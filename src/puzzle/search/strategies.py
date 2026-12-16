"""Search strategies and named strategy sets.

A strategy takes (ctx, piece) and returns one `QueryRun` per query it ran: the
query text and the repos it returned, in rank order. The engine turns every
(strategy, query, rank) into a `StrategyHit` and fuses them (fusion.py).

Letters A-E reproduce search-run-1 exactly (same query shapes, same fixed
5,000-star floor). The rest are the follow-ups search-run-1 suggested.
To add a strategy: write `def my_strategy(ctx, piece) -> list[QueryRun]`,
register it in STRATEGIES, and add it to a set in STRATEGY_SETS.
"""

from __future__ import annotations

import logging
import re
import urllib.parse
from collections.abc import Callable
from dataclasses import dataclass, field

from ..context import Context
from ..models import Piece, Repo
from . import awesome as aw
from .queries import piece_keywords, piece_language, plain_words, split_qualifiers, with_language

log = logging.getLogger(__name__)

FIXED_FLOOR = 5000  # search-run-1's E


@dataclass
class QueryRun:
    query: str
    repos: list[Repo] = field(default_factory=list)
    total: int | None = None  # total_count when the source reports it


Strategy = Callable[[Context, Piece], list[QueryRun]]


def _search(ctx: Context, q: str, sort: str | None = None) -> QueryRun:
    repos, total = ctx.gh.search_repos(q, sort=sort)
    return QueryRun(q, repos, total)


def _scfg(ctx: Context, key: str, default=None):
    return ctx.cfg.get_path(f"search.{key}", default)


# -- search-run-1 strategies -------------------------------------------------


def strat_A(ctx: Context, piece: Piece) -> list[QueryRun]:
    """Long query (4-6 words), best match."""
    if not piece.queries.long:
        return []
    return [_search(ctx, with_language(piece.queries.long, piece))]


def strat_B(ctx: Context, piece: Piece) -> list[QueryRun]:
    """Long query + stars:>=5000, best match."""
    if not piece.queries.long:
        return []
    return [_search(ctx, f"{with_language(piece.queries.long, piece)} stars:>={FIXED_FLOOR}")]


def strat_C(ctx: Context, piece: Piece) -> list[QueryRun]:
    """Long query sorted by stars."""
    if not piece.queries.long:
        return []
    return [_search(ctx, with_language(piece.queries.long, piece), sort="stars")]


def strat_D(ctx: Context, piece: Piece) -> list[QueryRun]:
    """Short query (1-3 words), best match. search-run-1's best single method."""
    return [_search(ctx, with_language(piece.queries.short, piece))]


def strat_E(ctx: Context, piece: Piece) -> list[QueryRun]:
    """Short query + fixed stars:>=5000, sorted by stars (reproduces search-run-1)."""
    return [_search(ctx, f"{with_language(piece.queries.short, piece)} stars:>={FIXED_FLOOR}", sort="stars")]


def star_floor(ctx: Context, piece: Piece) -> int:
    floors = _scfg(ctx, "star_floor", {}) or {}
    return int(floors.get(piece.size.value, FIXED_FLOOR))


def strat_E_scaled(ctx: Context, piece: Piece) -> list[QueryRun]:
    """Short query + size-scaled star floor (search.star_floor), sorted by stars."""
    return [_search(ctx, f"{with_language(piece.queries.short, piece)} stars:>={star_floor(ctx, piece)}", sort="stars")]


# -- follow-up strategies ----------------------------------------------------


def strat_alt(ctx: Context, piece: Piece) -> list[QueryRun]:
    """D on N alternate phrasings; N from search.alternates_by_size."""
    n = int((_scfg(ctx, "alternates_by_size", {}) or {}).get(piece.size.value, 1))
    short = piece.queries.short.strip().lower()
    alts = [a for a in piece.queries.alternates if a.strip().lower() != short][:n]
    return [_search(ctx, with_language(a, piece)) for a in alts]


def strat_topic(ctx: Context, piece: Piece) -> list[QueryRun]:
    """topic:<slug> sorted by stars, for the piece's topic slugs."""
    n = int(_scfg(ctx, "max_topics", 2))
    runs = []
    for slug in piece.queries.topics[:n]:
        slug = slug.strip().lower().replace(" ", "-")
        if slug:
            runs.append(_search(ctx, with_language(f"topic:{slug}", piece), sort="stars"))
    return runs


def strat_readme(ctx: Context, piece: Piece) -> list[QueryRun]:
    """<short words> in:readme: finds repos whose description is marketing copy."""
    words, quals = split_qualifiers(with_language(piece.queries.short, piece))
    if not words:
        return []
    return [_search(ctx, " ".join(words + ["in:readme"] + quals))]


def awesome_lists_for(ctx: Context, piece: Piece) -> list[str]:
    lists = _scfg(ctx, "awesome_lists", {}) or {}
    lang = piece_language(piece)
    return list(lists.get(lang or "any", []) or lists.get("any", []))


def strat_awesome(ctx: Context, piece: Piece) -> list[QueryRun]:
    """Mine curated awesome-lists for the piece's language.

    Each list README is fetched once (cached 30 days), lines linking a GitHub repo
    are scored by overlap with the piece's keywords and the heading they sit
    under, and the best few are resolved to repos (capped: each is a core call).
    A list-of-lists (lines linking other awesome-* repos) is followed one hop.
    """
    keywords = piece_keywords(piece)
    min_score = float(_scfg(ctx, "awesome_min_score", 2.0))
    cap = int(_scfg(ctx, "awesome_max_resolve", 8))
    max_sub = int(_scfg(ctx, "awesome_max_sublists", 2))

    candidates: list[tuple[aw.ListLine, str]] = []  # (line, list it came from)
    queue = awesome_lists_for(ctx, piece)
    seen_lists: set[str] = set()
    hops = 0
    while queue:
        lst = queue.pop(0)
        if lst.lower() in seen_lists:
            continue
        seen_lists.add(lst.lower())
        text, _ = ctx.gh.readme(lst)
        if not text:
            continue
        lines = aw.parse_lines(text, self_repo=lst)
        best = aw.best_lines(lines, keywords, min_score, cap * 2)
        for ln in best:
            if aw.is_awesome_list(ln.repo):
                if hops < max_sub:
                    queue.append(ln.repo)
                    hops += 1
                continue
            candidates.append((ln, lst))

    candidates.sort(key=lambda c: (-c[0].score, c[0].line_no))
    order: list[tuple[str, Repo]] = []
    seen: set[int] = set()
    for ln, lst in candidates:
        if len(order) >= cap:
            break
        repo = ctx.gh.get_repo(ln.repo)
        if not repo or repo.id in seen:
            continue
        seen.add(repo.id)
        order.append((lst, repo))
        ctx.fetcher.add_trimmed(len(ln.text) + len(repo.full_name) + 20)
    # one ranked list across all lists (rank = line score order); the query names the lists
    if not order:
        return []
    query = "awesome:" + ",".join(sorted({lst for lst, _ in order}))
    return [QueryRun(query, [r for _, r in order])]


GITHUB_URL = re.compile(r"github\.com[/:]([A-Za-z0-9][A-Za-z0-9-]*)/([A-Za-z0-9._-]+?)(?:\.git)?(?:[/#?].*)?$")


def repo_from_url(url: str | None) -> str | None:
    if not url:
        return None
    m = GITHUB_URL.search(url.strip())
    if not m:
        return None
    return f"{m.group(1)}/{m.group(2)}"


def strat_npm(ctx: Context, piece: Piece) -> list[QueryRun]:
    """npm registry search -> repository URL -> GitHub repo (JS/TS pieces only).

    Registries rank by real usage signals (downloads, dependents), which GitHub
    search does not see.
    """
    if not ctx.cfg.get_path("external.npm_search", True):
        return []
    if piece_language(piece) not in ("javascript", "typescript"):
        return []
    text = plain_words(piece.queries.short)
    if not text:
        return []
    url = "https://registry.npmjs.org/-/v1/search?" + urllib.parse.urlencode({"text": text, "size": "10"})
    data = ctx.fetcher.get_json(url, cache_kind="search")
    if not data:
        return []
    cap = int(_scfg(ctx, "npm_max_resolve", 5))
    repos: list[Repo] = []
    seen: set[int] = set()
    for obj in data.get("objects", []):
        if len(repos) >= cap:
            break
        pkg = obj.get("package") or {}
        name = repo_from_url((pkg.get("links") or {}).get("repository"))
        if not name:
            continue
        repo = ctx.gh.get_repo(name)
        if repo and repo.id not in seen:
            seen.add(repo.id)
            repos.append(repo)
            ctx.fetcher.add_trimmed(len(pkg.get("name", "")) + len(repo.full_name) + 20)
    return [QueryRun(f"npm:{text}", repos)] if repos else []


def strat_code(ctx: Context, piece: Piece) -> list[QueryRun]:
    """GitHub code search (10/min): repos whose files mention the short words.

    Off by default: slow budget, and code hits favor big monorepos. Useful for
    finding a module inside a big repo (search-run-1's LangChain splitter case).
    """
    words, quals = split_qualifiers(with_language(piece.queries.short, piece))
    if not words:
        return []
    q = " ".join(words + quals)
    hits = ctx.gh.search_code(q)
    repos: list[Repo] = []
    seen: set[int] = set()
    for h in hits:
        rid = h.get("repo_id")
        if not rid or rid in seen:
            continue
        seen.add(rid)
        known = ctx.db.get_repo(rid)
        repos.append(known or Repo(id=rid, full_name=h.get("full_name") or str(rid), source="github:code"))
    return [QueryRun(f"code:{q}", repos)]


def strat_web(ctx: Context, piece: Piece) -> list[QueryRun]:
    """Web-search hook (stub: returns []).

    search-run-1's web search found 17/30 at ~7x the tokens and ranked forks
    above originals. To plug a provider in: query it with something like
    f"best open source github library for {piece.title}", extract
    github.com/<owner>/<repo> links from the result snippets/URLs in order
    (`repo_from_url`), resolve each with `ctx.gh.get_repo(name)` (follows
    renames; fork parents are replaced by the engine), and return
    [QueryRun(f"web:{query}", repos)]. Provider calls should go through
    `ctx.fetcher.request` so they are cached, rate-limited and counted. No free,
    keyless, sign-up-free web search API is wired in, so this stays empty.
    """
    return []


STRATEGIES: dict[str, Strategy] = {
    "A": strat_A,
    "B": strat_B,
    "C": strat_C,
    "D": strat_D,
    "E": strat_E,
    "E-scaled": strat_E_scaled,
    "alt": strat_alt,
    "topic": strat_topic,
    "readme": strat_readme,
    "awesome": strat_awesome,
    "npm": strat_npm,
    "code": strat_code,
    "web": strat_web,
}

# Which config weight key each strategy uses (search.strategy_weights).
WEIGHT_KEY = {"A": "long", "B": "long", "C": "long", "E-scaled": "E"}


STRATEGY_SETS: dict[str, list[str]] = {
    # search-run-1, one at a time
    "A": ["A"],
    "B": ["B"],
    "C": ["C"],
    "D": ["D"],
    "E": ["E"],
    "E-scaled": ["E-scaled"],
    # search-run-1's recommendation, fixed and scaled floor
    "DE": ["D", "E"],
    "DE-scaled": ["D", "E-scaled"],
    # one follow-up at a time on top of DE-scaled (ablations)
    "DE+alt": ["D", "E-scaled", "alt"],
    "DE+topic": ["D", "E-scaled", "topic"],
    "DE+readme": ["D", "E-scaled", "readme"],
    "DE+awesome": ["D", "E-scaled", "awesome"],
    "DE+npm": ["D", "E-scaled", "npm"],
    # everything search-run-1 ran on GitHub
    "ABCDE": ["A", "B", "C", "D", "E"],
    # cheaper default: within one top-5 hit of puzzle on the eval, ~2 fewer searches per piece
    "lean": ["D", "E-scaled", "alt", "awesome"],
    # Puzzle's default (see config search.default_strategy_set and the eval evidence)
    "puzzle": ["D", "E-scaled", "alt", "topic", "awesome", "npm"],
    # everything cheap (no code search)
    "wide": ["D", "E-scaled", "alt", "topic", "awesome", "npm", "readme"],
    "code": ["code"],
}


def strategy_weight(ctx: Context, name: str) -> float:
    weights = _scfg(ctx, "strategy_weights", {}) or {}
    if name in weights:
        return float(weights[name])
    return float(weights.get(WEIGHT_KEY.get(name, name), 1.0))
