"""Eval harness: metric math on synthetic data, reports, and a recorded mini run."""

import json
from pathlib import Path

import yaml

from puzzle.evaluate import (
    aggregate,
    compare_evals,
    fixture_pieces,
    load_fixture,
    piece_metrics,
    run_eval,
    summary_markdown,
)
from puzzle.models import Candidate, PieceSearch, SizeClass, StrategyHit

FIX = Path(__file__).parent / "fixtures"


def C(rid, rank, hits, dropped=None):
    return Candidate(repo_id=rid, full_name=f"o/r{rid}", rank=rank, dropped=dropped,
                     hits=[StrategyHit(strategy=s, query="q", rank=r, via=v) for s, r, v in hits])


def ps(cands):
    return PieceSearch(piece_id="x", strategies=["D", "E"], candidates=cands)


def test_metrics_fused_vs_union():
    # answer 7 is fused #6 but #2 in E's own list: union hit, not a fused top-5 hit
    cands = [C(i, i, [("D", i, None)]) for i in range(1, 6)] + [C(7, 6, [("D", 9, None), ("E", 2, None)])]
    m = piece_metrics(ps(cands), {7}, set())
    assert m["fused_rank"] == 6 and not m["top5"] and m["top10"] and not m["top1"]
    assert m["union_rank"] == 2 and m["union_top5"]
    assert m["strategy_ranks"] == {"D": 9, "E": 2}
    assert not m["has_acceptable"] and not m["acceptable_top5"]


def test_metrics_fork_hits_do_not_count_for_union_and_dropped_ignored():
    cands = [C(1, 1, [("D", 1, None)]),
             C(5, 8, [("D", 2, 99)]),  # hit came through a fork (via=99)
             C(99, 0, [("D", 2, None)], dropped="fork of o/r5")]
    m = piece_metrics(ps(cands), {5}, set())
    assert m["fused_rank"] == 8 and m["union_rank"] is None
    m2 = piece_metrics(ps(cands), {99}, set())  # a dropped candidate never has a fused rank
    assert m2["fused_rank"] is None


def test_metrics_acceptable():
    cands = [C(1, 1, [("D", 1, None)]), C(2, 2, [("D", 2, None)])]
    m = piece_metrics(ps(cands), {50}, {2})
    assert m["fused_rank"] is None and m["acceptable_rank"] == 2
    assert m["acceptable_top5"] and m["good_or_acceptable_top5"] and m["has_acceptable"]


def test_aggregate_counts():
    rows = [
        {"top1": True, "top5": True, "top10": True, "union_top5": True, "search_calls": 2, "core_calls": 1,
         "other_calls": 0, "trimmed_bytes": 400, "seconds": 1.0, "has_acceptable": False},
        {"top1": False, "top5": False, "top10": True, "union_top5": True, "search_calls": 2, "core_calls": 0,
         "other_calls": 1, "trimmed_bytes": 800, "seconds": 2.0, "has_acceptable": True, "acceptable_top5": True},
    ]
    a = aggregate(rows)
    assert (a["n"], a["top1"], a["top5"], a["top10"], a["union_top5"]) == (2, 1, 1, 2, 2)
    assert a["calls_per_piece"] == 3.0 and a["search_per_piece"] == 2.0
    assert a["tokens"] == 300 and a["tokens_per_piece"] == 150
    assert a["acceptable_top5"] == 1 and a["acceptable_n"] == 1


def test_fixture_matches_test_set():
    fx = load_fixture(FIX / "testset.yaml")
    items = fixture_pieces(fx)
    assert len(items) == 30
    sizes = [p.size for p, _ in items]
    assert sizes.count(SizeClass.BIG_STANDARD) == 15 and sizes.count(SizeClass.BIG_UNUSUAL) == 2
    assert sizes.count(SizeClass.SMALL_FOCUSED) == 10 and sizes.count(SizeClass.COMMODITY) == 3
    by = {p.id: p for p, _ in items}
    assert by["2c"].queries.short == "bpm language:python" and by["2c"].queries.language_strict
    assert by["1a"].queries.long == "codebase diagram walkthrough video" and not by["1a"].queries.language_strict
    assert by["3b"].language == "swift" and not by["3b"].queries.language_strict
    assert all(p.queries.alternates and p.queries.topics for p, _ in items)
    assert fx["baseline_search_run_1"]["DE"] == 21
    assert len(fixture_pieces(fx, plans=["4"])) == 5


def _fake_results(label, top5_d):
    rows = [{"set": "D", "piece": "1a", "size": "big_unusual", "fused_rank": 1 if top5_d else None,
             "union_rank": 1 if top5_d else None, "top1": top5_d, "top5": top5_d, "top10": top5_d,
             "union_top5": top5_d, "top5_names": ["o/a"], "search_calls": 1, "trimmed_bytes": 100, "seconds": 0.5}]
    agg = aggregate(rows)
    return {"label": label, "created_at": "now", "fixture": "x/testset.yaml", "blind": False, "sets": ["D"],
            "set_strategies": {"D": ["D"]}, "baseline_search_run_1": {"D": 20},
            "pieces": [{"id": "1a", "size": "big_unusual", "answers": [{"name": "a/b", "id": 1, "current": "a/c"}],
                        "acceptable": []}],
            "aggregates": {"D": {"overall": agg, "by_size": {"big_unusual": agg}}}, "rows": rows}


def test_summary_and_compare(tmp_path):
    a, b = _fake_results("one", False), _fake_results("two", True)
    md = summary_markdown(b)
    assert "| **D** |" in md and "renamed (matched by id): a/b → a/c" in md
    for name, r in (("a", a), ("b", b)):
        (tmp_path / name).mkdir()
        (tmp_path / name / "results.json").write_text(json.dumps(r))
    diff = compare_evals(tmp_path / "a", tmp_path / "b")
    assert "0 → 1 (+1)" in diff and "| D | 1a | – | 1 |" in diff


def test_recorded_mini_eval(ctx, tmp_path):
    fx = load_fixture(FIX / "testset.yaml")
    fx["pieces"] = [e for e in fx["pieces"] if e["id"] in ("2d", "4d")]
    mini = tmp_path / "mini.yaml"
    mini.write_text(yaml.safe_dump(fx))
    out = run_eval(ctx, mini, ["D", "DE", "puzzle"], label="mini", log=lambda *_: None)
    assert out.parent == ctx.cfg.path("evals")
    res = json.loads((out / "results.json").read_text())
    assert {(r["set"], r["piece"]) for r in res["rows"]} == {(s, p) for s in ("D", "DE", "puzzle") for p in ("2d", "4d")}
    d2d = next(r for r in res["rows"] if r["set"] == "D" and r["piece"] == "2d")
    assert d2d["top1"] and d2d["search_calls"] == 1
    pz = res["aggregates"]["puzzle"]["overall"]
    assert pz["n"] == 2 and pz["calls_per_piece"] > res["aggregates"]["D"]["overall"]["calls_per_piece"]
    assert (out / "per_piece.csv").exists() and "Top-5 fused" in (out / "SUMMARY.md").read_text()


class StubLLM:
    name = "stub"

    def __init__(self):
        self.tags = []

    def complete_json(self, prompt, schema, *, system=None, model=None, tag=None):
        self.tags.append(tag)
        assert "Fingerprint audio" in prompt and "dejavu" not in prompt.lower()
        return {"short": " audio fingerprint ", "long": "audio fingerprint matching library",
                "alternates": ["song matching", ""], "topics": ["audio-fingerprinting"], "language_strict": True}


def test_blind_queries_from_title_only():
    from puzzle.evaluate import blind_queries

    fx = load_fixture(FIX / "testset.yaml")
    piece = next(p for p, _ in fixture_pieces(fx) if p.id == "2d")

    class Ctx:
        llm = StubLLM()

    q = blind_queries(Ctx, piece, "Music Mapper engine (Python)")
    assert Ctx.llm.tags == ["blind-2d"]
    assert q.short == "audio fingerprint" and q.alternates == ["song matching"]
    assert q.language == "python" and q.language_strict and q.long
