"""Stage 8: eval harness.

Runs named search strategy sets over the test set (tests/fixtures/testset.yaml)
and reports, per set and per size class:

  top-1 / top-5 / top-10   rank of the first known-good repo in the FUSED list
                           (the single list the pipeline actually uses: the honest one)
  union top-5              search-run-1's metric: a known-good repo is in the top 5 of
                           ANY single strategy query's own results (for comparability)
  acceptable top-5         an acceptable alternative is in the fused top 5
  calls                    requests a cold run would make (search / core / other), plus
                           how many were actually served from the cache this time
  tokens                   trimmed bytes / 4 (what an agent would read); raw bytes too
  seconds                  wall time (small when cached)

Answers are matched by numeric repo id only (resolved via the API, following renames).
Each run is saved to <paths.evals>/<YYYYmmdd-HHMMSS>-<label>/ with results.json,
per_piece.csv and SUMMARY.md, so later changes can be compared (`compare_evals`).
"""

from __future__ import annotations

import csv
import json
import time
from datetime import datetime
from pathlib import Path
from typing import Any

import yaml

from .config import rel_path
from .context import Context
from .models import Piece, PieceSearch, QuerySet, SizeClass, now_iso

SIZE_ORDER = [s.value for s in SizeClass]
DEFAULT_BASELINE = {"A": 12, "B": 10, "C": 12, "D": 20, "E": 14, "DE": 21}


# ---------------------------------------------------------------------------
# Fixture
# ---------------------------------------------------------------------------


def load_fixture(path: str | Path) -> dict:
    with open(path) as f:
        return yaml.safe_load(f)


def fixture_pieces(fx: dict, plans: list[str] | None = None) -> list[tuple[Piece, dict]]:
    """(Piece, raw fixture entry) for each test piece, optionally only some plans."""
    plan_meta = {str(k): v for k, v in (fx.get("plans") or {}).items()}
    out = []
    for e in fx["pieces"]:
        plan = str(e.get("plan", ""))
        if plans and plan not in [str(p) for p in plans]:
            continue
        q = e.get("queries") or {}
        lang = e.get("language", (plan_meta.get(plan) or {}).get("language"))
        strict = e.get("language_strict")
        if strict is None:
            strict = "language:" in (q.get("short") or "")
        piece = Piece(
            id=str(e["id"]), title=e["title"], size=SizeClass(e["size"]), language=lang,
            queries=QuerySet(short=q["short"], long=q.get("long"), alternates=q.get("alternates") or [],
                             topics=q.get("topics") or [], language=lang, language_strict=bool(strict)),
            notes=f"plan {plan}: {(plan_meta.get(plan) or {}).get('title', '')}",
        )
        out.append((piece, e))
    return out


# ---------------------------------------------------------------------------
# Blind queries (LLM writes queries from the title alone)
# ---------------------------------------------------------------------------

BLIND_SCHEMA = {
    "type": "object",
    "properties": {
        "short": {"type": "string", "description": "1-3 plain words"},
        "long": {"type": "string", "description": "4-6 precise words"},
        "alternates": {"type": "array", "items": {"type": "string"}, "maxItems": 4},
        "topics": {"type": "array", "items": {"type": "string"}, "maxItems": 3},
        "language_strict": {"type": "boolean"},
    },
    "required": ["short", "long", "alternates", "topics", "language_strict"],
}

BLIND_PROMPT = """Write GitHub repository-search queries for one piece of a software project.

Project: {plan}
Project language: {lang}
Piece: {title}

GitHub repo search requires EVERY word to appear in a repo's name, description or topics,
so plain, generic words win and precise sentences find nothing.
- short: 1 to 3 plain words naming what the piece is (e.g. "progress bar", "vector database").
- long: 4 to 6 words describing it more precisely.
- alternates: 3 other short phrasings or synonyms (1 to 3 words each).
- topics: 2 GitHub topic slugs a repo doing this would likely carry (lowercase-hyphenated).
- language_strict: true if the repo must be written in the project language (a library
  imported by the code); false if any language works (a standalone tool, a JS widget
  in a native app, a reference design).
Do not include qualifiers like language: or stars:; do not name specific projects."""


def blind_queries(ctx: Context, piece: Piece, plan_title: str) -> QuerySet:
    ans = ctx.llm.complete_json(
        BLIND_PROMPT.format(plan=plan_title or "-", lang=piece.language or "any", title=piece.title),
        BLIND_SCHEMA, tag=f"blind-{piece.id}")
    return QuerySet(short=ans["short"].strip(), long=(ans.get("long") or "").strip() or None,
                    alternates=[a.strip() for a in ans.get("alternates", []) if a.strip()],
                    topics=[t.strip() for t in ans.get("topics", []) if t.strip()],
                    language=piece.language, language_strict=bool(ans.get("language_strict")))


# ---------------------------------------------------------------------------
# Metrics (pure; unit-tested on synthetic data)
# ---------------------------------------------------------------------------


def fused_rank(ps: PieceSearch, ids: set[int]) -> int | None:
    ranks = [c.rank for c in ps.candidates if not c.dropped and c.rank and c.repo_id in ids]
    return min(ranks) if ranks else None


def union_rank(ps: PieceSearch, ids: set[int]) -> int | None:
    """Best rank of a good repo inside any single strategy query's own results (forks excluded)."""
    ranks = [h.rank for c in ps.candidates if c.repo_id in ids for h in c.hits if h.via is None]
    return min(ranks) if ranks else None


def strategy_ranks(ps: PieceSearch, ids: set[int]) -> dict[str, int]:
    out: dict[str, int] = {}
    for c in ps.candidates:
        if c.repo_id not in ids:
            continue
        for h in c.hits:
            if h.via is None and (h.strategy not in out or h.rank < out[h.strategy]):
                out[h.strategy] = h.rank
    return out


def piece_metrics(ps: PieceSearch, answer_ids: set[int], acceptable_ids: set[int]) -> dict[str, Any]:
    fr = fused_rank(ps, answer_ids)
    ur = union_rank(ps, answer_ids)
    ar = fused_rank(ps, acceptable_ids) if acceptable_ids else None
    return {
        "fused_rank": fr,
        "top1": fr == 1,
        "top5": fr is not None and fr <= 5,
        "top10": fr is not None and fr <= 10,
        "union_rank": ur,
        "union_top5": ur is not None and ur <= 5,
        "acceptable_rank": ar,
        "acceptable_top5": ar is not None and ar <= 5,
        "has_acceptable": bool(acceptable_ids),
        "good_or_acceptable_top5": (fr is not None and fr <= 5) or (ar is not None and ar <= 5),
        "strategy_ranks": strategy_ranks(ps, answer_ids),
        "top5_names": [c.full_name for c in ps.candidates if not c.dropped][:5],
        "dropped": [f"{c.full_name} ({c.dropped})" for c in ps.candidates if c.dropped],
    }


def aggregate(rows: list[dict], search_rpm: float = 27.0, other_call_s: float = 0.4) -> dict[str, Any]:
    """Totals over a list of per-piece rows of one set.

    cold_seconds_per_piece estimates a cold run: searches are paced by the rate
    limiter (60/search_rpm s each); other calls take ~other_call_s.
    """
    n = len(rows)
    if not n:
        return {"n": 0}
    s = lambda k: sum(1 for r in rows if r.get(k))  # noqa: E731
    tot = lambda k: sum(r.get(k, 0) or 0 for r in rows)  # noqa: E731
    return {
        "n": n,
        "top1": s("top1"), "top5": s("top5"), "top10": s("top10"),
        "union_top5": s("union_top5"),
        "acceptable_top5": s("acceptable_top5"),
        "acceptable_n": s("has_acceptable"),
        "good_or_acceptable_top5": s("good_or_acceptable_top5"),
        "search_calls": tot("search_calls"), "core_calls": tot("core_calls"),
        "other_calls": tot("other_calls"), "cached_calls": tot("cached_calls"),
        "live_calls": tot("live_calls"),
        "calls_per_piece": round((tot("search_calls") + tot("core_calls") + tot("other_calls")) / n, 2),
        "search_per_piece": round(tot("search_calls") / n, 2),
        "raw_bytes": tot("raw_bytes"), "trimmed_bytes": tot("trimmed_bytes"),
        "tokens": tot("trimmed_bytes") // 4, "raw_tokens": tot("raw_bytes") // 4,
        "tokens_per_piece": round(tot("trimmed_bytes") / 4 / n),
        "seconds": round(tot("seconds"), 1),
        "cold_seconds_per_piece": round((tot("search_calls") * 60 / search_rpm
                                         + (tot("core_calls") + tot("other_calls")) * other_call_s) / n, 1),
    }


# ---------------------------------------------------------------------------
# Run
# ---------------------------------------------------------------------------


def _resolve(ctx: Context, names: list[str]) -> tuple[set[int], list[dict]]:
    ids, info = set(), []
    for n in names:
        repo = ctx.gh.get_repo(n)
        if repo:
            ids.add(repo.id)
            info.append({"name": n, "id": repo.id, "current": repo.full_name, "stars": repo.stars,
                         "license": repo.license_spdx})
        else:
            info.append({"name": n, "id": None, "current": None, "error": "not found"})
    return ids, info


def _calls_for_tag(ctx: Context, tag: str) -> dict[str, int]:
    rows = ctx.db.query("SELECT resource, cached, COUNT(*) n, COALESCE(SUM(bytes),0) b FROM api_calls "
                        "WHERE tag=? GROUP BY resource, cached", (tag,))
    out = {"search_calls": 0, "core_calls": 0, "other_calls": 0, "cached_calls": 0, "live_calls": 0, "raw_bytes": 0}
    for r in rows:
        res = r["resource"]
        key = {"search": "search_calls", "code_search": "search_calls", "core": "core_calls"}.get(res, "other_calls")
        if res == "raw":
            key = "other_calls"
        out[key] += r["n"]
        out["raw_bytes"] += r["b"]
        out["cached_calls" if r["cached"] else "live_calls"] += r["n"]
    return out


def run_eval(ctx: Context, fixture: str | Path, strategy_sets: list[str], plans: list[str] | None = None,
             blind: bool = False, label: str | None = None, log=print) -> Path:
    """Run the test set for each strategy set; write evals/<timestamp>-<label>/; return that dir."""
    from .search import resolve_set, search_piece_full

    fx = load_fixture(fixture)
    items = fixture_pieces(fx, plans)
    plan_meta = {str(k): v for k, v in (fx.get("plans") or {}).items()}
    baseline = fx.get("baseline_search_run_1") or DEFAULT_BASELINE
    for s in strategy_sets:
        resolve_set(ctx, s)  # fail fast on a typo

    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    label = label or ("blind" if blind else "run")
    out_dir = ctx.cfg.path("evals") / f"{stamp}-{label}"
    out_dir.mkdir(parents=True, exist_ok=True)
    tag_base = f"eval:{stamp}-{label}"

    # resolve answers by id
    pieces_meta = []
    resolved: dict[str, tuple[set[int], set[int]]] = {}
    for piece, e in items:
        a_ids, a_info = _resolve(ctx, e.get("answers") or [])
        c_ids, c_info = _resolve(ctx, e.get("acceptable") or [])
        resolved[piece.id] = (a_ids, c_ids - a_ids)
        pieces_meta.append({"id": piece.id, "plan": str(e.get("plan")), "size": piece.size.value,
                            "title": piece.title, "picked_by": e.get("picked_by"),
                            "answers": a_info, "acceptable": c_info})

    # blind: the LLM writes queries from the title alone
    if blind:
        new_items = []
        for piece, e in items:
            plan_title = (plan_meta.get(str(e.get("plan"))) or {}).get("title", "")
            qs = blind_queries(ctx, piece, plan_title)
            new_items.append((piece.model_copy(update={"queries": qs}), e))
            log(f"  blind {piece.id}: short={qs.short!r} alts={qs.alternates} topics={qs.topics}")
        items = new_items
    for pm, (piece, _) in zip(pieces_meta, items, strict=True):
        pm["queries"] = piece.queries.model_dump()

    rows: list[dict] = []
    for set_name in strategy_sets:
        t_set = time.time()
        for piece, e in items:
            tag = f"{tag_base}|{set_name}|{piece.id}"
            old_tag = ctx.fetcher.tag
            ctx.fetcher.tag = tag
            t0 = time.time()
            try:
                ps = search_piece_full(ctx, piece, set_name, keep_top=100)
            finally:
                ctx.fetcher.tag = old_tag
            secs = time.time() - t0
            a_ids, c_ids = resolved[piece.id]
            m = piece_metrics(ps, a_ids, c_ids)
            calls = _calls_for_tag(ctx, tag)
            row = {"set": set_name, "piece": piece.id, "plan": str(e.get("plan")), "size": piece.size.value,
                   **m, **calls, "trimmed_bytes": ps.stats.trimmed_bytes, "seconds": round(secs, 2),
                   "candidates": sum(1 for c in ps.candidates if not c.dropped)}
            rows.append(row)
        set_rows = [r for r in rows if r["set"] == set_name]
        agg = aggregate(set_rows)
        log(f"[eval] {set_name:<12} top1 {agg['top1']:>2}  top5 {agg['top5']:>2}  union5 {agg['union_top5']:>2}"
            f"  /{agg['n']}  calls/piece {agg['calls_per_piece']}  {time.time() - t_set:.0f}s")

    aggs: dict[str, Any] = {}
    for set_name in strategy_sets:
        set_rows = [r for r in rows if r["set"] == set_name]
        overall = aggregate(set_rows)
        by_size = {sz: aggregate([r for r in set_rows if r["size"] == sz]) for sz in SIZE_ORDER}
        aggs[set_name] = {"overall": overall, "by_size": {k: v for k, v in by_size.items() if v["n"]}}

    results = {
        "label": label, "created_at": now_iso(), "fixture": rel_path(fixture), "blind": blind,
        "plans": plans, "sets": strategy_sets,
        "set_strategies": {s: resolve_set(ctx, s)[1] for s in strategy_sets},
        "config": {"search": ctx.cfg.get("search", {}), "per_page": ctx.cfg.get_path("github.per_page")},
        "baseline_search_run_1": baseline,
        "pieces": pieces_meta, "aggregates": aggs, "rows": rows,
    }
    (out_dir / "results.json").write_text(json.dumps(results, indent=1, default=str))
    _write_csv(out_dir / "per_piece.csv", rows)
    (out_dir / "SUMMARY.md").write_text(summary_markdown(results))
    return out_dir


def _write_csv(path: Path, rows: list[dict]) -> None:
    cols = ["set", "piece", "plan", "size", "fused_rank", "top1", "top5", "top10", "union_rank", "union_top5",
            "acceptable_rank", "acceptable_top5", "good_or_acceptable_top5", "search_calls", "core_calls",
            "other_calls", "cached_calls", "live_calls", "raw_bytes", "trimmed_bytes", "seconds", "candidates",
            "strategy_ranks", "top5_names"]
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            r2 = dict(r)
            r2["strategy_ranks"] = json.dumps(r.get("strategy_ranks", {}))
            r2["top5_names"] = "; ".join(r.get("top5_names", []))
            w.writerow(r2)


# ---------------------------------------------------------------------------
# Reports
# ---------------------------------------------------------------------------


def _rank_cell(r: dict) -> str:
    fr, ur = r.get("fused_rank"), r.get("union_rank")
    if fr is not None and fr <= 5:
        cell = f"#{fr}"
    elif fr is not None and fr <= 10:
        cell = f"({fr})"
    else:
        cell = "–"
    if ur is not None and ur <= 5 and not (fr is not None and fr <= 5):
        cell += f" u{ur}"
    if r.get("acceptable_top5") and not r.get("top5"):
        cell += " +alt"
    return cell


def summary_markdown(res: dict) -> str:
    sets = res["sets"]
    base = res.get("baseline_search_run_1") or {}
    n_total = len(res["pieces"])
    L = [f"# Eval: {res['label']}", "",
         f"{res['created_at']} · fixture `{Path(res['fixture']).name}` · {n_total} pieces"
         + (" · **blind queries (LLM wrote them from the title)**" if res.get("blind") else ""), "",
         "Fused = rank in the single fused list the pipeline uses. Union = search-run-1's metric "
         "(good repo in the top 5 of any one strategy query). Calls are what a cold run makes "
         "(cached responses included); tokens = trimmed bytes / 4. Seconds = this run's wall time "
         "(near 0 when cached); est. cold s/piece = searches at the 27/min limit + ~0.4 s per other call.", "",
         "| Set | Strategies | Top-1 | Top-5 fused | Top-10 | Union top-5 | vs run-1 (union) | Acceptable top-5 | Good or acc. top-5 | Calls/piece (search) | Tokens/piece | Seconds | Est. cold s/piece |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for s in sets:
        a = res["aggregates"][s]["overall"]
        b = base.get(s)
        vs = f"{b} → {a['union_top5']}" if b is not None and n_total == 30 else "–"
        strat = " + ".join(res["set_strategies"].get(s, []))
        L.append(f"| **{s}** | {strat} | {a['top1']} | {a['top5']} | {a['top10']} | {a['union_top5']} | {vs} | "
                 f"{a['acceptable_top5']}/{a['acceptable_n']} | {a['good_or_acceptable_top5']} | "
                 f"{a['calls_per_piece']} ({a['search_per_piece']}) | {a['tokens_per_piece']} | {a['seconds']} | "
                 f"{a.get('cold_seconds_per_piece', '–')} |")
    L += ["", "## By size class (top-5 fused / union top-5 / n)", "",
          "| Set | " + " | ".join(SIZE_ORDER) + " |", "|---|" + "---|" * len(SIZE_ORDER)]
    for s in sets:
        bs = res["aggregates"][s]["by_size"]
        cells = [f"{bs[z]['top5']} / {bs[z]['union_top5']} / {bs[z]['n']}" if z in bs else "–" for z in SIZE_ORDER]
        L.append(f"| **{s}** | " + " | ".join(cells) + " |")

    L += ["", "## Per piece (fused rank; `(7)` = rank 6-10; `u3` = union-only hit at 3; `+alt` = acceptable alternative in top 5)", "",
          "| Piece | Size | " + " | ".join(sets) + " | Top 3 of last set |", "|---|---|" + "---|" * (len(sets) + 1)]
    by = {(r["set"], r["piece"]): r for r in res["rows"]}
    for pm in res["pieces"]:
        cells = [_rank_cell(by[(s, pm["id"])]) if (s, pm["id"]) in by else "" for s in sets]
        last = by.get((sets[-1], pm["id"]), {})
        L.append(f"| {pm['id']} | {pm['size']} | " + " | ".join(cells) + " | " + ", ".join(last.get("top5_names", [])[:3]) + " |")

    missing = [f"{pm['id']}: {a['name']}" for pm in res["pieces"] for a in pm["answers"] if not a.get("id")]
    renamed = [f"{a['name']} → {a['current']}" for pm in res["pieces"] for a in pm["answers"] + pm["acceptable"]
               if a.get("current") and a["current"].lower() != a["name"].lower()]
    if missing or renamed:
        L += ["", "## Answer resolution", ""]
        L += [f"- not found: {m}" for m in missing]
        L += [f"- renamed (matched by id): {r}" for r in renamed]
    if res.get("blind"):
        L += ["", "## Blind queries", "", "| Piece | short | long | alternates | topics | strict |", "|---|---|---|---|---|---|"]
        for pm in res["pieces"]:
            q = pm.get("queries") or {}
            L.append(f"| {pm['id']} | {q.get('short')} | {q.get('long')} | {', '.join(q.get('alternates', []))} | "
                     f"{', '.join(q.get('topics', []))} | {q.get('language_strict')} |")
    return "\n".join(L) + "\n"


def _load_results(p: str | Path) -> dict:
    p = Path(p)
    if p.is_dir():
        p = p / "results.json"
    return json.loads(p.read_text())


def compare_evals(a: str | Path, b: str | Path) -> str:
    """Markdown diff of two saved eval runs."""
    ra, rb = _load_results(a), _load_results(b)
    common = [s for s in ra["sets"] if s in rb["sets"]]
    L = [f"# Eval compare: `{ra['label']}` ({ra['created_at']}) → `{rb['label']}` ({rb['created_at']})", ""]
    metrics = ["top1", "top5", "top10", "union_top5", "acceptable_top5", "calls_per_piece", "tokens_per_piece", "cold_seconds_per_piece"]
    L += ["| Set | " + " | ".join(metrics) + " |", "|---|" + "---|" * len(metrics)]
    for s in common:
        x, y = ra["aggregates"][s]["overall"], rb["aggregates"][s]["overall"]
        cells = []
        for m in metrics:
            va, vb = x.get(m, 0), y.get(m, 0)
            d = vb - va
            cells.append(f"{va} → {vb}" + (f" ({'+' if d > 0 else ''}{round(d, 2)})" if d else ""))
        L.append(f"| {s} | " + " | ".join(cells) + " |")
    only_a = [s for s in ra["sets"] if s not in rb["sets"]]
    only_b = [s for s in rb["sets"] if s not in ra["sets"]]
    if only_a or only_b:
        L += ["", f"Only in A: {', '.join(only_a) or '-'} · only in B: {', '.join(only_b) or '-'}"]
    ia = {(r["set"], r["piece"]): r for r in ra["rows"]}
    ib = {(r["set"], r["piece"]): r for r in rb["rows"]}
    changes = []
    for s in common:
        for (ss, pid), r in ib.items():
            if ss != s or (s, pid) not in ia:
                continue
            fa, fb = ia[(s, pid)].get("fused_rank"), r.get("fused_rank")
            if fa != fb:
                changes.append(f"| {s} | {pid} | {fa or '–'} | {fb or '–'} |")
    L += ["", "## Per-piece fused-rank changes", ""]
    L += (["| Set | Piece | A | B |", "|---|---|---|---|"] + changes) if changes else ["No per-piece changes."]
    return "\n".join(L) + "\n"


def rebuild_summary(run_dir: str | Path) -> Path:
    """Recompute aggregates from a saved run's rows and rewrite SUMMARY.md (after report changes)."""
    run_dir = Path(run_dir)
    res = _load_results(run_dir)
    for s in res["sets"]:
        set_rows = [r for r in res["rows"] if r["set"] == s]
        by_size = {sz: aggregate([r for r in set_rows if r["size"] == sz]) for sz in SIZE_ORDER}
        res["aggregates"][s] = {"overall": aggregate(set_rows), "by_size": {k: v for k, v in by_size.items() if v["n"]}}
    (run_dir / "results.json").write_text(json.dumps(res, indent=1, default=str))
    (run_dir / "SUMMARY.md").write_text(summary_markdown(res))
    return run_dir / "SUMMARY.md"
