"""Choose one repo per piece when every distinct repo has a cost: exact, small and with no other imports.

Maximizes the total value of the choices minus the cost of each distinct repo used (the facility location
problem). A repo that fits one piece only is settled at once; branch and bound decides which of the shared
repos to use.

Meant for plans: 30 pieces and 10 shared repos take hundredths of a second. The worst case is exponential, so a
caller sets `max_steps`. Steps are counted, not seconds: the same plan ends the same way on every computer.
"""

from __future__ import annotations

import math
from collections.abc import Mapping

_EPS = 1e-9


class TooManyChoices(ValueError):
    """The best combination was not found within `max_steps`."""


def solve_cover(value: Mapping[str, Mapping[str, float]], cost: Mapping[str, float],
                max_steps: int | None = None) -> dict[str, str]:
    """`value[piece][repo]` is how well a repo does a piece. Returns piece -> repo.

    Every piece with an option gets one, even at a loss. On equal totals the better fit wins (saving a
    dependency has to be worth it), then the repo that comes first in `cost`.
    """
    order = {r: i for i, r in enumerate(cost)}
    if any(not math.isfinite(c) or c < 0 for c in cost.values()):
        raise ValueError("costs must be finite and not negative")
    options = {p: sorted(value[p].items(), key=lambda o: order[o[0]]) for p in sorted(value) if value[p]}
    if any(not math.isfinite(v) for o in options.values() for _, v in o):
        raise ValueError("values must be finite")
    pieces = list(options)
    fits: dict[str, list[tuple[int, float]]] = {}  # repo -> [(piece index, value)]
    for i, p in enumerate(pieces):
        for r, v in options[p]:
            fits.setdefault(r, []).append((i, v))
    shared = [r for r in cost if len(fits.get(r, ())) > 1]

    # what each piece gets without any shared repo; a piece with nothing yet counts as a loss no choice can beat
    uncovered = -1.0 - 2 * (sum(abs(v) for o in options.values() for _, v in o) + sum(cost.values()))
    alone: list[tuple[float, float, str | None]] = []
    for p in pieces:
        best: tuple[float, float, str | None] = (uncovered, uncovered, None)
        for r, v in options[p]:
            if len(fits[r]) == 1 and (v - cost[r], v) > best[:2]:
                best = (v - cost[r], v, r)
        alone.append(best)

    best_score, best_used, steps = (-math.inf, -math.inf), frozenset(), 0

    def search(k: int, net: list[float], fit: list[float], spent: float, used: frozenset[str]) -> None:
        nonlocal best_score, best_used, steps
        steps += len(net) + sum(len(fits[r]) for r in shared[k:])  # what the rest of this call looks at
        if max_steps is not None and steps > max_steps:
            raise TooManyChoices(f"no answer within {max_steps} steps")
        now = sum(net) - spent
        score = (now, sum(fit))
        if score[0] > best_score[0] + _EPS or (score[0] > best_score[0] - _EPS and score[1] > best_score[1] + _EPS):
            best_score, best_used = score, used
        # a limit on what the remaining repos can add: split each repo's cost evenly over the pieces it would
        # improve, then let every piece take its best offer. No real choice can beat that.
        gains, offer = [], [0.0] * len(net)
        for r in shared[k:]:
            better = [(i, v - net[i]) for i, v in fits[r] if v > net[i]]
            gains.append(sum(g for _, g in better) - cost[r])
            for i, g in better:
                offer[i] = max(offer[i], g - cost[r] / len(better))
        if now + sum(offer) < best_score[0] - _EPS:
            return
        for j, r in enumerate(shared[k:]):
            if gains[j] < -_EPS:
                continue  # never worth its cost from here on
            net2, fit2 = list(net), list(fit)
            for i, v in fits[r]:
                if (v, v) > (net2[i], fit2[i]):
                    net2[i], fit2[i] = v, v
            search(k + j + 1, net2, fit2, spent + cost[r], used | {r})

    search(0, [a[0] for a in alone], [a[1] for a in alone], 0.0, frozenset())

    out = {}
    for i, p in enumerate(pieces):
        net, fit, pick = alone[i]
        for r, v in options[p]:
            if r in best_used and (v, v) > (net + _EPS, fit):
                net, fit, pick = v, v, r
        assert pick is not None
        out[p] = pick
    return out
