"""How `eval-run` reports pieces that share a dependency after a merge."""

import pytest
import yaml
from test_decide import piece, rid

from puzzle.decompose import load_pieces
from puzzle.evaluate import fixture_pieces, load_fixture
from puzzle.models import (
    Decision,
    DecisionResult,
    MergeChange,
    MergeResult,
    Mode,
    PieceScores,
    PieceSearch,
    PieceSet,
    ScoreResult,
    SearchResult,
)
from puzzle.runeval import check_run
from puzzle.runstore import RunStore

PICKS = {"5b": "tqdm/tqdm", "5d": "Textualize/rich"}


def _check(ctx, tmp_path, monkeypatch, covers=None, moved_to="Textualize/rich"):
    fx = {"plans": {"5": {}}, "pieces": [{"id": p, "plan": "5", "title": p, "answers": [n]} for p, n in PICKS.items()]}
    (tmp_path / "testset.yaml").write_text(yaml.safe_dump(fx))
    if covers:
        (tmp_path / "coverage.yaml").write_text(yaml.safe_dump(
            {"plans": {"5": {"textualize/Rich": {"5b": {"covers": covers}}}}}))
    monkeypatch.setattr(ctx.gh, "resolve_id", rid)
    store = RunStore.create(tmp_path / "runs", "t")
    now = {**PICKS, **({"5b": moved_to} if moved_to else {})}
    for stage, obj in {
        "pieces": PieceSet(plan_title="T", pieces=[piece(p) for p in PICKS]),
        "search": SearchResult(strategy_set="t", pieces=[PieceSearch(piece_id=p, strategies=[], candidates=[]) for p in PICKS]),
        "score": ScoreResult(weights={}, pieces=[PieceScores(piece_id=p, scores=[]) for p in PICKS]),
        "decide": DecisionResult(decisions=[Decision(piece_id=p, mode=Mode.DEPEND, pick=n, pick_repo_id=rid(n), reason="",
                                                     license_consequence="") for p, n in now.items()]),
    }.items():
        store.save(stage, obj)
    if moved_to:
        store.save("merge", MergeResult(changes=[MergeChange(piece_id="5b", before="tqdm/tqdm", after=moved_to,
                                                             shared_with=["5d"], rating=3, quote="q")]))
    md, rows = check_run(ctx, store.dir, tmp_path / "testset.yaml")
    return md, {r["piece"]: r["outcome"] for r in rows}


@pytest.mark.parametrize(("covers", "outcome"), [("yes", "covered"), ("partly", "moved"), ("no", "moved"),
                                                 ("unknown", "moved"), (None, "moved")])
def test_a_moved_piece_is_never_a_plain_pick(ctx, tmp_path, monkeypatch, covers, outcome):
    md, got = _check(ctx, tmp_path, monkeypatch, covers)
    assert got == {"5b": outcome, "5d": "pick"}
    assert "**1 pick ·" in md and f"1 {outcome}**" in md and "Distinct dependencies: 1" in md


def test_a_run_without_merges_reads_as_before(ctx, tmp_path, monkeypatch):
    md, got = _check(ctx, tmp_path, monkeypatch, "yes", moved_to=None)
    assert got == {"5b": "pick", "5d": "pick"}
    assert "*covered*" not in md and "*moved*" not in md and "Distinct dependencies: 2" in md


@pytest.mark.parametrize(("name", "plan"), [("cli-tool", "5"), ("doc-qa", "6")])
def test_the_example_plans_are_the_test_sets_own_pieces(name, plan):
    ours = load_pieces(f"examples/pieces/{name}.yaml").pieces
    theirs = [p for p, _ in fixture_pieces(load_fixture("tests/fixtures/testset.yaml"), [plan])]
    keep = {"id", "title", "size", "language", "queries"}
    for p in theirs:  # a pieces file moves `language:` out of the words; the search puts it back
        p.queries.short, p.queries.long = (q.replace(" language:python", "") for q in (p.queries.short, p.queries.long))
    assert [p.model_dump(include=keep) for p in ours] == [p.model_dump(include=keep) for p in theirs]
