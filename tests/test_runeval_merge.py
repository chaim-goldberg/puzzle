"""How `eval-run` reports pieces that share a dependency after a merge."""

import pytest
import yaml
from test_decide import cand, piece, rid

from puzzle.decompose import load_pieces
from puzzle.evaluate import fixture_pieces, load_fixture
from puzzle.models import (
    Candidate,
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


def _check(ctx, tmp_path, monkeypatch, covers=None, pick="Textualize/rich", merged=True, found=()):
    """5b ends up with `pick`, through a merge or because decide chose it. `found` is what its search found."""
    fx = {"plans": {"5": {}}, "pieces": [{"id": p, "plan": "5", "title": p, "answers": [n]} for p, n in PICKS.items()]}
    (tmp_path / "testset.yaml").write_text(yaml.safe_dump(fx))
    if covers:
        (tmp_path / "coverage.yaml").write_text(yaml.safe_dump(
            {"plans": {"5": {"textualize/Rich": {"5b": {"covers": covers}}}}}))
    monkeypatch.setattr(ctx.gh, "resolve_id", rid)
    store = RunStore(tmp_path / "runs" / f"t-{merged}")
    now = {**PICKS, "5b": pick}
    seen = {"5b": found, "5d": ["Textualize/rich"]}
    for stage, obj in {
        "pieces": PieceSet(plan_title="T", pieces=[piece(p) for p in PICKS]),
        "search": SearchResult(strategy_set="t", pieces=[PieceSearch(piece_id=p, strategies=[], candidates=[
            Candidate(repo_id=rid(n), full_name=n, rank=i + 1) for i, n in enumerate(seen[p])]) for p in PICKS]),
        "score": ScoreResult(weights={}, pieces=[PieceScores(piece_id=p, scores=[
            cand(n, 0.8 - i / 10, pid=p) for i, n in enumerate(seen[p])]) for p in PICKS]),
        "decide": DecisionResult(merge="m1" if merged else "", decisions=[
            Decision(piece_id=p, mode=Mode.DEPEND, pick=n, pick_repo_id=rid(n), reason="", license_consequence="") for p, n in now.items()]),
    }.items():
        store.dir.mkdir(parents=True, exist_ok=True)
        store.save(stage, obj)
    if merged:
        store.save("merge", MergeResult(id="m1", changes=[MergeChange(piece_id="5b", before="tqdm/tqdm", after=pick,
                                                                      shared_with=["5d"], rating=3, quote="q")]))
    md, rows = check_run(ctx, store.dir, tmp_path / "testset.yaml")
    return md, {r["piece"]: r["outcome"] for r in rows}, store


@pytest.mark.parametrize(("found", "outcome"), [
    ((), "not-found"), (("Textualize/rich",), "not-found"), (("tqdm/tqdm", "Textualize/rich"), "decided-away"),
    (("Textualize/rich", "tqdm/tqdm"), "outranked")])
@pytest.mark.parametrize("covers", ["yes", "partly", "no", "unknown", None])
def test_the_same_pick_gets_the_same_grade_with_or_without_a_merge(ctx, tmp_path, monkeypatch, covers, found, outcome):
    md, got, _ = _check(ctx, tmp_path, monkeypatch, covers, found=found)
    plain, alone, _ = _check(ctx, tmp_path, monkeypatch, covers, found=found, merged=False)
    assert got == alone == {"5b": outcome, "5d": "pick"}
    counts = [x for x in md.splitlines() if x.startswith("**1 pick")]
    assert counts and counts == [x for x in plain.splitlines() if x.startswith("**1 pick")]


@pytest.mark.parametrize(("covers", "says"), [("yes", "yes"), ("partly", "partly"), ("no", "no"), (None, "nothing")])
def test_what_the_key_says_about_each_move_is_told_apart_from_the_grades(ctx, tmp_path, monkeypatch, covers, says):
    md, _, _ = _check(ctx, tmp_path, monkeypatch, covers)
    good = 1 if covers == "yes" else 0
    assert f"Moved by a merge: 1 piece(s), {good} of them to a repo that does the whole job according to coverage.yaml." in md
    assert f"shares Textualize/rich, was tqdm/tqdm; the coverage key says {says}" in md
    assert "Distinct dependencies: 1" in md


def test_a_run_without_merges_says_nothing_about_them(ctx, tmp_path, monkeypatch):
    md, got, _ = _check(ctx, tmp_path, monkeypatch, "yes", pick="tqdm/tqdm", merged=False)
    assert got == {"5b": "pick", "5d": "pick"}
    assert "merge" not in md and "Distinct dependencies: 2" in md


def test_a_merge_file_about_other_decisions_is_not_counted(ctx, tmp_path, monkeypatch):
    _, _, store = _check(ctx, tmp_path, monkeypatch, "yes")
    other = store.load("decide")
    other.merge = ""
    store.save("decide", other)
    assert "Moved by a merge" not in check_run(ctx, store.dir, tmp_path / "testset.yaml")[0]


@pytest.mark.parametrize(("name", "plan"), [("cli-tool", "5"), ("doc-qa", "6")])
def test_the_example_plans_are_the_test_sets_own_pieces(name, plan):
    ours = load_pieces(f"examples/pieces/{name}.yaml").pieces
    theirs = [p for p, _ in fixture_pieces(load_fixture("tests/fixtures/testset.yaml"), [plan])]
    keep = {"id", "title", "size", "language", "queries"}
    for p in theirs:  # a pieces file moves `language:` out of the words; the search puts it back
        p.queries.short, p.queries.long = (q.replace(" language:python", "") for q in (p.queries.short, p.queries.long))
    assert [p.model_dump(include=keep) for p in ours] == [p.model_dump(include=keep) for p in theirs]
