"""Orchestration: run stages in order, saving each stage's output to the run folder.

Every function here takes a RunStore and only reads what earlier stages saved,
so `run_stage(store, "decide")` works on a run made yesterday.
"""

from __future__ import annotations

from collections.abc import Callable
from functools import wraps
from pathlib import Path

from .context import Context
from .llm import LLMLog
from .models import CallStats, DecisionResult, Ledger, PieceSet, ReadResult, ScoreResult, SearchResult, VerifyResult
from .runstore import STAGE_ORDER, RunStore

FIRST_PASS = "search.first.json"  # search before escalation (see stage_score)


def _merge_llm(ctx: Context, stats: CallStats, before: CallStats) -> CallStats:
    s = ctx.llm.stats
    stats.llm_calls += s.llm_calls - before.llm_calls
    stats.llm_input_tokens += s.llm_input_tokens - before.llm_input_tokens
    stats.llm_output_tokens += s.llm_output_tokens - before.llm_output_tokens
    return stats


def _tracked(ctx: Context, fn: Callable):
    before = ctx.llm.stats.model_copy()
    with ctx.fetcher.track() as stats:
        out = fn()
    return out, _merge_llm(ctx, stats, before)


def _reads(ctx: Context, store: RunStore) -> ReadResult:
    """The read stage's output. A run saved before package identity checks gets them now, once."""
    from .identity import ensure

    reads: ReadResult = store.load("read")  # type: ignore[assignment]
    if ensure(ctx, reads):
        store.save("read", reads)
    return reads


def _correct_commands(store: RunStore, decisions: DecisionResult, reads: ReadResult, pieces: PieceSet | None) -> None:
    """Install commands stored before packages were checked (or edited by hand) are worked out again."""
    from .identity import printable

    lang = {p.id: p.language for p in pieces.pieces} if pieces else {}
    by_id = {r.repo_id: r for r in reads.reports}
    fixed = [printable(d, lang.get(d.piece_id), by_id) for d in decisions.decisions]
    if fixed != decisions.decisions:
        decisions.decisions = fixed
        store.save("decide", decisions)


LLM_NOTE = "LLM failed in "


LLM_STALE = f"{LLM_NOTE}score, since rerun"  # score is redone, but the saved decisions used the old scores


def _reports_llm_failures(stage: str):
    """Stages may fall back to rules when the LLM can't answer, but the run must say it happened."""

    def deco(fn: Callable):
        @wraps(fn)
        def inner(ctx: Context, store: RunStore, *a, **kw):
            ctx.llm_log = LLMLog()
            out = fn(ctx, store, *a, **kw)
            why = ctx.llm_log.summary()
            meta = store.meta()
            old = [n for n in meta.notes if n.startswith(f"{LLM_NOTE}{stage}")
                   or (stage == "decide" and n.startswith(LLM_STALE))]
            notes = [n for n in meta.notes if n not in old]
            if why:
                notes.append(f"{LLM_NOTE}{stage}: {why}")
            elif stage == "score" and old and store.has("decide"):
                notes.append(f"{LLM_STALE}: the saved decisions still rest on rules-only scores. "
                             f"Run `puzzle run --resume {store.dir.name} --start-at score`.")
            if notes != meta.notes:
                meta.notes = notes
                store.save_meta(meta)
            return out
        return inner
    return deco


def llm_warnings(store: RunStore) -> list[str]:
    return [n for n in store.meta().notes if n.startswith(LLM_NOTE)]


def rules_only_banner(warnings: list[str], fix: str) -> str:
    """Markdown for the top of a report. Empty when no result rests on rules that the LLM should have checked."""
    from .report import md

    if not any("rules decided" in w or "rules-only" in w for w in warnings):
        return ""
    return ("> **Partly or fully rules only.** This run asked for the LLM and didn't always get it, so fit and picks "
            f"are weaker than usual. {fix}\n" + "".join(f">\n> - {md(w)}\n" for w in warnings) + "\n")


def stage_decompose(ctx: Context, store: RunStore, plan_path: str | Path | None = None,
                    pieces_path: str | Path | None = None) -> PieceSet:
    from .decompose import decompose, load_pieces

    if pieces_path:
        pieces, stats = _tracked(ctx, lambda: load_pieces(pieces_path))
    else:
        plan_path = Path(plan_path or store.meta().plan_path)
        text = plan_path.read_text()
        title = store.meta().plan_title
        pieces, stats = _tracked(ctx, lambda: decompose(ctx, text, title, str(plan_path)))
    store.save("pieces", pieces, stats)
    return pieces


def stage_search(ctx: Context, store: RunStore, strategy_set: str | None = None) -> SearchResult:
    from .search import search

    pieces: PieceSet = store.load("pieces")  # type: ignore[assignment]
    result, stats = _tracked(ctx, lambda: search(ctx, pieces, strategy_set))
    store.save("search", result, stats)
    store.file(FIRST_PASS).unlink(missing_ok=True)  # a fresh search is a new first pass
    return result


@_reports_llm_failures("score")
def stage_score(ctx: Context, store: RunStore) -> ScoreResult:
    from .escalate import escalate
    from .score import score

    pieces = store.load("pieces")
    # escalation rewrites search.json; score always starts from the original first pass so
    # rerunning it is idempotent
    first = store.file(FIRST_PASS)
    if first.exists():
        sr = SearchResult.model_validate_json(first.read_text())
    else:
        sr = store.load("search")
        first.write_text(sr.model_dump_json(indent=2))

    def go():
        first = score(ctx, pieces, sr)  # type: ignore[arg-type]
        # adaptive budget: re-search + re-score only the pieces whose best fit is weak
        return escalate(ctx, pieces, sr, first)  # type: ignore[arg-type]

    (sr2, result, weak), stats = _tracked(ctx, go)
    if weak:
        store.save("search", sr2)
        meta = store.meta()
        meta.notes = [n for n in meta.notes if not n.startswith("escalated search")]
        meta.notes.append("escalated search for weak pieces: " +
                          "; ".join(f"{k} ({v})" for k, v in weak.items()))
        store.save_meta(meta)
    store.save("score", result, stats)
    return result


def stage_read(ctx: Context, store: RunStore, top_n: int | None = None,
               deep_top_n: int | None = None) -> ReadResult:
    from .read import read

    pieces = store.load("pieces")
    scores = store.load("score")
    result, stats = _tracked(ctx, lambda: read(ctx, pieces, scores, top_n, deep_top_n))  # type: ignore[arg-type]
    store.save("read", result, stats)
    return result


@_reports_llm_failures("decide")
def stage_decide(ctx: Context, store: RunStore, use_llm: bool | None = None) -> DecisionResult:
    from .decide import decide

    pieces = store.load("pieces")
    scores = store.load("score")
    reads = _reads(ctx, store)
    result, stats = _tracked(ctx, lambda: decide(ctx, pieces, scores, reads, use_llm))  # type: ignore[arg-type]
    store.save("decide", result, stats)
    for stale in ("verify.json", "VERIFY.md"):  # it checked the old decisions; rerun verify
        store.file(stale).unlink(missing_ok=True)
    return result


def stage_verify(ctx: Context, store: RunStore) -> VerifyResult:
    from .verify import apply_verify, verify, verify_markdown

    decisions = store.load("decide")
    pieces = store.load("pieces") if store.has("pieces") else None
    reads = _reads(ctx, store)
    _correct_commands(store, decisions, reads, pieces)  # type: ignore[arg-type]
    result, stats = _tracked(ctx, lambda: verify(ctx, decisions, reads, pieces))  # type: ignore[arg-type]
    earlier = []  # a rerun on decisions verify already corrected keeps the record of those changes
    if store.has("verify"):
        marked = {d.piece_id for d in decisions.decisions  # type: ignore[attr-defined]
                  if any(r.rule.startswith("verify:") for r in d.rule_trace)}
        earlier = [c for c in store.load("verify").changes if c.piece_id in marked]  # type: ignore[attr-defined]
    changes = apply_verify(decisions, result, ctx.cfg.get("verify", {}) or {})  # type: ignore[arg-type]
    if changes:  # the ledger and report that follow read the corrected decisions
        store.save("decide", decisions)  # type: ignore[arg-type]
        if any(c.after != "depend (review)" for c in changes):  # a pick left depend: check what remains
            result, more = _tracked(ctx, lambda: verify(ctx, decisions, reads, pieces))  # type: ignore[arg-type]
            stats = stats.add(more)
    result.changes = earlier + changes
    store.save("verify", result, stats)
    store.write_text("VERIFY.md", verify_markdown(result))
    return result


def stage_report(ctx: Context, store: RunStore) -> Ledger:
    from .board import board_html
    from .ledger import build_ledger, notices_markdown
    from .report import assembly_markdown, report_markdown

    pieces = store.load("pieces")
    sr = store.load("search")
    scores = store.load("score")
    reads = _reads(ctx, store)
    decisions = store.load("decide")
    meta = store.meta()

    def go():
        ledger = build_ledger(ctx, pieces, decisions, reads, meta.plan_title)  # type: ignore[arg-type]
        store.save("ledger", ledger)
        store.write_text("THIRD_PARTY_NOTICES.md", notices_markdown(ctx, ledger, reads))  # type: ignore[arg-type]
        return ledger

    ledger, stats = _tracked(ctx, go)
    meta = store.meta()
    meta.stats["report"] = stats
    if "report" not in meta.stages_done:
        meta.stages_done.append("report")
    store.save_meta(meta)
    from .report import load_repos

    repos = load_repos(ctx.db, sr, scores, reads, decisions)  # stars/descriptions for report + board
    report_md = report_markdown(pieces, sr, scores, reads, decisions, ledger, meta, repos=repos)  # type: ignore[arg-type]
    if store.has("verify"):
        from .verify import verify_summary

        lines = verify_summary(store.load("verify"))  # type: ignore[arg-type]
        if lines:
            report_md += "\n## Assembly check\n\n" + "\n".join(f"- {x}" for x in lines) + "\n\nDetails: VERIFY.md\n"
    title, _, body = report_md.partition("\n")
    fix = f"Fix the cause, then run `puzzle run --resume {store.dir.name} --start-at score`."
    banner = rules_only_banner(llm_warnings(store), fix)
    if banner:
        report_md = f"{title}\n\n{banner}{body.lstrip()}"
    store.write_text("REPORT.md", report_md)
    store.write_text("ASSEMBLY.md", assembly_markdown(pieces, decisions, reads, ledger))  # type: ignore[arg-type]
    store.write_text("board.html", board_html(pieces, sr, scores, reads, decisions, meta, repos=repos))  # type: ignore[arg-type]
    return ledger


def run_all(ctx: Context, store: RunStore, *, plan_path: str | Path | None = None,
            pieces_path: str | Path | None = None, strategy_set: str | None = None,
            use_llm: bool | None = None, start_at: str = "pieces",
            log: Callable[[str], None] = print) -> RunStore:
    order = STAGE_ORDER[STAGE_ORDER.index(start_at):]
    for stage in order:
        log(f"[puzzle] stage: {stage}")
        if stage == "pieces":
            ps = stage_decompose(ctx, store, plan_path, pieces_path)
            log(f"  {len(ps.pieces)} pieces")
        elif stage == "search":
            sr = stage_search(ctx, store, strategy_set)
            log(f"  {sum(len(p.candidates) for p in sr.pieces)} candidates, {sr.stats.search_calls} searches")
        elif stage == "score":
            stage_score(ctx, store)
        elif stage == "read":
            rr = stage_read(ctx, store)
            log(f"  read {len(rr.reports)} repos")
        elif stage == "decide":
            dr = stage_decide(ctx, store, use_llm)
            counts: dict[str, int] = {}
            for d in dr.decisions:
                counts[d.mode.value] = counts.get(d.mode.value, 0) + 1
            log(f"  decisions: {counts}")
        elif stage == "verify":
            vr = stage_verify(ctx, store)
            flagged = sum(len(p.flagged) for p in vr.packages)
            res = ", ".join(f"{r.ecosystem} {'ok' if r.ok else 'FAILS' if r.ok is False else 'skipped'}"
                            for r in vr.resolves) or "no resolve"
            log(f"  {res}; {len(vr.packages)} packages audited, {flagged} copyleft/source-available deps")
        elif stage == "ledger":
            continue  # written together with the report
        elif stage == "report":
            stage_report(ctx, store)
            log(f"  wrote {store.dir}/REPORT.md, ASSEMBLY.md, board.html")
    for w in llm_warnings(store):
        log(f"[puzzle] WARNING {w}")
    return store
