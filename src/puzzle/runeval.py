"""Pipeline eval: did a run's final *decision* pick the known-good repo, and if not, where was it lost?

The search eval (evaluate.py) asks "did search surface the right repo?". This asks the
question that matters for the user: what did Puzzle finally recommend, and when it differs
from docs/test-set.md, which stage is responsible:

  not-found     search never surfaced a known-good repo
  gated         found, but a hard gate removed it (archived, fork, not-software...)
  outranked     found and eligible, but another candidate scored higher
  decided-away  ranked first by score, but decide chose otherwise (license rule, build...)
  pick          the decision picked a known-good repo
  acceptable    the decision picked one of search-run-1's acceptable alternatives

Run pieces are matched to test-set pieces by id (hand-written YAML uses the test-set ids),
else by title word overlap (LLM decompose invents its own ids).
"""

from __future__ import annotations

import re
from pathlib import Path

from .context import Context
from .evaluate import load_fixture
from .models import Decision, Mode, PieceScores, PieceSearch
from .runstore import RunStore

_STOP = {"a", "an", "the", "and", "or", "of", "to", "for", "from", "in", "on", "with", "into",
         "one", "its", "it", "app", "s"}


def _words(text: str) -> set[str]:
    return {w.rstrip("s") for w in re.findall(r"[a-z0-9]+", text.lower()) if w not in _STOP and len(w) > 1}


def _jaccard(a: set[str], b: set[str]) -> float:
    return len(a & b) / len(a | b) if a and b else 0.0


def _run_words(p) -> set[str]:
    q = p.queries
    return _words(" ".join([p.title, p.description or "", q.short, *q.alternates, q.long or ""]))


def _fx_words(f: dict) -> set[str]:
    q = f.get("queries") or {}
    return _words(" ".join([f["title"], q.get("short", ""), q.get("long", ""), *q.get("alternates", [])]))


def match_pieces(run_pieces: list, fx_pieces: list[dict], min_overlap: float = 0.12) -> dict[str, dict]:
    """run piece id -> fixture piece. Exact ids first, then greedy best title overlap."""
    out: dict[str, dict] = {}
    by_id = {str(f["id"]): f for f in fx_pieces}
    used: set[str] = set()
    for p in run_pieces:
        if p.id in by_id:
            out[p.id] = by_id[p.id]
            used.add(p.id)
    pairs = []
    for p in run_pieces:
        if p.id in out:
            continue
        pw = _run_words(p)
        for f in fx_pieces:
            if str(f["id"]) in used:
                continue
            pairs.append((_jaccard(pw, _fx_words(f)), p.id, f))
    for score, pid, f in sorted(pairs, key=lambda x: -x[0]):
        if score < min_overlap or pid in out or str(f["id"]) in used:
            continue
        out[pid] = f
        used.add(str(f["id"]))
    return out


def grade_piece(ps: PieceSearch | None, sc: PieceScores | None, d: Decision | None,
                good: set[int], ok: set[int]) -> dict:
    """Outcome of one piece against its known-good and acceptable repo ids (see the module docstring).

    Shared by the test-set check and the held-out exam, so both mean the same thing by each word.
    """
    live = [c for c in (ps.candidates if ps else []) if not c.dropped]
    search_rank = next((c.rank or i + 1 for i, c in enumerate(live) if c.repo_id in good), None)
    dropped_good = next((c for c in (ps.candidates if ps else []) if c.dropped and c.repo_id in good), None)
    scored = sc.scores if sc else []
    cs = next((s for s in scored if s.repo_id in good), None)
    eligible = [s for s in scored if s.eligible]
    score_rank = next((i + 1 for i, s in enumerate(eligible) if s.repo_id in good), None)

    if d and d.pick_repo_id in good:
        outcome = "pick"
    elif d and d.pick_repo_id in ok:
        outcome = "acceptable"
    elif search_rank is None and dropped_good is not None:
        outcome = "gated"
    elif search_rank is None:
        outcome = "not-found"
    elif cs is not None and not cs.eligible:
        outcome = "gated"
    elif score_rank and score_rank > 1:
        outcome = "outranked"
    else:
        outcome = "decided-away"
    why = ""
    if outcome == "gated" and dropped_good is not None and search_rank is None:
        why = f"dropped in search: {dropped_good.dropped}"
    elif outcome == "gated" and cs:
        why = ", ".join(g.name for g in cs.gates if g.hard and not g.passed)
    elif outcome == "outranked" and cs and eligible:
        top = eligible[0]
        why = f"{top.full_name} {top.total:.2f} vs {cs.total:.2f} (" + ", ".join(
            f"{x.name} {x.value:.2f}" for x in cs.parts if x.name in ("fit", "health", "popularity")) + ")"
    elif outcome == "decided-away" and d:
        why = d.rule_trace[-1].effect if d.rule_trace else d.decided_by
    return {"outcome": outcome, "search_rank": search_rank, "score_rank": score_rank, "why": why}


def check_run(ctx: Context, run_dir: str | Path, fixture: str | Path) -> tuple[str, list[dict]]:
    store = RunStore(run_dir)
    fx = load_fixture(fixture)
    pieces = store.load("pieces")
    search = store.load("search")
    scores = store.load("score")
    decisions = store.load("decide")
    plan_ids = None
    mapping = match_pieces(pieces.pieces, fx["pieces"])  # type: ignore[attr-defined]
    if mapping:
        plan_ids = {f["plan"] for f in mapping.values()}

    s_by = {p.piece_id: p for p in search.pieces}  # type: ignore[attr-defined]
    sc_by = {p.piece_id: p for p in scores.pieces}  # type: ignore[attr-defined]
    d_by = {d.piece_id: d for d in decisions.decisions}  # type: ignore[attr-defined]

    moved = {c.piece_id: c for c in store.load("merge").changes} if store.has("merge") else {}  # type: ignore[attr-defined]
    covers = Path(fixture).with_name("coverage.yaml")  # which repo does another piece's whole job
    covers_by = (load_fixture(covers).get("plans") or {}) if moved and covers.exists() else {}

    rows: list[dict] = []
    for p in pieces.pieces:  # type: ignore[attr-defined]
        f = mapping.get(p.id)
        if not f:
            rows.append({"piece": p.id, "title": p.title, "testset": None, "outcome": "unmatched"})
            continue
        good = {i for i in (ctx.gh.resolve_id(n) for n in f.get("answers", [])) if i}
        ok = {i for i in (ctx.gh.resolve_id(n) for n in f.get("acceptable", []) or []) if i}
        d = d_by.get(p.id)
        g = grade_piece(s_by.get(p.id), sc_by.get(p.id), d, good, ok)
        if p.id in moved and g["outcome"] != "pick":
            c = moved[p.id]
            key = {k.lower(): v for k, v in (covers_by.get(str(f["plan"])) or {}).items()}
            says = ((key.get(c.after.lower()) or {}).get(str(f["id"])) or {}).get("covers", "nothing")
            g["outcome"] = "covered" if says == "yes" else "moved"
            g["why"] = f"shares {c.after}, was {c.before}; the coverage key says {says}"
        rows.append({
            "piece": p.id, "title": p.title, "testset": f["id"], "answers": ", ".join(f.get("answers", [])),
            "picked_by": f.get("picked_by"), "mode": d.mode.value if d else None, "pick": d.pick if d else None,
            **g,
        })

    md = _markdown(store, rows, plan_ids, len({d.pick_repo_id for d in d_by.values() if d.mode == Mode.DEPEND}))
    return md, rows


def _markdown(store: RunStore, rows: list[dict], plan_ids: set | None, dependencies: int) -> str:
    matched = [r for r in rows if r.get("testset")]
    counts: dict[str, int] = {}
    for r in matched:
        counts[r["outcome"]] = counts.get(r["outcome"], 0) + 1
    order = ["pick", "acceptable", "decided-away", "outranked", "gated", "not-found"]
    order += [k for k in ("covered", "moved") if k in counts]
    lines = [
        f"# Test-set check: `{store.run_id}`",
        "",
        f"Run pieces matched to docs/test-set.md: {len(matched)} of {len(rows)}"
        + (f" (plans {', '.join(sorted(plan_ids))})" if plan_ids else "") + ".",
        "",
        "**" + " · ".join(f"{counts.get(k, 0)} {k}" for k in order) + "**",
        "",
        "Outcomes: *pick* = decision chose a known-good repo; *acceptable* = chose one of "
        "search-run-1's reasonable alternatives; otherwise the stage that lost it: *decided-away* "
        "(score ranked it first, decide chose otherwise), *outranked* (scored below another "
        "candidate), *gated* (a hard gate removed it), *not-found* (search never surfaced it). "
        "26 of 30 test-set answers are Claude's picks, not ground truth: a miss can mean the key is narrow."
        + (" After a merge: *covered* = shares another piece's repo, and coverage.yaml says that repo does this job; "
           "*moved* = shares one and the key doesn't say so." if "covered" in counts or "moved" in counts else ""),
        "",
        f"Distinct dependencies: {dependencies}.",
        "",
        "| Run piece | Test piece | Known-good | Decision | Outcome | Search rank | Score rank | Why |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for r in rows:
        if not r.get("testset"):
            lines.append(f"| `{r['piece']}` | – | – | – | unmatched | | | |")
            continue
        star = " ★" if r.get("picked_by") == "chaim" else ""
        dec = f"{r['mode']} `{r['pick']}`" if r.get("pick") else (r.get("mode") or "–")
        lines.append(f"| `{r['piece']}` | {r['testset']}{star} | {r['answers']} | {dec} | **{r['outcome']}** | "
                     f"{r['search_rank'] or '–'} | {r['score_rank'] or '–'} | {r['why'].replace('|', '/')} |")
    lines.append("")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Expectation checks: objective outcomes (traps to avoid, pieces to build)
# ---------------------------------------------------------------------------


def check_expectations(ctx: Context, run_dir: str | Path, expect_path: str | Path) -> tuple[str, list[dict]]:
    """Grade a run's decisions against an expect file (see examples/pieces/traps.expect.yaml).

    A piece passes when its pick is none of `avoid` (a `reference` decision is not a pick:
    studying a deprecated repo is fine) and, if `mode` is given, the decision has that mode.
    Repo names are resolved to ids, so renames and case differences don't matter.
    """
    import yaml

    store = RunStore(run_dir)
    expect = yaml.safe_load(Path(expect_path).read_text()) or {}
    decisions = {d.piece_id: d for d in store.load("decide").decisions}  # type: ignore[attr-defined]
    rows: list[dict] = []
    for pid, e in expect.items():
        d = decisions.get(str(pid))
        if d is None:
            rows.append({"piece": pid, "outcome": "missing", "decision": "-", "why": e.get("why", "")})
            continue
        mode = d.mode.value if hasattr(d.mode, "value") else str(d.mode)
        avoid_ids = {i for i in (ctx.gh.resolve_id(n) for n in e.get("avoid", []) or []) if i}
        avoid_names = {n.lower() for n in e.get("avoid", []) or []}
        picked_trap = mode != "reference" and d.pick and (
            d.pick.lower() in avoid_names or (d.pick_repo_id and d.pick_repo_id in avoid_ids))
        wrong_mode = bool(e.get("mode")) and mode != e["mode"]
        outcome = "fail: picked a trap" if picked_trap else ("fail: wrong mode" if wrong_mode else "pass")
        rows.append({"piece": pid, "outcome": outcome, "decision": f"{mode} {d.pick or ''}".strip(),
                     "expected": (f"mode {e['mode']}; " if e.get("mode") else "") + "avoid " +
                                 ", ".join(e.get("avoid", []) or ["-"]),
                     "why": e.get("why", "")})
    n_pass = sum(r["outcome"] == "pass" for r in rows)
    lines = [f"# Expectation check: `{store.run_id}`", "",
             f"Expect file: `{Path(expect_path).name}`. **{n_pass} of {len(rows)} pass.**", "",
             "| Piece | Decision | Expected | Outcome | Why |", "|---|---|---|---|---|"]
    for r in rows:
        lines.append(f"| `{r['piece']}` | {r['decision']} | {r.get('expected', '')} | **{r['outcome']}** | {r['why']} |")
    return "\n".join(lines) + "\n", rows
