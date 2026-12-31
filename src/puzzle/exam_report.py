"""The exam's arithmetic, the published summary, and the comparison of two runs. Rows in, totals out."""

from __future__ import annotations

import json
import math
from collections import defaultdict
from collections.abc import Callable
from pathlib import Path
from typing import Any

from .exam_guard import GITHUB, KINDS, LLM, STORE, ExamError
from .models import CallStats, SizeClass, now_iso

WRONG_ANSWER = ["not-found", "gated", "outranked", "decided-away", "built", "trap"]
UNANSWERED = "unanswered"  # an outside service never answered about it, so it says nothing about Puzzle
WRONG_BUILD = ["reference-only", "forced-pick", "trap"]

# ---------------------------------------------------------------------------
# Arithmetic
# ---------------------------------------------------------------------------


def wilson(k: int, n: int, z: float = 1.959963984540054) -> tuple[float, float]:
    """Wilson score interval for k of n (95% by default)."""
    if not n:
        return 0.0, 1.0
    p, zz = k / n, z * z
    mid = (p + zz / (2 * n)) / (1 + zz / n)
    half = z * math.sqrt(p * (1 - p) / n + zz / (4 * n * n)) / (1 + zz / n)
    return max(0.0, mid - half), min(1.0, mid + half)


def sign_test(won: int, lost: int) -> float:
    """Exact two-sided sign test: how likely is a split at least this lopsided if both sides are equal?"""
    n = won + lost
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(min(won, lost) + 1)) / 2 ** n)


def rate(rows: list[dict], hit: Callable[[dict], bool]) -> dict:
    k, n = sum(map(hit, rows)), len(rows)
    low, high = wilson(k, n)
    return {"k": k, "n": n, "rate": round(k / n, 4) if n else None, "low": round(low, 4), "high": round(high, 4)}


def pool(rows: list[dict], key: str, floor: int) -> dict[str, list[dict]]:
    """Rows by row[key], groups under `floor` merged into one.

    If the merged group is still too small, the next smallest joins it: a lone hidden group could be worked
    out from the total. {} when that leaves no breakdown.
    """
    groups: dict[str, list[dict]] = defaultdict(list)
    for r in rows:
        groups[r[key]].append(r)
    merged: list[str] = []
    for k in sorted(groups, key=lambda k: (len(groups[k]), k)):
        if len(groups[k]) < floor or (merged and sum(len(groups[m]) for m in merged) < floor):
            merged.append(k)
    out = {k: v for k, v in groups.items() if k not in merged}
    if merged:
        out[" + ".join(sorted(merged))] = [r for k in merged for r in groups[k]]
    return out if len(out) > 1 else {}


def mask(counts: dict[str, int], floor: int) -> dict[str, int | str]:
    """Counts under `floor` as "<floor". If only one is hidden, the next smallest is blurred to "floor+" so
    the total can't give it away."""
    out: dict[str, int | str] = {k: v if v >= floor else f"<{floor}" for k, v in counts.items()}
    shown = sorted((v, k) for k, v in counts.items() if v >= floor)
    if len(counts) - len(shown) == 1 and shown:
        out[shown[0][1]] = f"{floor}+"
    return out


def summarize(rows: list[dict], state: dict, floor: int) -> dict:
    """Aggregates only. A rate needs a group of at least `floor` pieces, the overall one too; outcome counts under it
    are masked. Unanswered pieces are counted once, and are in no rate."""
    full, pieces = state["mode"] == "full", len(rows)
    rows = [r for r in rows if r["outcome"] != UNANSWERED]
    known = [r for r in rows if r["kind"] == "known answer"]
    build = [r for r in rows if r["kind"] == "build"]
    traps = [r for r in rows if r["trap"]]

    def ok(r: dict) -> bool:
        return bool(r["correct"])

    def counts(part: list[dict], outcomes: list[str]) -> dict:
        return mask({o: sum(r["outcome"] == o for r in part) for o in outcomes}, floor)

    def top(k: int) -> Callable[[dict], bool]:
        return lambda r: bool(r.get("first_rank") and r["first_rank"] <= k)

    graded = rows if full else known
    big_enough = len(graded) >= max(floor, 1)
    by_kind = pool(rows, "kind", floor) if full else {}
    detail = full and (len(by_kind) == 2 or not (known and build))  # else one kind is too small to talk about
    cost = CallStats(**state["cost"])
    live = cost.search_calls + cost.code_search_calls + cost.core_calls + cost.other_calls
    out: dict[str, Any] = {
        "pieces": pieces, "unanswered": pieces - len(rows), "too_few_for_a_score": not big_enough,
        # among a few pieces, how many broke says as much about each as a score would
        "errors": sum(r["outcome"] == "error" for r in rows) if big_enough else f"<{floor}",
        "correct": rate(rows, ok) if full and big_enough else None,
        "by_kind": {k: rate(v, ok) for k, v in by_kind.items()},
        "by_size": {k: rate(v, ok) for k, v in pool(graded, "size", floor).items()} if big_enough else {},
        "by_label": {k: rate(v, ok) for k, v in pool(graded, "label", floor).items()} if big_enough else {},
        "found": None, "lost": None, "build": None, "traps": None,
        "search": {f"top{k}": rate(known, top(k)) for k in (1, 5, 10)} if len(known) >= floor else None,
        "cost": {"requests": live + cost.cached_calls, "live_requests": live, "cached_requests": cost.cached_calls,
                 "search_requests": cost.search_calls + cost.code_search_calls,
                 "llm_calls": cost.llm_calls, "llm_calls_cached": state["llm_cached"],
                 "llm_input_tokens": cost.llm_input_tokens, "llm_output_tokens": cost.llm_output_tokens,
                 "seconds": round(cost.seconds, 1)},
        # every call that failed, also those a second try or a resume put right
        "llm_calls_failed": state["failed"].get(LLM, 0), "github_requests_failed": state["failed"].get(GITHUB, 0),
        "registry_requests_failed": sum(n for who, n in state["failed"].items() if who not in (LLM, GITHUB, STORE)),
        "store_errors": state["failed"].get(STORE, 0),
    }
    if full and len(traps) >= floor:
        out["traps"] = rate(traps, lambda r: r["outcome"] not in ("trap", "error"))
    elsewhere = {"trap"} if out["traps"] else set()  # that table has the count, which these would have to hide
    if detail and len(known) >= floor:
        right = [r for r in known if ok(r)]
        out["found"] = {**counts(right, ["pick", "acceptable"]), "of these, decided as reference":
                        mask({"n": sum(r["mode"] == "reference" for r in right)}, floor)["n"]}
        out["lost"] = counts(known, [o for o in WRONG_ANSWER if o not in elsewhere])
    if detail and len(build) >= floor:
        out["build"] = counts(build, [o for o in WRONG_BUILD if o not in elsewhere])
    return out


# ---------------------------------------------------------------------------
# Reports
# ---------------------------------------------------------------------------


def _names(names: dict[str, int]) -> str:
    return ", ".join(sorted(names)) or "not recorded"


def _cells(r: dict) -> str:
    return f"{r['k']} of {r['n']} | {r['rate']:.0%} | {r['low']:.0%} to {r['high']:.0%}"


def summary_markdown(res: dict, floor: int) -> str:
    s, c = res["summary"], res["summary"]["cost"]
    full = res["mode"] == "full"
    judge = f"LLM ({res['llm']['model']}, {res['llm']['fast_model']})" if res["llm"] else "rules only, no LLM"
    answered = "; ".join(f"{kind} {_names(names)}" for kind, names in sorted((res.get("models") or {}).items()))
    L = [f"# Held-out exam: {res['label']}", "",
         f"{res['finished_at'][:10]} · {'full pipeline' if full else 'search only'} · {judge} · commit "
         f"`{res['commit'][:7]}`{' with uncommitted changes' if res['dirty'] else ''} · config "
         f"`{res['config_sha256'][:12]}` · exam `{res['exam_sha256'][:12]}`", ""]
    if answered:
        L += [f"Models that answered: {answered}.", ""]
    if s["too_few_for_a_score"]:
        L += [f"**No score: fewer than {floor} pieces were graded.** So few would show how single pieces went. "
              "The results are with the private ones.", ""]
    elif full:
        r = s["correct"]
        L += [f"**Correct: {r['k']} of {r['n']} ({r['rate']:.0%}, 95% interval {r['low']:.0%} to {r['high']:.0%}).** "
              "It picked the known answer or an acceptable one, or said build where nothing fits.", ""]
    if s["errors"] and not s["too_few_for_a_score"]:
        L += [f"**Puzzle broke on {s['errors']} of {s['pieces']} pieces.** They count as not correct.", ""]
    if s["unanswered"]:
        L += [f"**{s['unanswered']} of {s['pieces']} pieces are not graded**, because GitHub, a registry or the LLM "
              "never answered about them. They are in no share below or above.", ""]
    L += [f"Calls that failed: LLM {s['llm_calls_failed']}, GitHub {s['github_requests_failed']}, package registries "
          f"{s['registry_requests_failed']}, evidence store {s['store_errors']}. Each was tried again.", ""]
    head = ["| | Pieces | Share | 95% interval |", "|---|---|---|---|"]
    measure = "correct" if full else "known answer in the top 5"
    for title, key in (("kind", "by_kind"), ("size", "by_size"), ("where the answer came from", "by_label")):
        if s[key]:
            L += [f"## By {title} ({measure})", "", *head, *(f"| {k} | {_cells(r)} |" for k, r in s[key].items()), ""]
    if s["search"]:
        L += ["## Search: where the known answer ranked, before escalation", "", *head,
              *(f"| Top {k} | {_cells(s['search'][f'top{k}'])} |" for k in (1, 5, 10)), ""]
    if s["traps"]:
        L += ["## Traps", "", *head, f"| Avoided | {_cells(s['traps'])} |", ""]
    for title, key in (("Known answer: found as", "found"), ("Known answer: lost at", "lost"),
                       ("Build pieces: missed as", "build")):
        if s[key]:
            L += [f"## {title}", "", "| | Pieces |", "|---|---|", *(f"| {k} | {v} |" for k, v in s[key].items()), ""]
    L += ["## Cost", "",
          f"{c['requests']} requests ({c['search_requests']} new searches, {c['cached_requests']} from the cache), "
          f"{c['llm_calls']} new LLM calls ({c['llm_calls_cached']} from the cache), {c['llm_input_tokens']:,} tokens in, "
          f"{c['llm_output_tokens']:,} out, {c['seconds']:.0f} seconds.", "",
          f"Groups under {floor} pieces are merged and counts under {floor} are hidden, so no single piece can be "
          "worked out. The exam is private; `SEAL.json` holds its SHA-256.", ""]
    return "\n".join(L)


def own_words(floor: int) -> str:
    """All that a report says by itself, whatever the exam: made-up results with something in every table and every
    warning on. A title that is in here could never be published, which has to come out before the run."""
    sizes, labels = [s.value for s in SizeClass], ["project-fact", "objective", "ai-pick", "person"]

    def rows(kind: str, outcomes: list[str]) -> list[dict]:
        return [{"kind": kind, "outcome": o, "correct": o in ("pick", "acceptable", "right-build"), "trap": True,
                 "size": size, "label": labels[n % 4], "mode": "reference", "first_rank": 1}
                for o in outcomes for n in range(max(4, floor)) for size in sizes]

    every = [*rows("known answer", ["pick", "acceptable", *WRONG_ANSWER, "error", UNANSWERED]), *rows("build", ["right-build", *WRONG_BUILD])]
    out = []
    for mode in ("full", "search-only"):
        for llm, pieces in ((True, every), (False, every), (False, rows("known answer", [UNANSWERED]))):  # the last has no score
            result = {"label": "", "finished_at": now_iso(), "mode": mode, "dirty": True, "commit": "unknown", "commits": [],
                      "llm": {"backend": "", "model": "", "fast_model": ""} if llm else None, "config_sha256": "",
                      "code_sha256": "", "exam_sha256": "", "graded_by": "", "started_at": "",
                      "models": {k: {} for k in KINDS.values()} if llm else {}}
            result["summary"] = summarize(
                pieces, {"mode": mode, "cost": CallStats().model_dump(), "llm_cached": 0, "failed": {}}, floor)
            out += [json.dumps(result), summary_markdown(result, floor)]
    return "\n".join(out)


# ---------------------------------------------------------------------------
# compare
# ---------------------------------------------------------------------------


def find_result(folder: Path, ref: str) -> dict:
    """A private result by file or by label (the latest one)."""
    path = Path(ref)
    if not path.is_file():
        hits = sorted(f for f in (folder / "results").glob("*.json") if f.stem[16:] == ref)
        if not hits:
            raise ExamError(f"no result labelled {ref}")
        path = hits[-1]
    try:
        res = json.loads(path.read_text())
    except (OSError, ValueError):
        raise ExamError(f"{path.name} is not a result file") from None
    if not isinstance(res, dict) or "rows" not in res:
        raise ExamError("that file has no per-piece rows: compare needs the private results, not the published ones")
    return res


def model_changes(a: dict, b: dict) -> list[str]:
    """Kinds of call that the two runs did not put to the same exact models, or that did not say. An LLM run against
    a rules-only one is no such case: that difference is the thing being compared."""
    if not (a.get("llm") and b.get("llm")):
        return []
    ma, mb = a.get("models") or {}, b.get("models") or {}
    return [f"{kind}: {_names(ma.get(kind, {}))} in {a['label']}, {_names(mb.get(kind, {}))} in {b['label']}"
            for kind in sorted({*ma, *mb}) or ["all calls"]
            if set(ma.get(kind, {})) != set(mb.get(kind, {})) or not ma.get(kind) or "unknown" in ma[kind]]


def compare_results(a: dict, b: dict, alpha: float = 0.05, max_ungraded: int = 3) -> dict:
    """B against A, paired by piece. Counts only; pairs are (in A, in B).

    A piece Puzzle broke on is not correct, as in the score. One that nobody answered about, or that a result
    lacks, says nothing about which run is better and is left out. With more than `max_ungraded` of those, what
    is left may not be a fair sample: no p and no verdict. None either when the models differ.
    """
    if a["exam_sha256"] != b["exam_sha256"]:
        raise ExamError("these results are from different exams")
    if a["mode"] != b["mode"]:
        raise ExamError("one result is search-only, the other is not: they measure different things")
    skip = {r["piece"] for x in (a, b) for r in x["rows"] if r["outcome"] == "not graded"}  # not part of the measurement
    sides = [{r["piece"]: r for r in x["rows"] if r["piece"] not in skip} for x in (a, b)]
    ra, rb = sides
    both = [(ra[k], rb[k]) for k in ra if k in rb and UNANSWERED not in (ra[k]["outcome"], rb[k]["outcome"])]
    won = sum(bool(y["correct"] and not x["correct"]) for x, y in both)
    lost = sum(bool(x["correct"] and not y["correct"]) for x, y in both)
    left_out, models = len({*ra, *rb}) - len(both), model_changes(a, b)
    p = sign_test(won, lost) if left_out <= max_ungraded and not models else None
    return {"won": won, "lost": lost, "unchanged": len(both) - won - lost, "left_out": left_out, "models": models, "p": p,
            "errors": [sum(r["outcome"] == "error" for r in side.values()) for side in sides],
            "ungraded": [sum(r["outcome"] == UNANSWERED for r in side.values()) for side in sides],
            "missing": [len({*rb} - {*ra}), len({*ra} - {*rb})],
            "verdict": "no verdict" if p is None else "noise" if p >= alpha else "better" if won > lost else "worse"}
