"""Adaptive search budget: spend more search only on pieces where the first pass found nothing good.

The research plan (area 6) asks how much search each piece deserves. Instead of guessing
up front, Puzzle searches every piece with the default budget, scores it, and then
re-searches only the pieces whose best eligible fit is still weak, with every alternate
phrasing and the wide strategy set. Then it re-scores just those pieces.

First real case (Music Mapper, Dec 15): the LLM wrote "macos updater" as the app-updater
piece's 3rd alternate, but big_standard pieces only run 1 alternate, so Sparkle was never
found and the piece came out "build". Escalation runs that alternate.
"""

from __future__ import annotations

from dataclasses import replace

from .config import Config, deep_merge
from .context import Context
from .models import PieceSet, ScoreResult, SearchResult


def best_fit(piece_scores) -> float:
    fits = [next((p.value for p in s.parts if p.name == "fit"), 0.0) for s in piece_scores.scores if s.eligible]
    return max(fits, default=0.0)


def best_llm_rating(piece_scores) -> int | None:
    """Highest LLM fit rating (0-3) among eligible candidates, None if the judge didn't run."""
    rs = [next((p.evidence.get("llm_rating") for p in s.parts if p.name == "fit"), None)
          for s in piece_scores.scores if s.eligible]
    rs = [r for r in rs if isinstance(r, (int, float))]
    return int(round(max(rs))) if rs else None  # averaged ratings (llm_fit_samples > 1) round to the nearest step


def weak_pieces(scores: ScoreResult, fit_below: float, need_direct_fit: bool = False) -> dict[str, float]:
    """Pieces whose best eligible fit is under `fit_below`, or (with `need_direct_fit`) where the
    LLM judge rated no candidate a direct fit (3/3). The second trigger exists because a
    wrong-but-related repo rated 2/3 lifts fit past a numeric threshold (Dec 15: uptick, an app
    that updates *other* apps, fit 0.64, kept Sparkle from being searched for)."""
    out = {}
    for ps in scores.pieces:
        bf = best_fit(ps)
        rating = best_llm_rating(ps)
        if bf < fit_below or (need_direct_fit and rating is not None and rating < 3):
            out[ps.piece_id] = bf
    return out


def escalate(ctx: Context, pieces: PieceSet, search: SearchResult,
             scores: ScoreResult) -> tuple[SearchResult, ScoreResult, dict[str, str]]:
    """Returns updated (search, scores) and {piece_id: what escalation changed}."""
    from .score import score
    from .search import search_piece

    ecfg = ctx.cfg.get("escalate", {}) or {}
    if not ecfg.get("enabled", True):
        return search, scores, {}
    weak = weak_pieces(scores, float(ecfg.get("fit_below", 0.6)), bool(ecfg.get("when_no_direct_fit", True)))
    weak = dict(list(weak.items())[: int(ecfg.get("max_pieces", 10))])
    if not weak:
        return search, scores, {}

    n_alt = int(ecfg.get("alternates", 6))
    keep = int(ecfg.get("keep_top", 20))
    # wider net: every alternate, more topics, keep more fused candidates, and let the LLM fit
    # judge see all of them (a lone alternate's #1 hit can fuse below the default top 10:
    # Sparkle for "macos updater" did, Dec 15)
    wide = Config(deep_merge(ctx.cfg, {
        "search": {
            "alternates_by_size": {k: n_alt for k in ("big_standard", "big_unusual", "small_focused", "commodity")},
            "max_topics": int(ecfg.get("max_topics", 3)),
            "keep_top": keep,
            # the default phrasing already failed: alternates become first-class queries
            # (no weight split) and D/E count half. Under the default weights a lone
            # alternate's #1 hit scores 0.7/3/(5+1) = 0.04, below D's rank 7 (0.08), so it
            # can never surface however many candidates are kept.
            "split_multi_query": False,
            "strategy_weights": {"D": 0.5, "E": 0.5, "E-scaled": 0.5, "alt": 1.0},
        },
        "score": {"llm_fit_top": keep},
    }))
    ectx = replace(ctx, cfg=wide)
    by_id = {p.id: p for p in pieces.pieces}
    set_name = ecfg.get("strategy_set", "wide")

    first_pass = {ps.piece_id: ps for ps in search.pieces}
    new_search = dict(first_pass)
    relax = bool(ecfg.get("relax_language", True))
    for pid, before in weak.items():
        piece = by_id[pid]
        tag = f"escalated(best fit {before:.2f})"
        if relax and piece.queries.language_strict:
            # a strict language filter can hide the best answer (Dec 15: color-thief is
            # TypeScript, the now-playing CLIs are Objective-C/Perl). Search every language;
            # scoring still uses the strict piece, so other-language repos keep the fit
            # penalty and lose 'copy' (they can be ported or studied).
            piece = piece.model_copy(update={"queries": piece.queries.model_copy(update={"language_strict": False})})
            tag += " +all languages"
        ps = search_piece(ectx, piece, set_name)
        ps.strategies = ps.strategies + [tag]
        new_search[pid] = ps
    search = search.model_copy(update={"pieces": [new_search[ps.piece_id] for ps in search.pieces]})

    sub_pieces = pieces.model_copy(update={"pieces": [by_id[pid] for pid in weak]})
    sub_search = search.model_copy(update={"pieces": [new_search[pid] for pid in weak]})
    rescored = {ps.piece_id: ps for ps in score(ectx, sub_pieces, sub_search).pieces}

    # keep the escalated result only if it improved the piece: a higher best LLM rating, or a
    # best fit at least `min_gain` higher. Re-scoring re-asks the fit judge over a bigger list,
    # which can reshuffle a good first-pass answer (Dec 15: 3e's known-good answer lost its
    # place after an escalation that found nothing better).
    min_gain = float(ecfg.get("min_gain", 0.05))
    old_scores = {ps.piece_id: ps for ps in scores.pieces}
    outcome: dict[str, str] = {}
    for pid in weak:
        before_s, after_s = old_scores[pid], rescored[pid]
        r0, r1 = best_llm_rating(before_s), best_llm_rating(after_s)
        better = (r1 or 0) > (r0 or 0) or best_fit(after_s) >= best_fit(before_s) + min_gain
        change = f"best fit {best_fit(before_s):.2f} -> {best_fit(after_s):.2f}, rating {r0} -> {r1}"
        if better:
            outcome[pid] = f"{change}: kept"
        else:
            outcome[pid] = f"{change}: nothing better, first pass kept"
            rescored.pop(pid)
            new_search[pid] = first_pass[pid].model_copy(update={
                "strategies": first_pass[pid].strategies + ["escalated: nothing better found, kept first pass"]})
    search = search.model_copy(update={"pieces": [new_search[ps.piece_id] for ps in search.pieces]})
    scores = scores.model_copy(update={"pieces": [rescored.get(ps.piece_id, ps) for ps in scores.pieces]})
    return search, scores, outcome
