"""Reciprocal rank fusion with fork replacement.

score(repo) = sum over hits of weight[strategy] / (k + rank)

Repos are keyed by numeric id (names change). A fork is replaced by its parent
(or root source): the fork's hits move to the parent, marked `via=<fork id>`,
and the fork itself stays at the end of the list with `dropped="fork of ..."`.
Pure functions: the engine supplies fork parents, so this is testable offline.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from ..models import Candidate, Repo, StrategyHit


@dataclass
class RunHits:
    strategy: str
    query: str
    repos: list[Repo]


ParentLookup = Callable[[Repo], tuple[int, str] | None]


def fuse(runs: list[RunHits], weights: dict[str, float], k: float = 10.0, *,
         drop_forks: bool = True, drop_archived: bool = False,
         parent_of: ParentLookup | None = None, keep_top: int | None = None,
         split_multi_query: bool = False, nominate_top: int = 0) -> list[Candidate]:
    """Fuse ranked runs into one candidate list: ranked first, dropped at the end.

    split_multi_query: a strategy that ran n queries (alt, topic) gets weight/n per
    query, so one strategy can't outvote the others just by running more queries.
    """
    nq: dict[str, int] = {}
    for run in runs:
        nq[run.strategy] = nq.get(run.strategy, 0) + 1
    names: dict[int, str] = {}
    hits: dict[int, list[StrategyHit]] = {}
    first_seen: dict[int, int] = {}
    dropped: dict[int, str] = {}
    order = 0

    def add(rid: int, name: str, hit: StrategyHit) -> None:
        nonlocal order
        names.setdefault(rid, name)
        lst = hits.setdefault(rid, [])
        # one hit per (strategy, query) per repo, best rank wins: otherwise a parent collects a
        # hit from each of its forks in the same results and outranks a repo that is #1 everywhere
        same = next((h for h in lst if h.strategy == hit.strategy and h.query == hit.query), None)
        if same is None:
            lst.append(hit)
        elif hit.rank < same.rank:
            lst[lst.index(same)] = hit
        if rid not in first_seen:
            first_seen[rid] = order
            order += 1

    for run in runs:
        for i, repo in enumerate(run.repos, 1):
            hit = StrategyHit(strategy=run.strategy, query=run.query, rank=i)
            add(repo.id, repo.full_name, hit)
            if drop_archived and repo.archived and repo.id not in dropped:
                dropped[repo.id] = "archived"
            if drop_forks and repo.is_fork:
                parent = parent_of(repo) if parent_of else None
                if parent and parent[0] != repo.id:
                    pid, pname = parent
                    dropped[repo.id] = f"fork of {pname}"
                    add(pid, pname, hit.model_copy(update={"via": repo.id}))
                else:
                    dropped.setdefault(repo.id, "fork (parent unknown)")

    def score(rid: int) -> float:
        return sum(weights.get(h.strategy, 1.0) / (nq.get(h.strategy, 1) if split_multi_query else 1) / (k + h.rank)
                   for h in hits[rid])

    cands = [Candidate(repo_id=rid, full_name=names[rid], hits=hits[rid], fused_score=round(score(rid), 6),
                       dropped=dropped.get(rid)) for rid in hits]
    live = [c for c in cands if not c.dropped]
    dead = [c for c in cands if c.dropped]
    live.sort(key=lambda c: (-c.fused_score, min(h.rank for h in c.hits), first_seen[c.repo_id]))
    dead.sort(key=lambda c: (-c.fused_score, first_seen[c.repo_id]))
    if keep_top is not None:
        kept = live[:keep_top]
        # every query nominates its best `nominate_top` hits: a lone alternate's #1 result is
        # kept (after the fused top N) so the scorer's fit judge can see it. Without this,
        # "audio fingerprinting" -> dejavu #1 and "macos updater" -> Sparkle #1 were cut.
        if nominate_top > 0:
            have = {c.repo_id for c in kept}
            by_id = {c.repo_id: c for c in live}
            for run in runs:
                for repo in run.repos[:nominate_top]:
                    rid = parent_of(repo)[0] if (drop_forks and repo.is_fork and parent_of and parent_of(repo)) else repo.id
                    if rid in by_id and rid not in have:
                        kept.append(by_id[rid])
                        have.add(rid)
        live = kept
    for i, c in enumerate(live, 1):
        c.rank = i
    return live + dead
