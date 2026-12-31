"""An answer Puzzle didn't get is never an answer: for every request, every way to fail and every tool."""

from __future__ import annotations

import copy
import itertools
import json
import os
import re
import sqlite3
import time
from dataclasses import replace
from datetime import UTC, datetime, timedelta

import pytest
from test_lookup import (
    DATES,
    SHA,
    b64,
    dates_world,
    find,
    put_npm,
    put_osv,
    put_repo,
    put_search,
    repo_json,
)
from test_lookup import ctx as ctx  # noqa: PLC0414 - the fixture

from conftest import FIXTURES, put_fixture
from puzzle import lookup
from puzzle.config import load_config
from puzzle.context import make_context
from puzzle.github import API
from puzzle.licenses import classify_spdx, normalize_spdx
from puzzle.models import LicenseClass, Repo
from puzzle.net import NetError, Response

NPM_SEARCH = "https://registry.npmjs.org/-/v1/search?text=human+dates&size=10"
SECRET = repo_json(5, "me/secret", "secret plans", private=True, language="TypeScript")


@pytest.fixture(autouse=True)
def no_backoff(request):
    if "ctx" in request.fixturenames:
        for part in ("find", "check"):
            request.getfixturevalue("ctx").cfg["mcp"][part]["github"]["backoff_seconds"] = 0


def check(ctx, name="good/dateparser", **kw) -> dict:
    return lookup.check_repo(ctx, name, **kw)


# ---------------------------------------------------------------------------
# The property: no failure makes an answer more positive, and none leaves it "complete"
# ---------------------------------------------------------------------------


class Flaky:
    """The recorded world, in which one request goes wrong. Remembers what was asked."""

    def __init__(self, inner):
        self.inner, self.asked, self.broken, self.how = inner, [], None, None

    def request(self, method, url, headers, body) -> Response:
        if url not in self.asked:
            self.asked.append(url)
        resp = self.inner.request(method, url, headers, body)
        return self.how(resp) if url == self.broken else resp


def _raise(resp):
    raise NetError("connection reset")


def _bug(resp):
    raise RuntimeError("not a network error")


def _reply(status, body):
    return lambda resp: Response(status, {}, body, resp.url)


def _strings_for_containers(resp):
    """The right keys, but every list or object inside is a word: what a changed or broken service sends."""
    try:
        d = json.loads(resp.body)
    except ValueError:
        return Response(200, {}, "<html>", resp.url)
    if resp.status == 404 or isinstance(d, dict) and not any(isinstance(v, (dict, list)) for v in d.values()):
        raise NothingToBreak
    d = {k: "x" if isinstance(v, (dict, list)) else v for k, v in d.items()} if isinstance(d, dict) else "x"
    return Response(200, resp.headers, json.dumps(d), resp.url)


class NothingToBreak(BaseException):
    """A plain reply: this failure would leave it as it is."""


FAILURES = {"exception": _raise, "another exception": _bug, "refused": _reply(403, "Forbidden"), "down": _reply(503, "down"),
            "wrong shape": _reply(200, '{"message": "try again later"}'), "words for lists": _strings_for_containers,
            "too old": _raise}


def _world_good(fx):
    dates_world(fx, repo_json(2, "calm/humandates", "Human dates"))


def _world_advisory(fx):
    dates_world(fx)
    put_osv(fx, "dateparser", vulns=[{"id": "GHSA-1", "affected": [{"versions": ["1.0"]}]}])


def _world_malware(fx):
    dates_world(fx)
    put_osv(fx, "dateparser", vulns=[{"id": "MAL-1", "affected": [{"versions": ["1.0"]}]}])


def _world_npm(fx, **package):
    """GitHub's search finds nothing: only npm's search knows the package."""
    put_search(fx, "human dates", [], language="javascript")
    put_fixture(fx, NPM_SEARCH, {"objects": [{"package": {"name": "dateparser", "links": {"repository": "https://github.com/good/dateparser"}}}]})
    put_repo(fx, repo_json(1, "good/dateparser", "Parser for human readable dates", language="JavaScript"),
             manifest=("package.json", '{"name": "dateparser", "version": "1.0.0", "license": "MIT"}'))
    put_npm(fx, "dateparser", "good/dateparser", **package)


def _world_npm_deprecated(fx):
    _world_npm(fx, deprecated="use another one")


def _world_go(fx):
    r = repo_json(1, "good/dateparser", "Parser for human readable dates", language="Go")
    put_search(fx, "human dates", [r], language="go")
    put_repo(fx, r, manifest=("go.mod", "module github.com/good/dateparser\n\ngo 1.22\n"))
    put_osv(fx, "github.com/good/dateparser", "Go")


def _world_fork(fx):
    """Search finds a fork; the original it is swapped for is the one to use."""
    put_repo(fx, DATES)
    fork = repo_json(6, "some/humandates", "Parser for human readable dates", fork=True)
    put_search(fx, "human dates", [fork])
    put_fixture(fx, f"{API}/repositories/6", fork | {"source": {"id": 1, "full_name": "good/dateparser", "private": False}})
    put_fixture(fx, f"{API}/repositories/1", DATES)


def _world_stolen_name(fx):
    """The PyPI page claims this repo, but the build record says someone else made it."""
    dates_world(fx)
    put_fixture(fx, f"{API}/repos/evil/lookalike", repo_json(66, "evil/lookalike", "x"))
    put_fixture(fx, "https://api.deps.dev/v3/systems/PYPI/packages/dateparser/versions/1.0", {
        "versionKey": {}, "attestations": [{"verified": True, "sourceRepository": "https://github.com/evil/lookalike"}]})


def _world_paid_part(fx):
    """MIT on the label, but a second license file and the README say otherwise."""
    dates_world(fx)
    tree = [{"path": p, "type": "blob", "size": 900} for p in ("LICENSE", "LICENSE-ENTERPRISE", "pyproject.toml", "src/main.py")]
    put_fixture(fx, f"{API}/repos/good/dateparser/git/trees/{SHA}?recursive=1", {"tree": tree, "truncated": False})
    put_fixture(fx, f"{API}/repos/good/dateparser/contents/LICENSE-ENTERPRISE?ref={SHA}",
                {"content": b64("Business Source License 1.1\n\nLicensor: Good Inc. Production use is not allowed.")})


def _world_readme_says_gpl(fx):
    put_search(fx, "human dates", [DATES])
    put_repo(fx, DATES, readme="# Dates\n\n## License\n\nThis project is licensed under the AGPL-3.0 license.")


def _world_archived_since(fx):
    """Search still says it is alive; the repo itself says it was archived."""
    dates_world(fx)
    put_fixture(fx, f"{API}/repos/good/dateparser", DATES | {"archived": True})


WORLDS = {_world_good: "python", _world_advisory: "python", _world_malware: "python", _world_npm: "javascript",
          _world_npm_deprecated: "javascript", _world_go: "go", _world_fork: "python", _world_stolen_name: "python",
          _world_paid_part: "python", _world_readme_says_gpl: "python", _world_archived_since: "python"}
CFG = load_config(overrides={"llm": {"backend": "none"}, "mcp": {
    "find": {"github": {"retries": 0}}, "check": {"github": {"retries": 0}}}})
CFG["search"]["awesome_lists"] = {"any": []}
YES = {"yes": 2, "with care": 1}


def ask(fx, tmp, tool: str, language: str, broken: str | None = None, how: str = "down", healthy: dict | None = None) -> tuple[dict, list[str]]:
    """One call against a new store: healthy, or with one request failing (twice, since a failure must not be kept as evidence)."""
    n = len(os.listdir(tmp))
    c = make_context(copy.deepcopy(CFG), transport="recorded", llm_backend="none", db_path=tmp / f"{n}" / "s.sqlite", fixture_dir=fx,
                     rate_limit=False)
    c.db.execute("PRAGMA synchronous=OFF")
    c.fetcher.transport = t = Flaky(c.fetcher.transport)
    call = {"find": lambda: find(c, language=language), "check": lambda: check(c)}[tool]
    try:
        if how == "too old":
            call()
            c.db.execute("UPDATE http_cache SET fetched_at = fetched_at - 3600000, expires_at = expires_at - 3600000")
            c.db.execute("UPDATE facts SET fetched_at = '2020-01-01T00:00:00+00:00'")
        t.broken, t.how = broken, FAILURES[how]
        out = call()
        if broken and how == "exception":
            t.asked = []
            again = call()
            if not settled_without(broken, t.asked, again, healthy):
                assert_no_better(out, again, "asked again")
        return out, t.asked
    finally:
        c.close()


def settled_without(broken: str, asked: list[str], again: dict, healthy: dict | None) -> bool:
    """The first call may have learned what rules the repo out (it was archived). Then the second one never needs the
    broken request, and its answer is the healthy one. Whether it did depends on the second each reply arrived in."""
    return (healthy is not None and healthy.get("suggestion", {}).get("mode") == "build" and broken not in asked
            and all(again[k] == healthy[k] for k in ("complete", "suggestion", "candidates")))


def assert_no_better(healthy: dict, broken: dict, why) -> None:
    assert broken["complete"] is False and broken["notes"], (why, broken)
    assert "as_of" in broken, why
    if "suggestion" not in healthy:
        assert broken["found"] is not False, (why, broken)
        if broken["found"] is None:
            return
        assert YES.get(broken["depend"], 0) <= YES.get(healthy["depend"], 0), (why, broken["why"])
        assert broken["depend"] != "no" or healthy["depend"] == "no", (why, broken["why"])  # nor a "no" out of nothing
        assert broken["copy"] == "no" or healthy["copy"] == "yes", why
        assert set(broken["modes"]) <= set(healthy["modes"]), why
        assert broken["install"] in (None, healthy["install"]), why
        assert broken["advisories"] in (healthy["advisories"], "not checked"), (why, broken["advisories"])
        return
    was = {c["repo"]: {"modes": ["reference"], "use": "reference"} for c in broken["candidates"]} | {c["repo"]: c for c in healthy["candidates"]}
    for c in broken["candidates"]:
        assert set(c["modes"]) <= set(was[c["repo"]]["modes"]), (why, c)
        assert c["use"] in ("unknown", "reference", was[c["repo"]]["use"]), (why, c)
    s = broken["suggestion"]
    assert s["mode"] != "build", (why, s)
    if s["mode"] != "unknown":
        assert s["mode"] in was[s["pick"]]["modes"], (why, s)
        assert s["pick"] != healthy["suggestion"]["pick"] or s["install"] in (None, healthy["suggestion"]["install"]), (why, s)


@pytest.mark.parametrize("tool", ["find", "check"])
@pytest.mark.parametrize("world", WORLDS, ids=lambda w: w.__name__[7:])
def test_no_failure_makes_an_answer_more_positive(tmp_path, world, tool):
    fx = tmp_path / "http"
    fx.mkdir()
    world(fx)
    (tmp_path / "stores").mkdir()
    healthy, asked = ask(fx, tmp_path / "stores", tool, WORLDS[world])
    assert healthy["complete"] is True, healthy["notes"]
    assert len(asked) >= 9
    for url in asked:
        for how in FAILURES:
            if (how, url) == ("too old", f"{API}/repositories/6"):
                continue  # which repo a fork came from doesn't change, so it isn't asked again
            try:
                broken, _ = ask(fx, tmp_path / "stores", tool, WORLDS[world], url, how, healthy)
            except NothingToBreak:
                continue
            assert_no_better(healthy, broken, (how, url))


def test_an_answer_that_no_longer_needs_the_broken_request_may_be_complete(tmp_path, monkeypatch):
    """The order that made the test above fail now and then: "archived" arrives a second after the search said "alive"."""
    fx = tmp_path / "http"
    fx.mkdir()
    _world_archived_since(fx)
    (tmp_path / "stores").mkdir()
    clock, settled, request, check_settled = itertools.count(), [], Flaky.request, settled_without
    monkeypatch.setattr(Flaky, "request", lambda self, *a: (r := request(self, *a)) and replace(r, fetched_at=r.fetched_at + next(clock)))
    monkeypatch.setitem(globals(), "settled_without", lambda *a: settled.append(check_settled(*a)) or settled[-1])
    healthy, asked = ask(fx, tmp_path / "stores", "find", "python")
    for url in asked:
        out, _ = ask(fx, tmp_path / "stores", "find", "python", url, "exception", healthy)
        assert_no_better(healthy, out, url)
    assert True in settled and False in settled, "both kinds of second answer were seen"


def test_the_worlds_hold_the_bad_news_they_should(tmp_path):
    """Otherwise the property above proves nothing."""
    got = {}
    for world in WORLDS:
        fx = tmp_path / world.__name__
        fx.mkdir()
        world(fx)
        (tmp_path / f"{world.__name__}-stores").mkdir()
        stores = tmp_path / f"{world.__name__}-stores"
        out, found = (ask(fx, stores, tool, WORLDS[world])[0] for tool in ("check", "find"))
        got[world.__name__[7:]] = (out["depend"], out["copy"], found["suggestion"]["mode"])
    assert got == {"good": ("yes", "yes", "depend"), "advisory": ("with care", "yes", "depend"), "malware": ("no", "yes", "copy"),
                   "npm": ("yes", "yes", "depend"), "npm_deprecated": ("no", "yes", "copy"), "go": ("with care", "yes", "depend"),
                   "fork": ("yes", "yes", "depend"), "stolen_name": ("no", "yes", "reference"), "paid_part": ("yes", "no", "depend"),
                   "readme_says_gpl": ("yes", "no", "depend"), "archived_since": ("no", "yes", "build")}


# ---------------------------------------------------------------------------
# A step that didn't finish, whatever stopped it
# ---------------------------------------------------------------------------


def test_a_search_that_broke_inside_puzzle_is_no_reason_to_build(ctx):
    put_search(ctx.fx, "human dates", [], language="typescript")
    put_fixture(ctx.fx, NPM_SEARCH, {"objects": [{"package": {"name": "dates", "links": "x"}}]})
    out = find(ctx, language="typescript")
    assert out["suggestion"]["mode"] == "unknown" and out["complete"] is False and out["notes"]


def test_a_normal_run_counts_a_search_that_broke(ctx, monkeypatch):
    from puzzle.models import Piece, PieceSet, QuerySet
    from puzzle.search import engine

    monkeypatch.setitem(engine.STRATEGIES, "D", lambda ctx, piece: 1 / 0)
    pieces = PieceSet(plan_title="x", pieces=[Piece(id="1", title="x", size="commodity", queries=QuerySet(short="x"))])
    [ps] = engine.search(ctx, pieces, "D").pieces
    assert ps.stats.failed_searches == 1 and ps.unfinished == ["D"]


def broken_store(ctx) -> None:
    ctx.db.execute("PRAGMA query_only=ON")


@pytest.mark.parametrize("known", [False, True])
def test_a_store_that_cannot_be_written_gives_no_verdict(ctx, known):
    dates_world(ctx.fx)
    if known:
        check(ctx)
    broken_store(ctx)
    found, checked = find(ctx), check(ctx)
    assert found["suggestion"]["mode"] == "unknown" and found["suggestion"]["pick"] is None
    assert checked.get("depend") in (None, "unknown") and checked.get("copy") in (None, "no")
    for out in (found, checked):
        assert out["complete"] is False and any("store" in n for n in out["notes"]) and "as_of" in out


def test_a_bug_in_puzzle_gives_no_verdict_either(ctx, monkeypatch):
    dates_world(ctx.fx)
    monkeypatch.setattr(lookup, "score", lambda *a: 1 / 0)
    found, checked = find(ctx), check(ctx)
    assert found["suggestion"]["mode"] == "unknown" and checked["found"] is None
    assert found["complete"] is checked["complete"] is False and found["notes"] and checked["notes"]
    assert "division" not in json.dumps([found, checked])


def test_a_locked_store_does_not_hold_the_answer(ctx):
    put_repo(ctx.fx, DATES)
    check(ctx)
    ctx.db.clear_cache()
    ctx.cfg["mcp"] |= {"time_budget_seconds": 1, "store_wait_seconds": 0.3}
    other = sqlite3.connect(ctx.db.path)
    other.execute("BEGIN IMMEDIATE")
    try:
        t0 = time.monotonic()
        out = check(ctx)
        assert time.monotonic() - t0 < 3
        assert out["complete"] is False and out.get("depend") in (None, "unknown") and any("store" in n for n in out["notes"])
    finally:
        other.rollback()
        other.close()


# ---------------------------------------------------------------------------
# Registries Puzzle doesn't check
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("language, registry", [
    ("Java", "Maven Central"), ("Kotlin", "Maven Central"), ("Ruby", "RubyGems"), ("PHP", "Packagist"), ("C#", "NuGet"),
    ("Dart", "pub.dev"), ("Elixir", "Hex"), ("Shell", "Shell"), (None, "language")])
def test_an_unchecked_registry_is_neither_yes_nor_no(ctx, language, registry):
    r = DATES | {"language": language}
    put_search(ctx.fx, "human dates", [r], language=None)
    put_repo(ctx.fx, r, manifest=("build.txt", "x"))
    out = check(ctx)
    assert (out["depend"], out["copy"], out["install"]) == ("unknown", "yes", None)
    assert registry in out["why"] and "no installable package" not in json.dumps(out)
    assert out["advisories"] == "not checked" and out["complete"] is False
    found = find(ctx, language=None)
    assert found["suggestion"]["mode"] == "unknown" and registry in found["suggestion"]["why"] and found["complete"] is False
    assert found["candidates"][0]["use"] == "unknown"


def test_a_java_repo_with_an_npm_package_is_not_vouched_for(ctx):
    r = DATES | {"language": "Java"}
    put_repo(ctx.fx, r, manifest=("package.json", '{"name": "dateparser", "version": "1.0.0"}'))
    put_npm(ctx.fx, "dateparser", "good/dateparser")
    out = check(ctx)
    assert out["depend"] == "unknown" and "Maven Central" in out["why"] and out["install"] is None


def test_a_checked_registry_without_the_package_is_still_a_no(ctx):
    put_repo(ctx.fx, DATES, manifest=("build.txt", "x"))
    put_fixture(ctx.fx, "https://pypi.org/pypi/dateparser/json", {}, status=404)
    out = check(ctx)
    assert out["depend"] == "no" and out["complete"] is True and "no installable package" in out["why"]


def test_swift_packages_have_advisories_too(ctx):
    r = DATES | {"language": "Swift"}
    put_repo(ctx.fx, r, manifest=("Package.swift", 'let package = Package(name: "dateparser")'))
    put_osv(ctx.fx, "github.com/good/dateparser", "SwiftURL")
    assert (check(ctx)["depend"], check(ctx)["advisories"]) == ("yes", [])
    ctx.db.clear_cache()
    put_osv(ctx.fx, "github.com/good/dateparser", "SwiftURL", vulns=[{"id": "GHSA-9xyz", "affected": []}])
    out = check(ctx)
    assert out["depend"] == "with care" and out["advisories"] == ["GHSA-9xyz"]


def test_go_says_what_was_not_asked(ctx):
    put_repo(ctx.fx, DATES | {"language": "Go"}, manifest=("go.mod", "module github.com/good/dateparser\n\ngo 1.22\n"))
    put_osv(ctx.fx, "github.com/good/dateparser", "Go")
    out = check(ctx)
    assert out["depend"] == "with care" and any("deprecat" in c for c in out["care_because"])


# ---------------------------------------------------------------------------
# Yesterday's news
# ---------------------------------------------------------------------------


def age(ctx, hours: float) -> None:
    ctx.db.execute("UPDATE http_cache SET fetched_at = fetched_at - ?, expires_at = expires_at - ?", (hours * 3600, hours * 3600))


def day(hours_ago: float) -> str:
    return (datetime.now(UTC) - timedelta(hours=hours_ago)).strftime("%Y-%m-%d")


BUSL = "Business Source License 1.1\n\nLicensor: Good Inc.\nLicensed Work: dates. Production use is not allowed."


def _relicensed(fx):
    put_fixture(fx, f"{API}/repos/good/dateparser/license", {"license": {"spdx_id": "BUSL-1.1"}, "path": "LICENSE", "content": b64(BUSL)})


def _archived(fx):
    put_fixture(fx, f"{API}/repos/good/dateparser", DATES | {"archived": True})


def _vulnerable(fx):
    put_osv(fx, "dateparser", vulns=[{"id": "MAL-7", "affected": [{"versions": ["1.0"]}]}])


def _renumbered(fx):
    """A new version whose build record names someone else."""
    put_fixture(fx, "https://pypi.org/pypi/dateparser/json", {
        "info": {"classifiers": ["Development Status :: 7 - Inactive"], "version": "1.0",
                 "project_urls": {"Source": "https://github.com/good/dateparser"}}})


@pytest.mark.parametrize("change", [_relicensed, _archived, _vulnerable, _renumbered])
def test_facts_that_decide_are_a_day_old_at_most(ctx, change):
    dates_world(ctx.fx)
    assert (check(ctx)["depend"], find(ctx)["suggestion"]["mode"]) == ("yes", "depend")
    change(ctx.fx)
    age(ctx, 23)
    warm = check(ctx)
    assert (warm["depend"], warm["as_of"]) == ("yes", day(23))
    age(ctx, 2)
    assert check(ctx)["depend"] == "no" and check(ctx)["as_of"] == day(0)
    assert find(ctx)["suggestion"]["mode"] != "depend"


def test_how_old_is_a_setting(ctx):
    put_repo(ctx.fx, DATES)
    ctx.cfg["mcp"]["max_age_hours"] = 48
    check(ctx)
    _relicensed(ctx.fx)
    age(ctx, 30)
    out = check(ctx)
    assert (out["copy"], out["as_of"]) == ("yes", day(30))


def test_health_figures_may_be_older_and_do_not_set_the_date(ctx):
    put_repo(ctx.fx, DATES)
    check(ctx)
    age(ctx, 30)
    before = ctx.db.summary()["live_calls"]
    out = check(ctx)
    asked = [r["url"] for r in ctx.db.query("SELECT url FROM api_calls WHERE cached=0 ORDER BY rowid DESC LIMIT ?",
                                            (ctx.db.summary()["live_calls"] - before,))]
    assert out["as_of"] == day(0) and out["complete"] is True
    assert not [u for u in asked if re.search(r"contributors|releases|issues|events|/git/trees/|/contents/", u)], asked


def test_the_date_is_the_oldest_fact_not_the_newest(ctx):
    put_repo(ctx.fx, DATES)
    check(ctx)
    ctx.db.execute("UPDATE http_cache SET fetched_at = fetched_at - 72000 WHERE url LIKE '%/license'")
    assert check(ctx)["as_of"] == day(20)


def test_every_answer_has_a_date(ctx):
    put_fixture(ctx.fx, f"{API}/repos/no/such", {"message": "Not Found"}, status=404)
    put_search(ctx.fx, "human dates", [])
    ctx.cfg["paths"]["runs"] = str(FIXTURES)
    pid = json.loads((FIXTURES / "sample_run" / "pieces.json").read_text())["pieces"][0]["id"]
    made = json.loads((FIXTURES / "sample_run" / "run.json").read_text())["created_at"][:10]
    assert check(ctx, "no/such")["as_of"] == day(0) and find(ctx)["as_of"] == day(0)
    assert lookup.explain_piece(ctx, "sample_run", pid)["as_of"] == made


# ---------------------------------------------------------------------------
# License names
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("name, spdx", [
    ("GPLv3", "GPL-3.0"), ("GPLv2", "GPL-2.0"), ("gpl-3.0-only", "GPL-3.0-only"), ("GPL v3", "GPL-3.0"), ("GPL3", "GPL-3.0"), ("GPL-3", "GPL-3.0"),
    ("GNU GPLv2+", "GPL-2.0-or-later"), ("GPL-2.0+", "GPL-2.0-or-later"), ("GPL v3 or later", "GPL-3.0-or-later"),
    ("GNU General Public License v3.0", "GPL-3.0"), ("GNU General Public License version 2 only", "GPL-2.0-only"),
    ("AGPLv3", "AGPL-3.0"), ("GNU Affero General Public License v3", "AGPL-3.0"), ("LGPLv3", "LGPL-3.0"), ("LGPL v2.1+", "LGPL-2.1-or-later"),
    ("GNU Lesser General Public License v3.0", "LGPL-3.0"), ("mit", "MIT"), ("MIT License", "MIT"), ("apache-2.0", "Apache-2.0"),
    ("Apache 2.0", "Apache-2.0"), ("Apache License 2.0", "Apache-2.0"), ("mit or gplv2", "MIT OR GPL-2.0"),
    ("GPL-2.0-only WITH Classpath-exception-2.0", "GPL-2.0-only WITH Classpath-exception-2.0"),
    ("LicenseRef-GPL-3-ish", "LicenseRef-GPL-3-ish"), ("MIT-like, see website", "MIT-like, see website"), ("", ""), (None, None)])
def test_license_names_people_write(name, spdx):
    assert normalize_spdx(name) == spdx
    assert normalize_spdx(spdx) == spdx


def test_a_name_puzzle_only_half_knows_is_not_made_permissive():
    assert classify_spdx("MIT-like, see website") == LicenseClass.UNKNOWN


@pytest.mark.parametrize("project, repo, ok", [
    ("GPLv3", "GPL-2.0", False), ("GPLv2", "GPL-3.0", False), ("GPLv3", "GPL-3.0", True), ("GPLv2+", "GPL-3.0", True),
    ("GPL-2.0-only", "Apache-2.0", False), ("GPLv2", "LGPL-3.0", False), ("GPL-2.0-only", "LGPL-2.1", True), ("GPL-2.0-only", "MIT", True),
    ("GPL-2.0-or-later", "Apache-2.0", True), ("GPL-3.0-only", "Apache-2.0", True), ("GPL-2.0-only", "Apache-2.0 OR MIT", True),
    ("GPL-2.0-only", "Apache-2.0 WITH LLVM-exception", True), ("GPL-2.0-only", "(Apache-2.0 AND MIT) OR GPL-3.0-only", False),
    ("GPL-2.0-only", "MIT OR (Apache-2.0 AND BSD-3-Clause)", True), ("GPL-3.0-only", "EPL-2.0", False), ("GPL-3.0-only", "MPL-2.0", True),
    ("GPL-3.0-only", "CDDL-1.0", False), ("AGPL-3.0", "Apache-2.0", True), ("MIT", "Apache-2.0", True), ("MIT", "LGPL-3.0", True)])
def test_what_a_gpl_project_may_depend_on(ctx, project, repo, ok):
    r = repo_json(2, "some/humandates", "Human dates", spdx=repo)
    put_repo(ctx.fx, r, license_text=None)
    out = check(ctx, "some/humandates", project_license=project)
    assert ("depend" in out["modes"]) is ok and (ok or not {"copy", "adapt"} & set(out["modes"])), out["why"]
    private = check(ctx, "some/humandates", project_license=project, distribution="private")
    assert "depend" in private["modes"]  # nothing is published, so nothing has to be combined under one license


# ---------------------------------------------------------------------------
# Private repos: not stored, not exported, not named
# ---------------------------------------------------------------------------


def dump(ctx) -> str:
    return "\n".join(ctx.db.conn.iterdump())


def test_a_private_repo_behind_a_package_is_never_stored(ctx):
    put_search(ctx.fx, "human dates", [], language="typescript")
    put_fixture(ctx.fx, NPM_SEARCH, {"objects": [{"package": {"name": "dates", "links": {"repository": "https://github.com/me/secret"}}}]})
    put_fixture(ctx.fx, f"{API}/repos/me/secret", SECRET)
    out = find(ctx, language="typescript")
    assert "secret" not in json.dumps(out) and "secret plans" not in dump(ctx)
    for table in ("repos", "repo_names", "documents", "facts", "api_calls"):
        assert "me/secret" not in json.dumps(ctx.db.query(f"SELECT * FROM {table}")), table


@pytest.mark.parametrize("way", ["search", "parent", "check"])
def test_no_way_in_stores_a_private_repo(ctx, way):
    if way == "search":  # a normal run's search is not limited to public repos
        put_fixture(ctx.fx, f"{API}/search/repositories?q=dates&per_page=10", {"total_count": 2, "items": [DATES, SECRET]})
        repos, _ = ctx.gh.search_repos("dates")
        assert [r.full_name for r in repos] == ["good/dateparser"]
    elif way == "parent":
        fork = repo_json(6, "pub/human-dates", "Human dates", fork=True)
        put_fixture(ctx.fx, f"{API}/repos/pub/human-dates", fork | {"parent": SECRET, "source": SECRET})
        put_fixture(ctx.fx, f"{API}/repositories/6", fork | {"parent": SECRET, "source": SECRET})
        put_fixture(ctx.fx, f"{API}/repositories/5", SECRET)
        put_search(ctx.fx, "human dates", [fork])
        put_repo(ctx.fx, fork | {"source": SECRET, "parent": SECRET})
        find(ctx)
        out = check(ctx, "pub/human-dates")
        assert out["status"]["fork_of"] is None and out["depend"] == "no"
    else:
        put_fixture(ctx.fx, f"{API}/repos/me/secret", SECRET)
        assert check(ctx, "me/secret")["found"] is False
    assert "me/secret" not in dump(ctx) and "secret plans" not in dump(ctx)


def test_a_fork_whose_parent_nobody_vouched_for_goes_unnamed(ctx):
    """The parent was stored before Puzzle kept visibility, and GitHub's reply doesn't mention it."""
    put_repo(ctx.fx, DATES | {"fork": True})
    ctx.db.put_fact(1, "fork_source", {"id": 5, "full_name": "me/secret"}, "github:repo")
    out = check(ctx)
    assert "me/secret" not in json.dumps(out) and out["depend"] == "no" and "fork" in out["why"]


@pytest.mark.parametrize("fmt", ["csv", "json"])
def test_exports_hold_only_what_is_known_to_be_public(ctx, tmp_path, fmt):
    for rid, name, private in ((1, "good/dateparser", False), (5, "me/secret", True), (6, "me/unsure", None)):
        ctx.db.upsert_repo(Repo(id=rid, full_name=name, description=f"about {name}", private=private))
        ctx.db.put_document(rid, "readme", "README.md", f"text of {name}", "github:readme")
        ctx.db.put_fact(rid, "head_sha", name, "github:commits")
        for url in (f"{API}/repos/{name}/readme", f"{API}/repositories/{rid}",
                    "https://api.deps.dev/v3/projects/github.com%2F" + name.replace("/", "%2F")):
            ctx.db.log_call("core", url, False, 200, 1, 1)
    ctx.db.put_fact(1, "fork_source", {"id": 6, "full_name": "me/unsure"}, "github:repo")
    ctx.db.log_call("search", f"{API}/search/repositories?q=dates", False, 200, 1, 1)
    for table in ("repos", "repo_names", "documents", "facts", "api_calls"):
        path = tmp_path / f"{table}.{fmt}"
        n, left_out = ctx.db.export(table, fmt, path)
        text = path.read_text()
        assert "secret" not in text and "unsure" not in text and not re.search(r"repositories/[56]", text), table
        assert n and left_out and (table == "api_calls" or "good/dateparser" in text), table


# -- explain ----------------------------------------------------------------


@pytest.fixture
def explained(ctx):
    """The sample run, over a store that knows none of its repos. -> ask(), the pick, {id: name}"""
    ctx.cfg["paths"]["runs"] = str(FIXTURES)
    run = FIXTURES / "sample_run"
    pid = json.loads((run / "pieces.json").read_text())["pieces"][0]["id"]
    d = next(x for x in json.loads((run / "decisions.json").read_text())["decisions"] if x["piece_id"] == pid)
    ps = next(x for x in json.loads((run / "scores.json").read_text())["pieces"] if x["piece_id"] == pid)
    names = {s["repo_id"]: s["full_name"] for s in ps["scores"]}
    for rid, name in names.items():
        put_fixture(ctx.fx, f"{API}/repos/{name}", repo_json(rid, name, "x"))
    return lambda: lookup.explain_piece(ctx, "sample_run", pid), d, names


def test_explain_asks_whether_an_unknown_repo_is_public(ctx, explained):
    ask_, d, names = explained
    out = ask_()
    assert out["complete"] is True and out["decision"]["pick"] == d["pick"]
    assert {c["repo"] for c in out["candidates"]} <= set(names.values())
    calls = ctx.db.summary()["api_calls"]
    assert ask_() == out and ctx.db.summary()["api_calls"] == calls  # once known, it is known


@pytest.mark.parametrize("how", list(FAILURES))
def test_explain_names_nobody_github_did_not_vouch_for(ctx, explained, how):
    ask_, d, _ = explained
    t = ctx.fetcher.transport = Flaky(ctx.fetcher.transport)
    t.broken, t.how = f"{API}/repos/{d['pick']}", FAILURES[how]
    out = ask_()
    assert d["pick"] not in json.dumps(out) and out["complete"] is False and out["notes"] and "as_of" in out


def test_explain_forgets_a_repo_that_is_private_or_gone(ctx, explained):
    ask_, d, _ = explained
    for status, body in ((200, repo_json(d["pick_repo_id"], d["pick"], "x", private=True)), (404, {"message": "Not Found"})):
        put_fixture(ctx.fx, f"{API}/repos/{d['pick']}", body, status=status)
        out = ask_()
        assert d["pick"] not in json.dumps(out) and out["complete"] is True


# ---------------------------------------------------------------------------


def test_the_example_run_exists():
    pytest.importorskip("mcp")
    from puzzle import mcp_server
    from puzzle.config import PROJECT_ROOT

    [example] = re.findall(r"run folder's name, e\.g\. ([\w-]+)", open(mcp_server.__file__).read())
    assert (PROJECT_ROOT / "runs" / example / "run.json").exists()


def test_a_store_from_before_the_private_column_loses_no_repo(ctx):
    """Its rows say nothing about visibility, and they are newer than the cached reply that does."""
    put_search(ctx.fx, "human dates", [DATES])
    put_repo(ctx.fx, DATES)
    before = find(ctx)
    ctx.db.execute("UPDATE repos SET private=NULL, fetched_at='2099-01-01T00:00:00+00:00'")
    after = find(ctx)
    assert before["suggestion"]["pick"] == after["suggestion"]["pick"] == "good/dateparser" and after["complete"] is True


def test_an_older_reply_does_not_make_a_hidden_repo_public_again(ctx):
    put_search(ctx.fx, "human dates", [DATES])
    put_repo(ctx.fx, DATES)
    find(ctx)
    ctx.db.hide_repo(1)
    ctx.db.upsert_repo(ctx.db.get_repo(1).model_copy(update={"private": False, "fetched_at": "2020-01-01T00:00:00+00:00"}))
    assert ctx.db.get_repo(1).private is True


def test_a_repo_left_out_because_nobody_said_it_is_public_is_told(ctx, monkeypatch):
    put_search(ctx.fx, "human dates", [DATES])
    put_repo(ctx.fx, DATES)
    search = lookup.search

    def forgetful(*a):
        found = search(*a)
        ctx.db.execute("UPDATE repos SET private=NULL")
        return found

    monkeypatch.setattr(lookup, "search", forgetful)
    out = find(ctx)
    assert out["candidates"] == [] and out["suggestion"]["mode"] == "unknown" and out["complete"] is False and out["notes"]
