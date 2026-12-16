"""Mine curated awesome-lists: match list lines to a piece, return linked GitHub repos.

An awesome list is a README where each bullet line names a project, links it,
and describes it in a few words, grouped under headings ("## Audio"). Human
curation surfaces repos that search ranking buries (marketing descriptions,
odd names), so a line whose words and heading overlap the piece is a strong hint.

Parsing is plain text: no markdown library, one pass, heading stack kept.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from .queries import tokens

GITHUB_LINK = re.compile(r"github\.com/([A-Za-z0-9][A-Za-z0-9-]*)/([A-Za-z0-9._-]+)")
HEADING = re.compile(r"^(#{1,6})\s+(.*)$")
NOT_OWNERS = {"sponsors", "topics", "orgs", "features", "marketplace", "apps", "settings", "site",
              "about", "collections", "trending", "search", "login", "join", "notifications", "explore"}


@dataclass
class ListLine:
    repo: str  # owner/name of the first GitHub repo linked on the line
    text: str  # line text with links stripped
    headings: list[str] = field(default_factory=list)  # heading path, outermost first
    line_no: int = 0
    score: float = 0.0


def first_repo_link(line: str) -> str | None:
    for m in GITHUB_LINK.finditer(line):
        owner, name = m.group(1), m.group(2)
        name = re.sub(r"\.git$", "", name).rstrip(".")
        if owner.lower() in NOT_OWNERS or not name or name.startswith("."):
            continue
        return f"{owner}/{name}"
    return None


def _strip_links(line: str) -> str:
    line = re.sub(r"!\[[^\]]*\]\([^)]*\)", " ", line)  # images/badges
    line = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", line)  # [text](url) -> text
    line = re.sub(r"https?://\S+", " ", line)
    line = re.sub(r"<[^>]+>", " ", line)
    return re.sub(r"\s+", " ", line).strip(" -*")


def parse_lines(markdown: str, self_repo: str | None = None) -> list[ListLine]:
    """Every line that links a GitHub repo, with the heading path it sits under."""
    out: list[ListLine] = []
    stack: list[tuple[int, str]] = []
    in_code = False
    for i, raw in enumerate(markdown.splitlines(), 1):
        if raw.strip().startswith("```"):
            in_code = not in_code
            continue
        if in_code:
            continue
        h = HEADING.match(raw.strip())
        if h:
            level = len(h.group(1))
            stack = [s for s in stack if s[0] < level] + [(level, _strip_links(h.group(2)))]
            continue
        repo = first_repo_link(raw)
        if not repo:
            continue
        if self_repo and repo.lower() == self_repo.lower():
            continue
        out.append(ListLine(repo=repo, text=_strip_links(raw), headings=[s[1] for s in stack], line_no=i))
    return out


def score_line(line: ListLine, keywords: dict[str, float], heading_weight: float = 0.5) -> float:
    """Sum of keyword weights found in the line, plus a fraction for heading matches.

    A line must match at least one keyword itself; a heading alone ("## Audio")
    is too weak, since every line under it would tie.
    """
    words = set(tokens(line.text))
    # the repo name counts as line text ("tqdm", "rapidfuzz")
    words |= set(tokens(line.repo.split("/")[1].replace("-", " ").replace("_", " ")))
    own = sum(w for k, w in keywords.items() if k in words)
    if own <= 0:
        return 0.0
    head_words = set()
    for h in line.headings:
        head_words |= set(tokens(h))
    head = sum(w for k, w in keywords.items() if k in head_words and k not in words)
    return own + heading_weight * head


def best_lines(lines: list[ListLine], keywords: dict[str, float], min_score: float,
               limit: int) -> list[ListLine]:
    """Top `limit` lines by score (distinct repos), ties broken by list order."""
    scored = []
    for ln in lines:
        ln.score = score_line(ln, keywords)
        if ln.score >= min_score:
            scored.append(ln)
    scored.sort(key=lambda x: (-x.score, x.line_no))
    seen: set[str] = set()
    out = []
    for ln in scored:
        key = ln.repo.lower()
        if key in seen:
            continue
        seen.add(key)
        out.append(ln)
        if len(out) >= limit:
            break
    return out


def is_awesome_list(repo: str) -> bool:
    return "awesome" in repo.split("/")[1].lower()
