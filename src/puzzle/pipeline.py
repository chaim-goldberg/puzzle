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
    from .prose import plan_text

    lang = {p.id: p.language for p in pieces.pieces} if pieces else {}
    plan = plan_text(pieces) if pieces else []
    by_id = {r.repo_id: r for r in reads.reports}
    fixed = [printable(d, lang.get(d.piece_id), by_id, plan=plan) for d in decisions.decisions]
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


def _undo_merge(store: RunStore) -> None:
    """Back to the decisions as they were before pieces shared a dependency, and nothing left that is about the merge.
    decisions.json goes first: until it is written the merge still counts, and after that merge.json is ignored."""
    from .merge import undo_merges

    if result := store.merge():
        _drop(store, "verify.json", "VERIFY.md")  # about the merged plan
        store.save("decide", undo_merges(store.load("decide"), result))  # type: ignore[arg-type]
    _forget_merge(store)


def _forget_merge(store: RunStore) -> None:
    _drop(store, "merge.json")
    meta = store.meta()
    if meta.llm.pop("merge", None):  # a failed call no longer matters
        store.save_meta(meta)


def _drop(store: RunStore, *names: str) -> None:
    for name in names:
        store.file(name).unlink(missing_ok=True)


def search_warnings(store: RunStore) -> list[str]:
    """Pieces whose search is missing answers: "nothing found, build it" may only mean the search failed."""
    if not store.has("search"):
        return []
    short = {p.piece_id: p.stats.failed_searches for p in store.load("search").pieces if p.stats.failed_searches}  # type: ignore[attr-defined]
    if not short:
        return []
    return [f"{sum(short.values())} search(es) failed or were cut short, for {', '.join(sorted(short))}: repos may be "
            f"missing there, so don't read a \"build\" as proof that nothing exists. Run "
            f"`puzzle run --resume {store.shown_path()} --start-at search`."]


def run_warnings(store: RunStore) -> list[str]:
    return search_warnings(store) + llm_warnings(store.meta(), store.shown_path())


def stage_decompose(ctx: Context, store: RunStore, plan_path: str | Path | None = None,
                    pieces_path: str | Path | None = None) -> PieceSet:
    from .decompose import decompose, load_pieces, plan_file

    if pieces_path:
        pieces, stats = _tracked(ctx, lambda: load_pieces(pieces_path))
        if pieces.made_from or Path(pieces_path).suffix != ".json":  # saved pieces that don't name their plan: still unknown
            pieces.made_from.append(plan_file(pieces_path))
    else:
        plan_path = Path(plan_path or store.meta().plan_path)
        made, text = plan_file(plan_path), plan_path.read_text()
        title = store.meta().plan_title
        pieces, stats = _tracked(ctx, lambda: decompose(ctx, text, title, str(plan_path)))
        pieces.made_from = [made]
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
        sr = store.readable(SearchResult.model_validate_json(first.read_text()))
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
    # about the old decisions; rerun verify. prove.json may stay: a proof counts only for the pick it was about
    _drop(store, "verify.json", "VERIFY.md", "PROVE.md")
    store.save("decide", result, stats)
    _forget_merge(store)  # last: until the old decisions are gone it holds the picks they replaced
    use = ctx.llm_log.use(p for p, why in ctx.llm_log.about.items() if why)  # one call per piece
    scored = store.meta().llm.get("score")
    use.from_scores = scored.rules_only if scored else []
    _save_llm_use(store, "decide", use)
    return result


def _verified(ctx: Context, decisions: DecisionResult, reads: ReadResult, pieces: PieceSet | None) -> tuple[VerifyResult, CallStats]:
    """Check the decisions together and write what that finds into them; `changes` lists it."""
    from .verify import apply_verify, verify

    result, stats = _tracked(ctx, lambda: verify(ctx, decisions, reads, pieces))
    changes = apply_verify(decisions, result, ctx.cfg.get("verify", {}) or {})
    if any(c.after != "depend (review)" for c in changes):  # a pick left depend: check what remains
        result, more = _tracked(ctx, lambda: verify(ctx, decisions, reads, pieces))
        stats = stats.add(more)
    result.changes = changes
    return result, stats


def _save_verify(store: RunStore, result: VerifyResult, stats: CallStats | None = None) -> None:
    from .verify import verify_markdown

    store.save("verify", result, stats)
    store.write_text("VERIFY.md", verify_markdown(store.load("verify")))  # type: ignore[arg-type]


def stage_verify(ctx: Context, store: RunStore) -> VerifyResult:
    known = store.load("verify").changes if store.has("verify") else []  # type: ignore[attr-defined]
    _undo_merge(store)
    decisions: DecisionResult = store.load("decide")  # type: ignore[assignment]
    pieces = store.load("pieces") if store.has("pieces") else None
    reads = _reads(ctx, store)
    _correct_commands(store, decisions, reads, pieces)  # type: ignore[arg-type]
    # a rerun on decisions verify already corrected keeps the record of those changes
    marked = {d.piece_id for d in decisions.decisions if any(r.rule.startswith("verify:") for r in d.rule_trace)}
    result, stats = _verified(ctx, decisions, reads, pieces)  # type: ignore[arg-type]
    if result.changes:  # the ledger and report that follow read the corrected decisions
        store.save("decide", decisions)
    result.changes = [c for c in known if c.piece_id in marked] + result.changes
    _save_verify(store, result, stats)
    return result


def stage_merge(ctx: Context, store: RunStore) -> MergeResult:
    from .merge import merge_decisions

    known = stage_verify(ctx, store).changes  # undoes an earlier merge; only a checked plan is merged
    ctx.llm_log = LLMLog()
    pieces, scores, decisions = store.load("pieces"), store.load("score"), store.load("decide")
    reads = _reads(ctx, store)
    checks: list[VerifyResult] = []

    def check(plan: DecisionResult):
        checks.append(_verified(ctx, plan, reads, pieces)[0])  # type: ignore[arg-type]
        return checks[-1].changes

    (merged, result), stats = _tracked(ctx, lambda: merge_decisions(ctx, pieces, scores, reads, decisions, check))  # type: ignore[arg-type]
    # in this order a run can be cut off anywhere: merge.json counts from the moment decisions.json names it
    store.save("merge", result, stats)
    if ctx.llm_log.asked:
        _save_llm_use(store, "merge", ctx.llm_log.use([]))
    if checks:
        _drop(store, "verify.json", "VERIFY.md")  # about the plan before
    store.save("decide", merged)
    if checks:
        moved = {c.piece_id for c in result.changes}  # what was found about a library that is gone went with it
        checks[-1].changes = [c for c in known if c.piece_id not in moved] + checks[-1].changes
        _save_verify(store, checks[-1])  # its calls are in the merge stage's stats
    return result


def _prove_input(ctx: Context, store: RunStore) -> tuple:
    if not ctx.cfg.get_path("prove.enabled", False):
        raise ProveError("proving is switched off: prove.enabled is false in the config")
    missing = [s for s in ("pieces", "read", "decide") if not store.has(s)]
    if missing:
        raise ProveError(f"this run has no {', '.join(missing)} output yet: run it through decide first")
    return store.load("pieces"), store.load("decide"), _reads(ctx, store), store.load("verify") if store.has("verify") else None


def _save_prove(ctx: Context, store: RunStore, result: ProveResult) -> ProveSpec | None:
    """Write the jobs that still need a result, then the result. Nothing is written if the spec is refused.
    The only place that writes a spec, so the rules on what may become public are checked here."""
    from .prove import leave_out_private, make_spec, require_public

    require_public(store)
    leave_out_private(ctx, result.rows)
    started = re.match(r"\d{8}-\d{6}(?![^-])", store.run_id)  # the rest is the title, or what someone made of it
    spec = make_spec(ctx.cfg, started.group() if started else "run", result.rows)
    if spec:
        store.save("prove-jobs", spec)
    else:
        store.file("prove-jobs.json").unlink(missing_ok=True)
    store.save("prove", result)  # LLM trouble is told by the commands and in the notes: no pick rests on these calls
    return spec


def stage_prove_plan(ctx: Context, store: RunStore) -> tuple[ProveSpec | None, ProveResult]:
    from .prove import plan, require_public

    found = _prove_input(ctx, store)
    require_public(store)  # _save_prove asks again; here it saves the LLM calls
    ctx.llm_log = LLMLog()
    result, stats = _tracked(ctx, lambda: plan(ctx, *found))
    result.stats = stats  # kept here, not in run.json: planning alone must not change the report
    spec = _save_prove(ctx, store, result)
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
    ignored: dict[int, str] = {}
    if store.has("prove-jobs"):
        ignored = collect(store.load("prove-jobs"), result, folder, actions_run)  # type: ignore[arg-type]
        remember(ctx.db, result)
        store.save("prove", result)
    now = targets(ctx.cfg, *found)
    return unproven(found[1], result, now), [*(f"result-{i} doesn't count: {why}" for i, why in ignored.items()),
                                             *prove_summary(found[1], result, now)]


def stage_prove_repair(ctx: Context, store: RunStore) -> list[str]:
    """Returns the pieces whose test was rewritten and has to run again."""
    from .prove import repair, require_public

    found = _prove_input(ctx, store)
    require_public(store)
    if not store.has("prove"):
        raise ProveError("nothing was planned for this run: run `puzzle prove plan` first")
    result: ProveResult = store.load("prove")  # type: ignore[assignment]
    ctx.llm_log = LLMLog()
    changed, stats = _tracked(ctx, lambda: repair(ctx, result, *found))
    if changed:
        result.stats = result.stats.add(stats)
        _save_prove(ctx, store, result)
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
    if merged := store.merge():
        from .merge import merge_markdown

        report_md += "\n" + merge_markdown(merged)
    if store.has("verify"):
        from .verify import verify_summary

        lines = verify_summary(store.load("verify"))  # type: ignore[arg-type]
        if lines:
            report_md += "\n## Assembly check\n\n" + "\n".join(f"- {x}" for x in lines) + "\n\nDetails: VERIFY.md\n"
    report_md += f"\n## Proof\n\n{proof.section}\n"
    if proof.page:
        store.write_text("PROVE.md", proof.page)
    else:
        store.file("PROVE.md").unlink(missing_ok=True)  # an older page would contradict the report
    title, _, body = report_md.partition("\n")
    fix = f"Fix the cause, then run `puzzle run --resume {store.shown_path()} --start-at score`."
    banner = rules_only_banner(meta, store.shown_path(), fix)
    if banner:
        report_md = f"{title}\n\n{banner}{body.lstrip()}"
    if search_warnings(store):
        title, _, body = report_md.partition("\n")
        report_md = f"{title}\n\n> **Search incomplete.** {' '.join(search_warnings(store))}\n\n{body.lstrip()}"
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
            if store.has("merge") or "merge" in store.meta().llm:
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
