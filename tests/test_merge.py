"""One dependency for several pieces (merge.py). No network; the judge is a stub."""

import json
import re

import pytest
from test_decide import cand as plain_cand
from test_decide import piece, read, rid

from puzzle.config import PROJECT_ROOT, load_config
from puzzle.merge import merge_decisions, undo_merges
from puzzle.models import (
    Decision,
    DecisionResult,
    Gate,
    LicenseClass,
    Mode,
    PackageCheck,
    PieceScores,
    PieceSet,
    ReadResult,
    Repo,
    RuleStep,
    ScorePart,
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
                 "quote": self.quote[min(n, len(self.quote) - 1)] if isinstance(self.quote, list) else self.quote}
                for (r, p), s in self.ratings.items()]
        return {"ratings": rows}


def cand(name, total, rating=2.0, **kw):
    """A candidate the fit judge gave `rating` of 3 for this piece, long before anyone thought of merging."""
    c = plain_cand(name, total, **kw)
    if rating is not None:
        c.parts[0].evidence["llm_rating"] = rating
    return c


def plan(ctx, *, repos=None, pieces=None, modes=None, reads=None, cands=None):
    """5b progress bars -> tqdm, 5d tables -> rich, 5e dates -> dateparser. Each piece's search also found the other
    two repos, and they fit well enough to reuse. `cands` replaces what a piece found: {piece: [candidate]}."""
    picks = {"5b": "tqdm/tqdm", "5d": "Textualize/rich", "5e": "scrapinghub/dateparser"}
    pieces = pieces or [piece(p, SizeClass.SMALL_FOCUSED) for p in picks]
    for name in picks.values():
        ctx.db.upsert_repo(Repo(id=rid(name), full_name=name, stars=30_000, license_spdx="MIT", language="Python",
                                pushed_at="2026-12-01T00:00:00Z", **(repos or {}).get(name, {})))
    scores = ScoreResult(weights={}, pieces=[PieceScores(piece_id=p, scores=[
        cand(n, 0.8, pid=p), *(cands or {}).get(p, [cand(o, 0.4, fit=0.55, pid=p) for o in picks.values() if o != n])])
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
    assert by["5b"].confidence == by["5d"].confidence == 0.7, "no surer than the piece it shares with"
    assert any("5b" in r and "tqdm/tqdm" in r for r in by["5d"].risks), "dropping rich now breaks two pieces"
    assert "Shares Textualize/rich with 5d. If it falls short here, go back to tqdm/tqdm." in by["5b"].risks and "5d" in by["5b"].reason and "tqdm/tqdm" in by["5b"].reason
    assert by["5b"].allowed_modes == [Mode.DEPEND, Mode.COPY, Mode.ADAPT, Mode.REFERENCE], "rich's, not tqdm's"
    assert [by[p].rule_trace[-1].effect for p in ("5b", "5d")] == ["tqdm/tqdm -> Textualize/rich: one dependency less", "also takes over 5b"]
    assert by["5e"] == before.decisions[2], "an uninvolved piece is untouched"
    assert before.decisions[0].pick == "tqdm/tqdm", "the input is not changed"


def test_the_judge_is_asked_three_times_only_when_something_might_merge(ctx):
    judge = Judge({("Textualize/rich", "5b"): 3})
    merge(ctx, judge)
    assert len(judge.prompts) == 3
    judge = Judge({("Textualize/rich", "5b"): 1})
    _, result, _ = merge(ctx, judge)
    assert len(judge.prompts) == 1 and not result.changes


@pytest.mark.parametrize(("votes", "moves"), [([3, 3, 3], True), ([3, 3, 2], True), ([2, 3, 3], True), ([3, 2, 2], False),
                                              ([2, 3, 2], False), ([1, 3, 3], False)])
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


def test_one_pass_without_a_real_quote_counts_as_a_no(ctx):
    _, result, _ = merge(ctx, Judge({(RICH, "5b"): 3}, quote=[QUOTE, "It replaces tqdm completely.", QUOTE]))
    assert not result.changes and result.ratings[0].rating == 2.0


@pytest.mark.parametrize("quote", ["progress bars for long", "it can  also SHOW\ncontinuously updated"])
def test_a_short_quote_in_other_spacing_is_still_a_quote(ctx, quote):
    assert merge(ctx, Judge({(RICH, "5b"): 3}, quote=quote))[1].changes


def test_only_the_part_of_the_readme_that_was_shown_can_be_quoted(ctx):
    ctx.cfg["merge"]["readme_chars"] = README.index("It can also")
    judge = Judge({(RICH, "5b"): 3})
    _, result, _ = merge(ctx, judge)
    assert not result.changes and QUOTE not in judge.prompts[0] and "Rich draws tables" in judge.prompts[0]


def test_names_with_spaces_around_them_are_understood(ctx):
    assert merge(ctx, Judge({(f" {RICH.upper()} ", " 5b\n"): 3}))[1].changes


@pytest.mark.parametrize(("other", "moves"), [(None, True), (1, True), (2, False), (3, False)])
def test_which_ratings_count_as_a_claim(ctx, other, moves):
    """With at most one other piece allowed: rated high for just that one is fine, and "a small part" is no claim."""
    ctx.cfg["merge"]["max_pieces"] = 1
    assert bool(merge(ctx, Judge({(RICH, "5b"): 3, **({(RICH, "5e"): other} if other else {})}))[1].changes) is moves


@pytest.mark.parametrize(("tqdm", "stays"), [(0.9, "tqdm/tqdm"), (0.7, "Textualize/rich")])
def test_of_two_that_do_both_jobs_the_better_one_stays(ctx, tqdm, stays):
    both = read("tqdm/tqdm", pkgs={"pypi": "tqdm"})
    both.readme_excerpt = README
    ps, sc, rr, dr = plan(ctx, reads={"tqdm/tqdm": both})
    sc.pieces[0].scores[0].total = tqdm
    sc.pieces[1].scores[1].total = sc.pieces[0].scores[1].total = 0.4
    ctx.llm = Judge({(RICH, "5b"): 3, ("tqdm/tqdm", "5d"): 3})
    assert {c.after for c in merge_decisions(ctx, ps, sc, rr, dr)[1].changes} == {stays}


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


RICH = "Textualize/rich"


def found(**kw):
    """What 5b's search found besides its own pick: rich, as described."""
    return {"5b": [cand(RICH, **{"total": 0.4, "fit": 0.55, "pid": "5b", **kw})]}


@pytest.mark.parametrize(("cands", "why"), [
    ({"5b": []}, "its search never found rich"),
    ({"5b": [cand("some/other", 0.4, fit=0.55, pid="5b")]}, "it found something else"),
    (found(fit=0.34), "rich fits too badly"),
    (found(total=0.24), "rich scores too low"),
    (found(eligible=False), "a hard gate dropped rich: archived, a fork, a template"),
    (found(allowed=[Mode.COPY, Mode.REFERENCE]), "too few stars for a dependency of this size"),
    (found(flags=["superseded"]), "rich says something newer replaces it"),
    (found(rating=1), "the fit judge said it does a small part of the job"),
    (found(rating=1.99), "not quite most of it"),
    (found(rating=None), "nobody judged the fit: rules only, or the LLM gave no answer"),
    (found(rating="3"), "a file edited by hand"),
])
def test_a_piece_only_moves_to_a_repo_its_own_search_and_rules_allow(ctx, cands, why):
    judge = Judge({(RICH, "5b"): 3})
    by, result, _ = merge(ctx, judge, cands=cands)
    assert not result.changes and by["5b"].pick == "tqdm/tqdm", why
    assert not any("5b" in p.split("===")[0] for p in judge.prompts), "the judge isn't even asked"


def test_the_star_floor_of_the_new_piece_counts(ctx):
    """100 stars where 500 are asked: under a quarter is too few for a dependency, and the quarter is a setting."""
    few = found(gates=[Gate(name="star_floor", hard=False, passed=False)])
    few["5b"][0].parts.append(ScorePart(name="popularity", value=0.1, weight=0, evidence={"stars": 100, "floor": 500}))
    assert not merge(ctx, Judge({(RICH, "5b"): 3}), cands=few)[1].changes
    ctx.cfg["score"]["floor_mode_ratio"] = 0.1
    assert merge(ctx, Judge({(RICH, "5b"): 3}), cands=few)[1].changes


def test_the_warnings_about_the_kept_library_come_along(ctx):
    ps, sc, rr, dr = plan(ctx, cands=found(flags=["stale"]))
    dr.decisions[1].install_note = "unconfirmed: check it"
    ctx.llm = Judge({(RICH, "5b"): 3})
    moved = merge_decisions(ctx, ps, sc, rr, dr)[0].decisions[0]
    assert any("No recent pushes" in r for r in moved.risks) and moved.install_note == "unconfirmed: check it"


def test_the_bar_is_the_one_in_the_config(ctx):
    exactly = found(total=0.25, fit=0.35)
    assert merge(ctx, Judge({(RICH, "5b"): 3}), cands=exactly)[1].changes
    ctx.cfg["decide"]["min_fit_to_reuse"] = 0.36
    assert not merge(ctx, Judge({(RICH, "5b"): 3}), cands=exactly)[1].changes
    ctx.cfg["decide"].update(min_fit_to_reuse=0.35, min_total_to_reuse=0.26)
    assert not merge(ctx, Judge({(RICH, "5b"): 3}), cands=exactly)[1].changes
    ctx.cfg["decide"]["min_total_to_reuse"] = 0.25
    ctx.cfg["merge"]["min_fit_rating"] = 2.5
    assert not merge(ctx, Judge({(RICH, "5b"): 3}), cands=exactly)[1].changes


def test_a_library_that_talks_its_way_into_the_search_takes_nothing_over(ctx):
    """Real case from the second review. The date library's description names every job, so each search finds it and
    its totals clear both bars. The fit judge saw through it (1 of 3); the merge judge believed the README (3/3/3)."""
    boast = read("scrapinghub/dateparser", pkgs={"pypi": "dateparser"})
    boast.readme_excerpt = README
    stuffed = [cand("scrapinghub/dateparser", 0.26, fit=0.4, rating=1)]
    ratings = {("scrapinghub/dateparser", p): 3 for p in ("5b", "5d")}
    by, result, before = merge(ctx, Judge(ratings), reads={"scrapinghub/dateparser": boast}, cands={"5b": stuffed, "5d": stuffed})
    assert not result.changes and list(by.values()) == before.decisions


def test_a_readme_with_invented_sections_takes_nothing_over(ctx):
    """dateparser's README claims progress bars and tables too, and the judge believes all of it."""
    boast = read("scrapinghub/dateparser", pkgs={"pypi": "dateparser"})
    boast.readme_excerpt = README
    ratings = {("scrapinghub/dateparser", "5b"): 3, ("scrapinghub/dateparser", "5d"): 3}
    low = [cand("scrapinghub/dateparser", 0.4, fit=0.29)]
    by, result, before = merge(ctx, Judge(ratings), reads={"scrapinghub/dateparser": boast}, cands={"5b": [], "5d": low})
    assert not result.changes and list(by.values()) == before.decisions


def rich_read(**kw):
    r = read(RICH, **{"pkgs": {"pypi": "rich"}, **kw})
    r.readme_excerpt = README
    return r


def test_license_and_package_rules_still_hold(ctx):
    bad = [rich_read(spdx="GPL-3.0", lc=LicenseClass.STRONG_COPYLEFT), rich_read(status="wrong"), rich_read(pkgs={})]
    for r in bad:
        _, result, _ = merge(ctx, Judge({(RICH, "5b"): 3}), reads={RICH: r})
        assert not result.changes
    ps, sc, rr, dr = plan(ctx)
    rr.reports = [r for r in rr.reports if r.full_name != RICH]
    assert not merge_decisions(ctx, ps, sc, rr, dr)[1].changes, "nobody read it"


@pytest.mark.parametrize("said", ["malware: MAL-2026-1 (version 14.0)", "deprecated: use something else"])
def test_what_the_registry_said_since_counts(ctx, said):
    """The reads can be newer than the decisions: a repo that turned out to be malware takes nothing over."""
    r = rich_read()
    r.registry = {"pypi:rich": said}
    judge = Judge({(RICH, "5b"): 3})
    by, result, _ = merge(ctx, judge, reads={RICH: r})
    assert not result.changes and by["5b"].pick == "tqdm/tqdm"
    r.registry = {"npm:rich": said}
    assert merge(ctx, judge, reads={RICH: r})[1].changes, "another package of the repo isn't the one installed"


def test_a_pick_and_a_takeover_go_through_the_same_rules(ctx, monkeypatch):
    from puzzle import decide as decide_mod

    asked = []
    real = decide_mod.rules_for
    monkeypatch.setattr(decide_mod, "rules_for", lambda c, p, s, *a: asked.append((p.id, s.full_name)) or real(c, p, s, *a))
    ps, sc, rr, dr = plan(ctx)
    decide_mod.decide(ctx, ps, sc, rr, use_llm=False)
    assert ("5b", RICH) in asked
    asked.clear()
    ctx.llm = Judge({(RICH, "5b"): 3})
    merge_decisions(ctx, ps, sc, rr, dr)
    assert ("5b", RICH) in asked


SAVED = PROJECT_ROOT / "runs/20261216-004548-music-mapper-handwritten"


def test_music_mapper_merges_nothing_whatever_the_judge_says(ctx):
    """3d is Swift only and moved to the npm package antvis/G6 once. A real run, with a judge that says yes to all."""
    from puzzle.runstore import RunStore

    store = RunStore(SAVED)
    ps, sc, rr, dr = (store.load(s) for s in ("pieces", "score", "read", "decide"))
    picks = {d.pick for d in dr.decisions if d.mode == Mode.DEPEND}
    assert "antvis/G6" in picks and next(p for p in ps.pieces if p.id == "3d").language == "swift"
    for r in rr.reports:
        r.readme_excerpt = README
        ctx.db.upsert_repo(Repo(id=r.repo_id, full_name=r.full_name, stars=90_000, license_spdx="MIT", pushed_at="2026-12-01T00:00:00Z"))
    ctx.llm = Judge({(r, p.id): 3 for r in picks for p in ps.pieces})
    ctx.cfg["merge"]["max_pieces"] = 99
    out, result = merge_decisions(ctx, ps, sc, rr, dr)
    assert not result.changes and out.decisions == dr.decisions


def test_a_pick_that_verify_flagged_takes_nothing_over(ctx):
    ps, sc, rr, dr = plan(ctx)
    dr.decisions[1].rule_trace.append(RuleStep(rule="verify: transitive copyleft", effect="pulls in x"))
    ctx.llm = Judge({(RICH, "5b"): 3})
    assert not merge_decisions(ctx, ps, sc, rr, dr)[1].changes


def test_a_repo_that_verify_flagged_in_any_piece_takes_nothing_over(ctx):
    """5d and 5e both use rich, and verify marked only one of them."""
    ps, sc, rr, dr = plan(ctx)
    e = dr.decisions[2]
    e.pick, e.pick_repo_id = RICH, rid(RICH)
    dr.decisions[1].rule_trace.append(RuleStep(rule="verify: package identity", effect="x"))
    ctx.llm = Judge({(RICH, "5b"): 3})
    assert not merge_decisions(ctx, ps, sc, rr, dr)[1].changes


@pytest.mark.parametrize("who", ["5b", "5d"])
def test_a_problem_in_either_piece_undoes_the_merge(ctx, who):
    from puzzle.models import VerifyChange

    seen = []

    def check(plan):
        seen.append([d.pick for d in plan.decisions])
        return [VerifyChange(piece_id=who, before="depend", after="reference", why="is broken")] if RICH == plan.decisions[0].pick else []

    ps, sc, rr, dr = plan(ctx)
    ctx.llm = Judge({(RICH, "5b"): 3})
    out, result = merge_decisions(ctx, ps, sc, rr, dr, check)
    assert not result.changes and out.decisions == dr.decisions and len(seen) == 2
    assert result.notes == [f"{RICH} was left out: the check after merging found that it is broken"]


def test_the_kept_library_is_as_sure_as_before(ctx):
    ps, sc, rr, dr = plan(ctx)
    dr.decisions[0].confidence, dr.decisions[1].confidence = 0.2, 0.9
    ctx.llm = Judge({(RICH, "5b"): 3})
    by = {d.piece_id: d for d in merge_decisions(ctx, ps, sc, rr, dr)[0].decisions}
    assert (by["5b"].confidence, by["5d"].confidence) == (0.2, 0.9)


def test_a_moved_piece_leaves_what_verify_said_about_its_old_library_behind(ctx):
    ps, sc, rr, dr = plan(ctx)
    old = dr.decisions[0]
    old.confidence = 0.4  # capped, because tqdm pulls in a GPL package
    old.rule_trace += [RuleStep(rule="1 reuse threshold", effect="fine"), RuleStep(rule="verify: transitive copyleft", effect="pulls in gplthing")]
    old.risks.append("pulls in gplthing 1.0")
    old.license_consequence += " Transitively pulls in gplthing 1.0"
    ctx.llm = Judge({(RICH, "5b"): 3})
    out, result = merge_decisions(ctx, ps, sc, rr, dr)
    new = out.decisions[0]
    assert new.pick == RICH and "gplthing" not in new.model_dump_json()
    assert [r.rule for r in new.rule_trace] == ["1 reuse threshold", "merge"]
    assert new.confidence == 0.7, "the cap was about tqdm"
    assert undo_merges(out, result) == dr


def test_the_same_package_for_both_pieces_or_nothing(ctx):
    """rich is on npm and PyPI here. The JavaScript piece installs another package, so sharing saves nothing there,
    and the Python piece gets the Python command."""
    both = rich_read(pkgs={"npm": "rich-js", "pypi": "rich"})
    ps, sc, rr, dr = plan(ctx, reads={RICH: both})
    ps.pieces[2].language = "javascript"
    e = dr.decisions[2]
    e.pick, e.pick_repo_id, e.install_hint = RICH, rid(RICH), "npm install rich-js"
    dr.decisions = [e, *dr.decisions[:2]]
    ctx.llm = Judge({(RICH, "5b"): 3})
    out, result = merge_decisions(ctx, ps, sc, rr, dr)
    moved = next(d for d in out.decisions if d.piece_id == "5b")
    assert moved.pick == RICH and moved.install_hint == "uv add rich"


@pytest.mark.parametrize("fail_on", [0, 1, 2])
def test_a_failed_call_means_no_merges(ctx, fail_on):
    by, result, before = merge(ctx, Judge({("Textualize/rich", "5b"): 3}, fail_on=fail_on))
    assert not result.changes and any("no judge today" in n for n in result.notes)
    assert list(by.values()) == before.decisions


def test_without_a_judge_nothing_merges(ctx):
    from puzzle.llm import NoLLM

    ctx.llm = NoLLM()
    ps, sc, rr, dr = plan(ctx)
    out, result = merge_decisions(ctx, ps, sc, rr, dr)
    assert out.decisions == dr.decisions and not result.changes and result.notes == ["not checked: this needs the LLM"]
    assert not ctx.llm_log.asked


def said(**kw):
    return {"repo": RICH, "piece": "5b", "score": 3, "quote": QUOTE, **kw}


def without(key):
    return {k: v for k, v in said().items() if k != key}


JUNK = [[], "x", None, {}, {"ratings": None}, {"ratings": 5}, {"ratings": {"a": 1}}, {"ratings": "x"}, {"ratings": ["x"]}, {"ratings": [None]},
        *({"ratings": [said(score=s)]} for s in (10, 4, -1, "3", "lots", None, 2.5, True, [3], float("inf"))),
        *({"ratings": [said(), without(k)]} for k in ("repo", "piece", "score", "quote")),
        *({"ratings": [said(), said(**{k: 7})]} for k in ("repo", "piece", "quote")),
        {"ratings": [said(), said(piece="5e", score=10)]}]


@pytest.mark.parametrize("junk", JUNK, ids=lambda j: str(j)[:60])
@pytest.mark.parametrize("when", [0, 1, 2])
def test_an_answer_of_the_wrong_shape_is_a_failed_rating(ctx, junk, when):
    """No merge, no crash, not kept in the cache, and the reader is told."""
    from puzzle.llm import CachedLLM

    judge = Judge({(RICH, "5b"): 3})
    good = judge.complete_json
    judge.complete_json = lambda *a, **k: junk if len(judge.prompts) == when and not judge.prompts.append("") else good(*a, **k)
    ctx.llm = CachedLLM(judge, ctx.db)
    ps, sc, rr, dr = plan(ctx)
    out, result = merge_decisions(ctx, ps, sc, rr, dr)
    assert not result.changes and out.decisions == dr.decisions
    assert any(n.startswith("not checked: the LLM failed") for n in result.notes) and ctx.llm_log.failed
    judge.complete_json = good
    assert merge_decisions(ctx, ps, sc, rr, dr)[1].changes, "asked again, not answered from the cache"


def test_an_old_bad_answer_in_the_cache_is_thrown_out(ctx):
    from puzzle.llm import CachedLLM

    ctx.llm = CachedLLM(Judge({(RICH, "5b"): 3}), ctx.db)
    ps, sc, rr, dr = plan(ctx)
    assert merge_decisions(ctx, ps, sc, rr, dr)[1].changes
    ctx.db.execute("UPDATE http_cache SET body=? WHERE url LIKE '%cover-s1'", (json.dumps({"ratings": [said(score=10)]}),))
    assert not merge_decisions(ctx, ps, sc, rr, dr)[1].changes
    assert merge_decisions(ctx, ps, sc, rr, dr)[1].changes


def test_ratings_nobody_asked_for_change_nothing(ctx):
    judge = Judge({(RICH, "5b"): 3, ("no/such", "5b"): 3, (RICH, "9z"): 3, (RICH, "5d"): 3})
    _, result, _ = merge(ctx, judge)
    assert [(r.full_name, r.piece_id) for r in result.ratings] == [(RICH, "5b")] and len(result.changes) == 1


def test_two_ratings_for_the_same_pair_count_as_the_lower_one(ctx):
    for rows in ([said(), said(score=1)], [said(score=1), said()]):
        judge = Judge({})
        judge.complete_json = lambda *a, rows=rows, **k: {"ratings": rows}
        _, result, _ = merge(ctx, judge)
        assert not result.changes and result.ratings[0].passes == [1]


def test_too_many_combinations_merge_nothing_and_say_so(ctx):
    ctx.cfg["merge"]["max_steps"] = 1
    by, result, before = merge(ctx, Judge({(RICH, "5b"): 3}))
    assert not result.changes and list(by.values()) == before.decisions
    assert any("too many" in n for n in result.notes) and result.dependencies_after == 3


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
    sc = ScoreResult(weights={}, pieces=[PieceScores(piece_id=p, scores=[
        cand(n, 0.8, pid=p), *(cand(o, 0.4, fit=0.55, pid=p) for o in reads if o != n)]) for p, n in names.items()])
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
        """Finds what the test put in `store.problems`: {repo: a GPL package it pulls in, or a function of the picks}."""
        picks = {d.piece_id: d.pick for d in decisions.decisions if d.mode == Mode.DEPEND}
        asked.append(sorted(picks.values()))
        out = VerifyResult()
        for repo in dict.fromkeys(picks.values()):
            bad = store.problems.get(repo)
            bad = bad(set(picks.values())) if callable(bad) else bad
            pids = [q for q, n in picks.items() if n == repo]
            out.packages.append(PackageCheck(piece_id=pids[0], piece_ids=pids, ecosystem="pypi", package=repo.split("/")[1],
                                             flagged=[f"{bad} 1.0: GPL-3.0 (strong_copyleft)"] if bad else []))
        return out

    monkeypatch.setattr(verify, "verify", fake_verify)
    monkeypatch.setattr(pipeline, "_reads", lambda c, s: s.load("read"))
    store = RunStore.create(tmp_path / "runs", "cli-tool")
    for stage, obj in zip(("pieces", "score", "read", "decide"), plan(ctx), strict=True):
        store.save(stage, obj)
    store.save("search", SearchResult(strategy_set="t", pieces=[PieceSearch(piece_id=p, strategies=[], candidates=[]) for p in ("5b", "5d", "5e")]))
    ctx.llm = Judge({("Textualize/rich", "5b"): 3})
    store.asked, store.problems = asked, {}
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


def test_merging_starts_from_a_checked_plan(merged_run):
    """decide, then merge: verify never ran, and rich turns out to pull in a GPL package."""
    from puzzle.pipeline import stage_merge

    ctx, store = merged_run
    store.problems[RICH] = "gplthing"
    result = stage_merge(ctx, store)
    assert store.asked[0] == ["Textualize/rich", "scrapinghub/dateparser", "tqdm/tqdm"], "before anything is merged"
    assert not result.changes and _picks(store)[0] == "tqdm/tqdm"
    assert any("gplthing" in r for r in store.load("decide").decisions[1].risks)


def test_a_library_that_verify_took_out_is_no_host(merged_run):
    from puzzle.pipeline import stage_merge

    ctx, store = merged_run
    ctx.cfg["verify"]["transitive_copyleft"] = "block"
    store.problems[RICH] = "gplthing"
    assert not stage_merge(ctx, store).changes
    assert [d.mode for d in store.load("decide").decisions] == [Mode.DEPEND, Mode.REFERENCE, Mode.DEPEND]
    assert store.asked == [["Textualize/rich", "scrapinghub/dateparser", "tqdm/tqdm"], ["scrapinghub/dateparser", "tqdm/tqdm"]], \
        "what remains is checked again, and once is enough when nothing merges"


def test_verify_forgets_changes_to_decisions_that_are_gone(merged_run):
    """verify.json lists a change to 5b, and the decision for 5b was made anew since: it carries no mark."""
    from puzzle.models import VerifyChange, VerifyResult
    from puzzle.pipeline import stage_verify

    ctx, store = merged_run
    store.save("verify", VerifyResult(changes=[VerifyChange(piece_id="5b", before="depend", after="adapt", why="old news")]))
    stage_verify(ctx, store)
    assert not store.load("verify").changes


@pytest.mark.parametrize("policy", ["warn", "block"])
def test_a_problem_found_after_merging_undoes_that_merge(merged_run, policy):
    """The second check finds something in rich the first one missed. The finding reaches the piece that keeps rich."""
    from puzzle.pipeline import stage_merge, stage_report, stage_verify

    ctx, store = merged_run
    ctx.cfg["verify"]["transitive_copyleft"] = policy
    stage_verify(ctx, store)
    plain = store.load("decide").decisions
    store.asked.clear()
    store.problems[RICH] = lambda picks: "gplthing" if len(store.asked) > 1 else None
    result = stage_merge(ctx, store)
    now = store.load("decide").decisions
    assert not result.changes and result.dependencies_after == result.dependencies_before == 3
    assert [now[0], now[2]] == [plain[0], plain[2]], "tqdm is back, dateparser was never touched"
    assert any("gplthing" in r for r in now[1].risks) and now[1].mode == (Mode.DEPEND if policy == "warn" else Mode.REFERENCE)
    assert any(RICH in n and "gplthing" in n for n in result.notes)
    assert "tqdm/tqdm" in store.asked[-1], "the plan as it ended up was checked"
    assert [c.piece_id for c in store.load("verify").changes] == ["5d"]
    stage_report(ctx, store)
    assert "instead of" not in store.file("REPORT.md").read_text().split("## Shared dependencies")[1].split("## ")[0]


def test_a_problem_in_another_library_reaches_its_decision_and_the_merge_stays(merged_run):
    from puzzle.pipeline import stage_merge, stage_verify

    ctx, store = merged_run
    store.problems["scrapinghub/dateparser"] = lambda picks: "gplthing" if "tqdm/tqdm" not in picks else None
    assert [c.piece_id for c in stage_merge(ctx, store).changes] == ["5b"]
    assert any("gplthing" in r for r in store.load("decide").decisions[2].risks)
    assert [c.piece_id for c in store.load("verify").changes] == ["5e"]
    stage_verify(ctx, store)
    assert _picks(store)[0] == "tqdm/tqdm" and any("gplthing" in r for r in store.load("decide").decisions[2].risks)


def test_a_run_merged_before_merges_had_an_id_can_be_undone(merged_run):
    from puzzle.pipeline import stage_merge, stage_verify

    ctx, store = merged_run
    stage_verify(ctx, store)
    before = json.loads(store.file("decisions.json").read_text())
    stage_merge(ctx, store)
    for name, key in (("decisions.json", "merge"), ("merge.json", "id")):
        d = json.loads(store.file(name).read_text())
        assert d.pop(key)
        store.file(name).write_text(json.dumps(d))
    stage_verify(ctx, store)
    assert json.loads(store.file("decisions.json").read_text()) == before


def test_calls_are_counted_once(merged_run, monkeypatch):
    """The second check runs inside the merge stage: its calls belong to that stage only."""
    from puzzle import verify
    from puzzle.pipeline import stage_merge

    ctx, store = merged_run
    real = verify.verify

    def calls(c, *a, **k):
        c.fetcher._account("core", False, 0)
        return real(c, *a, **k)

    monkeypatch.setattr(verify, "verify", calls)
    stage_merge(ctx, store)
    stats = store.meta().stats
    assert len(store.asked) == 2 and (stats["verify"].core_calls, stats["merge"].core_calls) == (1, 1)


def test_one_bad_merge_does_not_undo_a_good_one(merged_run):
    from puzzle.pipeline import stage_merge

    ctx, store = merged_run
    ps, sc, rr, dr = (store.load(s) for s in ("pieces", "score", "read", "decide"))
    # a fourth piece on arrow, which dateparser covers
    ctx.db.upsert_repo(Repo(id=rid("arrow-py/arrow"), full_name="arrow-py/arrow", stars=30_000, license_spdx="MIT", language="Python"))
    ps.pieces.append(piece("5f", SizeClass.SMALL_FOCUSED))
    sc.pieces.append(PieceScores(piece_id="5f", scores=[cand("arrow-py/arrow", 0.8, pid="5f"),
                                                        cand("scrapinghub/dateparser", 0.4, fit=0.55, pid="5f")]))
    rr.reports.append(read("arrow-py/arrow", pkgs={"pypi": "arrow"}))
    rr.reports[2].readme_excerpt = README
    dr.decisions.append(dr.decisions[0].model_copy(update={"piece_id": "5f", "pick": "arrow-py/arrow",
                                                           "pick_repo_id": rid("arrow-py/arrow"), "install_hint": "uv add arrow"}))
    for stage, obj in (("pieces", ps), ("score", sc), ("read", rr), ("decide", dr)):
        store.save(stage, obj)
    ctx.llm = Judge({(RICH, "5b"): 3, ("scrapinghub/dateparser", "5f"): 3})
    assert len(stage_merge(ctx, store).changes) == 2
    store.problems[RICH] = lambda picks: "gplthing" if "arrow-py/arrow" not in picks else None  # only seen after merging
    result = stage_merge(ctx, store)
    assert [(c.piece_id, c.after) for c in result.changes] == [("5f", "scrapinghub/dateparser")]
    assert _picks(store) == ["tqdm/tqdm", RICH, "scrapinghub/dateparser", "scrapinghub/dateparser"]
    assert any("gplthing" in r for r in store.load("decide").decisions[1].risks)
    assert (result.dependencies_before, result.dependencies_after) == (4, 3)


def test_the_report_forgets_what_the_dropped_library_pulled_in(merged_run):
    from puzzle.pipeline import stage_merge, stage_report, stage_verify

    ctx, store = merged_run
    store.problems["tqdm/tqdm"] = store.problems["scrapinghub/dateparser"] = "gplthing"
    stage_verify(ctx, store)
    stage_report(ctx, store)
    assert "`5b`: depend → depend (review): pulls in gplthing" in store.file("REPORT.md").read_text()
    checked = store.file("decisions.json").read_text()
    stage_merge(ctx, store)
    stage_report(ctx, store)
    assert [c.piece_id for c in store.load("verify").changes] == ["5e"], "what is still in the plan is still reported"
    for name in ("REPORT.md", "VERIFY.md"):
        lines = [x for x in store.file(name).read_text().splitlines() if "gplthing" in x]
        assert lines and not any("5b" in x for x in lines), name
    stage_verify(ctx, store)
    stage_report(ctx, store)
    assert store.file("decisions.json").read_text() == checked, "and it is back when the library is"
    assert any("5b" in x for x in store.file("REPORT.md").read_text().splitlines() if "gplthing" in x)


# --- a run cut off half way ------------------------------------------------------


class Cut(BaseException):
    """The process dies here."""


def cut_at(monkeypatch, n):
    """From now on, the nth change to the disk stops everything: a write leaves half a file, a rename or a delete
    doesn't happen. Returns a counter."""
    from pathlib import Path

    seen = [0]
    real = Path.write_text

    def hit():
        seen[0] += 1
        return seen[0] == n

    def write_text(self, text, *a, **k):
        if hit():
            real(self, text[: len(text) // 2], *a, **k)
            raise Cut
        return real(self, text, *a, **k)

    monkeypatch.setattr(Path, "write_text", write_text)
    for name in ("replace", "rename", "unlink"):
        real_op = getattr(Path, name)

        def op(self, *a, real_op=real_op, **k):
            if hit():
                raise Cut
            return real_op(self, *a, **k)

        monkeypatch.setattr(Path, name, op)
    return seen


@pytest.mark.parametrize("stage", ["merge", "merge again", "verify", "decide", "decide the same"])
def test_a_run_cut_off_anywhere_can_go_on(merged_run, monkeypatch, stage):
    """Whatever change to the disk was the last one: the report tells what the decisions say, and going back or on
    gives the same as a run that was never cut off."""
    import shutil

    from puzzle import decide as decide_mod
    from puzzle.pipeline import stage_decide, stage_merge, stage_report, stage_verify

    ctx, store = merged_run
    stage_verify(ctx, store)
    fresh = store.load("decide")
    if stage == "decide":  # deciding again gives another pick for a piece the merge touched
        fresh.decisions[1] = fresh.decisions[1].model_copy(update={"reason": "decided again", "confidence": 0.6})
    monkeypatch.setattr(decide_mod, "decide", lambda *a, **k: fresh.model_copy(deep=True))
    apart = store.file("decisions.json").read_text()
    if stage != "merge":
        stage_merge(ctx, store)
    together = store.file("decisions.json").read_text()
    start = store.dir.with_name("start")
    shutil.copytree(store.dir, start)
    go = {"merge": stage_merge, "merge again": stage_merge, "verify": stage_verify}.get(stage, stage_decide)
    n, cut = 0, True
    while cut:
        n += 1
        shutil.rmtree(store.dir)
        shutil.copytree(start, store.dir)
        with monkeypatch.context() as m:
            cut_at(m, n)
            try:
                go(ctx, store)
                cut = False
            except Cut:
                pass
        was = store.file("decisions.json").read_text()
        redone = "decided again" in was
        moved = _picks(store)[0] == RICH
        stage_report(ctx, store)
        assert ("instead of" in store.file("REPORT.md").read_text()) is moved, n
        if store.has("verify"):
            assert {p.package for p in store.load("verify").packages} == {x.split("/")[1] for x in _picks(store)}, n
        stage_verify(ctx, store)
        back = json.loads(store.file("decisions.json").read_text())
        assert not store.has("merge") and _picks(store)[0] == "tqdm/tqdm", n
        assert (back["decisions"][1]["reason"] == "decided again") is redone, f"{n}: old decisions came back"
        if not redone:
            assert back["decisions"] == json.loads(apart)["decisions"], n
        stage_merge(ctx, store)
        assert _picks(store)[0] == RICH and store.load("merge").changes, n
        if not redone and stage != "merge":
            assert json.loads(store.file("decisions.json").read_text())["decisions"] == json.loads(together)["decisions"], n
    assert n > 4, "it did write something"


def test_a_merge_file_about_other_decisions_is_ignored(merged_run, tmp_path, monkeypatch):
    """decisions.json was replaced after the merge, and merge.json stayed."""
    from puzzle.pipeline import stage_merge, stage_report, stage_verify

    ctx, store = merged_run
    stage_verify(ctx, store)
    other = store.load("decide")
    other.decisions[1].reason = "decided again"
    stage_merge(ctx, store)
    store.save("decide", other)
    stage_report(ctx, store)
    assert "Shared dependencies" not in store.file("REPORT.md").read_text()
    stage_verify(ctx, store)
    assert store.load("decide").decisions[1].reason == "decided again" and not store.has("merge")


def test_a_merge_that_changed_nothing_belongs_to_its_decisions_too(merged_run):
    from puzzle.pipeline import stage_merge, stage_report, stage_verify

    ctx, store = merged_run
    ctx.llm = Judge({})
    stage_verify(ctx, store)
    before = store.file("decisions.json").read_text()
    stage_merge(ctx, store)
    stage_report(ctx, store)
    assert "No dependency in this plan does another piece's whole job." in store.file("REPORT.md").read_text()
    stage_verify(ctx, store)
    assert store.file("decisions.json").read_text() == before


# --- the warning about a failed call ---------------------------------------------


def test_a_failed_merge_call_is_only_news_while_it_matters(merged_run):
    from puzzle.pipeline import run_all, run_warnings, stage_merge

    ctx, store = merged_run
    good = ctx.llm

    def fail():
        ctx.llm = Judge({(RICH, "5b"): 3}, fail_on=0)
        stage_merge(ctx, store)
        assert any("LLM failed in merge" in w for w in run_warnings(store))

    fail()
    ctx.llm = good
    stage_merge(ctx, store)
    assert not run_warnings(store), "it worked this time"
    fail()
    pieces = store.load("pieces")
    for p, lang in zip(pieces.pieces, ("python", "go", "swift"), strict=True):
        p.language = lang
    saved = store.file("pieces.json").read_text()
    store.save("pieces", pieces)
    stage_merge(ctx, store)
    assert not run_warnings(store), "nothing left to ask"
    store.file("pieces.json").write_text(saved)
    for start in ("verify", "merge"):
        fail()
        ctx.cfg["merge"]["enabled"] = False
        said = []
        run_all(ctx, store, start_at=start, log=said.append)
        assert not run_warnings(store) and "WARNING" not in " ".join(said), "merging is off"
        ctx.cfg["merge"]["enabled"] = True


def test_switching_off_clears_what_is_left_of_either_file(merged_run):
    """An earlier version deleted merge.json and left the warning. And a merge that had nothing to ask leaves no warning."""
    from puzzle.pipeline import run_all, run_warnings, stage_merge

    ctx, store = merged_run
    ctx.cfg["merge"]["enabled"] = False
    ctx.llm = Judge({(RICH, "5b"): 3}, fail_on=0)
    stage_merge(ctx, store)
    store.file("merge.json").unlink()
    run_all(ctx, store, start_at="merge", log=lambda _: None)
    assert not run_warnings(store)
    scores = store.load("score")
    for p in scores.pieces:
        p.scores = p.scores[:1]
    store.save("score", scores)
    stage_merge(ctx, store)
    assert store.has("merge") and "merge" not in store.meta().llm
    run_all(ctx, store, start_at="merge", log=lambda _: None)
    assert not store.has("merge") and "Shared dependencies" not in store.file("REPORT.md").read_text()


def test_deciding_again_drops_the_warning_too(merged_run, monkeypatch):
    from puzzle import decide as decide_mod
    from puzzle.pipeline import run_warnings, stage_decide, stage_merge

    ctx, store = merged_run
    fresh = store.load("decide")
    ctx.llm = Judge({(RICH, "5b"): 3}, fail_on=0)
    stage_merge(ctx, store)
    monkeypatch.setattr(decide_mod, "decide", lambda *a, **k: fresh)
    stage_decide(ctx, store)
    assert not run_warnings(store)


# --- the report ------------------------------------------------------------------


def test_everything_from_outside_is_escaped(ctx):
    from puzzle.merge import merge_markdown
    from puzzle.models import MergeChange, MergeResult

    evil = "**x** <img src=x> [a](http://b) `c` | # d"
    assert "whole job" not in merge_markdown(MergeResult(notes=["not checked: this needs the LLM"])), "nobody looked"
    change = MergeChange(piece_id=f"p{evil}", before=f"b{evil}", after=f"a{evil}", shared_with=[f"s{evil}"], rating=3, quote=f"q{evil}")
    for text in (merge_markdown(MergeResult(changes=[change])), merge_markdown(MergeResult(notes=[f"n{evil}"]))):
        outside_code = re.sub(r"(`+)(?!`).*?(?<!`)\1(?!`)", "", text)
        for raw in ("<img", "[a](", "x** <", "\n# d"):
            assert raw not in outside_code, (raw, text)
        assert "img" in text, "shown, not dropped"
