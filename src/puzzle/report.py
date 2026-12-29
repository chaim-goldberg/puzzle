"""Stage 7b: REPORT.md (for the human) and ASSEMBLY.md (for the implementing agent).

Both are plain string templates over the stage models; nothing here fetches or
asks a model. Repo facts (stars, description) come from an optional `repos`
map (built from the DB by `load_repos`), falling back to score evidence.
Strings that came from GitHub (descriptions, names) are untrusted and are
escaped before they go into markdown.
"""

from __future__ import annotations

import re
from collections import Counter
from typing import Any

from .identity import printable, scrub, usable
from .models import (
    CallStats,
    CandidateScore,
    DecisionResult,
    Ledger,
    LedgerEntry,
    LicenseClass,
    Mode,
    Piece,
    PieceSet,
    ReadReport,
    ReadResult,
    Repo,
    RunMeta,
    ScoreResult,
    SearchResult,
)

MODE_ORDER = [Mode.DEPEND, Mode.COPY, Mode.ADAPT, Mode.REFERENCE, Mode.BUILD]
SIZE_LABEL = {
    "big_standard": "big, standard",
    "big_unusual": "big, unusual",
    "small_focused": "small, focused",
    "commodity": "commodity",
}
PART_ORDER = ["fit", "health", "popularity", "adoption", "license", "authenticity"]
RISKY_FLAGS = ("star-burst", "stale", "dead", "vuln", "archived", "no-license", "superseded")


# ---------------------------------------------------------------------------
# Shared helpers (board.py uses these too)
# ---------------------------------------------------------------------------


def load_repos(db: Any, *results: Any) -> dict[int, Repo]:
    """Repo records from the DB for every repo id mentioned in search/score/read results."""
    ids: set[int] = set()
    for res in results:
        if isinstance(res, SearchResult):
            ids |= {c.repo_id for p in res.pieces for c in p.candidates}
        elif isinstance(res, ScoreResult):
            ids |= {s.repo_id for p in res.pieces for s in p.scores}
        elif isinstance(res, ReadResult):
            ids |= {r.repo_id for r in res.reports}
        elif isinstance(res, DecisionResult):
            ids |= {i for d in res.decisions for i in (d.pick_repo_id, d.runner_up_repo_id) if i}
    out: dict[int, Repo] = {}
    for i in sorted(ids):
        r = db.get_repo(i)
        if r is not None:
            out[i] = r
    return out


def repo_facts(repo_id: int | None, repos: dict[int, Repo] | None,
               score: CandidateScore | None = None, reads: dict[int, ReadReport] | None = None) -> dict[str, Any]:
    """stars / description / license / pushed_at / language for a repo, best source first."""
    facts: dict[str, Any] = {"stars": None, "description": None, "license": None,
                             "pushed_at": None, "language": None, "archived": False}
    r = (repos or {}).get(repo_id) if repo_id is not None else None
    if r is not None:
        facts.update(stars=r.stars, description=r.description, license=r.license_spdx,
                     pushed_at=r.pushed_at, language=r.language, archived=r.archived)
    if score is not None:
        for p in score.parts:
            ev = p.evidence or {}
            if facts["stars"] is None and isinstance(ev.get("stars"), int):
                facts["stars"] = ev["stars"]
            if facts["description"] is None and isinstance(ev.get("description"), str):
                facts["description"] = ev["description"]
            if facts["license"] is None and isinstance(ev.get("spdx"), str):
                facts["license"] = ev["spdx"]
            if facts["pushed_at"] is None and isinstance(ev.get("pushed_at"), str):
                facts["pushed_at"] = ev["pushed_at"]
    if facts["description"]:  # the repo owner's own words: they may say "pip install <anything>"
        proven = {(i.ecosystem, i.name) for i in usable((reads or {}).get(repo_id or 0))}
        facts["description"] = scrub(facts["description"], proven)
    return facts


def resolved_license(repo_id: int | None, reads_by_id: dict[int, ReadReport],
                     facts: dict[str, Any] | None = None) -> str | None:
    rr = reads_by_id.get(repo_id) if repo_id is not None else None
    if rr is not None and rr.license is not None:
        return rr.license.spdx
    return (facts or {}).get("license")


def fmt_stars(n: int | None) -> str:
    if n is None:
        return "?"
    if n >= 10_000:
        return f"{n / 1000:.0f}k"
    if n >= 1000:
        return f"{n / 1000:.1f}k"
    return str(n)


def topo_order(pieces: list[Piece]) -> tuple[list[Piece], list[str]]:
    """Kahn's algorithm, stable by plan order. Returns (ordered pieces, warnings).

    Unknown dependency ids are ignored (with a warning); cycles are broken by
    appending the remaining pieces in plan order.
    """
    ids = {p.id for p in pieces}
    warnings: list[str] = []
    deps: dict[str, set[str]] = {}
    for p in pieces:
        known = {d for d in p.depends_on if d in ids and d != p.id}
        for d in p.depends_on:
            if d not in ids:
                warnings.append(f"`{p.id}` depends on unknown piece `{d}` (ignored)")
        deps[p.id] = known
    done: list[Piece] = []
    placed: set[str] = set()
    remaining = list(pieces)
    while remaining:
        ready = [p for p in remaining if deps[p.id] <= placed]
        if not ready:
            cyc = ", ".join(f"`{p.id}`" for p in remaining)
            warnings.append(f"dependency cycle among {cyc}: listed in plan order")
            done.extend(remaining)
            break
        nxt = ready[0]
        done.append(nxt)
        placed.add(nxt.id)
        remaining.remove(nxt)
    return done, warnings


def md(text: Any) -> str:
    """Escape an untrusted one-line string for markdown (tables included)."""
    if text is None:
        return ""
    s = str(text)
    # HTML is neutralised and table pipes / link brackets escaped; emphasis and code spans are
    # left alone so prose like `beat_track` reads naturally in the raw file.
    s = s.replace("<", "&lt;").replace(">", "&gt;").replace("|", "\\|")
    s = s.replace("[", "\\[").replace("]", "\\]")
    return re.sub(r"\s+", " ", s).strip()


def code(text: Any) -> str:
    """Wrap a string in a code span (no markdown escaping inside; strip backticks/newlines)."""
    s = re.sub(r"\s+", " ", str(text or "")).replace("`", "'").replace("|", "\\|").strip()
    return f"`{s}`"


def short(text: str | None, n: int = 110) -> str:
    if not text:
        return ""
    t = re.sub(r"\s+", " ", text).strip()
    return t if len(t) <= n else t[: n - 1].rstrip() + "…"


def mode_counts(decisions: DecisionResult) -> Counter:
    return Counter(d.mode for d in decisions.decisions)


def summary_line(pieces: PieceSet, decisions: DecisionResult) -> str:
    c = mode_counts(decisions)
    bits = [f"{c[m]} {m.value}" for m in MODE_ORDER if c[m]]
    undecided = len(pieces.pieces) - len(decisions.decisions)
    if undecided > 0:
        bits.append(f"{undecided} undecided")
    return f"{len(pieces.pieces)} pieces: " + " · ".join(bits)


class _Index:
    """Lookups across stage outputs, shared by report and assembly."""

    def __init__(self, pieces: PieceSet, decisions: DecisionResult, reads: ReadResult,
                 scores: ScoreResult | None = None, search: SearchResult | None = None,
                 repos: dict[int, Repo] | None = None):
        self.pieces = {p.id: p for p in pieces.pieces}
        self.reads = {r.repo_id: r for r in reads.reports}
        self.decisions = {d.piece_id: printable(d, self.pieces[d.piece_id].language if d.piece_id in self.pieces else None,
                                                self.reads) for d in decisions.decisions}
        self.scores = {ps.piece_id: ps.scores for ps in (scores.pieces if scores else [])}
        self.search = {ps.piece_id: ps for ps in (search.pieces if search else [])}
        self.repos = repos or {}

    def score(self, piece_id: str, repo_id: int | None) -> CandidateScore | None:
        if repo_id is None:
            return None
        return next((s for s in self.scores.get(piece_id, []) if s.repo_id == repo_id), None)

    def facts(self, piece_id: str, repo_id: int | None) -> dict[str, Any]:
        return repo_facts(repo_id, self.repos, self.score(piece_id, repo_id), self.reads)

    def license(self, piece_id: str, repo_id: int | None) -> str | None:
        return resolved_license(repo_id, self.reads, self.facts(piece_id, repo_id))

    def label(self, piece_id: str, name: str | None, repo_id: int | None) -> str:
        """`owner/name` (★ 6.8k, MIT)"""
        if not name:
            return "—"
        f = self.facts(piece_id, repo_id)
        lic = self.license(piece_id, repo_id) or "no license"
        return f"{code(name)} (★ {fmt_stars(f['stars'])}, {md(lic)})"


def _stats_rows(meta: RunMeta) -> list[tuple[str, CallStats]]:
    order = ["pieces", "search", "score", "read", "decide", "ledger", "report"]
    keys = sorted(meta.stats, key=lambda k: order.index(k) if k in order else 99)
    return [(k, meta.stats[k]) for k in keys if any(getattr(meta.stats[k], f) for f in CallStats.model_fields)]


# ---------------------------------------------------------------------------
# REPORT.md
# ---------------------------------------------------------------------------


def report_markdown(pieces: PieceSet, search: SearchResult, scores: ScoreResult, reads: ReadResult,
                    decisions: DecisionResult, ledger: Ledger, meta: RunMeta, *,
                    repos: dict[int, Repo] | None = None) -> str:
    ix = _Index(pieces, decisions, reads, scores, search, repos)
    ledger_by = {e.piece_id: e for e in ledger.entries}
    date = (meta.created_at or "")[:10]
    out: list[str] = [
        f"# Puzzle report: {md(meta.plan_title or pieces.plan_title)}",
        "",
        f"Run `{meta.run_id}` · {date}"
        + (f" · plan {code(meta.plan_path or pieces.plan_path)}" if (meta.plan_path or pieces.plan_path) else "")
        + f" · search strategy set {code(search.strategy_set)}"
        + (f" · policy: {md(decisions.policy.get('project_license', '?'))}, "
           f"{md(decisions.policy.get('distribution', '?'))}" if decisions.policy else ""),
        "",
        f"**{summary_line(pieces, decisions)}**",
        "",
        "| # | Piece | Size | Decision | Pick | License | Runner-up |",
        "|---|---|---|---|---|---|---|",
    ]
    for p in pieces.pieces:
        d = ix.decisions.get(p.id)
        if d is None:
            out.append(f"| `{p.id}` | {md(p.title)} | {SIZE_LABEL.get(p.size.value, p.size.value)} | _undecided_ | | | |")
            continue
        pick = f"{code(d.pick)} ★ {fmt_stars(ix.facts(p.id, d.pick_repo_id)['stars'])}" if d.pick else "—"
        lic = md(ix.license(p.id, d.pick_repo_id) or ("no license" if d.pick else "—"))
        ru = f"{code(d.runner_up)}" if d.runner_up else "—"
        star = " _(central)_" if p.central else ""
        out.append(f"| `{p.id}` | {md(p.title)}{star} | {SIZE_LABEL.get(p.size.value, p.size.value)} | "
                   f"**{d.mode.value}** | {pick} | {lic} | {ru} |")
    out += ["", "## Pieces", ""]

    for p in pieces.pieces:
        d = ix.decisions.get(p.id)
        out += [f"### `{p.id}` · {md(p.title)}", ""]
        meta_bits = [SIZE_LABEL.get(p.size.value, p.size.value)]
        if p.language:
            meta_bits.append(p.language)
        if p.depends_on:
            meta_bits.append("needs " + ", ".join(f"`{x}`" for x in p.depends_on))
        if p.central:
            meta_bits.append("central piece")
        out += ["_" + " · ".join(meta_bits) + "_", ""]
        if p.why:
            out += [f"Why it matters: {md(p.why)}", ""]
        if d is None:
            out += ["_No decision was made for this piece._", ""]
            continue
        head = f"**Decision: {d.mode.value.upper()}**"
        if d.pick:
            head += f" · {ix.label(p.id, d.pick, d.pick_repo_id)}"
        head += f" · confidence {d.confidence:.2f} · decided by {md(d.decided_by)}"
        out += [head, "", md(d.reason) if d.reason else "_No reason recorded._", ""]
        if d.mode == Mode.DEPEND:
            command, note = d.install_hint, d.install_note
            out += ["Install: " + (code(command) + (f" ({md(note)})" if note else "") if command
                                   else f"no command given: {md(note)}"), ""]
        out += [f"**License consequence:** {md(d.license_consequence)}", ""]
        e = ledger_by.get(p.id)
        if e and e.obligations and d.mode != Mode.BUILD:
            out.append("**Obligations:** " + " ".join(md(o) for o in e.obligations))
            out.append("")
        if d.risks:
            out.append("**Risks:**")
            out += [f"- {md(r)}" for r in d.risks]
            out.append("")
        pick_score = ix.score(p.id, d.pick_repo_id)
        if pick_score is not None and pick_score.parts:
            out += [f"**Why the pick scored {pick_score.total:.3f}:**", "",
                    "| Part | Value | Weight | Detail |", "|---|---|---|---|"]
            parts = sorted(pick_score.parts, key=lambda x: PART_ORDER.index(x.name) if x.name in PART_ORDER else 99)
            for part in parts:
                out.append(f"| {md(part.name)} | {part.value:.2f} | {part.weight:g} | {md(part.detail)} |")
            out.append("")
            failed = [g for g in pick_score.gates if not g.passed]
            if failed or pick_score.flags:
                bits = [f"gate `{g.name}` failed ({md(g.detail)})" for g in failed]
                bits += [f"flag `{f}`" for f in pick_score.flags]
                out += ["Caveats on the pick: " + "; ".join(bits) + ".", ""]
        if d.runner_up:
            rs = ix.score(p.id, d.runner_up_repo_id)
            line = f"**Runner-up:** {ix.label(p.id, d.runner_up, d.runner_up_repo_id)}"
            if rs is not None:
                line += f", score {rs.total:.3f}"
                failed = [g for g in rs.gates if not g.passed]
                if failed:
                    line += "; " + "; ".join(md(g.detail or g.name) for g in failed)
            out += [line, ""]
        others = [s for s in ix.scores.get(p.id, [])
                  if s.repo_id not in (d.pick_repo_id, d.runner_up_repo_id)]
        if others:
            out.append("**Also considered:**")
            for s in others:
                f = ix.facts(p.id, s.repo_id)
                lic = ix.license(p.id, s.repo_id) or "no license"
                bits = [f"★ {fmt_stars(f['stars'])}", md(lic), f"score {s.total:.3f}"]
                if not s.eligible:
                    bits.append("ineligible")
                bits += [f"`{fl}`" for fl in s.flags]
                desc = short(f.get("description"), 90)
                out.append(f"- {code(s.full_name)}: " + ", ".join(bits) + (f". {md(desc)}" if desc else ""))
            out.append("")
        ps = ix.search.get(p.id)
        dropped = [c for c in (ps.candidates if ps else []) if c.dropped]
        if dropped:
            out.append("Dropped before scoring: " + "; ".join(f"{code(c.full_name)} ({md(c.dropped)})" for c in dropped) + ".")
            out.append("")

    # Build ourselves
    builds = [ix.pieces[d.piece_id] for d in decisions.decisions if d.mode == Mode.BUILD and d.piece_id in ix.pieces]
    refs = [ix.pieces[d.piece_id] for d in decisions.decisions if d.mode == Mode.REFERENCE and d.piece_id in ix.pieces]
    out += ["## Build ourselves", ""]
    if not builds and not refs:
        out += ["Nothing: every piece has something to reuse.", ""]
    for p in builds:
        d = ix.decisions[p.id]
        out.append(f"- **`{p.id}` {md(p.title)}**" + (" (central)" if p.central else "")
                   + f": {md(short(d.reason, 240))}")
    for p in refs:
        d = ix.decisions[p.id]
        out.append(f"- **`{p.id}` {md(p.title)}**: write our own, after studying {code(d.pick)} (reference only, clean-room).")
    out.append("")

    # Risks
    out += ["## Risks", ""]
    risk_lines = _risk_lines(pieces, decisions, ix)
    out += risk_lines or ["No license or health risks were flagged."]
    out.append("")

    # Cost
    out += ["## Cost", ""]
    rows = _stats_rows(meta)
    if rows:
        out += ["| Stage | Searches | Core calls | Other calls | Cached | LLM calls | LLM tokens (in/out) | Seconds |",
                "|---|---|---|---|---|---|---|---|"]
        total = CallStats()
        for name, s in rows:
            total = total.add(s)
            out.append(f"| {name} | {s.search_calls + s.code_search_calls} | {s.core_calls} | {s.other_calls} | "
                       f"{s.cached_calls} | {s.llm_calls} | {s.llm_input_tokens:,} / {s.llm_output_tokens:,} | {s.seconds:.1f} |")
        out.append(f"| **total** | **{total.search_calls + total.code_search_calls}** | **{total.core_calls}** | "
                   f"**{total.other_calls}** | **{total.cached_calls}** | **{total.llm_calls}** | "
                   f"**{total.llm_input_tokens:,} / {total.llm_output_tokens:,}** | **{total.seconds:.1f}** |")
        if total.raw_bytes:
            out += ["", f"GitHub responses: {total.raw_bytes / 1e6:.1f} MB raw, trimmed to "
                        f"{total.trimmed_bytes / 1e3:.0f} KB before anything reached a model."]
        tokens_read = sum(r.tokens_estimate for r in reads.reports)
        if tokens_read:
            out += ["", f"Repo reading pulled about {tokens_read:,} tokens of README/LICENSE/manifest/code into context."]
    else:
        out.append("No call statistics were recorded for this run.")
    out.append("")

    out += [
        "## How to read this",
        "",
        "- **depend**: install the package; **copy**: vendor the code unchanged and keep its notices; "
        "**adapt**: copy then change it, marking the changes; **reference**: study the approach, write our own "
        "(clean-room); **build**: nothing fit, write it.",
        "- Scores are weighted sums of parts, each 0–1: fit, health, popularity, adoption, license, authenticity. "
        "Gates either remove a candidate (hard) or restrict its modes (soft). Weights live in `config/puzzle.yaml`.",
        "- Licenses come from tools (GitHub's license field, LICENSE text fingerprints, SPDX headers), never from a "
        "model's guess. The license consequence assumes the project policy above. Not legal advice.",
        "- Next: `ASSEMBLY.md` is the step-by-step plan for the implementing agent; `THIRD_PARTY_NOTICES.md` and "
        "`puzzle-ledger.json` record provenance; `board.html` shows this run as a puzzle board.",
        "",
    ]
    return "\n".join(out)


def _risk_lines(pieces: PieceSet, decisions: DecisionResult, ix: _Index) -> list[str]:
    from .licenses import classify_spdx

    lines: list[str] = []
    for p in pieces.pieces:
        d = ix.decisions.get(p.id)
        if d is None:
            continue
        found: list[str] = []
        for role, name, rid in (("pick", d.pick, d.pick_repo_id), ("runner-up", d.runner_up, d.runner_up_repo_id)):
            if not name:
                continue
            s = ix.score(p.id, rid)
            lic = ix.license(p.id, rid)
            # classify the tool-resolved license; GitHub's field (in the score) is the fallback
            lc = classify_spdx(lic) if lic else (s.license_class if s is not None else LicenseClass.NONE)
            if lc in (LicenseClass.STRONG_COPYLEFT, LicenseClass.NETWORK_COPYLEFT):
                if role == "pick" and d.mode not in (Mode.REFERENCE, Mode.BUILD):
                    found.append(f"pick {code(name)} is {md(lic)}: using it in a published project makes the project copyleft")
                else:
                    found.append(f"{role} {code(name)} is {md(lic)}: reference only, do not copy")
            elif lc == LicenseClass.NONE:
                found.append(f"{role} {code(name)} has no license: reference only")
            elif lc == LicenseClass.SOURCE_AVAILABLE:
                found.append(f"{role} {code(name)} is source-available ({md(lic)}), not open source: reference only")
            elif lc == LicenseClass.UNKNOWN and role == "pick":
                found.append(f"pick {code(name)}: license not identified ({md(lic)}), confirm by hand")
            if s is not None:
                for fl in s.flags:
                    if any(fl.startswith(k) for k in RISKY_FLAGS) and fl != "no-license":
                        found.append(f"{role} {code(name)} flagged `{fl}`")
        for r in d.risks:
            found.append(md(r).rstrip("."))
        seen: set[str] = set()
        uniq = [x for x in found if not (x in seen or seen.add(x))]
        if uniq:
            lines.append(f"- **`{p.id}`** ({d.mode.value})")
            lines += [f"  - {x}" for x in uniq]
    return lines


# ---------------------------------------------------------------------------
# ASSEMBLY.md
# ---------------------------------------------------------------------------


def _words(text: str) -> set[str]:
    return {w for w in re.findall(r"[a-z0-9]{3,}", text.lower())}


def _relevant_map(piece: Piece, rr: ReadReport, limit: int = 5) -> list[tuple[str, list[str]]]:
    """Repo-map entries most related to the piece (word overlap with path + symbols)."""
    want = _words(" ".join([piece.title, piece.description, piece.queries.short,
                            " ".join(piece.queries.alternates)]))
    scored = []
    for i, e in enumerate(rr.repo_map):
        have = _words(e.path + " " + " ".join(e.symbols))
        boost = 1 if e.path in rr.entry_points else 0
        scored.append((-(len(want & have) + boost), i, e))
    scored.sort()
    hits = [(e.path, e.symbols[:6]) for neg, _, e in scored if neg < 0][:limit]
    return hits or [(e.path, e.symbols[:6]) for _, _, e in scored[:3]]


def _vendor_dir(full_name: str) -> str:
    return "third_party/" + re.sub(r"[^A-Za-z0-9._-]+", "-", full_name.replace("/", "-")).lower()


def assembly_markdown(pieces: PieceSet, decisions: DecisionResult, reads: ReadResult,
                      ledger: Ledger) -> str:
    ix = _Index(pieces, decisions, reads)
    ledger_by: dict[str, LedgerEntry] = {e.piece_id: e for e in ledger.entries}
    ordered, warnings = topo_order(pieces.pieces)
    step_of = {p.id: i for i, p in enumerate(ordered, 1)}
    out: list[str] = [
        f"# Assembly plan: {md(pieces.plan_title)}",
        "",
        "Instructions for the agent implementing this plan, generated by Puzzle from the run's decisions. "
        "Work through the steps **in order**: each piece comes after the pieces it depends on. "
        f"{summary_line(pieces, decisions)}.",
        "",
        "## Ground rules",
        "",
        "- **Do exactly what each step's mode says.** `depend` = install the package; `copy` = vendor unchanged; "
        "`adapt` = copy, then change; `reference` = read, then write our own; `build` = write from scratch.",
        "- **Copy only at the pinned commit** given in the step, never from the default branch, so the ledger "
        "stays true.",
        "- **Never copy from a `reference` source**, and never from a repo with no license or a GPL/AGPL license "
        "unless the step says the project policy allows it. Clean-room means: read to understand, close the "
        "source, write from your own notes; no pasted code, no closely paraphrased functions, no copied comments.",
        "- **Wrap every dependency** behind a small module of ours so it can be swapped later.",
        "- **Keep `puzzle-ledger.json` true:** after copying or adapting, add the file paths and line ranges "
        "you took to that piece's entry.",
        "- Do not run code from cloned repos outside a sandbox, and do not install their dependencies globally.",
        "",
    ]
    if warnings:
        out += ["> **Ordering notes:** " + "; ".join(warnings), ""]
    out += ["## Steps", ""]

    for n, p in enumerate(ordered, 1):
        d = ix.decisions.get(p.id)
        mode = d.mode.value if d else "undecided"
        out += [f"### {n}. `{p.id}`: {md(p.title)} ({mode})", ""]
        if p.depends_on:
            after = ", ".join(f"`{x}` (step {step_of[x]})" if x in step_of else f"`{x}`" for x in p.depends_on)
            out += [f"After: {after}.", ""]
        if d is None:
            out += ["No decision was made for this piece. Rerun `puzzle decide` or decide by hand.", ""]
            continue
        e = ledger_by.get(p.id)
        rr = ix.reads.get(d.pick_repo_id) if d.pick_repo_id is not None else None
        sha = (rr.head_sha if rr else None) or (e.commit_sha if e else None)
        lic = (e.spdx_root if e else None) or ix.license(p.id, d.pick_repo_id)
        if d.mode == Mode.DEPEND:
            command, note = d.install_hint, d.install_note
            out.append(f"- **Install:** {code(command)}" + (f" (**{md(note)}**)" if note else "") if command
                       else f"- **Install:** no command given for {code(d.pick)}: {md(note)}.")
            out.append(f"- **Source:** {code(d.pick)} ({md(lic or 'license unknown')})"
                       + (f", package {code(e.package)}" if e and e.package else ""))
            mod = re.sub(r"[^a-z0-9]+", "_", p.id.lower()).strip("_")
            out.append(f"- **Wire:** add a thin adapter module (e.g. `adapters/{mod}.py`) exposing only what "
                       f"\"{md(p.title.rstrip('.'))}\" needs; the rest of the code imports from the adapter.")
            if rr and rr.entry_points:
                out.append("- **Start from:** " + ", ".join(f"{code(x)}" for x in rr.entry_points[:4]) + " in its source/docs.")
        elif d.mode in (Mode.COPY, Mode.ADAPT):
            out.append(f"- **Source:** {code(d.pick)} at commit `{sha or 'UNKNOWN: pin one first'}` ({md(lic or 'license unknown')}).")
            if sha and d.pick:
                out.append(f"  Fetch: `git clone --filter=blob:none https://github.com/{d.pick} sandbox/{d.pick.replace('/', '__')} "
                           f"&& git -C sandbox/{d.pick.replace('/', '__')} checkout {sha}`")
            take = []
            if rr:
                rel = _relevant_map(p, rr)
                for path, syms in rel:
                    take.append(f"  - {code(path)}" + (": " + ", ".join(f"{code(s)}" for s in syms) if syms else ""))
                if not rel and rr.entry_points:
                    take += [f"  - {code(x)}" for x in rr.entry_points[:5]]
            if take:
                out.append("- **What to take** (from the repo map; confirm by reading):")
                out += take
            else:
                out.append("- **What to take:** no repo map was recorded; read the repo's tree and take the smallest set of files that does the job.")
            if d.mode == Mode.COPY:
                out.append(f"- **Where:** vendor the files unchanged under `{_vendor_dir(d.pick or p.id)}/`, with the "
                           "upstream LICENSE file next to them.")
            else:
                cr = (e.copyright[0] if e and e.copyright else "the upstream copyright line")
                out += [
                    "- **Where:** into our own module; keep upstream structure where it helps diffs.",
                    "- **Header** for each adapted file:",
                    "",
                    "  ```",
                    f"  # Adapted from {d.pick}@{(sha or 'SHA')[:12]} ({lic or 'LICENSE?'}), <upstream path>",
                    f"  # {cr}",
                    "  # Changes (<date>): <what we changed and why>",
                    "  ```",
                    "",
                ]
            if d.reason:
                out.append(f"- **Why this repo:** {md(d.reason)}")
        elif d.mode == Mode.REFERENCE:
            out.append(f"- **Study:** {code(d.pick)}" + (f" at `{sha[:12]}`" if sha else "") + f" ({md(lic or 'no license')}).")
            if rr:
                rel = _relevant_map(p, rr)
                if rel:
                    out.append("- **Look at:** " + "; ".join(
                        f"{code(path)}" + (f" ({', '.join(md(s.split('(')[0]) for s in syms[:3])})" if syms else "")
                        for path, syms in rel))
                elif rr.entry_points:
                    out.append("- **Look at:** " + ", ".join(f"{code(x)}" for x in rr.entry_points[:5]))
            out.append("- **Clean-room rule:** write notes on the approach (data flow, key ideas, edge cases), close the "
                       "source, then write our implementation from the notes. Do not paste or closely paraphrase code, "
                       "names or comments.")
            out.append(f"- **Write:** {md(p.title)}" + (f": {md(p.description)}" if p.description else "."))
            if d.reason:
                out.append(f"- **What to learn:** {md(d.reason)}")
        elif d.mode == Mode.BUILD:
            out.append(f"- **Write ourselves:** {md(p.title)}" + (f". {md(p.description)}" if p.description else "."))
            if p.why:
                out.append(f"- **Why it matters:** {md(p.why)}")
            inputs = []
            for dep in p.depends_on:
                dd = ix.decisions.get(dep)
                if dd is not None:
                    src = f" via {code(dd.pick)}" if dd.pick and dd.mode != Mode.REFERENCE else ""
                    inputs.append(f"`{dep}` ({dd.mode.value}{src})")
            if inputs:
                out.append("- **Builds on:** " + ", ".join(inputs) + ".")
            if d.reason:
                out.append(f"- **Why nothing fit:** {md(d.reason)}")
            if d.runner_up:
                out.append(f"- **Closest candidate:** {code(d.runner_up)}: do not copy from it unless its license allows "
                           "(see REPORT.md).")
        if e and e.obligations and d.mode != Mode.BUILD:
            out.append("- **Obligations:**")
            out += [f"  - {md(o)}" for o in e.obligations]
        if d.risks:
            out.append("- **Watch out:** " + " ".join(md(r) for r in d.risks))
        out.append("")

    n_used = sum(1 for d in decisions.decisions if d.mode in (Mode.DEPEND, Mode.COPY, Mode.ADAPT))
    n_copied = sum(1 for d in decisions.decisions if d.mode in (Mode.COPY, Mode.ADAPT))
    apache = any(e.spdx_root and "Apache" in e.spdx_root for e in ledger.entries
                 if e.mode in (Mode.DEPEND, Mode.COPY, Mode.ADAPT))
    out += [
        "## Checklist",
        "",
        f"- [ ] All {n_used} depend/copy/adapt sources are listed in `THIRD_PARTY_NOTICES.md` with license text (no TODO lines left).",
        f"- [ ] Every copied or adapted file ({n_copied} piece(s)) keeps its upstream copyright line and license.",
        "- [ ] Adapted files carry a header saying they were modified, when, and how.",
    ]
    if apache:
        out.append("- [ ] Apache-2.0 sources: upstream NOTICE content is carried in `THIRD_PARTY_NOTICES.md`.")
    out += [
        "- [ ] `puzzle-ledger.json` updated with file paths and line ranges for each copy/adapt entry.",
        "- [ ] Reference pieces were written clean-room (no pasted or paraphrased code).",
        "- [ ] Dependencies are pinned in the lockfile and wrapped behind our own modules.",
        "- [ ] The project's own LICENSE is compatible with every entry (check REPORT.md › Risks).",
        "",
    ]
    return "\n".join(out)
