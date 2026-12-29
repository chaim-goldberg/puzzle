"""One dependency for several pieces (merge.py). No network; the judge is a stub."""

import json

import pytest
from test_decide import cand, piece, read, rid

from puzzle.config import load_config
from puzzle.merge import merge_decisions, undo_merges
from puzzle.models import (
    Decision,
    DecisionResult,
    LicenseClass,
    Mode,
    PackageCheck,
    PieceScores,
    PieceSet,
    ReadResult,
    Repo,
    RuleStep,
    ScoreResult,
    SizeClass,
)

README = "Rich draws tables and coloured text. It can also show continuously updated progress bars for long tasks."
QUOTE = "It can also show continuously updated progress bars for long tasks."


class Judge:
    """Answers with the ratings given: {(repo, piece): score or [score per pass]}."""

    name = "claude-cli"

    def __init__(self, ratings, quote=QUOTE, fail_on=None):
        from puzzle.models import CallStats

        self.stats, self.ratings, self.quote, self.fail_on, self.prompts = CallStats(), ratings, quote, fail_on, []

    def complete_json(self, prompt, schema, **kw):
        n = len(self.prompts)
        self.prompts.append(prompt)
        if self.fail_on == n:
            raise RuntimeError("no judge today")
        rows = [{"repo": r, "piece": p, "score": s[min(n, len(s) - 1)] if isinstance(s, list) else s,
                 "quote": self.quote} for (r, p), s in self.ratings.items()]
        return {"ratings": rows}


def plan(ctx, *, repos=None, pieces=None, modes=None, reads=None):
    """5b progress bars -> tqdm, 5d tables -> rich, 5e dates -> dateparser."""
    picks = {"5b": "tqdm/tqdm", "5d": "Textualize/rich", "5e": "scrapinghub/dateparser"}
    pieces = pieces or [piece(p, SizeClass.SMALL_FOCUSED) for p in picks]
    for name in picks.values():
        ctx.db.upsert_repo(Repo(id=rid(name), full_name=name, stars=30_000, license_spdx="MIT", language="Python",
                                pushed_at="2026-12-01T00:00:00Z", **(repos or {}).get(name, {})))
    scores = ScoreResult(weights={}, pieces=[PieceScores(piece_id=p, scores=[cand(n, 0.8, pid=p)])
                                             for p, n in picks.items()])
    rs = {n: read(n, pkgs={"pypi": n.split("/")[1]}) for n in picks.values()}
    for r in rs.values():
        r.readme_excerpt = README if "rich" in r.full_name else f"{r.full_name} does its one job."
    rs.update(reads or {})
    ds = [Decision(piece_id=p, mode=(modes or {}).get(p, Mode.DEPEND), pick=n, pick_repo_id=rid(n),
                   reason=f"{n} fits", license_consequence="MIT: keep the notice", confidence=0.9 if p == "5b" else 0.7,
                   install_hint=f"uv add {n.split('/')[1]}", allowed_modes=[Mode.DEPEND, Mode.REFERENCE])
          for p, n in picks.items()]
    return PieceSet(plan_title="T", pieces=pieces), scores, ReadResult(reports=list(rs.values())), DecisionResult(decisions=ds)


def merge(ctx, judge, **kw):
    ctx.llm = judge
    ps, sc, rr, dr = plan(ctx, **kw)
    out, result = merge_decisions(ctx, ps, sc, rr, dr)
    return {d.piece_id: d for d in out.decisions}, result, dr


def test_a_repo_that_does_the_whole_job_takes_the_piece_over(ctx):
    by, result, before = merge(ctx, Judge({("Textualize/rich", "5b"): 3}))
    assert by["5b"].pick == "Textualize/rich" and by["5b"].mode == Mode.DEPEND
    assert by["5b"].install_hint == "uv add rich" and by["5b"].runner_up == "tqdm/tqdm"
    assert (result.dependencies_before, result.dependencies_after) == (3, 2)
    (change,) = result.changes
    assert (change.piece_id, change.before, change.after, change.rating) == ("5b", "tqdm/tqdm", "Textualize/rich", 3.0)
    assert change.quote == QUOTE and change.shared_with == ["5d"]
    assert by["5b"].confidence == by["5d"].confidence == 0.7
    assert any("5b" in r and "tqdm/tqdm" in r for r in by["5d"].risks), "dropping rich now breaks two pieces"
    assert by["5e"] == before.decisions[2], "an uninvolved piece is untouched"
    assert before.decisions[0].pick == "tqdm/tqdm", "the input is not changed"


def test_the_judge_is_asked_three_times_only_when_something_might_merge(ctx):
    judge = Judge({("Textualize/rich", "5b"): 3})
    merge(ctx, judge)
    assert len(judge.prompts) == 3
    judge = Judge({("Textualize/rich", "5b"): 1})
    _, result, _ = merge(ctx, judge)
    assert len(judge.prompts) == 1 and not result.changes


@pytest.mark.parametrize(("votes", "moves"), [([3, 3, 3], True), ([3, 3, 2], True), ([3, 2, 2], False), ([2, 3, 2], False)])
def test_two_of_three_must_say_it_does_exactly_this_job(ctx, votes, moves):
    _, result, _ = merge(ctx, Judge({("Textualize/rich", "5b"): votes}))
    assert bool(result.changes) is moves


def test_the_prompt_does_not_say_what_was_picked(ctx):
    judge = Judge({})
    merge(ctx, judge)
    assert "pick" not in judge.prompts[0].lower() and "depend" not in judge.prompts[0].lower()


@pytest.mark.parametrize("quote", ["It replaces tqdm completely.", "", "It can", "a"])
def test_a_quote_that_is_not_in_the_readme_counts_as_no(ctx, quote):
    _, result, _ = merge(ctx, Judge({("Textualize/rich", "5b"): 3}, quote=quote))
    assert not result.changes and "quote" in result.ratings[0].rejected


def test_a_readme_that_claims_everything_is_ignored(ctx):
    ctx.cfg["merge"]["max_pieces"] = 1
    by, result, _ = merge(ctx, Judge({("Textualize/rich", "5b"): 3, ("Textualize/rich", "5e"): 3}))
    assert not result.changes and by["5b"].pick == "tqdm/tqdm"
    assert any("Textualize/rich" in n for n in result.notes)


@pytest.mark.parametrize("mode", [Mode.COPY, Mode.ADAPT, Mode.REFERENCE, Mode.BUILD])
def test_only_dependencies_move_or_take_over(ctx, mode):
    for who in ("5b", "5d"):
        _, result, _ = merge(ctx, Judge({("Textualize/rich", "5b"): 3}), modes={who: mode})
        assert not result.changes


def test_another_language_is_never_asked_about(ctx):
    judge = Judge({("Textualize/rich", "5b"): 3})
    ps = [piece("5b", SizeClass.SMALL_FOCUSED, language="swift"), piece("5d", SizeClass.SMALL_FOCUSED),
          piece("5e", SizeClass.SMALL_FOCUSED, language="go")]
    _, result, _ = merge(ctx, judge, pieces=ps)
    assert not judge.prompts and not result.changes


def test_the_star_floor_of_the_new_piece_counts(ctx):
    big = [piece("5b", SizeClass.BIG_STANDARD), piece("5d", SizeClass.SMALL_FOCUSED), piece("5e", SizeClass.SMALL_FOCUSED)]
    _, result, _ = merge(ctx, Judge({("Textualize/rich", "5b"): 3}), pieces=big)
    assert result.changes
    ps, sc, rr, dr = plan(ctx, pieces=big)
    ctx.db.upsert_repo(Repo(id=rid("Textualize/rich"), full_name="Textualize/rich", stars=600, license_spdx="MIT",
                            language="Python", pushed_at="2026-12-01T00:00:00Z"))
    _, result = merge_decisions(ctx, ps, sc, rr, dr)
    assert not result.changes, "600 stars is enough for a small piece, not for a big one"


def test_license_and_package_rules_still_hold(ctx):
    gpl = read("Textualize/rich", spdx="GPL-3.0", lc=LicenseClass.STRONG_COPYLEFT, pkgs={"pypi": "rich"})
    unproven = read("Textualize/rich", pkgs={"pypi": "rich"}, status="wrong")
    for r in (gpl, unproven):
        r.readme_excerpt = README
        _, result, _ = merge(ctx, Judge({("Textualize/rich", "5b"): 3}), reads={"Textualize/rich": r})
        assert not result.changes


def test_a_pick_that_verify_flagged_takes_nothing_over(ctx):
    ps, sc, rr, dr = plan(ctx)
    dr.decisions[1].rule_trace.append(RuleStep(rule="verify: transitive copyleft", effect="pulls in x"))
    ctx.llm = Judge({("Textualize/rich", "5b"): 3})
    assert not merge_decisions(ctx, ps, sc, rr, dr)[1].changes


@pytest.mark.parametrize("fail_on", [0, 1, 2])
def test_a_failed_call_means_no_merges(ctx, fail_on):
    by, result, before = merge(ctx, Judge({("Textualize/rich", "5b"): 3}, fail_on=fail_on))
    assert not result.changes and any("no judge today" in n for n in result.notes)
    assert list(by.values()) == before.decisions


def test_without_a_judge_nothing_merges(ctx):
    ps, sc, rr, dr = plan(ctx)  # the ctx fixture has no LLM
    out, result = merge_decisions(ctx, ps, sc, rr, dr)
    assert out == dr and not result.changes and any("LLM" in n for n in result.notes)


@pytest.mark.parametrize("junk", [{}, {"ratings": None}, {"ratings": ["x", {"repo": "Textualize/rich"},
                                  {"repo": "no/such", "piece": "5b", "score": 3, "quote": QUOTE},
                                  {"repo": "Textualize/rich", "piece": "5b", "score": "lots", "quote": QUOTE}]}])
def test_junk_answers_merge_nothing(ctx, junk):
    judge = Judge({})
    judge.complete_json = lambda *a, **k: junk
    assert not merge(ctx, judge)[1].changes


def test_a_piece_moves_only_if_that_saves_a_dependency(ctx):
    """a and b share R, c and d share S, and each does everything the other does. Whatever the solver makes of the
    ties, a piece never leaves a repo that stays in the plan."""
    names = {"a": "z/r", "b": "z/r", "c": "a/s", "d": "a/s", "e": "m/t"}
    for name in set(names.values()):
        ctx.db.upsert_repo(Repo(id=rid(name), full_name=name, stars=30_000, license_spdx="MIT", language="Python",
                                pushed_at="2026-12-01T00:00:00Z"))
    reads = {n: read(n, pkgs={"pypi": n[2:]}) for n in set(names.values())}
    for r in reads.values():
        r.readme_excerpt = README
    ps = PieceSet(plan_title="T", pieces=[piece(p, SizeClass.SMALL_FOCUSED) for p in names])
    sc = ScoreResult(weights={}, pieces=[PieceScores(piece_id=p, scores=[cand(n, 0.8, pid=p)]) for p, n in names.items()])
    ds = DecisionResult(decisions=[Decision(piece_id=p, mode=Mode.DEPEND, pick=n, pick_repo_id=rid(n), reason="x",
                                            license_consequence="") for p, n in names.items()])
    for ratings in ({("a/s", "a"): 3, ("z/r", "c"): 3},                          # no repo can go
                    {("a/s", "a"): 3, ("z/r", "e"): 3, ("a/s", "b"): 2},         # r stays for b and takes e
                    {("a/s", "a"): 3, ("a/s", "b"): 3, ("z/r", "c"): 3, ("z/r", "d"): 3}):  # either one can go
        ctx.llm = Judge(ratings)
        out, result = merge_decisions(ctx, ps, sc, ReadResult(reports=list(reads.values())), ds)
        kept = {d.pick for d in out.decisions}
        assert all(names[c.piece_id] not in kept and c.shared_with for c in result.changes)
        assert result.dependencies_after == len(kept) == 3 - len({c.before for c in result.changes})
        assert bool(result.changes) is (len(ratings) > 2)


def test_undo_puts_every_decision_back(ctx):
    ps, sc, rr, dr = plan(ctx)
    ctx.llm = Judge({("Textualize/rich", "5b"): 3})
    out, result = merge_decisions(ctx, ps, sc, rr, dr)
    assert out != dr and undo_merges(out, result) == dr
    assert undo_merges(dr, result) == dr, "also when the merged decisions were never saved"


# --- in a run ------------------------------------------------------------------


@pytest.fixture
def merged_run(ctx, tmp_path, monkeypatch):
    """A finished run with three dependencies, and a judge that says rich does 5b."""
    from puzzle import pipeline, verify
    from puzzle.models import PieceSearch, SearchResult, VerifyResult
    from puzzle.runstore import RunStore

    asked = []

    def fake_verify(c, decisions, reads, pieces=None):
        asked.append(sorted(d.pick for d in decisions.decisions if d.mode == Mode.DEPEND))
        return VerifyResult(packages=[PackageCheck(piece_id=d.piece_id, ecosystem="pypi", package=d.pick)
                                      for d in decisions.decisions if d.mode == Mode.DEPEND])

    monkeypatch.setattr(verify, "verify", fake_verify)
    monkeypatch.setattr(pipeline, "_reads", lambda c, s: s.load("read"))
    store = RunStore.create(tmp_path / "runs", "cli-tool")
    for stage, obj in zip(("pieces", "score", "read", "decide"), plan(ctx), strict=True):
        store.save(stage, obj)
    store.save("search", SearchResult(strategy_set="t", pieces=[PieceSearch(piece_id=p, strategies=[], candidates=[]) for p in ("5b", "5d", "5e")]))
    ctx.llm = Judge({("Textualize/rich", "5b"): 3})
    store.asked = asked
    return ctx, store


def _picks(store):
    return [d.pick for d in store.load("decide").decisions]


def test_a_merge_is_saved_checked_again_and_reported(merged_run):
    from puzzle.pipeline import stage_merge, stage_report, stage_verify

    ctx, store = merged_run
    stage_verify(ctx, store)
    stage_merge(ctx, store)
    assert _picks(store) == ["Textualize/rich", "Textualize/rich", "scrapinghub/dateparser"]
    assert "tqdm/tqdm" not in store.asked[-1], "what is left is checked again"
    assert "tqdm" not in {p.package for p in store.load("verify").packages}
    stage_report(ctx, store)
    text = store.file("REPORT.md").read_text()
    assert "## Shared dependencies" in text and "tqdm/tqdm" in text and QUOTE in text


def test_rerunning_any_stage_starts_from_the_original_decisions(merged_run):
    from puzzle.pipeline import stage_merge, stage_verify

    ctx, store = merged_run
    before = json.loads(store.file("decisions.json").read_text())
    stage_verify(ctx, store)
    stage_merge(ctx, store)
    once = store.file("decisions.json").read_text()
    stage_merge(ctx, store)
    assert store.file("decisions.json").read_text() == once, "merging twice is the same as once"
    stage_verify(ctx, store)
    assert json.loads(store.file("decisions.json").read_text()) == before and not store.has("merge")


def test_deciding_again_forgets_the_merge(merged_run, monkeypatch):
    from puzzle import decide as decide_mod
    from puzzle.pipeline import stage_decide, stage_merge

    ctx, store = merged_run
    fresh = store.load("decide")
    stage_merge(ctx, store)
    monkeypatch.setattr(decide_mod, "decide", lambda *a, **k: fresh)
    stage_decide(ctx, store)
    assert not store.has("merge") and _picks(store)[0] == "tqdm/tqdm"


def test_it_is_off_until_switched_on(merged_run):
    from puzzle.pipeline import run_all

    assert load_config()["merge"]["enabled"] is False
    ctx, store = merged_run
    ctx.cfg["merge"]["enabled"] = False
    said = []
    run_all(ctx, store, start_at="verify", log=said.append)
    off = {n: store.file(n).read_text() for n in ("decisions.json", "REPORT.md")}
    assert not ctx.llm.prompts and not store.has("merge") and "merge" not in " ".join(said)
    assert "Shared dependencies" not in off["REPORT.md"]
    ctx.cfg["merge"]["enabled"] = True
    run_all(ctx, store, start_at="verify", log=said.append)
    assert store.has("merge") and _picks(store)[0] == "Textualize/rich"
    ctx.cfg["merge"]["enabled"] = False
    run_all(ctx, store, start_at="merge", log=said.append)
    assert store.file("decisions.json").read_text() == off["decisions.json"] and not store.has("merge")
