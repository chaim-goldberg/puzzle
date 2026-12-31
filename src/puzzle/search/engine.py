"""Run a strategy set for each piece and fuse the results."""

from __future__ import annotations

import logging

from ..context import Context
from ..models import CallStats, Piece, PieceSearch, PieceSet, Repo, SearchResult
from .fusion import RunHits, fuse
from .strategies import STRATEGIES, STRATEGY_SETS, QueryRun, strategy_weight

log = logging.getLogger(__name__)


def resolve_set(ctx: Context, strategy_set: str | None) -> tuple[str, list[str]]:
    """Name -> strategy list. Accepts a named set or an ad-hoc 'D+E-scaled+topic' list."""
    name = strategy_set or ctx.cfg.get_path("search.default_strategy_set", "puzzle")
    if name in STRATEGY_SETS:
        return name, list(STRATEGY_SETS[name])
    parts = [p.strip() for p in name.replace(",", "+").split("+") if p.strip()]
    unknown = [p for p in parts if p not in STRATEGIES]
    if not parts or unknown:
        raise ValueError(f"unknown strategy set or strategies {unknown or name!r}; "
                         f"named sets: {', '.join(STRATEGY_SETS)}; strategies: {', '.join(STRATEGIES)}")
    return name, parts


def parent_lookup(ctx: Context):
    """Fork -> (root source or parent id, name). One cached core call per fork."""

    def lookup(repo: Repo) -> tuple[int, str] | None:
        fact = ctx.db.get_fact(repo.id, "fork_source") or ctx.db.get_fact(repo.id, "fork_parent")
        if not fact:
            try:
                ctx.gh.get_repo(repo.id)
            except Exception as e:  # network trouble: keep the fork, flagged
                log.warning("fork parent lookup failed for %s: %s", repo.full_name, e)
                return None
            fact = ctx.db.get_fact(repo.id, "fork_source") or ctx.db.get_fact(repo.id, "fork_parent")
        if not fact:
            return None
        try:
            parent = ctx.gh.get_repo(int(fact["id"]))  # also puts it in the store, for scoring
        except Exception:
            parent = ctx.db.get_repo(int(fact["id"]))
        return (parent.id, parent.full_name) if parent and not parent.private else None

    return lookup


def run_strategies(ctx: Context, piece: Piece, strategies: list[str]) -> tuple[list[RunHits], list[str]]:
    """-> (what was found, the strategies that did not finish). Only one that finished has answered, whatever stopped it."""
    runs: list[RunHits] = []
    unfinished = list(strategies)
    for s in strategies:
        fn = STRATEGIES[s]
        try:
            out: list[QueryRun] = fn(ctx, piece)
        except Exception as e:
            log.warning("strategy %s failed for piece %s: %s", s, piece.id, e)
            continue
        runs.extend(RunHits(s, r.query, r.repos) for r in out)
        unfinished.remove(s)
    return runs, unfinished


def search_piece_full(ctx: Context, piece: Piece, strategy_set: str | None,
                      keep_top: int | None = None) -> PieceSearch:
    name, strategies = resolve_set(ctx, strategy_set)
    scfg = ctx.cfg.get("search", {})
    with ctx.fetcher.track() as stats:
        runs, unfinished = run_strategies(ctx, piece, strategies)
        weights = {s: strategy_weight(ctx, s) for s in strategies}
        cands = fuse(runs, weights, float(scfg.get("rrf_k", 10)),
                     drop_forks=bool(scfg.get("drop_forks", True)),
                     drop_archived=bool(scfg.get("drop_archived", False)),
                     parent_of=parent_lookup(ctx),
                     split_multi_query=bool(scfg.get("split_multi_query", False)),
                     nominate_top=int(scfg.get("nominate_top", 0)),
                     keep_top=keep_top if keep_top is not None else int(scfg.get("keep_top", 10)))
    stats.failed_searches = max(stats.failed_searches, len(unfinished))
    return PieceSearch(piece_id=piece.id, strategies=strategies, candidates=cands, stats=stats, unfinished=unfinished)


def search_piece(ctx: Context, piece: Piece, strategy_set: str) -> PieceSearch:
    return search_piece_full(ctx, piece, strategy_set)


def search(ctx: Context, pieces: PieceSet, strategy_set: str | None = None,
           only: list[str] | None = None) -> SearchResult:
    name, _ = resolve_set(ctx, strategy_set)
    out: list[PieceSearch] = []
    total = CallStats()
    for p in pieces.pieces:
        if only and p.id not in only:
            continue
        ps = search_piece_full(ctx, p, name)
        out.append(ps)
        total = total.add(ps.stats)
    return SearchResult(pieces=out, strategy_set=name, stats=total)
