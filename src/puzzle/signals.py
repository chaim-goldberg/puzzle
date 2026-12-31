"""Pure scoring math for stage 4 (filter + score).

Everything here is a plain function of numbers and strings: no network, no
database. score.py gathers the inputs and glues the parts together, so each
formula can be unit-tested and explained on its own.

Each `*_part` function returns (value 0..1, human detail, raw evidence dict).
"""

from __future__ import annotations

import math
import re
import statistics
from collections.abc import Iterable
from datetime import UTC, datetime
from typing import Any

from .licenses import classify_spdx, license_modes
from .models import LicenseClass, Mode, Piece, Repo, SizeClass

# ---------------------------------------------------------------------------
# Text: tokenize, light stemming, small synonym table
# ---------------------------------------------------------------------------

STOPWORDS = {
    "a", "an", "the", "and", "or", "for", "from", "to", "of", "in", "on", "with", "by", "into",
    "its", "it", "is", "are", "be", "as", "at", "this", "that", "your", "you", "our", "we", "us",
    "use", "using", "via", "like", "one", "any", "across", "between", "simple", "fast", "easy",
    "library", "libraries", "lib", "package", "framework", "tool", "tools", "app", "apps",
    "application", "code", "based", "support", "written", "implementation", "open", "source",
    "project", "reference", "let", "lets", "make", "turn", "get", "s", "what", "how", "who",
    "language", "modern", "high", "level", "performance", "powerful", "lightweight", "small",
    "pure", "official", "unofficial", "new", "more", "most", "very", "all", "other",
    # language names: the language is a qualifier, not a content word
    "python", "py", "javascript", "js", "typescript", "ts", "swift", "go", "golang", "rust",
    "java", "kotlin", "ruby", "php", "c", "cpp", "node", "nodejs", "objective", "objc",
}

# canonical token -> synonyms (all compared after stemming)
SYNONYMS: dict[str, list[str]] = {
    "tempo": ["bpm", "beat", "rhythm", "onset"],
    "audio": ["sound", "wav", "mp3", "signal"],
    "music": ["song", "songs", "track", "musical", "mir"],
    "fuzzy": ["fuzz", "approximate", "levenshtein", "similarity"],
    "tag": ["metadata", "id3", "tagger", "tagging"],
    "auth": ["authentication", "authorization", "login", "signin", "oauth", "sso"],
    "database": ["db", "sql", "orm"],
    "cli": ["commandline", "command", "terminal", "console", "shell"],
    "color": ["colour", "palette", "dominant"],
    "visualization": ["viz", "visualisation", "visualize", "chart", "plot"],
    "embed": ["embedding", "vector", "vectors"],
    "retry": ["backoff", "retrying"],
    "progress": ["progressbar", "bar"],
    "queue": ["job", "jobs", "worker"],
    "editor": ["wysiwyg"],
    "shortcut": ["hotkey", "hotkeys", "keybinding", "keyboard"],
    "update": ["updater", "autoupdate", "autoupdater"],
    "record": ["recorder", "capture", "screencast"],
    "video": ["movie", "clip", "clips"],
    "parse": ["parser", "parsing"],
    "split": ["splitter", "chunk", "chunking", "chunker"],
    "fingerprint": ["fingerprinting", "acoustid", "shazam"],
    "detect": ["detection", "detector", "estimation", "estimate", "extraction", "extract"],
    "graph": ["network", "force"],
    "date": ["datetime", "dates"],
    "pdf": ["pdfs"],
    "markdown": ["md"],
    "macos": ["mac", "osx", "cocoa", "appkit"],
    "client": ["bindings", "binding", "wrapper", "sdk", "webservice"],
    "skill": ["skills", "agent-skill", "agentskill"],
}


def split_words(text: str | None) -> list[str]:
    """Lowercase words; splits camelCase and any non-alphanumeric run."""
    if not text:
        return []
    text = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", text)
    return re.findall(r"[a-z0-9]+", text.lower())


def stem(word: str) -> str:
    """A deliberately small stemmer: plural, -ing, -ed, -er/-or, -ion, trailing e, double consonant."""
    w = word
    if len(w) <= 3 or w.isdigit():
        return w
    if w.endswith("sses"):
        w = w[:-2]
    elif w.endswith("ies") and len(w) > 4:
        w = w[:-3] + "y"
    elif w.endswith("es") and len(w) > 4 and w[-3] in "sxz" or w.endswith(("ches", "shes")):
        w = w[:-2]
    elif w.endswith("s") and not w.endswith(("ss", "us", "is")):
        w = w[:-1]
    for suf in ("ing", "ion", "ed", "er", "or"):
        if w.endswith(suf) and len(w) - len(suf) >= 4:
            w = w[: -len(suf)]
            break
    if w.endswith("e") and len(w) > 4:
        w = w[:-1]
    if len(w) > 4 and w[-1] == w[-2] and w[-1] not in "aeiouls":
        w = w[:-1]
    return w


def _build_canon() -> dict[str, str]:
    canon: dict[str, str] = {}
    for head, syns in SYNONYMS.items():
        h = stem(head)
        canon[h] = h
        for s in syns:
            canon.setdefault(stem(s), h)
    return canon


_CANON = _build_canon()


def norm_token(word: str) -> str:
    s = stem(word)
    return _CANON.get(s, s)


def tokens(text: str | None) -> list[str]:
    """Content tokens: split, drop stopwords, stem, map synonyms to a canonical token."""
    out = []
    for w in split_words(text):
        if w in STOPWORDS or len(w) < 2:
            continue
        t = norm_token(w)
        if t not in STOPWORDS:
            out.append(t)
    return out


_QUALIFIER = re.compile(r"\b(?:language|stars|forks|pushed|created|in|is|user|org|license|size|archived|fork):\S+")


def strip_qualifiers(q: str | None) -> str:
    """Remove GitHub search qualifiers (language:python, stars:>=500...) but keep topic:x values."""
    if not q:
        return ""
    q = re.sub(r"\btopic:(\S+)", r"\1", q)
    return _QUALIFIER.sub(" ", q)


def piece_terms(piece: Piece) -> dict[str, float]:
    """Weighted query terms for a piece: core phrasings 1.0, title 0.7, long/description 0.4."""
    weights: dict[str, float] = {}

    def add(text: str | None, w: float) -> None:
        for t in tokens(strip_qualifiers(text)):
            weights[t] = max(weights.get(t, 0.0), w)

    q = piece.queries
    add(q.short, 1.0)
    for a in q.alternates:
        add(a, 1.0)
    for t in q.topics:
        add(t.replace("-", " "), 1.0)
    add(piece.title, 0.7)
    add(q.long, 0.4)
    add(piece.description, 0.4)
    return weights


DESC_NORM_TOKENS = 30  # descriptions longer than this get a mild per-match discount


def desc_strength(desc_tokens: int, base: float = 0.85) -> float:
    """Match strength of a description token, discounted for very long descriptions.

    BM25's length normalisation in one line: a 120-token description that mentions
    everything matches each term by chance more often than a 10-token one.
    """
    if desc_tokens <= DESC_NORM_TOKENS:
        return base
    return base * (DESC_NORM_TOKENS / desc_tokens) ** 0.25


def repo_terms(repo: Repo) -> dict[str, float]:
    """Repo tokens with match strength: name and topics 1.0, description 0.85 (less if very long)."""
    strength: dict[str, float] = {}

    def add(text: str | None, s: float) -> None:
        for t in tokens(text):
            strength[t] = max(strength.get(t, 0.0), s)

    add(repo.description, desc_strength(len(tokens(repo.description))))
    for t in repo.topics:
        add(t.replace("-", " "), 1.0)
    add(repo.name.replace("-", " ").replace("_", " ").replace(".", " "), 1.0)
    return strength


def piece_phrases(piece: Piece) -> list[tuple[str, ...]]:
    """Multi-word core phrasings ("now playing", "dominant color") as token tuples."""
    q = piece.queries
    out: list[tuple[str, ...]] = []
    for text in [q.short, *q.alternates]:
        toks = tuple(tokens(strip_qualifiers(text)))
        if 2 <= len(toks) <= 4 and toks not in out:
            out.append(toks)
    return out


def phrase_match(phrase: tuple[str, ...], repo: Repo) -> float:
    """1.0 if the phrase is joined in the repo name (nowplaying-cli), 0.85 if contiguous in the
    description or a topic, else 0."""
    joined = "".join(phrase)
    name = "".join(tokens(repo.name.replace("-", " ").replace("_", " ").replace(".", " ")))
    if len(joined) >= 6 and joined in name:
        return 1.0
    for text in [repo.description or "", *[t.replace("-", " ") for t in repo.topics]]:
        toks = tokens(text)
        n = len(phrase)
        if any(tuple(toks[i:i + n]) == phrase for i in range(len(toks) - n + 1)):
            return 0.85
    return 0.0


def pool_term_weights(piece: Piece, repos: list[Repo], floor: float = 0.4, min_pool: int = 6) -> dict[str, float]:
    """Down-weight piece terms that most of this piece's candidates share (IDF over the pool).

    A term every candidate matches ("macos", "graph", "video") cannot tell them apart;
    it keeps `floor` of its weight. Pools smaller than `min_pool` are left alone.
    """
    if len(repos) < min_pool:
        return {}
    terms = piece_terms(piece)
    rts = [repo_terms(r) for r in repos]
    n = len(rts)
    return {t: round(1.0 - (1.0 - floor) * sum(1 for rt in rts if t in rt) / n, 3) for t in terms}


def lexical_fit(piece: Piece, repo: Repo, power: float = 0.6,
                pool_weights: dict[str, float] | None = None) -> tuple[float, dict[str, Any]]:
    """Weighted share of the piece's terms (and core phrases) found in the repo's name/topics/description.

    A query term that is only a substring of a compound repo name (fuzzy ~ rapidfuzz) counts 0.6.
    Multi-word core phrasings count as extra terms of weight 1.0 (see phrase_match).
    `pool_weights` (from pool_term_weights) scales terms most candidates share.
    The coverage is raised to `power` (<1) to spread out low coverage values.
    """
    q = piece_terms(piece)
    r = repo_terms(repo)
    if not q:
        return 0.0, {"terms": {}, "coverage": 0.0}
    pw = pool_weights or {}
    name_parts = [p for p in split_words(repo.name) if len(p) >= 5]
    matched: dict[str, float] = {}
    num = den = 0.0
    for term, w in q.items():
        w *= pw.get(term, 1.0)
        m = r.get(term, 0.0)
        if not m and len(term) >= 4:
            if any(term[:4] in part for part in name_parts):
                m = 0.6
        if m:
            matched[term] = round(m, 2)
        num += w * m
        den += w
    phrases = {}
    for ph in piece_phrases(piece):
        m = phrase_match(ph, repo)
        if m:
            phrases[" ".join(ph)] = m
        num += m
        den += 1.0
    cov = num / den if den else 0.0
    ev: dict[str, Any] = {"coverage": round(cov, 3), "matched": matched,
                          "missed": sorted(t for t in q if t not in matched)}
    if phrases:
        ev["phrases"] = phrases
    if pw:
        ev["shared_terms"] = sorted(t for t, v in pw.items() if v < 0.7)
    return cov ** power if cov > 0 else 0.0, ev


# ---------------------------------------------------------------------------
# Hard-gate heuristics: is this software at all?
# ---------------------------------------------------------------------------

_NOT_SOFTWARE_NAME = re.compile(
    r"(^awesome(?=[-_.]|$)|(?:^|[-_.])(?:tutorials?|courses?|books?|interviews?|cheat-?sheets?|roadmaps?|"
    r"resources|learning|notes|exercises|homework|100-days)(?=[-_.]|$))", re.I)
_NOT_SOFTWARE_DESC = re.compile(
    r"\b(curated|awesome)\s+list\b|\ba\s+(curated\s+)?list\s+of\b|\blist\s+of\s+(awesome|useful|great|the\s+best)\b|"
    r"\bcollection\s+of\s+(awesome\s+)?(resources|tutorials|links|articles|papers|notebooks|examples|books)\b|"
    r"\b(tutorials?|course\s+materials?|lecture\s+notes|interview\s+questions|cheat\s*sheet|study\s+guide)\b"
    r"(?!.*\b(library|framework|sdk|api|cli)\b)", re.I)
_MIRROR_DESC = re.compile(r"^\s*(\(?read[- ]only\)?\s+)?mirror\b|\b(read[- ]only|unofficial|automatic)\s+mirror\b|\bmirror\s+of\b", re.I)


def not_software(repo: Repo) -> str | None:
    """Reason string if the repo looks like a list/tutorial/mirror rather than reusable software."""
    desc = repo.description or ""
    topics = {t.lower() for t in repo.topics}
    if repo.name.lower() == "awesome" or "awesome-list" in topics or "awesome-lists" in topics:
        return "awesome-list"
    m = _NOT_SOFTWARE_NAME.search(repo.name)
    if m and not re.search(r"\b(library|framework|sdk|cli|engine|toolkit|package)\b", desc, re.I):
        return f"name suggests a '{m.group(1).strip('-_.').lower()}' repo, not software"
    if _MIRROR_DESC.search(desc):
        return "mirror of another repository"
    m = _NOT_SOFTWARE_DESC.search(desc)
    if m:
        return f"description reads like a resource collection ('{m.group(0).strip()}')"
    return None


_SUPERSEDED = re.compile(
    r"\b(deprecated|unmaintained|no\s+longer\s+(maintained|supported|developed|active)|not\s+maintained|"
    r"superseded|obsolete|abandoned|end[- ]of[- ]life)\b|\buse\s+[\w./@-]+\s+instead\b|"
    r"\b(project|repo|repository|library|package)\s+(has\s+)?moved\s+to\b|\bsee\s+[\w./@-]+\s+instead\b",
    re.I)


def superseded(text: str | None) -> str | None:
    if not text:
        return None
    m = _SUPERSEDED.search(text)
    return m.group(0) if m else None


# ---------------------------------------------------------------------------
# Time helpers
# ---------------------------------------------------------------------------


def parse_dt(s: str | None) -> datetime | None:
    if not s:
        return None
    try:
        d = datetime.fromisoformat(s.replace("Z", "+00:00"))
    except ValueError:
        return None
    return d if d.tzinfo else d.replace(tzinfo=UTC)


def days_since(s: str | None, now: datetime) -> float | None:
    d = parse_dt(s)
    return None if d is None else max(0.0, (now - d).total_seconds() / 86400)


def _interp(x: float, pts: list[tuple[float, float]]) -> float:
    """Piecewise-linear interpolation through (x, y) points sorted by x."""
    if x <= pts[0][0]:
        return pts[0][1]
    for (x0, y0), (x1, y1) in zip(pts, pts[1:], strict=False):
        if x <= x1:
            return y0 + (y1 - y0) * (x - x0) / (x1 - x0)
    return pts[-1][1]


# ---------------------------------------------------------------------------
# Parts
# ---------------------------------------------------------------------------


def recency_value(days: float | None, size: SizeClass, stale_days: float, dead_days: float) -> float:
    """1.0 if pushed within 90 days, sliding down to 'stale' and 'dead' anchors.

    Small focused / commodity pieces are often *finished* libraries that rarely change,
    so their curve is gentler (0.75 at stale, 0.45 at dead vs 0.5 / 0.15 for big pieces).
    """
    if days is None:
        return 0.5
    small = size in (SizeClass.SMALL_FOCUSED, SizeClass.COMMODITY)
    at_stale, at_dead, floor = (0.75, 0.45, 0.3) if small else (0.5, 0.15, 0.05)
    return _interp(days, [(90, 1.0), (stale_days, at_stale), (dead_days, at_dead), (dead_days * 2, floor)])


def release_value(days: float | None) -> float | None:
    if days is None:
        return None
    return _interp(days, [(180, 1.0), (365, 0.85), (730, 0.6), (1460, 0.3)])


def issue_close_value(median_days: float | None) -> float | None:
    if median_days is None:
        return None
    return _interp(median_days, [(3, 1.0), (14, 0.85), (60, 0.6), (180, 0.4), (365, 0.2)])


def contributors_value(n: int | None, size: SizeClass) -> float | None:
    """log-scaled; a small focused library reaches 1.0 at 15 contributors, a big one at 60."""
    if n is None:
        return None
    target = 15 if size in (SizeClass.SMALL_FOCUSED, SizeClass.COMMODITY) else 60
    return min(1.0, math.log10(n + 1) / math.log10(target + 1))


def median_days_to_close(issues: Iterable[dict]) -> tuple[float | None, int]:
    """Median days from open to close over real issues (PRs excluded)."""
    spans = []
    for i in issues:
        if i.get("is_pr"):
            continue
        a, b = parse_dt(i.get("created_at")), parse_dt(i.get("closed_at"))
        if a and b:
            spans.append(max(0.0, (b - a).total_seconds() / 86400))
    if len(spans) < 3:
        return None, len(spans)
    return statistics.median(spans), len(spans)


def health_part(repo: Repo, size: SizeClass, now: datetime, cfg: dict,
                deep: dict | None = None) -> tuple[float, str, dict]:
    """Weighted mean of sub-signals; missing sub-signals take the neutral value and say so."""
    stale = float(cfg.get("stale_days", 540))
    dead = float(cfg.get("dead_days", 1095))
    neutral = float(cfg.get("neutral", 0.5))
    w = cfg.get("health_parts") or {"recency": 0.4, "contributors": 0.25, "issues": 0.2, "release": 0.15}
    deep = deep or {}
    push_days = days_since(repo.pushed_at, now)
    rel = deep.get("latest_release")
    rel_days = days_since(rel.get("published_at"), now) if isinstance(rel, dict) else None
    issues = deep.get("issue_close") or {}
    med = issues.get("median_days")
    contrib = deep.get("contributors")

    subs: dict[str, float | None] = {
        "recency": recency_value(push_days, size, stale, dead),
        "contributors": contributors_value(contrib, size),
        "issues": issue_close_value(med),
        "release": release_value(rel_days),
    }
    bits, total, wsum = [], 0.0, 0.0
    for k, v in subs.items():
        wk = float(w.get(k, 0))
        val = neutral if v is None else v
        total += wk * val
        wsum += wk
    value = total / wsum if wsum else neutral
    bits.append(f"last push {push_days:.0f}d ago" if push_days is not None else "push date unknown")
    if contrib is not None:
        bits.append(f"{contrib} contributors")
    if med is not None:
        bits.append(f"issues closed in ~{med:.0f}d (median of {issues.get('n')})")
    if rel_days is not None:
        bits.append(f"latest release {rel_days:.0f}d ago")
    elif "latest_release" in deep:
        bits.append("no GitHub releases")
    missing = [k for k, v in subs.items() if v is None]
    if missing:
        bits.append(f"n/a (neutral): {', '.join(missing)}" if deep else "deep checks not run (neutral contributors/issues/release)")
    if push_days is not None and push_days > stale and size in (SizeClass.SMALL_FOCUSED, SizeClass.COMMODITY):
        bits.append("small piece: a finished library may rarely change, penalty softened")
    ev = {"push_days": None if push_days is None else round(push_days), "release_days": None if rel_days is None else round(rel_days),
          "contributors": contrib, "issue_median_days": med, "issue_n": issues.get("n"),
          "sub_values": {k: (None if v is None else round(v, 3)) for k, v in subs.items()}}
    return value, "; ".join(bits), ev


def popularity_part(stars: int, floor: int) -> tuple[float, str, dict]:
    """log10 stars mapped so floor/10 -> 0, the floor -> 0.5, floor*10 -> 1.

    For a small piece (floor 500) a 300-star niche repo scores ~0.39, not zero.
    """
    floor = max(1, int(floor))
    lo, hi = math.log10(max(floor / 10, 1)), math.log10(floor * 10)
    v = (math.log10(stars + 1) - lo) / (hi - lo) if hi > lo else 1.0
    v = min(1.0, max(0.02, v))
    rel = "above" if stars >= floor else "below"
    return v, f"{stars:,} stars, {rel} the {floor:,} floor for this size", {"stars": stars, "floor": floor}


def license_part(spdx: str | None, policy: dict) -> tuple[float, str, dict, LicenseClass, list[Mode]]:
    """Value from how many reuse modes the license leaves open under the project's policy."""
    lc = classify_spdx(spdx)
    modes, why = license_modes(lc, policy, spdx)
    if lc == LicenseClass.NONE:
        v = 0.1
    elif lc == LicenseClass.UNKNOWN:
        v = 0.5
    elif set(modes) >= {Mode.DEPEND, Mode.COPY, Mode.ADAPT}:
        v = 1.0 if lc == LicenseClass.PERMISSIVE else 0.8
    elif Mode.DEPEND in modes:
        v = 0.65
    else:
        v = 0.25
    detail = f"{spdx or 'no license'} ({lc.value}): {why}"
    return v, detail, {"spdx": spdx, "class": lc.value, "modes": [m.value for m in modes]}, lc, modes


_REGISTRY_NAME = {"npm": "npm", "pypi": "PyPI", "cargo": "crates.io", "maven": "Maven", "nuget": "NuGet",
                  "rubygems": "RubyGems"}


def adoption_part(dd: dict | None, neutral: float = 0.5) -> tuple[float, str, dict]:
    """deps.dev: dependents (log, 1000 -> 1.0), OpenSSF scorecard (0-10), published to a registry.

    Any missing piece is left out of the mean; with nothing at all the value is neutral.
    The package is counted but never named: deps.dev lists whoever claims the repo as source, and
    nothing has proved the claim at this stage. Proven names come from identity.py.
    """
    if not dd:
        return neutral, "deps.dev not checked (neutral)", {}
    if not dd.get("found"):
        return neutral, "no deps.dev record for this repo (neutral, not a penalty)", {"found": False, "error": dd.get("error")}
    comps: list[tuple[float, float]] = []
    bits = []
    dep = dd.get("dependents")
    prim = dd.get("primary_package")
    system = str(prim or "").split(":", 1)[0]
    registry = _REGISTRY_NAME.get(system, "registry")
    if dep is not None:
        comps.append((0.5, min(1.0, math.log10(dep + 1) / 3.0)))
        bits.append(f"{dep:,} dependents of the {registry} package deps.dev links to it")
    sc = dd.get("scorecard")
    if sc is not None:
        comps.append((0.3, max(0.0, min(1.0, sc / 10.0))))
        bits.append(f"OpenSSF scorecard {sc:.1f}/10")
    if prim:
        comps.append((0.2, 1.0))
    else:
        comps.append((0.2, 0.3))
        bits.append(dd.get("note") or "no registry package built from this repo")
    if dep is None and prim:
        bits.append(f"deps.dev links a package on {registry} to it; dependents unknown (best effort)")
    wsum = sum(w for w, _ in comps)
    v = sum(w * x for w, x in comps) / wsum if wsum else neutral
    return v, "; ".join(bits), {k: dd.get(k) for k in ("dependents", "scorecard", "maintained")} | {
        "registry": system or None, "packages": len(dd.get("packages") or [])}
