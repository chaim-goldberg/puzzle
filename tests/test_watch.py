"""puzzle watch: snapshots of tracked repos and the report of what changed (synthetic GitHub)."""

import json
import re
from datetime import datetime

import pytest
from typer.testing import CliRunner

from conftest import put_fixture
from puzzle.cli import app
from puzzle.db import Database
from puzzle.models import (
    CandidateScore,
    Decision,
    DecisionResult,
    Mode,
    Piece,
    PieceScores,
    PieceSet,
    QuerySet,
    ScoreResult,
    SizeClass,
)
from puzzle.net import Response
from puzzle.runstore import RunStore
from puzzle.series import Series
from puzzle.watch import (
    add_repos,
    add_run,
    backfill,
    parse_version,
    remove,
    report,
    snapshot,
    subject,
    tracked,
)

API = "https://api.github.com"
D1, D2, D3 = "2026-12-01T09:00:00+00:00", "2026-12-08T09:00:00+00:00", "2026-12-15T09:00:00+00:00"
RUN = "20261201-080000-demo"


def repo_json(rid, name, **over):
    return {"id": rid, "full_name": name, "stargazers_count": 1000, "forks_count": 50, "open_issues_count": 7,
            "license": {"spdx_id": "MIT"}, "archived": False, "disabled": False, "default_branch": "main",
            "pushed_at": "2026-11-28T10:00:00Z", "created_at": "2020-01-01T00:00:00Z"} | over


def put_repo(ctx, rid, name, *, release="v1.2.0", released="2026-11-20T00:00:00Z", earlier=(), status=200, drop=(),
             **over):
    """GitHub's answers about one repo, as of now. release=None: no releases. earlier: (tag, date) of older ones."""
    data = repo_json(rid, name, **over)
    for k in drop:
        del data[k]
    put_fixture(ctx.fx, f"{API}/repositories/{rid}", data if status == 200 else {"message": "Not Found"}, status)
    put_fixture(ctx.fx, f"{API}/repos/{name}", data if status == 200 else {"message": "Not Found"}, status)
    put_fixture(ctx.fx, f"{API}/repositories/{rid}/releases/latest",
                {"tag_name": release, "published_at": released} if release else {"message": "Not Found"},
                200 if release else 404)
    listed = ([(release, released)] if release else []) + list(earlier)
    put_fixture(ctx.fx, f"{API}/repositories/{rid}/releases?per_page=30", [
        {"tag_name": t, "published_at": d, "draft": False, "prerelease": "rc" in t} for t, d in listed])


def stored(db, at, *repos, url=f"{API}/search/repositories?q=x", body=None):
    """A GitHub answer the evidence store kept from an earlier day. repos: repo_json(...)."""
    key = f"GET {url} {at}"
    db.cache_put(key, url, 200, {}, json.dumps({"items": list(repos)}) if body is None else body, 168)
    db.execute("UPDATE http_cache SET fetched_at=? WHERE key=?", (datetime.fromisoformat(at).timestamp(), key))


def unplug(ctx, rid):
    """No answer about this repo any more."""
    for f in list(ctx.fx.iterdir()):
        if json.loads(f.read_text())["key"].startswith(f"GET {API}/repositories/{rid}"):
            f.unlink()


def track(ctx, *repos):
    for rid, name in repos:
        put_repo(ctx, rid, name)
    added, failed = add_repos(ctx, [n for _, n in repos])
    assert added == [n for _, n in repos] and not failed


def values(ctx, rid):
    return {m: o.value for m, o in Series(ctx.db).state(subject(rid)).items()}


def section(md, title):
    """The text under one `## title` heading ('' if the report has no such section)."""
    m = re.search(rf"^## {re.escape(title)}[^\n]*\n(.*?)(?=^## |\Z)", md, re.S | re.M)
    return m.group(1) if m else ""


def make_run(ctx, tmp_path, picks, scored=()):
    """A saved run. picks: (piece id, title, mode, pick (id, name) or None, runner-up or None). scored: (id, name)."""
    st = RunStore(tmp_path / RUN)
    st.dir.mkdir(exist_ok=True)
    st.save("pieces", PieceSet(plan_title="Demo", pieces=[
        Piece(id=p, title=t, size=SizeClass.SMALL_FOCUSED, queries=QuerySet(short="x")) for p, t, *_ in picks]))
    st.save("decide", DecisionResult(decisions=[Decision(
        piece_id=p, mode=mode, pick=pick and pick[1], pick_repo_id=pick and pick[0], runner_up=ru and ru[1],
        runner_up_repo_id=ru and ru[0], reason="r", license_consequence="c") for p, _, mode, pick, ru in picks]))
    st.save("score", ScoreResult(weights={}, created_at=D1, pieces=[PieceScores(piece_id="p", scores=[
        CandidateScore(piece_id="p", repo_id=i, full_name=n) for i, n in scored])]))
    return st


# -- tracking ----------------------------------------------------------------


def test_add_list_remove_and_removing_keeps_history(synth_ctx):
    track(synth_ctx, (1, "a/one"), (2, "b/two"))
    snapshot(synth_ctx, at=D1)
    assert [(r.repo_id, r.name) for r in tracked(synth_ctx.db)] == [(1, "a/one"), (2, "b/two")]
    assert remove(synth_ctx.db, ["A/One", "never/added"]) == ["a/one"]
    assert [r.repo_id for r in tracked(synth_ctx.db)] == [2]
    assert values(synth_ctx, 1)["stars"] == 1000


def test_add_refuses_what_is_not_a_repo_name(synth_ctx):
    put_fixture(synth_ctx.fx, f"{API}/repos/no/such", {"message": "Not Found"}, 404)
    added, failed = add_repos(synth_ctx, ["../../etc", "a/b?x=1", "a/..", "no/such"])
    assert added == [] and [n for n, _ in failed] == ["../../etc", "a/b?x=1", "a/..", "no/such"]


def test_add_run_tracks_every_pick_and_runner_up_without_a_call(synth_ctx, tmp_path):
    run = make_run(synth_ctx, tmp_path, [("tempo", "Estimate BPM", Mode.DEPEND, (1, "a/one"), (2, "b/two")),
                                         ("pad", "Left-pad", Mode.BUILD, None, (1, "a/one"))])
    assert add_run(synth_ctx, run) == ["a/one", "b/two"]
    one = tracked(synth_ctx.db)[0]
    assert [(u.piece_id, u.role, u.mode, u.other) for u in one.uses] == [
        ("tempo", "pick", "depend", "b/two"), ("pad", "runner-up", "build", "")]
    # the run was decided again: what it no longer recommends is dropped
    run = make_run(synth_ctx, tmp_path, [("tempo", "Estimate BPM", Mode.DEPEND, (2, "b/two"), None)])
    add_run(synth_ctx, run)
    assert [r.name for r in tracked(synth_ctx.db)] == ["b/two"]


# -- snapshots ---------------------------------------------------------------


def test_snapshot_records_every_fact_under_one_time(synth_ctx):
    track(synth_ctx, (1, "a/one"))
    res = snapshot(synth_ctx, at=D1)
    assert (res.at, res.read, res.failures) == (D1, 1, [])
    assert values(synth_ctx, 1) == {
        "status": 200, "name": "a/one", "stars": 1000, "forks": 50, "open_issues": 7, "license": "MIT",
        "archived": 0, "disabled": 0, "default_branch": "main", "pushed_at": "2026-11-28T10:00:00Z",
        "release_tag": "v1.2.0", "release_at": "2026-11-20T00:00:00Z"}
    assert Series(synth_ctx.db).times(metric="stars") == [D1]


def test_snapshot_goes_past_the_cache(synth_ctx):
    track(synth_ctx, (1, "a/one"))  # add_repos caches the repo call
    synth_ctx.gh.get_repo(1)
    snapshot(synth_ctx, at=D1)
    put_repo(synth_ctx, 1, "a/one", stargazers_count=1010)
    snapshot(synth_ctx, at=D2)
    assert values(synth_ctx, 1)["stars"] == 1010
    assert synth_ctx.db.get_repo(1).stars == 1010  # the evidence store gets the fresh facts too


def test_two_snapshots_on_one_day_are_both_kept_and_the_report_looks_past_the_first(synth_ctx):
    track(synth_ctx, (1, "a/one"))
    snapshot(synth_ctx, at=D1)
    put_repo(synth_ctx, 1, "a/one", stargazers_count=1100)
    snapshot(synth_ctx, at="2026-12-08T09:00:00+00:00")
    put_repo(synth_ctx, 1, "a/one", stargazers_count=1101)
    second = snapshot(synth_ctx, at="2026-12-08T09:00:00+00:00")  # even in the same second
    assert second.at == "2026-12-08T09:00:01+00:00"
    assert [o.value for o in Series(synth_ctx.db).window(subject(1), "stars")] == [1000, 1100, 1101]
    md = report(synth_ctx)
    assert "2026-12-01" in md and "+101" in md


def test_missing_fields_and_failed_calls_record_nothing(synth_ctx):
    synth_ctx.fetcher.retries = 0
    track(synth_ctx, (1, "a/one"))
    snapshot(synth_ctx, at=D1)
    put_repo(synth_ctx, 1, "a/one", drop=("stargazers_count", "license", "archived"))
    put_fixture(synth_ctx.fx, f"{API}/repositories/1/releases/latest", "oops", 502)
    res = snapshot(synth_ctx, at=D2)
    assert res.failures == [("a/one", "latest release: HTTP 502")]
    s = Series(synth_ctx.db)
    for metric in ("stars", "license", "archived", "release_tag"):
        assert s.latest(subject(1), metric).at == D1
    md = report(synth_ctx)
    assert "nothing needs a look" in md.lower() and "`a/one` (latest release)" in md


def test_network_failure_halfway_keeps_what_was_read_and_never_looks_like_a_change(synth_ctx):
    track(synth_ctx, (1, "a/one"), (2, "b/two"), (3, "c/three"))
    snapshot(synth_ctx, at=D1)
    put_repo(synth_ctx, 1, "a/one", stargazers_count=1200)
    unplug(synth_ctx, 2)
    unplug(synth_ctx, 3)
    res = snapshot(synth_ctx, at=D2)
    assert res.read == 1 and [n for n, _ in res.failures] == ["b/two", "c/three"]
    assert values(synth_ctx, 2)["stars"] == 1000 and values(synth_ctx, 2)["status"] == 200
    md = report(synth_ctx)
    unread = next(line for line in md.splitlines() if "read" in line and "`b/two`" in line)
    assert "`c/three`" in unread and "`a/one`" not in unread
    assert not section(md, "Gone")


def test_snapshot_stops_early_when_nothing_answers(synth_ctx):
    track(synth_ctx, *[(i, f"o/r{i}") for i in range(1, 7)])

    class Down:
        calls = 0

        def request(self, method, url, headers, body):
            Down.calls += 1
            return Response(599, {}, "network error", url)

    synth_ctx.fetcher.transport, synth_ctx.fetcher.retries = Down(), 0
    res = snapshot(synth_ctx, at=D1)
    assert res.read == 0 and len(res.failures) == 6 and Down.calls == synth_ctx.cfg["watch"]["stop_after_failures"]
    assert Series(synth_ctx.db).times() == []


# -- report: what changed ----------------------------------------------------


def two_snapshots(ctx, after, *, rid=1, name="a/one", before=None):
    put_repo(ctx, rid, name, **(before or {}))
    add_repos(ctx, [name])
    snapshot(ctx, at=D1)
    put_repo(ctx, rid, after.pop("name", name), **after)
    snapshot(ctx, at=D2)
    return report(ctx)


def test_nothing_tracked_no_snapshot_and_one_snapshot_all_say_so(synth_ctx):
    assert "puzzle watch add" in report(synth_ctx)
    track(synth_ctx, (1, "a/one"))
    assert "puzzle watch snapshot" in report(synth_ctx)
    snapshot(synth_ctx, at=D1)
    md = report(synth_ctx)
    assert "only one snapshot so far (2026-12-01)" in md.lower() and "`a/one`" in md
    assert "## " not in md.replace("## Where things stand", "")


def test_renamed_same_id_new_name(synth_ctx):
    md = two_snapshots(synth_ctx, {"name": "a/uno"})
    s = section(md, "Renamed or moved")
    assert "`a/one`" in s and "[`a/uno`](https://github.com/a/uno)" in s and "same owner" in s
    assert not section(md, "Gone") and len(tracked(synth_ctx.db)) == 1


def test_moved_to_another_owner_says_so_and_a_change_of_case_is_nothing(synth_ctx):
    assert "new owner" in section(two_snapshots(synth_ctx, {"name": "corp/one"}), "Renamed or moved")
    put_repo(synth_ctx, 1, "Corp/One")
    snapshot(synth_ctx, at=D3)
    assert not section(report(synth_ctx), "Renamed or moved")


def test_gone_then_back(synth_ctx):
    md = two_snapshots(synth_ctx, {"status": 404})
    assert "`a/one`" in section(md, "Gone") and "404" in section(md, "Gone")
    assert values(synth_ctx, 1)["stars"] == 1000  # the 404 recorded a status, not zeros
    put_repo(synth_ctx, 1, "a/one", stargazers_count=1001)
    snapshot(synth_ctx, at=D3)
    md = report(synth_ctx)
    assert not section(md, "Gone") and "2026-12-08" in section(md, "Back")
    # looking over the whole period it was there at both ends, but the gap still shows
    assert "2026-12-08" in section(report(synth_ctx, since="2026-12-01"), "Back")


def test_still_gone_is_not_news_again(synth_ctx):
    two_snapshots(synth_ctx, {"status": 404})
    snapshot(synth_ctx, at=D3)
    md = report(synth_ctx)
    assert not section(md, "Gone") and re.search(r"gone from GitHub.*`a/one`", md)


def test_gone_but_the_name_belongs_to_another_repo_now(synth_ctx):
    track(synth_ctx, (1, "a/one"))
    snapshot(synth_ctx, at=D1)
    put_repo(synth_ctx, 99, "a/one")
    put_fixture(synth_ctx.fx, f"{API}/repositories/1", {"message": "Not Found"}, 404)
    snapshot(synth_ctx, at=D2)
    assert "different repo" in section(report(synth_ctx), "Gone")


def test_archived_names_the_piece_it_affects_and_the_runner_up(synth_ctx, tmp_path):
    put_repo(synth_ctx, 1, "a/one")
    put_repo(synth_ctx, 2, "b/two")
    add_run(synth_ctx, make_run(synth_ctx, tmp_path, [
        ("tempo", "Estimate BPM", Mode.DEPEND, (1, "a/one"), (2, "b/two"))]))
    snapshot(synth_ctx, at=D1)
    put_repo(synth_ctx, 1, "a/one", archived=True)
    snapshot(synth_ctx, at=D2)
    s = section(report(synth_ctx), "Archived")
    assert "Picked as a dependency for “Estimate BPM” in the demo plan" in s and "`b/two`" in s
    put_repo(synth_ctx, 1, "a/one")
    snapshot(synth_ctx, at=D3)
    assert "unarchived" in section(report(synth_ctx), "Back")


def test_license_change_says_what_it_does_to_reuse(synth_ctx, tmp_path):
    put_repo(synth_ctx, 1, "a/one")
    add_run(synth_ctx, make_run(synth_ctx, tmp_path, [("tempo", "Estimate BPM", Mode.DEPEND, (1, "a/one"), None)]))
    snapshot(synth_ctx, at=D1)
    put_repo(synth_ctx, 1, "a/one", license={"spdx_id": "AGPL-3.0"})
    snapshot(synth_ctx, at=D2)
    s = section(report(synth_ctx), "License changed")
    assert "`MIT`" in s and "`AGPL-3.0`" in s and "reference only" in s
    assert "demo plan chose depend, which our policy no longer allows" in s


@pytest.mark.parametrize(("before", "after", "says"), [
    ({"spdx_id": "MIT"}, None, "no license"),
    ({"spdx_id": "MIT"}, {"spdx_id": "NOASSERTION"}, "can't identify"),
    (None, {"spdx_id": "NOASSERTION"}, "can't identify"),
    (None, {"spdx_id": "MIT"}, "`MIT`"),
    ({"spdx_id": "MIT"}, {"spdx_id": "Apache-2.0"}, "reuse rules stay the same"),
])
def test_no_license_and_unidentified_license_are_different_things(synth_ctx, before, after, says):
    assert says in section(two_snapshots(synth_ctx, {"license": after}, before={"license": before}), "License changed")


def test_no_license_twice_is_no_change(synth_ctx):
    md = two_snapshots(synth_ctx, {"license": None}, before={"license": None})
    assert not section(md, "License changed")


def test_went_quiet_only_when_it_crosses_the_line(synth_ctx):
    # last push 2025-12-05: under 12 months on Dec 1, over on Dec 8
    md = two_snapshots(synth_ctx, {"pushed_at": "2025-12-05T00:00:00Z"}, before={"pushed_at": "2025-12-05T00:00:00Z"})
    assert "2025-12-05" in section(md, "Went quiet")
    snapshot(synth_ctx, at=D3)
    md = report(synth_ctx)
    assert not section(md, "Went quiet") and re.search(r"no push in over 12 months.*`a/one`", md)


@pytest.mark.parametrize(("tag", "parsed"), [
    ("v2.0.0", ("", 2, 0, 0)), ("2.1", ("", 2, 1, 0)), ("v3", ("", 3, 0, 0)), ("librosa-0.11.0", ("librosa-", 0, 11, 0)),
    ("@antv/g6@5.0.1", ("@antv/g6@", 5, 0, 1)), ("nightly", None), ("v4.0.0-rc.1", None), ("", None), (None, None)])
def test_parse_version(tag, parsed):
    assert parse_version(tag) == parsed


@pytest.mark.parametrize(("before", "after", "major"), [
    ("v1.9.3", "v2.0.0", True), ("v1.9.3", "v1.10.0", False), ("v1.9.3", "v2.0.1", True),
    ("2025.4", "2026.1", False), ("v25.1.0", "v26.1.0", False),  # years, not major versions
    ("core@1.4.0", "docs@2.0.0", False),  # another package of the same monorepo
    (None, "v1.0.0", False), ("v2.0.0", "v1.9.9", False)])
def test_new_major_release(synth_ctx, before, after, major):
    md = two_snapshots(synth_ctx, {"release": after, "released": "2026-12-05T00:00:00Z"}, before={"release": before})
    assert bool(section(md, "New major release")) is major
    assert f"`{after}`" in md


def test_star_jump_needs_both_its_own_pace_and_the_group_to_be_beaten(synth_ctx):
    repos = [(i, f"o/r{i}") for i in range(1, 8)]
    track(synth_ctx, *repos)
    snapshot(synth_ctx, at=D1)
    for rid, name in repos:  # 1,000 stars in ~7 years is ~3 a week
        put_repo(synth_ctx, rid, name, stargazers_count=1500 if rid == 1 else 1004)
    snapshot(synth_ctx, at=D2)
    s = section(report(synth_ctx), "Unusual star change")
    assert "`o/r1`" in s and "+500" in s and "worth a look" in s and "o/r2" not in s
    assert "typical tracked repo grew 0.4%" in s and "`v1.2.0`" in s  # the figures to judge it by
    assert not re.search(r"fake|bought|fraud|cheat", s, re.I)


def test_no_star_jump_when_the_whole_group_moves(synth_ctx):
    repos = [(i, f"o/r{i}") for i in range(1, 8)]
    track(synth_ctx, *repos)
    snapshot(synth_ctx, at=D1)
    for rid, name in repos:
        put_repo(synth_ctx, rid, name, stargazers_count=1500)
    snapshot(synth_ctx, at=D2)
    assert not section(report(synth_ctx), "Unusual star change")


def test_star_jump_measured_against_recorded_history_when_there_is_enough(synth_ctx):
    track(synth_ctx, (1, "a/one"))
    for at, stars in ((D1, 1000), ("2026-12-20T09:00:00+00:00", 2000), ("2026-12-27T09:00:00+00:00", 2400)):
        put_repo(synth_ctx, 1, "a/one", stargazers_count=stars)
        snapshot(synth_ctx, at=at)
    # 57 a day is far over its 7-year average, but it was already gaining 53 a day
    assert not section(report(synth_ctx), "Unusual star change")


def test_star_loss(synth_ctx):
    s = section(two_snapshots(synth_ctx, {"stargazers_count": 900}), "Unusual star change")
    assert "-100" in s and "10%" in s and "worth a look" in s


def test_repo_text_cannot_break_the_report(synth_ctx, tmp_path):
    evil = "v9`|<img src=x onerror=1>](http://evil) @someone\u202e\x1b[31m"
    put_repo(synth_ctx, 1, "a/one")
    add_run(synth_ctx, make_run(synth_ctx, tmp_path, [
        ("p", "Title | <script>x</script> [a](b)", Mode.DEPEND, (1, "a/one"), None)]))
    snapshot(synth_ctx, at=D1)
    put_repo(synth_ctx, 1, "a/one", release=evil, released="2026-12-05T00:00:00Z", default_branch="x|<b>")
    snapshot(synth_ctx, at=D2)
    md = report(synth_ctx)
    outside_code = re.sub(r"`[^`\n]*`", "", md)
    assert "<script" not in md and "<img" not in outside_code and "<b>" not in outside_code
    assert "@someone" not in outside_code and "\x1b" not in md and "\u202e" not in md
    header, row = (next(ln for ln in md.splitlines() if ln.startswith(p)) for p in ("| Repo", "| [`a/one`]"))
    assert len(re.findall(r"(?<!\\)\|", row)) == header.count("|")


def test_an_odd_repo_name_is_never_linked(synth_ctx):
    md = two_snapshots(synth_ctx, {"name": "a/x](http://evil"})
    assert "](http://evil)" not in re.sub(r"`[^`\n]*`", "", md)


def test_a_date_that_is_not_one_is_never_stored(synth_ctx):
    track(synth_ctx, (1, "a/one"))
    put_repo(synth_ctx, 1, "a/one", pushed_at="soon", released="later")
    res = snapshot(synth_ctx, at=D1)
    assert [n for n, _ in res.failures] == ["a/one"]
    assert not {"pushed_at", "release_at", "release_tag"} & values(synth_ctx, 1).keys()


def test_every_repo_is_counted_once_also_when_new_or_unread(synth_ctx):
    track(synth_ctx, (1, "a/one"), (2, "b/two"))
    snapshot(synth_ctx, at=D1)
    track(synth_ctx, (3, "c/three"))
    put_repo(synth_ctx, 1, "a/one", archived=True)
    unplug(synth_ctx, 2)
    snapshot(synth_ctx, at=D2)
    track(synth_ctx, (4, "d/four"))  # after the snapshot
    md = report(synth_ctx)
    assert "4 repos" in md and "**1 needs a look**" in md and "1 seen for the first time" in md and "2 not read" in md
    assert "`d/four`" in md and "`b/two`" in md


def test_a_snapshot_of_other_repos_is_no_snapshot(synth_ctx):
    track(synth_ctx, (1, "a/one"))
    snapshot(synth_ctx, at=D1)
    remove(synth_ctx.db, ["a/one"])
    track(synth_ctx, (2, "b/two"))
    assert "puzzle watch snapshot" in report(synth_ctx)


def test_since_must_be_before_the_last_snapshot(synth_ctx):
    track(synth_ctx, (1, "a/one"))
    snapshot(synth_ctx, at=D1)
    with pytest.raises(ValueError, match="2026-12-01"):
        report(synth_ctx, since="2026-12-20")


# -- backfill ----------------------------------------------------------------


def test_backfill_records_stored_answers_under_the_time_they_were_fetched(synth_ctx, tmp_path):
    run = make_run(synth_ctx, tmp_path, [], scored=[(1, "a/one"), (2, "b/two"), (1, "a/one"), (3, "c/unknown")])
    stored(synth_ctx.db, "2026-11-10T08:00:00+00:00", repo_json(1, "a/old", stargazers_count=800), repo_json(9, "not/scored"))
    stored(synth_ctx.db, D1, repo_json(1, "a/one", stargazers_count=900),
           repo_json(2, "b/two", license=None, archived=True, stargazers_count=None))
    stored(synth_ctx.db, D2, url=f"{API}/repos/b/two", body=json.dumps(repo_json(2, "b/two", archived=True)))
    # other calls, and answers nobody can read, are passed over
    stored(synth_ctx.db, D2, url=f"{API}/repos/b/two/releases", body=json.dumps([repo_json(3, "c/unknown")]))
    stored(synth_ctx.db, D3, url=f"{API}/repos/c/unknown", body="<html>")
    res = backfill(synth_ctx, run)
    assert res.repos == 2 and res.skipped == ["c/unknown"]
    s = Series(synth_ctx.db)
    assert [(o.at, o.value, o.source) for o in s.window(subject(1), "stars")] == [
        ("2026-11-10T08:00:00+00:00", 800, "github:search"), (D1, 900, "github:search")]
    assert values(synth_ctx, 1) == {"name": "a/one", "stars": 900, "forks": 50, "open_issues": 7, "license": "MIT", "archived": 0,
                                    "disabled": 0, "default_branch": "main", "pushed_at": "2026-11-28T10:00:00Z"}
    assert [(o.at, o.value, o.source) for o in s.window(subject(2), "stars")] == [(D2, 1000, "github:repo")]
    assert s.state(subject(2), D1)["license"].value is None and values(synth_ctx, 2)["archived"] == 1
    assert values(synth_ctx, 3) == {} and s.subjects("github:repo:9") == []
    assert backfill(synth_ctx, run).new == 0  # harmless twice


def test_report_from_a_stored_answer_to_the_first_snapshot(synth_ctx, tmp_path):
    put_repo(synth_ctx, 1, "a/one", stargazers_count=1000)
    run = make_run(synth_ctx, tmp_path, [("tempo", "Estimate BPM", Mode.DEPEND, (1, "a/one"), None)], scored=[(1, "a/one")])
    stored(synth_ctx.db, D1, repo_json(1, "a/one", stargazers_count=900))
    add_run(synth_ctx, run)
    backfill(synth_ctx, run)
    assert "puzzle watch snapshot" in report(synth_ctx)  # history alone is not a snapshot
    snapshot(synth_ctx, at=D2)
    md = report(synth_ctx)
    assert "2026-12-01 to 2026-12-08" in md and "+100" in md
    assert "2026-12-01 to 2026-12-08" in report(synth_ctx, since="2026-12-05")  # the date the numbers are from


@pytest.mark.parametrize(("release", "earlier", "was"), [
    ("v4.0.1", [("v4.0.0", "2026-12-03"), ("v3.14.7", "2026-11-28"), ("v3.14.6", "2026-08-30")], "v3.14.7"),
    ("v4.0.552", [("v4.0.551", "2026-12-04"), ("v4.0.540", "2026-11-28")], None),
    ("v4.0.1", [("v3.9.9", "2026-11-29"), ("v4.0.0", "2026-11-20")], None),  # 3.9.9 was a fix for the old line
    ("v4.0.0", [("v4.0.0-rc1", "2026-11-29"), ("v3.1.0", "2026-11-01")], "v3.1.0"),
    ("core@2.0.0", [("docs@5.0.0", "2026-11-29"), ("core@1.3.0", "2026-11-28")], "core@1.3.0"),
    ("v4.0.0", [("v3.9.0", "2026-12-04")], None),  # the list doesn't reach back to the start: we can't tell
])
def test_first_snapshot_learns_the_release_before_the_period(synth_ctx, tmp_path, release, earlier, was):
    put_repo(synth_ctx, 1, "a/one", release=release, released="2026-12-05T00:00:00Z", earlier=earlier)
    add_repos(synth_ctx, ["a/one"])
    stored(synth_ctx.db, D1, repo_json(1, "a/one"))
    backfill(synth_ctx, make_run(synth_ctx, tmp_path, [], scored=[(1, "a/one")]))
    snapshot(synth_ctx, at=D2)
    md = report(synth_ctx)
    s = section(md, "New major release")
    assert f"(was `{was}`)" in s if was else not s
    assert f"`{release}`" in md


def test_release_history_is_asked_for_once(synth_ctx):
    track(synth_ctx, (1, "a/one"))
    snapshot(synth_ctx, at=D1)
    snapshot(synth_ctx, at=D2)
    urls = [r["url"] for r in synth_ctx.db.query("SELECT url FROM api_calls WHERE url LIKE '%per_page=30'")]
    assert len(urls) == 1


def test_a_failed_history_call_keeps_the_rest_and_is_tried_again(synth_ctx):
    track(synth_ctx, (1, "a/one"))
    listing = next(f for f in synth_ctx.fx.iterdir() if "per_page=30" in f.read_text())
    kept = listing.read_text()
    listing.unlink()
    assert snapshot(synth_ctx, at=D1).failures == [("a/one", "earlier releases: no answer")]
    assert values(synth_ctx, 1)["release_tag"] == "v1.2.0"
    listing.write_text(kept)
    assert snapshot(synth_ctx, at=D2).failures == []
    assert Series(synth_ctx.db).window(subject(1), "release_tag")[0].at == "2026-11-20T00:00:00+00:00"


# -- the command -------------------------------------------------------------


def test_cli(tmp_path, monkeypatch, synth_ctx):
    monkeypatch.setenv("PUZZLE_DATA_DIR", str(tmp_path / "data"))
    run = make_run(synth_ctx, tmp_path, [("tempo", "Estimate BPM", Mode.DEPEND, (1, "a/one"), None)],
                   scored=[(1, "a/one")])
    db = Database(tmp_path / "data" / "puzzle.sqlite")
    stored(db, D1, repo_json(1, "a/one"))
    db.close()

    def puzzle(*args, code=0):
        r = CliRunner().invoke(app, ["--offline", "--llm", "none", "watch", *map(str, args)])
        assert r.exit_code == code, r.output
        return r.output

    assert "a/one" in puzzle("add", "--run", run.dir)
    assert "a/one" in puzzle("list") and "Estimate BPM" in puzzle("list")
    puzzle("backfill", "--run", run.dir)
    out = puzzle("snapshot", code=1)  # offline: nothing could be read
    assert "a/one" in out and "0 of 1" in out
    puzzle("report", "--out", tmp_path / "r.md")
    assert (tmp_path / "r.md").read_text().startswith("# ")
    puzzle("report", "--since", "tomorrow-ish", code=1)
    puzzle("add", code=1)
    puzzle("backfill", "--run", tmp_path / "nowhere", code=1)
    assert "a/one" in puzzle("remove", "a/one")
    assert json.loads(CliRunner().invoke(app, ["--llm", "none", "db", "sql",
                      "select count(*) n from observations"]).output)[0]["n"] == 9
