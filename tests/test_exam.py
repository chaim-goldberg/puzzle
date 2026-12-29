"""Held-out exam runner: seal, run, compare, and above all: nothing about the exam leaks.

Everything here uses a made-up exam (tests/fixtures/exam) over a fake GitHub. The real exam lives in
the git-ignored private/holdout/ and no test may open it.
"""

import json
from pathlib import Path

from puzzle.config import load_config
from puzzle.context import make_context
from puzzle.models import Candidate, CandidateScore, Decision, Mode, PieceScores, PieceSearch

ROOT = Path(__file__).resolve().parents[1]
FIX = Path(__file__).parent / "fixtures"


# ---------------------------------------------------------------------------
# Shared grading (runeval) and the shared rate limiter (context)
# ---------------------------------------------------------------------------


def test_check_run_output_is_unchanged_by_the_shared_grader():
    """The committed check of a real run, reproduced offline from the run's own candidate ids."""
    from puzzle.runeval import check_run

    run = ROOT / "runs" / "20261216-004548-music-mapper"
    ids = {c["full_name"].lower(): c["repo_id"] for f in ("search.json", "search.first.json")
           for p in json.loads((run / f).read_text())["pieces"] for c in p["candidates"]}

    class Ctx:
        class gh:
            @staticmethod
            def resolve_id(name):
                return ids.get(name.lower())

    md, rows = check_run(Ctx, run, FIX / "testset.yaml")
    assert md == (run / "TESTSET_CHECK.md").read_text()
    assert len(rows) == 17


def _search(*cands):
    return PieceSearch(piece_id="x", strategies=["D"], candidates=[
        Candidate(repo_id=i, full_name=f"o/r{i}", rank=0 if dropped else n, dropped=dropped)
        for n, (i, dropped) in enumerate(cands, 1)])


def _scores(*cands):
    return PieceScores(piece_id="x", scores=[CandidateScore(piece_id="x", repo_id=i, full_name=f"o/r{i}", eligible=e)
                                             for i, e in cands])


def _decision(mode, repo_id=None):
    return Decision(piece_id="x", mode=mode, pick=f"o/r{repo_id}" if repo_id else None, pick_repo_id=repo_id,
                    reason="", license_consequence="")


def test_grade_piece_names_the_stage_that_lost_the_answer():
    from puzzle.runeval import grade_piece

    def outcome(search, scores, decision, good=frozenset({7}), ok=frozenset({8})):
        return grade_piece(search, scores, decision, set(good), set(ok))["outcome"]

    both = _search((1, None), (7, None))
    assert outcome(both, _scores((7, True), (1, True)), _decision(Mode.DEPEND, 7)) == "pick"
    assert outcome(both, _scores((7, True)), _decision(Mode.REFERENCE, 7)) == "pick"
    assert outcome(both, _scores((7, True)), _decision(Mode.DEPEND, 8)) == "acceptable"
    assert outcome(_search((1, None)), _scores((1, True)), _decision(Mode.DEPEND, 1)) == "not-found"
    assert outcome(_search((1, None), (7, "fork of o/r1")), _scores((1, True)), _decision(Mode.DEPEND, 1)) == "gated"
    assert outcome(both, _scores((1, True), (7, False)), _decision(Mode.DEPEND, 1)) == "gated"
    assert outcome(both, _scores((1, True), (7, True)), _decision(Mode.DEPEND, 1)) == "outranked"
    assert outcome(both, _scores((7, True), (1, True)), _decision(Mode.BUILD)) == "decided-away"
    assert outcome(None, None, None) == "not-found"


def test_limiter_dir_is_separate_from_the_store(tmp_path):
    cfg = load_config()
    c = make_context(cfg, transport="http", llm_backend="none", db_path=tmp_path / "exam" / "e.sqlite",
                     limiter_dir=tmp_path / "shared")
    d = make_context(cfg, transport="http", llm_backend="none", db_path=tmp_path / "plain" / "p.sqlite")
    try:
        assert c.fetcher.limiter.state_dir == tmp_path / "shared"
        assert d.fetcher.limiter.state_dir == tmp_path / "plain", "default: beside the store, as before"
    finally:
        c.close()
        d.close()
