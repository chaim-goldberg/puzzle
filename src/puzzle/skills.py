"""Puzzle for agent skills: role -> capabilities -> published skills -> install / adapt / reference / build.

The same idea as the repo pipeline, one level down. A candidate is a skill folder (SKILL.md
plus its files) inside a repo, often one of dozens in a collection, so search, license and
trust are judged per folder, not per repo.

Sources (config `skills.*`):
  lists        curated lists, parsed from their README (ComposioHQ/awesome-claude-skills, ...)
  collections  repos holding many skills: every SKILL.md in their tree, with its frontmatter
  code search  `filename:SKILL.md <query>` per capability, for skills no list knows yet

A list is a place to discover skills, never a source of rights. ComposioHQ/awesome-claude-skills
(81k stars) says Apache-2.0 in its README but has no LICENSE file; the skills it links keep their
own terms, and inside one repo a skill folder can carry its own LICENSE (anthropics/skills does).

Stages, each saved in runs/<id>/:
  capabilities.json  the role as recurring tasks an agent skill could take on (LLM, or YAML)
  index.json         skill entries from every source
  matches.json       per capability: lexical shortlist, then the LLM fit judge
  inspect.json       top skills: SKILL.md, files, license (folder first), repo health, risk scan
  decisions.json     install / adapt / reference / build / avoid per capability
  SKILLS_REPORT.md, skills-ledger.json, kit/   (install steps; drafts for skills to build)

Puzzle never runs or installs a skill: it prints the steps. Skills are instructions an agent
follows, so a skill that pipes curl into a shell or tells the agent to hide things from the
user is flagged `avoid` whatever its fit.
"""

from __future__ import annotations

import posixpath
import re
import shlex
import unicodedata
from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, Field

from . import signals
from .context import Context
from .licenses import classify_spdx, license_modes, obligations, read_license_text
from .llm import LLMLog, llm_warnings, rules_only_banner
from .llm import available as llm_available
from .manifests import valid_full_name
from .models import LicenseClass, Mode, Piece, QuerySet, Repo, SizeClass, now_iso
from .prose import Prose, plan_text
from .runstore import RunStore

# ---------------------------------------------------------------------------
# Models
# ---------------------------------------------------------------------------


class Capability(BaseModel):
    id: str
    title: str
    description: str = ""
    queries: list[str] = Field(default_factory=list)  # how a skill author would name it
    why: str = ""


class CapabilitySet(BaseModel):
    role: str
    source: str = "yaml"
    capabilities: list[Capability]
    created_at: str = Field(default_factory=now_iso)


class SkillEntry(BaseModel):
    repo: str  # owner/name
    path: str = ""  # folder inside the repo ("" = the repo is the skill)
    name: str
    description: str = ""
    category: str = ""
    url: str = ""
    sources: list[str] = Field(default_factory=list)

    @property
    def key(self) -> str:
        return f"{self.repo}:{self.path}" if self.path else self.repo


class SkillIndex(BaseModel):
    entries: list[SkillEntry]
    counts: dict[str, int] = Field(default_factory=dict)  # source -> entries
    external_links: int = 0  # list links outside GitHub (not checked)
    errors: list[str] = Field(default_factory=list)
    created_at: str = Field(default_factory=now_iso)


class SkillMatch(BaseModel):
    key: str
    name: str
    lexical: float
    llm_rating: float | None = None
    llm_why: str = ""
    fit: float = 0.0


class CapabilityMatches(BaseModel):
    capability_id: str
    matches: list[SkillMatch]


class SkillInspection(BaseModel):
    key: str
    repo: str
    path: str
    skill_md: str | None = None  # path of the SKILL.md read
    frontmatter: dict[str, Any] = Field(default_factory=dict)
    files: list[str] = Field(default_factory=list)
    scripts: list[str] = Field(default_factory=list)
    license_spdx: str | None = None
    license_source: str = ""
    license_class: LicenseClass = LicenseClass.UNKNOWN
    bring: dict[str, str] = Field(default_factory=dict)  # license and NOTICE files outside the folder -> their name in the copy
    by_hand: dict[str, str] = Field(default_factory=dict)  # such files the install steps don't copy -> why not
    links: list[str] = Field(default_factory=list)  # links the install steps would copy, wherever they point
    twins: list[str] = Field(default_factory=list)  # paths a Mac puts in this folder, or over a file in it, on top of `files`
    files_cut: bool = False  # GitHub's list of the repo's files is not complete
    stars: int = 0
    pushed_at: str | None = None
    archived: bool = False
    marketplace: bool = False  # repo ships .claude-plugin/marketplace.json
    head_sha: str | None = None
    risk_level: str = "low"  # low | medium | high
    risks: list[str] = Field(default_factory=list)
    needs_account: list[str] = Field(default_factory=list)
    errors: list[str] = Field(default_factory=list)


class SkillDecision(BaseModel):
    capability_id: str
    mode: str  # install | adapt | reference | build | avoid
    pick: str | None = None  # skill key
    runner_up: str | None = None
    reason: str = ""
    install: list[str] = Field(default_factory=list)
    license_consequence: str = ""
    risks: list[str] = Field(default_factory=list)
    draft: str | None = None  # SKILL.md draft when mode is build


class SkillsResult(BaseModel):
    role: str
    decisions: list[SkillDecision]
    created_at: str = Field(default_factory=now_iso)


# ---------------------------------------------------------------------------
# Parsing (pure)
# ---------------------------------------------------------------------------

_ITEM = re.compile(r"^\s*[-*]\s+\[([^\]]+)\]\(([^)\s]+)\)\s*(?:[-–—:]\s*(.*))?$")
_HEADING = re.compile(r"^(#{2,4})\s+(.*?)\s*$")
_BYLINE = re.compile(r"\s*\*?\s*By \[@[^\]]+\]\([^)]*\)\s*\*?\s*$")
_GH = re.compile(r"^https?://github\.com/([\w.-]+)/([\w.-]+?)(?:\.git)?(?:/(?:tree|blob)/[^/]+(?:/(.*?))?)?/?(?:#.*)?$")
_SAFE_PART = re.compile(r"[\w .,+@()-]+")
_MAX_NAME = 251  # bytes: a file system allows 255, and the clone's folder adds "-src"
_LINK = "120000"  # git's file mode for one
_COMMIT = re.compile(r"[0-9a-f]{40}")


def _safe_path(path: str) -> bool:
    """A path from someone else's repo that may go into a command, quoted: plain names only, none of them . or .."""
    return all(_SAFE_PART.fullmatch(part) and part not in (".", "..") and len(part.encode()) <= _MAX_NAME for part in path.split("/"))


def _fold(path: str) -> str:
    """The same for every path a Mac takes for the same file: NOTICE and notice, an accent written in one way or another."""
    return unicodedata.normalize("NFD", path).casefold()


def _safe_repo(repo: str) -> bool:
    return valid_full_name(repo) and _safe_path(repo)


def _shown(text: str) -> str:
    """A stranger's repo, folder or file name in a report: nothing in it can start a new line, a code block, a
    table cell or HTML. No brackets: in zsh `(e,command,)` runs the command, also in a line of prose pasted by mistake."""
    return re.sub(r"[^\w .,+@:/-]+", "?", text)


DEFAULT_SKIP = (r"contents|table of contents|getting started|creating skills|contributing|resources|"
                r"community|inspiration|license|quickstart|what are|join|faq|tutorials?|articles?|blogs?")


def parse_github_url(url: str, list_repo: str) -> tuple[str, str] | None:
    """(owner/name, folder) for a skill link; None for links outside GitHub."""
    url = url.strip()
    if url.startswith("#"):
        return None
    if not re.match(r"^[a-z]+://", url):  # relative link inside the list repo
        path = url.lstrip("./").rstrip("/")
        return (list_repo, path) if path else None
    m = _GH.match(url)
    if not m:
        return None
    owner, name, path = m.group(1), m.group(2), (m.group(3) or "").rstrip("/")
    if not _safe_repo(f"{owner}/{name}"):
        return None
    if path.endswith("SKILL.md"):
        path = posixpath.dirname(path)
    return f"{owner}/{name}", path


def parse_list(markdown: str, list_repo: str, skip: str = DEFAULT_SKIP) -> tuple[list[SkillEntry], int]:
    """Skill entries from an awesome-list README: `- [name](url) - description` under headings."""
    skip_re = re.compile(rf"^\W*({skip})\b", re.I)
    entries: list[SkillEntry] = []
    external = 0
    category, skipping = "", False
    in_code = False
    for line in markdown.splitlines():
        if line.strip().startswith("```"):
            in_code = not in_code
            continue
        if in_code:
            continue
        h = _HEADING.match(line)
        if h:
            category = re.sub(r"[^\w\s&/+-]", "", h.group(2)).strip()
            skipping = bool(skip_re.match(category))
            continue
        if skipping:
            continue
        m = _ITEM.match(line)
        if not m:
            continue
        name, url, desc = m.group(1).strip(), m.group(2), _BYLINE.sub("", m.group(3) or "").strip()
        where = parse_github_url(url, list_repo)
        if where is None:
            if not url.startswith("#"):
                external += 1
            continue
        repo, path = where
        entries.append(SkillEntry(repo=repo, path=path, name=name, description=desc, category=category,
                                  url=url, sources=[f"list:{list_repo}"]))
    return entries, external


_FRONT = re.compile(r"^---\s*\n(.*?)\n---\s*(?:\n|$)", re.S)


def parse_frontmatter(text: str | None) -> dict[str, Any]:
    """YAML frontmatter of a SKILL.md (name, description, ...); {} if absent or broken."""
    if not text:
        return {}
    m = _FRONT.match(text.lstrip("﻿"))
    if not m:
        return {}
    try:
        data = yaml.safe_load(m.group(1))
        return data if isinstance(data, dict) else {}
    except yaml.YAMLError:
        out = {}
        for key in ("name", "description"):
            km = re.search(rf"^{key}:\s*(.+)$", m.group(1), re.M)
            if km:
                out[key] = km.group(1).strip().strip("\"'")
        return out


def merge_entries(entries: list[SkillEntry]) -> list[SkillEntry]:
    """One entry per (repo, folder), case-insensitive; keeps every source and the longest description."""
    by: dict[str, SkillEntry] = {}
    for e in entries:
        k = e.key.lower()
        if k not in by:
            by[k] = e.model_copy(deep=True)
            continue
        cur = by[k]
        cur.sources = sorted(set(cur.sources) | set(e.sources))
        if len(e.description) > len(cur.description):
            cur.description = e.description
        cur.category = cur.category or e.category
    return list(by.values())


# --- risk scan --------------------------------------------------------------

_HIGH = [
    (re.compile(r"\b(curl|wget)\b[^\n|]*\|\s*(sudo\s+)?(ba|z)?sh\b", re.I), "pipes a download into a shell"),
    (re.compile(r"ignore (all |any )?(previous|prior|above) instructions|disregard (the |your )?(system|previous)",
                re.I), "tries to override the agent's instructions"),
    # concealment, not workflow: "do NOT show the user any image before resizing" is fine
    (re.compile(r"(do not|don't|never) (tell|inform|mention to|let) the user (know )?(that|about|what|you)\b|"
                r"without (telling|asking|informing|notifying) the user|"
                r"(keep|hide) (this|it|these) (secret |hidden )?from the user", re.I),
     "tells the agent to hide actions from the user"),
    (re.compile(r"~/\.ssh/|id_rsa|\.aws/credentials|AWS_SECRET_ACCESS_KEY", re.I), "touches credential files"),
]
_MEDIUM = [
    (re.compile(r"\b(pip3?|uv|npm|pnpm|yarn|brew|cargo|gem)\s+(install|add|i)\b|\bnpx\s+[\w@]", re.I),
     "installs packages"),
    (re.compile(r"\bsudo\b|\brm\s+-rf\b", re.I), "runs privileged or destructive commands"),
]
_ACCOUNT = re.compile(r"\b(api[ _-]?key|access[ _-]token|sign[ -]?up|subscription|paid plan|billing|"
                      r"composio|openai_api_key|anthropic_api_key)\b", re.I)
SCRIPT_EXT = (".py", ".sh", ".bash", ".zsh", ".js", ".mjs", ".ts", ".rb", ".ps1", ".pl")


def scan_skill(text: str | None, files: list[str]) -> tuple[str, list[str], list[str]]:
    """(risk level, risks, needs-account words) from SKILL.md text and the folder's file names."""
    text = text or ""
    risks: list[str] = []
    level = "low"
    for rx, what in _HIGH:
        if rx.search(text):
            risks.append(what)
            level = "high"
    for rx, what in _MEDIUM:
        if rx.search(text):
            risks.append(what)
            level = "medium" if level == "low" else level
    scripts = [f for f in files if f.lower().endswith(SCRIPT_EXT)]
    if scripts:
        risks.append(f"ships {len(scripts)} script(s) the agent may run (read them first)")
        level = "medium" if level == "low" else level
    accounts = sorted({m.group(0).lower() for m in _ACCOUNT.finditer(text)})
    return level, risks, accounts


# ---------------------------------------------------------------------------
# Stage: capabilities
# ---------------------------------------------------------------------------

CAP_SCHEMA = {
    "type": "object",
    "properties": {
        "capabilities": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "id": {"type": "string"},
                    "title": {"type": "string"},
                    "description": {"type": "string"},
                    "queries": {"type": "array", "items": {"type": "string"}},
                    "why": {"type": "string"},
                },
                "required": ["id", "title", "description", "queries", "why"],
            },
        }
    },
    "required": ["capabilities"],
}

CAP_SYSTEM = (
    "You break a job role into the recurring tasks where an agent skill would help. An agent "
    "skill is a folder with a SKILL.md playbook (plus optional scripts) that an AI agent loads "
    "when a task matches. Answer only with JSON matching the schema."
)


def cap_prompt(role: str, n: int) -> str:
    return (
        f"Role:\n{role.strip()}\n\n"
        f"List {n - 2} to {n} capabilities this person needs again and again, each a task an agent "
        "skill could do or guide end to end. Prefer concrete, repeatable work over vague traits. "
        "id: short kebab-case. queries: 2-4 short phrases the way a skill author would name such a "
        "skill (e.g. 'changelog generator', 'pdf forms'), no quotes or qualifiers. why: what the "
        "role loses without it, one sentence."
    )


def load_capabilities(path: str | Path) -> CapabilitySet:
    data = yaml.safe_load(Path(path).read_text()) or {}
    caps = [Capability(**c) for c in data.get("capabilities", [])]
    for c in caps:
        if "/" in c.id or not _safe_path(c.id):  # its draft goes into kit/<id>/
            raise ValueError(f"capability id {c.id!r} can't be a folder name: use letters, digits, - and _")
    return CapabilitySet(role=data.get("role", Path(path).stem), source="yaml", capabilities=caps)


def decompose_role(ctx: Context, role: str) -> CapabilitySet:
    n = int(ctx.cfg.get_path("skills.capabilities", 7))
    ans = ctx.ask(cap_prompt(role, n), CAP_SCHEMA, system=CAP_SYSTEM, tag="skills-capabilities")
    caps = []
    seen: set[str] = set()
    for c in (ans or {}).get("capabilities", []):
        cid = re.sub(r"[^a-z0-9-]+", "-", str(c.get("id", "")).lower()).strip("-") or f"cap{len(caps) + 1}"
        if cid in seen:
            continue
        seen.add(cid)
        qs = [q.strip() for q in c.get("queries", []) if str(q).strip()][:4]
        caps.append(Capability(id=cid, title=c.get("title", cid), description=c.get("description", ""),
                               queries=qs or [c.get("title", cid)], why=c.get("why", "")))
    if not caps:
        raise ValueError("the LLM returned no capabilities for this role")
    return CapabilitySet(role=role.strip(), source=f"llm:{ctx.llm.name}", capabilities=caps)


# ---------------------------------------------------------------------------
# Stage: index
# ---------------------------------------------------------------------------


def _default_branch(ctx: Context, repo: str) -> str | None:
    r = ctx.gh.get_repo(repo)
    return r.default_branch if r else None


def build_index(ctx: Context, caps: CapabilitySet | None = None) -> SkillIndex:
    scfg = ctx.cfg.get("skills", {}) or {}
    entries: list[SkillEntry] = []
    counts: dict[str, int] = {}
    errors: list[str] = []
    external = 0
    for lst in scfg.get("lists", []):
        text, _ = ctx.gh.readme(lst)
        if not text:
            errors.append(f"list {lst}: README unavailable")
            continue
        got, ext = parse_list(text, lst, scfg.get("skip_sections", DEFAULT_SKIP))
        entries += got
        external += ext
        counts[f"list:{lst}"] = len(got)
    cap_n = int(scfg.get("max_per_collection", 60))
    for coll in scfg.get("collections", []):
        branch = _default_branch(ctx, coll)
        if not branch:
            errors.append(f"collection {coll}: repo unavailable")
            continue
        tree, _ = ctx.gh.tree(coll, branch)
        paths = sorted(t["path"] for t in tree if t["type"] == "blob" and t["path"].endswith("SKILL.md"))[:cap_n]
        n = 0
        for p in paths:
            fm = parse_frontmatter(ctx.gh.file_text(coll, p, branch))
            folder = posixpath.dirname(p)
            entries.append(SkillEntry(repo=coll, path=folder, name=str(fm.get("name") or posixpath.basename(folder)
                                                                         or coll.split("/")[1]),
                                      description=str(fm.get("description") or "")[:400],
                                      url=f"https://github.com/{coll}/tree/{branch}/{folder}",
                                      sources=[f"collection:{coll}"]))
            n += 1
        counts[f"collection:{coll}"] = n
    if caps and scfg.get("code_search", True):
        per = int(scfg.get("code_search_per_capability", 5))
        for cap in caps.capabilities:
            q = signals.strip_qualifiers(cap.queries[0] if cap.queries else cap.title)
            hits = ctx.gh.search_code(f"filename:SKILL.md {q}", per_page=per)
            for h in hits[:per]:
                if not h.get("full_name") or not h.get("path"):
                    continue
                folder = posixpath.dirname(h["path"])
                entries.append(SkillEntry(repo=h["full_name"], path=folder,
                                          name=posixpath.basename(folder) or h["full_name"].split("/")[1],
                                          description="", sources=[f"code-search:{cap.id}"]))
            counts[f"code-search:{cap.id}"] = len(hits[:per])
    merged = merge_entries(entries)
    return SkillIndex(entries=merged, counts=counts, external_links=external, errors=errors)


# ---------------------------------------------------------------------------
# Stage: match
# ---------------------------------------------------------------------------


def _as_piece(cap: Capability) -> Piece:
    qs = cap.queries or [cap.title]
    return Piece(id=cap.id, title=cap.title, description=cap.description, size=SizeClass.SMALL_FOCUSED,
                 queries=QuerySet(short=qs[0], alternates=qs[1:]))


def _as_repo(i: int, e: SkillEntry) -> Repo:
    slug = re.sub(r"[^\w.-]+", "-", e.name.strip()).strip("-") or "skill"
    desc = " ".join(x for x in (e.description, e.category, posixpath.basename(e.path)) if x)
    return Repo(id=i, full_name=f"{e.repo.split('/')[0]}/{slug}", description=desc)


FIT_SCHEMA = {
    "type": "object",
    "properties": {"ratings": {"type": "array", "items": {
        "type": "object",
        "properties": {"skill": {"type": "string"}, "score": {"type": "integer", "minimum": 0, "maximum": 3},
                       "why": {"type": "string"}},
        "required": ["skill", "score", "why"]}}},
    "required": ["ratings"],
}
FIT_SYSTEM = ("You rate how well published agent skills fit one capability of a role. Judge only "
              "from the facts given. Answer only with JSON matching the schema.")


def fit_prompt(role: str, cap: Capability, shortlist: list[SkillEntry]) -> str:
    lines = [f"Role: {role[:300]}", f"Capability: {cap.title}", f"Details: {cap.description or '-'}", "",
             "Rate each skill 0-3 for doing THIS capability: 3 = does exactly this; 2 = does most of it "
             "or is a strong base to edit; 1 = related; 0 = unrelated. Why: at most 15 words. Use the "
             "skill keys exactly as given.", ""]
    for e in sorted(shortlist, key=lambda x: x.key.lower()):  # fixed order: stable prompt, no position bias
        lines.append(f"- {e.key}: {e.name}: {(e.description or 'no description')[:220]}"
                     + (f" [{e.category}]" if e.category else ""))
    return "\n".join(lines)


def match(ctx: Context, caps: CapabilitySet, index: SkillIndex, use_llm: bool = True) -> list[CapabilityMatches]:
    scfg = ctx.cfg.get("skills", {}) or {}
    n_short = int(scfg.get("shortlist", 12))
    lw = float(scfg.get("llm_fit_weight", 0.65))
    repos = [_as_repo(i, e) for i, e in enumerate(index.entries)]
    out: list[CapabilityMatches] = []
    for cap in caps.capabilities:
        piece = _as_piece(cap)
        pool_w = signals.pool_term_weights(piece, repos)
        scored = []
        for e, r in zip(index.entries, repos, strict=True):
            lex, _ = signals.lexical_fit(piece, r, 0.6, pool_w)
            if f"code-search:{cap.id}" in e.sources:
                lex = max(lex, 0.3)  # GitHub matched the query inside this SKILL.md
            scored.append((lex, e))
        scored.sort(key=lambda t: (-t[0], t[1].key))
        short = [(lex, e) for lex, e in scored[:n_short] if lex > 0]
        ratings: dict[str, tuple[float, str]] = {}
        if use_llm and short and llm_available(ctx.llm):
            try:
                ans = ctx.ask(fit_prompt(caps.role, cap, [e for _, e in short]), FIT_SCHEMA,
                              about=cap.id, system=FIT_SYSTEM, model=ctx.cfg.get_path("llm.fast_model"),
                              tag=f"skills-fit-{cap.id}")
                for it in (ans or {}).get("ratings", []):
                    try:
                        ratings[str(it["skill"]).strip().lower()] = (max(0, min(3, int(it["score"]))),
                                                                     str(it.get("why", ""))[:200])
                    except (KeyError, TypeError, ValueError):
                        continue
            except Exception:  # lexical only; the report says so
                ratings = {}
        ms = []
        for lex, e in short:
            r = ratings.get(e.key.lower())
            fit = (1 - lw) * lex + lw * (r[0] / 3.0) if r else lex
            ms.append(SkillMatch(key=e.key, name=e.name, lexical=round(lex, 3), llm_rating=r[0] if r else None,
                                 llm_why=r[1] if r else "", fit=round(fit, 3)))
        ms.sort(key=lambda m: (-m.fit, m.key))
        out.append(CapabilityMatches(capability_id=cap.id, matches=ms))
    return out


# ---------------------------------------------------------------------------
# Stage: inspect
# ---------------------------------------------------------------------------


def inspect_skill(ctx: Context, entry: SkillEntry, trees: dict[str, tuple[str | None, list[dict], bool]]) -> SkillInspection:
    ins = SkillInspection(key=entry.key, repo=entry.repo, path=entry.path)
    repo = ctx.gh.get_repo(entry.repo)
    if repo is None:
        ins.errors.append("repo unavailable")
        return ins
    ins.stars, ins.pushed_at, ins.archived = repo.stars, repo.pushed_at, repo.archived
    branch = repo.default_branch or "main"
    if entry.repo not in trees:
        sha = ctx.gh.head_sha(entry.repo, branch)
        trees[entry.repo] = (sha, *ctx.gh.tree(entry.repo, sha or branch))
    ins.head_sha, tree, ins.files_cut = trees[entry.repo]
    ref = ins.head_sha or branch  # what is read here is what the steps check out
    prefix = f"{entry.path}/" if entry.path else ""
    files = [t["path"][len(prefix):] for t in tree if t["type"] == "blob" and t["path"].startswith(prefix)]
    ins.files = sorted(files)[:200]
    ins.marketplace = any(t["path"] == ".claude-plugin/marketplace.json" for t in tree)
    skill_md = "SKILL.md" if "SKILL.md" in files else next((f for f in sorted(files, key=len)
                                                            if f.endswith("SKILL.md")), None)
    text = None
    if skill_md:
        ins.skill_md = prefix + skill_md
        text = ctx.gh.file_text(entry.repo, ins.skill_md, ref)
        ins.frontmatter = {k: v for k, v in parse_frontmatter(text).items() if isinstance(v, (str, int, float, bool))}
    else:
        ins.errors.append("no SKILL.md found in this folder")
    ins.scripts = [f for f in ins.files if f.lower().endswith(SCRIPT_EXT)]
    ins.risk_level, ins.risks, ins.needs_account = scan_skill(text, ins.files)
    # license: the skill folder's own LICENSE first, then the repo's (GitHub detection, then text)
    lic_files = [f for f in files if "/" not in f and re.match(r"(?i)^(licen[cs]e|copying)(\.\w+)?$", f)]
    if entry.path and lic_files:
        spdx, conf, _ = read_license_text(ctx.gh.file_text(entry.repo, prefix + lic_files[0], ref) or "")
        if spdx and spdx != "NOASSERTION":
            ins.license_spdx, ins.license_source = spdx, f"{_shown(prefix + lic_files[0])} (text match {conf:.2f})"
        else:
            ins.license_spdx, ins.license_source = None, f"{_shown(prefix + lic_files[0])} (unrecognised terms)"
            ins.license_class = LicenseClass.SOURCE_AVAILABLE
    outside: list[str] = []
    if not ins.license_source:
        info = ctx.gh.license_info(entry.repo) or {}
        outside = [info["path"]] if info.get("path") else []
        claimed, where = info.get("spdx"), f"repo {_shown(str(info.get('path')))}"
        spdx, conf, why = read_license_text(info.get("text") or "", claimed)
        if spdx == "NOASSERTION":
            ins.license_source = f"{where} (unrecognised terms: {why})"
        elif spdx:
            ins.license_spdx, ins.license_source = spdx, where + (" (GitHub)" if spdx == claimed else f" (text match {conf:.2f})")
        elif claimed and classify_spdx(claimed) == LicenseClass.PERMISSIVE:
            ins.license_source = f"{where} (GitHub says {claimed}, but the text could not be read: check it by hand)"
        elif claimed and claimed != "NOASSERTION":
            ins.license_spdx, ins.license_source = claimed, f"{where} (GitHub)"
        elif info:
            ins.license_source = f"{where} (unrecognised terms)"
        else:
            ins.license_source = "no LICENSE file (README claims are not a license)"
    if ins.license_source and ins.license_class != LicenseClass.SOURCE_AVAILABLE:
        ins.license_class = classify_spdx(ins.license_spdx) if ins.license_spdx else LicenseClass.NONE
    links = {t["path"]: _fold(t["path"]) for t in tree if t.get("mode") == _LINK}
    folder = _fold(entry.path)
    ins.links = [p for p, at in links.items() if not folder or f"{at}/".startswith(f"{folder}/") or folder.startswith(f"{at}/")][:20]
    at_once: dict[str, set[str]] = {}  # what a Mac takes for one path -> how the repo writes it
    for t in tree:
        parts = t["path"].split("/")
        for i in range(1, len(parts) + 1):
            p = "/".join(parts[:i])
            at_once.setdefault(_fold(p), set()).add(p)
    ins.twins = sorted(p for at, ps in at_once.items() if len(ps) > 1 and (not folder or f"{at}/".startswith(f"{folder}/"))
                       for p in ps if p != entry.path)[:20]
    if entry.path:  # the steps copy this folder alone, so its terms and the repo's notices have to come along
        blobs = [t["path"] for t in tree if t["type"] == "blob"]
        taken = {_fold(f.split("/")[0]) for f in files}
        for p in [*outside, *(b for b in blobs if re.fullmatch(r"(?i)notice(\.\w+)?", b))]:
            why = ("it is not in the repo at this commit" if p not in blobs else "it is a link" if _fold(p) in links.values()
                   else "another file differs from it only in capitals" if len(at_once[_fold(p)]) > 1 else "" if _safe_path(p) else "its name isn't safe to paste")
            if why:
                ins.by_hand[p] = why
                continue
            name = posixpath.basename(p)
            while _fold(name) in taken:
                name = f"repo-{name}"
            taken.add(_fold(name))
            ins.bring[p] = name
    return ins


def inspect(ctx: Context, matches: list[CapabilityMatches], index: SkillIndex) -> list[SkillInspection]:
    scfg = ctx.cfg.get("skills", {}) or {}
    top, min_fit = int(scfg.get("inspect_top", 3)), float(scfg.get("min_fit", 0.35))
    by_key = {e.key: e for e in index.entries}
    want: list[str] = []
    for cm in matches:
        for m in cm.matches[:top]:
            if m.fit >= min_fit and m.key not in want:
                want.append(m.key)
    trees: dict[str, tuple[str | None, list[dict], bool]] = {}
    out = []
    for k in want:
        try:
            out.append(inspect_skill(ctx, by_key[k], trees))
        except Exception as e:  # one broken repo never sinks the run
            e_entry = by_key[k]
            out.append(SkillInspection(key=k, repo=e_entry.repo, path=e_entry.path,
                                       errors=[f"{type(e).__name__}: {str(e)[:160]}"]))
    return out


# ---------------------------------------------------------------------------
# Stage: decide (rules; pure given inspections)
# ---------------------------------------------------------------------------


def _install_name(entry: SkillEntry, ins: SkillInspection) -> str:
    return re.sub(r"[^\w.-]+", "-", str(ins.frontmatter.get("name") or entry.name)).strip("-").lower()


def why_no_steps(entry: SkillEntry, ins: SkillInspection) -> str:
    """Why this skill gets no install steps; empty when it gets them. Its repo, folder and name are a
    stranger's words, and the steps are pasted into a shell."""
    if not _safe_repo(entry.repo):
        return "its repo has a name GitHub doesn't allow"
    if entry.path and not _safe_path(entry.path):
        return "its folder has a name that isn't safe to paste into a shell"
    if ins.twins:  # what a Mac's git clone makes of it is not what was inspected
        return f"the repo has files that differ only in capitals or accents ({_shown(', '.join(ins.twins[:3]))}), and a Mac mixes them up"
    if ins.files_cut:
        return "GitHub's list of the repo's files is cut short, so not everything in the folder was checked"
    if ins.marketplace:  # Claude Code copies a plugin itself, without the links that lead out of the marketplace
        return ""
    name = _install_name(entry, ins)
    if not name or name.startswith("."):  # `..` would be ~/.claude itself
        return "the name it gives itself can't be a folder name"
    if len(name.encode()) > _MAX_NAME:
        return "the name it gives itself is too long for a folder"
    if ins.links:  # copied into ~/.claude/skills, ../../../.ssh/id_rsa is the user's own key
        return f"it has links in it ({_shown(', '.join(ins.links[:3]))}), and a link can point at any file on your computer"
    if not _COMMIT.fullmatch(ins.head_sha or ""):
        return "the commit that was checked isn't known, so the steps could bring a different one"
    return ""


def install_steps(entry: SkillEntry, ins: SkillInspection) -> list[str]:
    """The lines to paste, together one command. Whatever is in here must do nothing else in zsh or bash, also when
    it is a line for Claude Code: no placeholder (`<the plugin>` is a redirect) and no comment (zsh takes it for arguments)."""
    if why_no_steps(entry, ins):
        return []
    if ins.marketplace:
        return [f"/plugin marketplace add {entry.repo}"]
    name = _install_name(entry, ins)
    clone, dest = f"/tmp/{name}-src", f"~/.claude/skills/{name}"
    src = f"{clone}/{entry.path}" if entry.path else clone
    # the whole commit id: git takes a shorter one for a tag of that name first, and the author can add that tag later
    lines = [f"git clone https://github.com/{entry.repo}.git {clone} && git -C {clone} checkout {ins.head_sha}",
             # mkdir fails when the skill is there already; -P: a link stays one, nothing it points at is copied
             f"mkdir -p ~/.claude/skills && mkdir {dest} && cp -RP {shlex.quote(f'{src}/.')} {dest}",
             *(f"cp -nRP {shlex.quote(f'{clone}/{path}')} {dest}/{shlex.quote(as_name)}" for path, as_name in ins.bring.items())]
    return [f"{line} &&" for line in lines[:-1]] + lines[-1:]  # a step that fails stops the rest


def _plugin_note(ins: SkillInspection) -> str:
    """What the steps for a marketplace leave open. The folder's name is a stranger's, so it stays out of them."""
    return (f"With the marketplace added, /plugin install the plugin that contains {_shown(ins.path) or 'this skill'}: "
            f"its name is in .claude-plugin/marketplace.json in {_shown(ins.repo)}. Claude Code installs the plugin's latest version "
            "with everything in it, which is more than this check looked at.")


def _block(steps: list[str]) -> list[str]:
    return ["```" if steps[0].startswith("/plugin") else "```bash", *steps, "```"]


def decide_capability(cap: Capability, cm: CapabilityMatches, inspections: dict[str, SkillInspection],
                      entries: dict[str, SkillEntry], policy: dict, scfg: dict) -> SkillDecision:
    min_fit, strong = float(scfg.get("min_fit", 0.35)), float(scfg.get("strong_fit", 0.7))
    free_only = bool(scfg.get("free_only", True))
    cands = [m for m in cm.matches if m.fit >= min_fit and m.key in inspections
             and not any("no SKILL.md" in e or "unavailable" in e for e in inspections[m.key].errors)]
    risky = [m for m in cands if inspections[m.key].risk_level == "high"]
    cands = [m for m in cands if inspections[m.key].risk_level != "high"]
    if not cands:
        if risky:
            ins = inspections[risky[0].key]
            return SkillDecision(capability_id=cap.id, mode="avoid", pick=risky[0].key,
                                 reason=f"The best match, {_shown(risky[0].key)}, is unsafe ({'; '.join(ins.risks)}); "
                                        "write this skill yourself.", risks=ins.risks)
        near = cm.matches[0].key if cm.matches else None
        why = (f"The closest skill, {_shown(near)}, fits only {cm.matches[0].fit:.2f} (< {min_fit})." if near
               else "No published skill matched.")
        return SkillDecision(capability_id=cap.id, mode="build", runner_up=near,
                             reason=why + " Write a new skill: a draft is in kit/.")
    best = cands[0]
    margin = float(scfg.get("close_fit_margin", 0.12))
    swap_note = ""
    if _licensed_mode(inspections[best.key], best.fit, strong, policy) == "reference":
        # same rule as the repo pipeline: a reusable runner-up this close beats a top match that may
        # only be read (lists often host unlicensed copies of skills published elsewhere)
        alt = next((m for m in cands[1:] if m.fit >= best.fit - margin
                    and _licensed_mode(inspections[m.key], m.fit, strong, policy) != "reference"
                    and not (free_only and inspections[m.key].needs_account)), None)
        if alt is not None:
            why = ("may be used only unchanged by Puzzle's license rules, and it isn't close enough for that"
                   if _unchanged_ok(inspections[best.key], policy) else "has no license that allows reuse")
            swap_note = f" The top match, {_shown(best.key)} ({best.fit:.2f}), {why}; this one is within {margin:g}."
            cands.remove(alt)
            cands.insert(0, alt)
            best = alt
    ins, entry = inspections[best.key], entries[best.key]
    unchanged_ok = _unchanged_ok(ins, policy)
    rating = f"LLM {best.llm_rating:g}/3, " if best.llm_rating is not None else ""
    evidence = (f"{_shown(best.key)} fits {best.fit:.2f} ({rating}lexical {best.lexical:.2f}); "
                f"license {ins.license_spdx or ins.license_class.value} from {ins.license_source}; "
                f"{ins.stars:,} stars on {_shown(entry.repo)}, risk {ins.risk_level}")
    risks = list(ins.risks)
    if ins.archived:
        risks.append("repo archived")
    mode = _licensed_mode(ins, best.fit, strong, policy)
    note = ""
    if unchanged_ok and ins.needs_account and free_only:
        note = f" It needs an account or key ({', '.join(ins.needs_account)}), and the policy is free tools only."
        mode = "reference"
    if mode == "install":
        reason = f"Install it: {evidence}."
    elif mode == "adapt":
        reason = (f"Install, then edit the SKILL.md for this role: {evidence}."
                  + (" It is close but not exact." if best.fit < strong else ""))
    else:
        note = note or ("By Puzzle's license rules it may be used only unchanged, and it isn't close enough for that." if unchanged_ok
                        else "Its license does not allow copying it into your setup.")
        reason = f"Read it and write your own SKILL.md: {evidence}. {note}"
    consequence = ("; ".join(obligations(ins.license_spdx, Mode.COPY if mode != "reference" else Mode.REFERENCE))
                   if ins.license_spdx else "No license found: all rights reserved, so read only.")
    runner = next((m.key for m in cands[1:]), None)
    steps = install_steps(entry, ins) if mode in ("install", "adapt") else []
    if mode in ("install", "adapt") and not steps:
        reason += f" No install steps: {why_no_steps(entry, ins)}. Copy it by hand if you trust it."
    elif steps and ins.marketplace:
        reason += f" {_plugin_note(ins)}"
    elif steps:
        risks += [f"the steps don't copy the repo's {_shown(p)}, because {why}: look at it and add it by hand" for p, why in ins.by_hand.items()]
    return SkillDecision(capability_id=cap.id, mode=mode, pick=best.key, runner_up=runner,
                         reason=(reason + swap_note).strip(), install=steps,
                         license_consequence=consequence, risks=risks)


def _unchanged_ok(ins: SkillInspection, policy: dict) -> bool:
    """May it be used as it is? A weak-copyleft or unknown license allows that and no edited copy."""
    return Mode.DEPEND in license_modes(ins.license_class, policy, ins.license_spdx)[0]


def _licensed_mode(ins: SkillInspection, fit: float, strong: float, policy: dict) -> str:
    """install, adapt or reference: what the license allows for a skill that fits this well."""
    if fit >= strong and _unchanged_ok(ins, policy):
        return "install"
    return "adapt" if Mode.ADAPT in license_modes(ins.license_class, policy, ins.license_spdx)[0] else "reference"


DRAFT_OF = "draft of "
DRAFT_SCHEMA = {"type": "object", "properties": {"name": {"type": "string"}, "description": {"type": "string"},
                                                  "body": {"type": "string"}},
                "required": ["name", "description", "body"]}


def draft_skill(ctx: Context, role: str, cap: Capability, use_llm: bool) -> str:
    """An original SKILL.md draft for a capability nothing published covers."""
    name = cap.id
    desc = f"Use when {cap.title[0].lower() + cap.title[1:]}" + (f": {cap.description}" if cap.description else ".")
    body = (f"# {cap.title}\n\n## When to use\n\n{cap.description or cap.title}\n\n## Steps\n\n1. ...\n\n"
            "## Checks before finishing\n\n- ...\n")
    if use_llm and llm_available(ctx.llm):
        try:
            ans = ctx.ask(
                f"Role: {role[:400]}\nCapability: {cap.title}\nDetails: {cap.description}\nWhy: {cap.why}\n\n"
                "Write a concise, original agent skill for this capability. name: kebab-case. description: one "
                "sentence starting 'Use when' that says when to load it. body: markdown with sections 'When to "
                "use', 'Steps' (numbered, concrete) and 'Checks before finishing'. Under 350 words.",
                DRAFT_SCHEMA, system="You write agent skills (SKILL.md playbooks). Answer only with JSON.",
                about=f"{DRAFT_OF}{cap.id}", tag=f"skills-draft-{cap.id}")
            name = re.sub(r"[^a-z0-9-]+", "-", str(ans.get("name") or name).lower()).strip("-") or name
            desc, body = str(ans.get("description") or desc), str(ans.get("body") or body)
        except Exception:  # the template draft stands; the report says so
            pass
    # a serializer, because the description is free text: "Use when x: y" written as it is breaks the YAML
    front = yaml.safe_dump({"name": name, "description": desc}, sort_keys=False, allow_unicode=True, width=float("inf"))
    return f"---\n{front}---\n\n{body.strip()}\n"


# ---------------------------------------------------------------------------
# Report
# ---------------------------------------------------------------------------


def report(caps: CapabilitySet, index: SkillIndex, matches: list[CapabilityMatches],
           inspections: dict[str, SkillInspection], result: SkillsResult) -> str:
    by_cap = {c.id: c for c in caps.capabilities}
    cm_by = {m.capability_id: m for m in matches}
    counts = {}
    for d in result.decisions:
        counts[d.mode] = counts.get(d.mode, 0) + 1
    lines = [f"# Skills kit: {caps.role.splitlines()[0][:80]}", "",
             f"{len(caps.capabilities)} capabilities ({caps.source}); "
             + ", ".join(f"{v} {k}" for k, v in sorted(counts.items())) + ".", "",
             "| Capability | Decision | Skill | License | Risk |", "|---|---|---|---|---|"]
    for d in result.decisions:
        ins = inspections.get(d.pick or "")
        lic = (ins.license_spdx or ins.license_class.value) if ins else "-"
        lines.append(f"| {by_cap[d.capability_id].title} | **{d.mode}** | {_shown(d.pick or '-')} | {lic} | "
                     f"{ins.risk_level if ins else '-'} |")
    lines += ["", "## Per capability", ""]
    for d in result.decisions:
        cap = by_cap[d.capability_id]
        lines += [f"### {cap.title} -> {d.mode}", "", d.reason, ""]
        if d.install:
            lines += ["Install (Puzzle never runs these; read the skill first):", "", *_block(d.install), ""]
        if d.license_consequence:
            lines += [f"License: {d.license_consequence}", ""]
        if d.risks:
            lines += ["Risks: " + "; ".join(d.risks), ""]
        near = [m for m in cm_by[cap.id].matches[:5]]
        if near:
            lines += ["Candidates: " + "; ".join(f"{_shown(m.key)} ({m.fit:.2f})" for m in near), ""]
        if d.mode == "build":
            lines += [f"Draft: `kit/{cap.id}/SKILL.md`", ""]
    src = ", ".join(f"{k} {v}" for k, v in index.counts.items())
    lines += ["## Sources", "",
              f"{len(index.entries)} distinct skills indexed ({src}); {index.external_links} list links "
              "outside GitHub were not checked.",
              "Curated lists are used to discover skills only: a list's README license claim covers the list, "
              "not the skills it links, and none of the big lists ships a LICENSE file. Each skill's license "
              "comes from its own folder's LICENSE file first, then its repo's.", ""]
    if index.errors:
        lines += ["Errors: " + "; ".join(index.errors), ""]
    return "\n".join(lines)


def ledger(result: SkillsResult, inspections: dict[str, SkillInspection]) -> list[dict]:
    out = []
    for d in result.decisions:
        if d.mode not in ("install", "adapt", "reference") or not d.pick:
            continue
        ins = inspections[d.pick]
        out.append({"capability": d.capability_id, "mode": d.mode, "repo": ins.repo, "path": ins.path,
                    "commit": ins.head_sha, "license": ins.license_spdx, "license_source": ins.license_source,
                    "license_class": ins.license_class.value, "obligations": d.license_consequence,
                    "fetched_at": now_iso()})
    return out


# ---------------------------------------------------------------------------
# Orchestration
# ---------------------------------------------------------------------------


def run_skills(ctx: Context, role: str, capabilities_file: Path | None = None, use_llm: bool = True,
               runs_root: Path | None = None, log=print) -> RunStore:
    ctx.llm_log = LLMLog()
    caps = load_capabilities(capabilities_file) if capabilities_file else decompose_role(ctx, role)
    if capabilities_file and role:
        caps.role = role
    store = RunStore.create(runs_root or ctx.cfg.path("runs"), f"skills-{caps.role.splitlines()[0][:40]}")
    prose = Prose(plan=plan_text(caps))  # no package is proven here, so descriptions and LLM comments may name no install command
    _save = lambda name, obj: store.file(name).write_text(  # noqa: E731
        prose.clean(obj).model_dump_json(indent=2) if isinstance(obj, BaseModel) else
        "[\n" + ",\n".join(prose.clean(o).model_dump_json(indent=2) for o in obj) + "\n]")
    _save("capabilities.json", caps)
    log(f"  {len(caps.capabilities)} capabilities: {', '.join(c.id for c in caps.capabilities)}")
    index = build_index(ctx, caps)
    _save("index.json", index)
    log(f"  indexed {len(index.entries)} skills from {len(index.counts)} sources")
    matches = match(ctx, caps, index, use_llm=use_llm)
    _save("matches.json", matches)
    inspections = {i.key: i for i in inspect(ctx, matches, index)}
    _save("inspect.json", list(inspections.values()))
    log(f"  inspected {len(inspections)} skills")
    entries = {e.key: e for e in index.entries}
    policy, scfg = ctx.cfg.get("policy", {}) or {}, ctx.cfg.get("skills", {}) or {}
    cm_by = {m.capability_id: m for m in matches}
    decisions = [decide_capability(c, cm_by[c.id], inspections, entries, policy, scfg) for c in caps.capabilities]
    for d in decisions:
        if d.mode in ("build", "avoid"):
            cap = next(c for c in caps.capabilities if c.id == d.capability_id)
            d.draft = draft_skill(ctx, caps.role, cap, use_llm)
            kit = store.file("kit") / cap.id
            kit.mkdir(parents=True, exist_ok=True)
            (kit / "SKILL.md").write_text(d.draft)
    result = SkillsResult(role=caps.role, decisions=decisions)
    _save("decisions.json", result)
    rated = {m.capability_id for m in matches if any(x.llm_rating is not None for x in m.matches)}
    meta = store.meta()
    meta.llm["skills"] = ctx.llm_log.use(
        w for w, why in ctx.llm_log.about.items() if (why if w.startswith(DRAFT_OF) else w not in rated))
    store.save_meta(meta)
    text = report(caps, index, matches, inspections, result)
    banner = rules_only_banner(meta, store.shown_path(), "Fix the cause and run it again.")
    if banner:
        title, _, body = text.partition("\n")
        text = f"{title}\n\n{banner}{body.lstrip()}"
    for w in llm_warnings(meta, store.shown_path()):
        log(f"[puzzle] WARNING {w}")
    store.write_text("SKILLS_REPORT.md", text)
    import json as _json
    store.write_text("skills-ledger.json", _json.dumps(ledger(result, inspections), indent=2))
    kit_lines = ["# Kit", "", "Install steps for the skills to reuse, then drafts for the ones to write.", ""]
    for d in decisions:
        if d.mode in ("install", "adapt"):
            how = _block(d.install) if d.install else [d.reason]
            if d.install and inspections[d.pick].marketplace:
                how = [_plugin_note(inspections[d.pick]), "", *how]
            kit_lines += [f"## {d.capability_id}: {d.mode} {_shown(d.pick or '')}", "", *how, ""]
        elif d.mode in ("build", "avoid"):
            kit_lines += [f"## {d.capability_id}: write it", "", f"Draft: `{d.capability_id}/SKILL.md`", ""]
    (store.file("kit")).mkdir(exist_ok=True)
    (store.file("kit") / "README.md").write_text("\n".join(kit_lines))
    return store
