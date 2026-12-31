"""Stage 1: plan -> pieces.

Two ways in:
  decompose(ctx, plan_text)  one LLM call turns a markdown plan into a PieceSet.
  load_pieces(path)          hand-written pieces (friendly YAML, or a saved pieces.json),
                             so search/eval never depend on an LLM.

The LLM prompt carries what the research found (docs/search-run-1.md, the
area-6 size table in docs/history/research-plan.md, the LEGO paper's
capability-sized requirements). Whatever the model answers is post-validated
here: ids deduped, enums fixed, search queries clamped to 1-3 plain words,
language qualifiers moved out of the query text into QuerySet.language.
"""

from __future__ import annotations

import difflib
import hashlib
import json
import re
from pathlib import Path
from typing import Any

import yaml

from .config import rel_path
from .context import Context
from .llm import LLMUnavailable, available
from .models import Piece, PieceSet, PlanFile, QuerySet, SizeClass

# ---------------------------------------------------------------------------
# Prompt
# ---------------------------------------------------------------------------

DECOMPOSE_SYSTEM = """\
You are the decomposition step of Puzzle, a tool that breaks a software plan into pieces \
and then searches GitHub for existing repos that already do each piece. Your output is \
used to drive GitHub repository search directly, so how you phrase the search queries \
matters more than anything else. Answer only with JSON matching the schema.

WHAT A PIECE IS
- A capability-sized requirement: one thing a library, tool or service could plausibly \
provide on its own ("detect a song's tempo from audio", "global keyboard shortcuts in a \
Mac app"). Not a task ("set up CI", "write tests"), not a screen or a layout, not glue code, \
not the project's own business logic that nobody else would have written.
- Split a plan with several parts (a demo video, an engine, an app) into the pieces of each \
part. Typically 3-7 pieces per part; skip anything not worth searching for and list it in \
"skipped" with a short reason.
- If the plan asks for a reference design or "something like X to learn from", that is a \
piece too (size big_standard if a well-known project category exists).

SIZE CLASS (pick one; cues in brackets)
- big_standard: a well-known product category with an obvious open-source leader \
[you can name the category in one or two nouns and would expect a 5,000+ star project: \
authentication, ORM, rich text editor, vector database, audio analysis library, app \
auto-updater, graph visualization, screen recorder, programmatic video]. Usually installed whole.
- big_unusual: substantial AND specific to this plan's idea, few direct matches \
[describing it needs the plan's own vocabulary; you could not name a leading repo; it is often \
the novel core]. Usually studied in 2+ repos, then built.
- small_focused: one job a single small library does, readable in full \
[an API client for one service, one file-format reader/writer, fuzzy string matching, a \
hotkey recorder, dominant colors from an image, a date parser]. Good small libraries often \
have only a few hundred stars.
- commodity: a generic helper every ecosystem has a standard package for \
[retries with backoff, progress bars, terminal colors, CLI argument parsing, HTTP client, \
logging]. Include one only if the plan clearly relies on it; it gets a quick check, not a deep search.

SEARCH QUERIES (this is the important part)
GitHub repo search requires EVERY word to appear in a repo's name, description or topics. \
Measured on a test set: 1-3 word queries found the right repo 20/30 times, 4-6 word queries \
only 12/30. Repo descriptions are often marketing copy ("polished demo videos" instead of \
"screen recorder"), so plain category nouns and alternates matter.
- short: 1-3 plain words, the category noun a README or description would use \
("screen recorder", "audio fingerprinting", "fuzzy matching", "keyboard shortcuts", \
"musicbrainz"). Never add filler like library, framework, tool, app, open source, best, \
simple, or the programming language; never use qualifiers (no "language:", "stars:").
- alternates: 2-4 OTHER 1-3 word phrasings: synonyms, the broader category noun, the \
technical term, how a maintainer would describe it ("tempo estimation", "beat tracking", \
"music analysis"). Each one must be able to stand alone as a search.
- Avoid ambiguous abbreviations on their own ("bpm" also matches business-process repos): \
pair them ("bpm detection") or use the full term.
- Naming an external service, format or platform is good (MusicBrainz, ID3, FLAC, macOS, \
Apple Music, PDF). Do NOT put the name of a specific open-source project you suspect is the \
answer into any query: describe the capability so the search can find the current best.
- topics: 1-3 GitHub topic slugs for the CATEGORY, likely tagged on such repos \
(lowercase-hyphenated, e.g. "screen-recorder", "audio-fingerprinting", "musicbrainz"). \
Never a specific project's name as a topic.
- Count words before answering: "apple music now playing" is 4 words and will be cut; \
write "now playing" or "apple music" instead.
- long: one precise 4-6 word query, kept only for comparison.

LANGUAGE
- language: the project's language for this piece, as a lowercase GitHub language name \
(python, swift, typescript, javascript, go, rust...), or "" if any language is fine.
- language_strict: true only when the code must run in-process in that language AND nearly \
all good candidates are written in it. GitHub labels a repo by its main language only, so a \
strict search misses usable code in neighbouring languages: mature Mac frameworks written in \
Objective-C work from Swift, C/C++ libraries often ship Python bindings. Set it true for, \
e.g., a Python engine's API client or tag reader, or a SwiftUI shortcut recorder. Set it false when another language can serve: a Swift app's interactive graph view can embed \
a JavaScript library in a web view; a tool used during development or to produce an asset \
(screen recorder, video renderer, diagram generator) can be in any language; a database or \
service run as a separate process can be in any language.

OTHER FIELDS
- id: short unique kebab-case slug (e.g. "tempo-detection").
- title: one line saying what the piece must do, in plain words.
- description: one or two sentences with the specifics from the plan.
- why: one sentence on what the plan loses without it.
- central: true for the one or two pieces that are the plan's novel core; false otherwise.
- depends_on: ids of pieces whose output this piece consumes (only ids you defined).
- group: which part of the plan it belongs to (e.g. "engine", "mac app", "demo video").
"""

DECOMPOSE_USER = """\
Break this plan into pieces for GitHub search. Follow the rules in the system prompt.
Plan title: {title}

<plan>
{plan}
</plan>
"""

PIECES_SCHEMA: dict[str, Any] = {
    "type": "object",
    "additionalProperties": False,
    "required": ["plan_title", "pieces", "skipped"],
    "properties": {
        "plan_title": {"type": "string"},
        "pieces": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "required": ["id", "title", "size", "short", "alternates", "topics", "long",
                             "language", "language_strict", "central", "why", "depends_on"],
                "properties": {
                    "id": {"type": "string"},
                    "title": {"type": "string"},
                    "description": {"type": "string"},
                    "group": {"type": "string"},
                    "size": {"type": "string", "enum": [s.value for s in SizeClass]},
                    "short": {"type": "string"},
                    "alternates": {"type": "array", "items": {"type": "string"}},
                    "topics": {"type": "array", "items": {"type": "string"}},
                    "long": {"type": "string"},
                    "language": {"type": "string"},
                    "language_strict": {"type": "boolean"},
                    "central": {"type": "boolean"},
                    "why": {"type": "string"},
                    "depends_on": {"type": "array", "items": {"type": "string"}},
                },
            },
        },
        "skipped": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "required": ["item", "reason"],
                "properties": {"item": {"type": "string"}, "reason": {"type": "string"}},
            },
        },
    },
}


class DecomposeError(RuntimeError):
    pass


class PiecesFileError(ValueError):
    """A hand-written pieces file has problems. The message lists all of them."""


# ---------------------------------------------------------------------------
# Normalization helpers (shared by the LLM and YAML paths)
# ---------------------------------------------------------------------------

_SIZE_SYNONYMS = {
    "big_standard": SizeClass.BIG_STANDARD, "big": SizeClass.BIG_STANDARD,
    "standard": SizeClass.BIG_STANDARD, "large": SizeClass.BIG_STANDARD,
    "big_std": SizeClass.BIG_STANDARD, "large_standard": SizeClass.BIG_STANDARD,
    "big_unusual": SizeClass.BIG_UNUSUAL, "unusual": SizeClass.BIG_UNUSUAL,
    "novel": SizeClass.BIG_UNUSUAL, "core": SizeClass.BIG_UNUSUAL, "big_novel": SizeClass.BIG_UNUSUAL,
    "large_unusual": SizeClass.BIG_UNUSUAL,
    "small_focused": SizeClass.SMALL_FOCUSED, "small": SizeClass.SMALL_FOCUSED,
    "focused": SizeClass.SMALL_FOCUSED, "small_focus": SizeClass.SMALL_FOCUSED,
    "commodity": SizeClass.COMMODITY, "commodity_helper": SizeClass.COMMODITY,
    "helper": SizeClass.COMMODITY, "trivial": SizeClass.COMMODITY, "utility": SizeClass.COMMODITY,
}

_LANG_SYNONYMS = {
    "py": "python", "python3": "python", "js": "javascript", "node": "javascript",
    "nodejs": "javascript", "ts": "typescript", "golang": "go", "rs": "rust",
    "objc": "objective-c", "c#": "c#", "csharp": "c#", "cpp": "c++",
}
_NO_LANG = {"", "any", "none", "null", "n/a", "na", "-", "*", "agnostic", "language-agnostic"}

# Words that never help a GitHub repo search: every word must match, so filler only hurts.
_FILLER = {
    "a", "an", "the", "for", "of", "in", "on", "with", "and", "to", "from", "via", "using",
    "library", "libraries", "lib", "framework", "tool", "tools", "app", "apps", "package",
    "module", "open", "source", "opensource", "open-source", "best", "simple", "easy", "fast",
    "lightweight", "modern", "github", "repo", "code", "python", "swift", "javascript",
    "typescript", "rust", "golang", "java", "kotlin",
}

_ID_RE = re.compile(r"[^a-z0-9]+")


def normalize_size(value: Any) -> SizeClass | None:
    if isinstance(value, SizeClass):
        return value
    if value is None:
        return None
    key = re.sub(r"[\s\-,/]+", "_", str(value).strip().lower()).strip("_")
    if key in _SIZE_SYNONYMS:
        return _SIZE_SYNONYMS[key]
    for word, size in (("unusual", SizeClass.BIG_UNUSUAL), ("novel", SizeClass.BIG_UNUSUAL),
                       ("commodity", SizeClass.COMMODITY), ("small", SizeClass.SMALL_FOCUSED),
                       ("focused", SizeClass.SMALL_FOCUSED), ("standard", SizeClass.BIG_STANDARD),
                       ("big", SizeClass.BIG_STANDARD)):
        if word in key:
            return size
    return None


def normalize_language(value: Any) -> str | None:
    if value is None:
        return None
    s = str(value).strip().lower()
    if s in _NO_LANG:
        return None
    return _LANG_SYNONYMS.get(s, s)


def slug_id(text: str, maxlen: int = 40) -> str:
    s = _ID_RE.sub("-", str(text).lower()).strip("-")
    return s[:maxlen].strip("-")


def split_qualifiers(query: str) -> tuple[list[str], dict[str, str]]:
    """Split a GitHub query into plain words and qualifiers (key:value)."""
    words: list[str] = []
    quals: dict[str, str] = {}
    for tok in str(query or "").replace('"', " ").replace("'", " ").split():
        if ":" in tok and not tok.startswith(":") and not tok.endswith(":"):
            k, v = tok.split(":", 1)
            quals[k.lower()] = v
        else:
            words.append(tok)
    return words, quals


def clamp_query(query: str, max_words: int = 3) -> tuple[str, dict[str, str]]:
    """Return (plain query of <= max_words words, qualifiers found).

    Filler words are dropped first (only if something else remains); then the
    query is cut to its first max_words words.
    """
    words, quals = split_qualifiers(query)
    words = [w.strip(",.;()[]") for w in words]
    words = [w for w in words if w]
    if len(words) > max_words:
        kept = [w for w in words if w.lower() not in _FILLER]
        words = kept or words
    return " ".join(words[:max_words]).lower(), quals


def clamp_windows(query: str, max_words: int = 3) -> tuple[str, str | None, dict[str, str]]:
    """Like clamp_query, but when words had to be cut also return the trailing window
    (English noun phrases end in their head noun: "apple music now playing" ->
    "apple music now" + "music now playing"), so the caller can keep it as an alternate."""
    head, quals = clamp_query(query, max_words)
    words = [w.strip(",.;()[]") for w in split_qualifiers(query)[0]]
    words = [w for w in words if w]
    kept = [w for w in words if w.lower() not in _FILLER] or words
    if len(kept) > max_words:
        tail = " ".join(kept[-max_words:]).lower()
        return head, (tail if tail != head else None), quals
    return head, None, quals


def clean_topic(t: str) -> str:
    t = str(t).strip().lower()
    if t.startswith("topic:"):
        t = t[6:]
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")[:50]


def _dedupe(items: list[str]) -> list[str]:
    seen: set[str] = set()
    out = []
    for i in items:
        if i and i not in seen:
            seen.add(i)
            out.append(i)
    return out


def build_queries(short: str, alternates: list[str] | None, long: str | None,
                  topics: list[str] | None, language: str | None, strict: bool,
                  title: str = "", clamp: bool = True) -> tuple[QuerySet, str | None, bool]:
    """Build a QuerySet. Returns (queries, language, strict) since a `language:` qualifier
    found in any query is moved into the language fields."""
    lang, strict_out = language, strict
    max_words = 3 if clamp else 99
    short_q, tail, quals = clamp_windows(short, max_words)
    all_quals = dict(quals)
    alts: list[str] = [tail] if tail else []
    for a in alternates or []:
        q, qq = clamp_query(a, max_words)
        all_quals.update(qq)
        alts.append(q)
    extra_topics = []
    if "topic" in all_quals:
        extra_topics.append(all_quals["topic"])
    if "language" in all_quals:
        lang = normalize_language(all_quals["language"]) or lang
        strict_out = True
    if not short_q:
        # fall back to an alternate, then to the title
        short_q = next((a for a in alts if a), "") or clamp_query(title, 3)[0]
    alts = [a for a in _dedupe(alts) if a != short_q][:4]
    long_q = None
    if long:
        lw, lq = split_qualifiers(long)
        if "language" in lq and not lang:
            lang = normalize_language(lq["language"])
        long_q = " ".join(lw[:6]).lower() or None
    if clamp and (not long_q or len(long_q.split()) < 4):
        # build a comparison long query from the short query plus title words
        extra = [w.lower() for w in re.findall(r"[A-Za-z0-9+#.]+", title)
                 if w.lower() not in _FILLER and w.lower() not in short_q.split()]
        long_q = " ".join((short_q.split() + extra)[:6]) or long_q
    tops = _dedupe([clean_topic(t) for t in (list(topics or []) + extra_topics)])[:3]
    lang = normalize_language(lang)
    if not lang:
        strict_out = False
    qs = QuerySet(short=short_q, alternates=alts, long=long_q, topics=tops,
                  language=lang, language_strict=bool(strict_out))
    return qs, lang, bool(strict_out)


# ---------------------------------------------------------------------------
# LLM path
# ---------------------------------------------------------------------------


def _title_from_plan(plan_text: str) -> str:
    for line in plan_text.splitlines():
        if line.strip().startswith("#"):
            return line.strip("# ").strip()
    return "Untitled plan"


def normalize_llm_pieces(raw: dict, plan_title: str | None = None, plan_path: str | None = None,
                         source: str = "llm") -> PieceSet:
    """Post-validate an LLM answer into a clean PieceSet. Never raises on fixable problems."""
    if not isinstance(raw, dict) or not isinstance(raw.get("pieces"), list):
        raise DecomposeError("LLM answer has no 'pieces' list")
    pieces: list[Piece] = []
    used: set[str] = set()
    id_map: dict[str, str] = {}
    for n, rp in enumerate(raw["pieces"], 1):
        if not isinstance(rp, dict):
            continue
        title = str(rp.get("title") or "").strip()
        if not title:
            continue
        notes: list[str] = []
        base = slug_id(rp.get("id") or title) or f"piece-{n}"
        pid, k = base, 2
        while pid in used:
            pid = f"{base}-{k}"
            k += 1
        if pid != base:
            notes.append(f"id renamed from duplicate '{base}'")
        used.add(pid)
        id_map.setdefault(str(rp.get("id") or ""), pid)
        id_map.setdefault(base, pid)
        size = normalize_size(rp.get("size"))
        if size is None:
            notes.append(f"unknown size '{rp.get('size')}', defaulted to small_focused")
            size = SizeClass.SMALL_FOCUSED
        lang = normalize_language(rp.get("language"))
        qs, lang, _ = build_queries(str(rp.get("short") or ""), list(rp.get("alternates") or []),
                                    rp.get("long"), list(rp.get("topics") or []), lang,
                                    bool(rp.get("language_strict")), title)
        if len(str(rp.get("short") or "").split()) > 3 and qs.short != str(rp.get("short")).lower():
            notes.append(f"short query clamped from '{rp.get('short')}'")
        if rp.get("group"):
            notes.insert(0, f"group: {rp['group']}")
        pieces.append(Piece(
            id=pid, title=title, description=str(rp.get("description") or ""), size=size,
            language=lang, queries=qs, why=str(rp.get("why") or ""),
            depends_on=[str(d) for d in (rp.get("depends_on") or [])],
            central=bool(rp.get("central")), notes="; ".join(notes)))
    if not pieces:
        raise DecomposeError("LLM answer contained no usable pieces")
    ids = {p.id for p in pieces}
    for p in pieces:
        fixed = []
        for d in p.depends_on:
            d2 = id_map.get(d) or slug_id(d)
            if d2 in ids and d2 != p.id and d2 not in fixed:
                fixed.append(d2)
        p.depends_on = fixed
    skipped = []
    for s in raw.get("skipped") or []:
        if isinstance(s, dict) and s.get("item"):
            skipped.append(f"{s['item']}: {s.get('reason', '')}".strip(": "))
        elif isinstance(s, str):
            skipped.append(s)
    title = plan_title or str(raw.get("plan_title") or "").strip() or "Untitled plan"
    return PieceSet(plan_title=title, plan_path=plan_path, pieces=pieces, source=source,
                    skipped=skipped)


def decompose(ctx: Context, plan_text: str, plan_title: str | None = None,
              plan_path: str | None = None) -> PieceSet:
    """One LLM call: markdown plan -> PieceSet (post-validated)."""
    if not plan_text.strip():
        raise DecomposeError("The plan is empty.")
    if not available(ctx.llm):
        raise LLMUnavailable(
            "Decompose needs an LLM, and the LLM backend is 'none'. Either pass hand-written "
            "pieces with --pieces (see examples/pieces/music-mapper.yaml) or choose a backend "
            "with --llm claude-cli.")
    title = plan_title or _title_from_plan(plan_text)
    prompt = DECOMPOSE_USER.format(title=title, plan=plan_text.strip())
    try:
        raw = ctx.llm.complete_json(prompt, PIECES_SCHEMA, system=DECOMPOSE_SYSTEM,
                                    tag=f"decompose-{slug_id(title) or 'plan'}")
    except LLMUnavailable as e:
        raise LLMUnavailable(
            f"Decompose could not reach the LLM ({e}). Pass hand-written pieces with --pieces "
            "(see examples/pieces/music-mapper.yaml) to skip this step.") from e
    return normalize_llm_pieces(raw, plan_title, plan_path, source=f"llm:{ctx.llm.name}")


# ---------------------------------------------------------------------------
# YAML / JSON path
# ---------------------------------------------------------------------------

_PIECE_KEYS = {
    "id", "title", "description", "size", "language", "query", "short", "queries", "alternates",
    "long", "topics", "strict", "language_strict", "why", "depends_on", "central", "notes", "group",
}
_QUERY_KEYS = {"short", "alternates", "long", "topics", "language", "language_strict"}
_TOP_KEYS = {"plan", "plan_title", "title", "plan_path", "defaults", "pieces", "source",
             "created_at", "skipped"}
_DEFAULT_KEYS = {"language", "size", "strict", "language_strict"}


def _unknown(keys: set[str], allowed: set[str], where: str) -> list[str]:
    errs = []
    for k in sorted(keys - allowed):
        hint = difflib.get_close_matches(k, sorted(allowed), n=1)
        errs.append(f"{where}: unknown field '{k}'" + (f" (did you mean '{hint[0]}'?)" if hint else ""))
    return errs


def _as_list(v: Any) -> list[str]:
    if v is None:
        return []
    if isinstance(v, str):
        return [x.strip() for x in v.split(",") if x.strip()]
    return [str(x) for x in v]


def _parse_friendly(data: Any, name: str) -> PieceSet:
    errors: list[str] = []
    if isinstance(data, list):
        data = {"pieces": data}
    if not isinstance(data, dict):
        raise PiecesFileError(f"{name}: expected a mapping with a 'pieces' list, got {type(data).__name__}")
    errors += _unknown(set(data), _TOP_KEYS, name)
    raw_pieces = data.get("pieces")
    if not isinstance(raw_pieces, list) or not raw_pieces:
        raise PiecesFileError(f"{name}: needs a non-empty 'pieces' list")
    defaults = data.get("defaults") or {}
    if not isinstance(defaults, dict):
        errors.append(f"{name}: 'defaults' must be a mapping")
        defaults = {}
    errors += _unknown(set(defaults), _DEFAULT_KEYS, f"{name} defaults")
    d_lang = normalize_language(defaults.get("language"))
    d_size = defaults.get("size")
    d_strict = defaults.get("language_strict", defaults.get("strict"))

    pieces: list[Piece] = []
    seen: set[str] = set()
    for n, rp in enumerate(raw_pieces, 1):
        if not isinstance(rp, dict):
            errors.append(f"{name}: piece #{n} must be a mapping, got {type(rp).__name__}")
            continue
        where = f"{name}: piece #{n}" + (f" (id '{rp['id']}')" if rp.get("id") is not None else "")
        errors += _unknown(set(rp), _PIECE_KEYS, where)
        q = rp.get("queries") or {}
        if not isinstance(q, dict):
            errors.append(f"{where}: 'queries' must be a mapping")
            q = {}
        errors += _unknown(set(q), _QUERY_KEYS, f"{where} queries")
        title = str(rp.get("title") or "").strip()
        if not title:
            errors.append(f"{where}: missing 'title' (one line: what the piece must do)")
        pid = str(rp["id"]).strip() if rp.get("id") is not None else f"p{n}"
        if pid in seen:
            errors.append(f"{where}: duplicate id '{pid}'")
        seen.add(pid)
        size_raw = rp.get("size", d_size)
        size = normalize_size(size_raw) if size_raw is not None else SizeClass.SMALL_FOCUSED
        if size is None:
            errors.append(f"{where}: unknown size '{size_raw}' "
                          f"(use one of: {', '.join(s.value for s in SizeClass)})")
            size = SizeClass.SMALL_FOCUSED
        short = rp.get("query", rp.get("short", q.get("short")))
        if not short or not str(short).strip():
            errors.append(f"{where}: missing 'query' (1-3 plain words, e.g. 'audio fingerprinting')")
            short = ""
        lang = normalize_language(rp.get("language", q.get("language", d_lang)))
        strict = rp.get("language_strict", rp.get("strict", q.get("language_strict", d_strict)))
        if strict is not None and not isinstance(strict, bool):
            errors.append(f"{where}: 'strict' must be true or false")
            strict = False
        qs, lang, _ = build_queries(
            str(short), _as_list(rp.get("alternates", q.get("alternates"))),
            rp.get("long", q.get("long")), _as_list(rp.get("topics", q.get("topics"))),
            lang, bool(strict), title, clamp=False)
        central = rp.get("central", False)
        if not isinstance(central, bool):
            errors.append(f"{where}: 'central' must be true or false")
            central = False
        notes = str(rp.get("notes") or "")
        if rp.get("group"):
            notes = f"group: {rp['group']}" + (f"; {notes}" if notes else "")
        pieces.append(Piece(
            id=pid, title=title or pid, description=str(rp.get("description") or ""),
            size=size, language=lang, queries=qs, why=str(rp.get("why") or ""),
            depends_on=_as_list(rp.get("depends_on")), central=central, notes=notes))
    ids = {p.id for p in pieces}
    for p in pieces:
        for d in p.depends_on:
            if d not in ids:
                errors.append(f"{name}: piece '{p.id}' depends_on unknown id '{d}'")
            elif d == p.id:
                errors.append(f"{name}: piece '{p.id}' depends on itself")
    if errors:
        raise PiecesFileError("Problems in pieces file:\n  - " + "\n  - ".join(errors))
    title = str(data.get("plan_title") or data.get("plan") or data.get("title") or Path(name).stem)
    kw: dict[str, Any] = {}
    if data.get("created_at"):
        kw["created_at"] = str(data["created_at"])
    ps = PieceSet(plan_title=title, plan_path=data.get("plan_path"), pieces=pieces,
                  source=str(data.get("source") or "yaml"), **kw)
    if data.get("skipped"):
        ps.skipped = _as_list(data["skipped"])
    return ps


def plan_file(path: str | Path) -> PlanFile:
    return PlanFile(path=rel_path(path), sha256=hashlib.sha256(Path(path).read_bytes()).hexdigest())


def load_pieces(path: str | Path) -> PieceSet:
    """Read hand-written pieces from YAML (or a saved pieces.json).

    Friendly YAML format (omitted fields get defaults):

        plan: Music Mapper
        defaults: {language: python}
        pieces:
          - id: 2a
            title: Query the MusicBrainz API from Python
            size: small_focused          # big_standard | big_unusual | small_focused | commodity
            query: musicbrainz language:python   # 1-3 words; language: moves to the language fields
            alternates: [musicbrainz client]
            topics: [musicbrainz]
            why: ...
            depends_on: []
            central: false
    """
    p = Path(path)
    if not p.exists():
        raise PiecesFileError(f"pieces file not found: {p}")
    text = p.read_text()
    try:
        data = json.loads(text) if p.suffix == ".json" else yaml.safe_load(text)
    except (json.JSONDecodeError, yaml.YAMLError) as e:
        raise PiecesFileError(f"{p.name}: could not parse: {e}") from e
    if p.suffix == ".json" and isinstance(data, dict):
        try:  # a saved pieces.json round-trips exactly
            return PieceSet.model_validate(data)
        except Exception:
            pass
    return _parse_friendly(data, p.name)
