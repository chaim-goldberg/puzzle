"""Orchestration: run stages in order, saving each stage's output to the run folder.

Every function here takes a RunStore and only reads what earlier stages saved,
so `run_stage(store, "decide")` works on a run made yesterday.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from pathlib import Path

from .config import Config
from .context import Context
from .llm import LLMLog, clean_error, llm_warnings, rules_only_banner
from .models import (
    CallStats,
    DecisionResult,
    Ledger,
    LLMUse,
    MergeResult,
    PieceSet,
    ProveResult,
    ProveSpec,
    ReadResult,
    ScoreResult,
    SearchResult,
    VerifyResult,
    now_iso,
)
from .prove import ProveError, Shown
from .runstore import STAGE_ORDER, RunStore, slugify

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


def _save_llm_use(store: RunStore, stage: str, use: LLMUse) -> None:
    meta = store.meta()
    meta.llm[stage] = use
    store.save_meta(meta)


def _recall_llm_use(store: RunStore) -> None:
    """Runs saved before LLM use was recorded still hold each failure's text. Read it back once, before a
    stage overwrites it."""
    from .escalate import best_llm_rating

    meta = store.meta()
    found: dict[str, dict[str, str]] = {"score": {}, "decide": {}}
    if "score" not in meta.llm and store.has("score"):
        for ps in store.load("score").pieces:  # type: ignore[attr-defined]
            said = [str(p.evidence.get("llm", "")) for s in ps.scores for p in s.parts if p.name == "fit"]
            why = next((x for x in said if x.startswith("LLM fit failed")), None)
            if why and best_llm_rating(ps) is None:
                found["score"][ps.piece_id] = why
    if "decide" not in meta.llm and store.has("decide"):
        for d in store.load("decide").decisions:  # type: ignore[attr-defined]
            why = next((r.effect for r in d.rule_trace if r.rule == "llm" and r.effect.startswith("LLM call failed")), None)
            if why:
                found["decide"][d.piece_id] = why
    uses = {stage: LLMUse(reason=clean_error(next(iter(whys.values()))), rules_only=sorted(whys))
            for stage, whys in found.items() if whys}
    if found["score"] and store.has("decide"):
        uses.setdefault("decide", LLMUse()).from_scores = sorted(found["score"])
    if uses:
        meta.llm |= uses
        store.save_meta(meta)


def run_warnings(store: RunStore) -> list[str]:
    return llm_warnings(store.meta(), store.shown_path())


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


def stage_score(ctx: Context, store: RunStore) -> ScoreResult:
    from .escalate import best_llm_rating, escalate
    from .score import score

    _recall_llm_use(store)
    ctx.llm_log = LLMLog()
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
    rated = {p.piece_id for p in result.pieces if best_llm_rating(p) is not None}
    _save_llm_use(store, "score", ctx.llm_log.use(p for p in ctx.llm_log.about if p not in rated))
    return result


def stage_read(ctx: Context, store: RunStore, top_n: int | None = None,
               deep_top_n: int | None = None) -> ReadResult:
    from .read import read

    pieces = store.load("pieces")
    scores = store.load("score")
    result, stats = _tracked(ctx, lambda: read(ctx, pieces, scores, top_n, deep_top_n))  # type: ignore[arg-type]
    store.save("read", result, stats)
    return result


def stage_decide(ctx: Context, store: RunStore, use_llm: bool | None = None) -> DecisionResult:
    from .decide import decide

    _recall_llm_use(store)
    ctx.llm_log = LLMLog()
    pieces = store.load("pieces")
    scores = store.load("score")
    reads = _reads(ctx, store)
    result, stats = _tracked(ctx, lambda: decide(ctx, pieces, scores, reads, use_llm))  # type: ignore[arg-type]
    store.save("decide", result, stats)
    use = ctx.llm_log.use(p for p, why in ctx.llm_log.about.items() if why)  # one call per piece
    scored = store.meta().llm.get("score")
    use.from_scores = scored.rules_only if scored else []
    _save_llm_use(store, "decide", use)
    # about the old decisions; rerun verify. prove.json may stay: a proof counts only for the pick it was about
    for stale in ("verify.json", "VERIFY.md", "merge.json", "PROVE.md"):
        store.file(stale).unlink(missing_ok=True)
    return result


def stage_verify(ctx: Context, store: RunStore) -> VerifyResult:
    from .verify import apply_verify, verify, verify_markdown

    if store.has("merge"):  # start from the decisions as they were before pieces shared a dependency
        from .merge import undo_merges

        store.save("decide", undo_merges(store.load("decide"), store.load("merge")))  # type: ignore[arg-type]
        store.file("merge.json").unlink()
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


def stage_merge(ctx: Context, store: RunStore) -> MergeResult:
    from .merge import merge_decisions
    from .verify import verify, verify_markdown

    if store.has("merge"):
        stage_verify(ctx, store)  # undoes it
    ctx.llm_log = LLMLog()
    pieces, scores, decisions = store.load("pieces"), store.load("score"), store.load("decide")
    reads = _reads(ctx, store)
    (merged, result), stats = _tracked(ctx, lambda: merge_decisions(ctx, pieces, scores, reads, decisions))  # type: ignore[arg-type]
    store.save("merge", result, stats)  # first: with the originals saved, a run cut off here can be undone
    if ctx.llm_log.asked:
        _save_llm_use(store, "merge", ctx.llm_log.use([]))
    if result.changes:
        store.save("decide", merged)
        if store.has("verify"):  # the same packages minus the dropped ones: check what is left
            earlier = store.load("verify").changes  # type: ignore[attr-defined]
            checked, more = _tracked(ctx, lambda: verify(ctx, merged, reads, pieces))  # type: ignore[arg-type]
            checked.changes = earlier
            store.save("verify", checked, more)
            store.write_text("VERIFY.md", verify_markdown(checked))
    return result


def _prove_input(ctx: Context, store: RunStore) -> tuple:
    if not ctx.cfg.get_path("prove.enabled", False):
        raise ProveError("proving is switched off: prove.enabled is false in the config")
    missing = [s for s in ("pieces", "read", "decide") if not store.has(s)]
    if missing:
        raise ProveError(f"this run has no {', '.join(missing)} output yet: run it through decide first")
    return store.load("pieces"), store.load("decide"), _reads(ctx, store), store.load("verify") if store.has("verify") else None


def _save_prove(ctx: Context, store: RunStore, result: ProveResult, llm_stage: str) -> ProveSpec | None:
    """Write the jobs that still need a result, then the result. Nothing is written if the spec is refused."""
    from .prove import make_spec

    run_id = store.run_id if re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,99}", store.run_id) else slugify(store.run_id)
    spec = make_spec(ctx.cfg, run_id, result.rows)
    if spec:
        store.save("prove-jobs", spec)
    else:
        store.file("prove-jobs.json").unlink(missing_ok=True)
    store.save("prove", result)
    if ctx.llm_log.asked:
        _save_llm_use(store, llm_stage, ctx.llm_log.use([]))  # nothing was left to rules: no test is no proof
    return spec


def stage_prove_plan(ctx: Context, store: RunStore) -> tuple[ProveSpec | None, ProveResult]:
    from .exam import git_ignores
    from .prove import plan

    found = _prove_input(ctx, store)
    if git_ignores(store.file("prove-jobs.json")):
        raise ProveError("git ignores this run's folder, so it is private, and the spec of a test run becomes public")
    ctx.llm_log = LLMLog()
    result, stats = _tracked(ctx, lambda: plan(ctx, *found))
    result.stats = stats  # kept here, not in run.json: planning alone must not change the report
    spec = _save_prove(ctx, store, result, "prove")
    if spec is None:  # everything is known already
        result.collected_at = now_iso()
        store.save("prove", result)
    return spec, result


def stage_prove_collect(ctx: Context, store: RunStore, folder: Path, actions_run: str | None) -> tuple[list[str], list[str]]:
    """Returns the pieces that still have no result, and the summary."""
    from .prove import collect, prove_summary, remember, targets, unproven

    found = _prove_input(ctx, store)
    if not store.has("prove"):
        raise ProveError("nothing was planned for this run: run `puzzle prove plan` first")
    result: ProveResult = store.load("prove")  # type: ignore[assignment]
    if store.has("prove-jobs"):
        collect(store.load("prove-jobs"), result, folder, actions_run)  # type: ignore[arg-type]
        remember(ctx.db, result)
        store.save("prove", result)
    now = targets(ctx.cfg, *found)
    return unproven(found[1], result, now), prove_summary(found[1], result, now)


def stage_prove_repair(ctx: Context, store: RunStore) -> list[str]:
    """Returns the pieces whose test was rewritten and has to run again."""
    from .prove import repair

    found = _prove_input(ctx, store)
    if not store.has("prove"):
        raise ProveError("nothing was planned for this run: run `puzzle prove plan` first")
    result: ProveResult = store.load("prove")  # type: ignore[assignment]
    ctx.llm_log = LLMLog()
    changed, stats = _tracked(ctx, lambda: repair(ctx, result, *found))
    if changed:
        result.stats = result.stats.add(stats)
        _save_prove(ctx, store, result, "prove-repair")
    return changed


def shown_decisions(cfg: Config, store: RunStore, pieces: PieceSet, decisions: DecisionResult, reads: ReadResult) -> Shown:
    """The decisions with failed proofs held against them, as the report and `puzzle explain` show them."""
    from .prove import show

    return show(cfg, store.load("prove") if store.has("prove") else None, pieces, decisions, reads,  # type: ignore[arg-type]
                store.load("verify") if store.has("verify") else None)  # type: ignore[arg-type]


def stage_report(ctx: Context, store: RunStore) -> Ledger:
    from .board import board_html
    from .ledger import build_ledger, notices_markdown
    from .report import assembly_markdown, report_markdown

    _recall_llm_use(store)
    pieces = store.load("pieces")
    sr = store.load("search")
    scores = store.load("score")
    reads = _reads(ctx, store)
    decisions = store.load("decide")
    proof = shown_decisions(ctx.cfg, store, pieces, decisions, reads)  # type: ignore[arg-type]
    decisions = proof.decisions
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
    if store.has("merge"):
        from .merge import merge_markdown

        report_md += "\n" + merge_markdown(store.load("merge"))  # type: ignore[arg-type]
    if store.has("verify"):
        from .verify import verify_summary

        lines = verify_summary(store.load("verify"))  # type: ignore[arg-type]
        if lines:
            report_md += "\n## Assembly check\n\n" + "\n".join(f"- {x}" for x in lines) + "\n\nDetails: VERIFY.md\n"
    report_md += f"\n## Proof\n\n{proof.section}\n"
    if proof.page:
        store.write_text("PROVE.md", proof.page)
    title, _, body = report_md.partition("\n")
    fix = f"Fix the cause, then run `puzzle run --resume {store.shown_path()} --start-at score`."
    banner = rules_only_banner(meta, store.shown_path(), fix)
    if banner:
        report_md = f"{title}\n\n{banner}{body.lstrip()}"
    store.write_text("REPORT.md", report_md)
    store.write_text("ASSEMBLY.md", assembly_markdown(pieces, decisions, reads, ledger))  # type: ignore[arg-type]
    store.write_text("board.html", board_html(pieces, sr, scores, reads, decisions, meta, repos=repos,  # type: ignore[arg-type]
                                               warnings=run_warnings(store)))
    return ledger


def run_all(ctx: Context, store: RunStore, *, plan_path: str | Path | None = None,
            pieces_path: str | Path | None = None, strategy_set: str | None = None,
            use_llm: bool | None = None, start_at: str = "pieces",
            log: Callable[[str], None] = print) -> RunStore:
    order = STAGE_ORDER[STAGE_ORDER.index(start_at):]
    for stage in order:
        if stage == "merge" and not ctx.cfg.get_path("merge.enabled", False):
            if store.has("merge"):
                stage_verify(ctx, store)  # switched off since: put the original picks back
            continue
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
        elif stage == "merge":
            mr = stage_merge(ctx, store)
            log(f"  {mr.dependencies_before} dependencies -> {mr.dependencies_after}")
        elif stage == "ledger":
            continue  # written together with the report
        elif stage == "report":
            stage_report(ctx, store)
            log(f"  wrote {store.dir}/REPORT.md, ASSEMBLY.md, board.html")
    for w in run_warnings(store):
        log(f"[puzzle] WARNING {w}")
    return store
