"""One test per safeguard of a lookup's yes or no: each was written because removing the safeguard went unnoticed."""

from __future__ import annotations

import json
import sqlite3

import pytest
from test_lookup import DATES, SHA, dates_world, find, put_npm, put_osv, put_repo, put_search, repo_json
from test_lookup import ctx as ctx  # noqa: PLC0414 - the fixture
from test_lookup_answers import check

from conftest import put_fixture
from puzzle import lookup, read
from puzzle.github import API, GitHub
from puzzle.identity import CONFIRMED, UNCONFIRMED, UNKNOWN, not_vouched_for
from puzzle.licenses import classify_spdx, obligations
from puzzle.models import LicenseClass, Mode, PackageIdentity, ReadReport, Repo
from puzzle.net import Response

R = f"{API}/repos/a/b"
DEV = "https://api.deps.dev/v3"
OSV = "https://api.osv.dev/v1/query"
NPM = "https://registry.npmjs.org"
REPO = {"id": 1, "full_name": "a/b", "private": False, "archived": False, "fork": False}


# ---------------------------------------------------------------------------
# What counts as an answer
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("url, status, body, why", [
    # there is none: an answer, except to a search or from an address nobody knows
    (f"{R}/readme", 404, {}, None), (f"{API}/search/repositories?q=x", 404, {}, "network"), ("https://example.com/x", 404, {}, "network"),
    ("https://example.com/x", 200, {}, "network"),
    # an empty list, and one too long to give: only health figures say it that way
    (f"{R}/contributors?per_page=1", 204, "", None), (f"{R}/license", 204, "", "network"), (OSV, 204, "", "network"),
    (f"{R}/contributors?per_page=1", 403, {"message": "The list is too large to list"}, None),
    (f"{R}/license", 403, {"message": "The list is too large to list"}, "refused"),
    # a repo's own facts
    (R, 200, REPO, None), (R, 200, REPO | {"private": None}, "network"), (R, 200, REPO | {"archived": "no"}, "network"),
    (R, 200, REPO | {"fork": 0}, "network"),
    (f"{R}/license", 200, {"content": "TUlU", "license": None}, None), (f"{R}/license", 200, {"license": {"spdx_id": "MIT"}}, "network"),
    (f"{R}/license", 200, {"content": "TUlU", "license": "MIT"}, "network"),
    # advisories: every other reply would read as "none known"
    (OSV, 200, {}, None), (OSV, 200, {"vulns": [{"id": "X-1"}]}, None), (OSV, 200, {"vulns": ["X-1"]}, "network"),
    (OSV, 200, {"vulns": [{"summary": "bad"}]}, "network"), (OSV, 200, {"vulns": [{"id": "X-1", "affected": "all"}]}, "network"),
    (OSV, 200, {"next_page_token": "x"}, "network"),
    # packages
    (f"{NPM}/x/latest", 200, {"name": "x", "version": "1.0.0"}, None), (f"{NPM}/x/latest", 200, {"name": "x"}, "network"),
    (f"{NPM}/x/latest", 200, {"name": "x", "version": "1.0.0", "deprecated": {"why": "old"}}, "network"),
    ("https://pypi.org/pypi/x/json", 200, {"info": {"version": "1.0"}}, None), ("https://pypi.org/pypi/x/json", 200, {"info": {}}, "network"),
    ("https://pypi.org/pypi/x/json", 200, {}, "network"),
    (f"{NPM}/-/v1/search?text=x", 200, {"objects": [{"package": {"name": "x"}}]}, None),
    (f"{NPM}/-/v1/search?text=x", 200, {"objects": [{"name": "x"}]}, "network"),
    (f"{DEV}/projects/github.com%2Fa%2Fb", 200, {"projectKey": {"id": "x"}}, None),
    (f"{DEV}/projects/github.com%2Fa%2Fb", 200, {"error": "later"}, "network"),
])
def test_what_counts_as_an_answer(url, status, body, why):
    text = body if isinstance(body, str) else json.dumps(body)
    assert lookup._failure(url, Response(status, {}, text, url)) == why


@pytest.mark.parametrize("url, day_old", [
    (R, False), (f"{API}/repositories/1", False), (f"{R}/license", False), (f"{R}/readme", False), (f"{R}/commits/main", False),
    (f"{R}/contents/LICENSE", False), (f"{R}/contents/LICENSE?ref=main", False), (f"{R}/git/trees/main?recursive=1", False),
    (f"{API}/search/repositories?q=x", False), (f"{NPM}/-/v1/search?text=x", False), (OSV, False), (f"{NPM}/x/latest", False),
    (f"{NPM}/@s/x/latest", False), ("https://pypi.org/pypi/x/json", False), ("https://crates.io/api/v1/crates/x", False),
    (f"{DEV}/systems/PYPI/packages/x/versions/1.0", False), ("https://example.com/x", False),
    (f"{R}/contents/LICENSE?ref={SHA}", True), (f"{R}/git/trees/{SHA}?recursive=1", True), (f"{R}/contributors?per_page=1", True),
    (f"{R}/releases?per_page=1", True), (f"{DEV}/projects/github.com%2Fa%2Fb", True)])
def test_what_may_be_more_than_a_day_old(url, day_old):
    """A file at a commit never changes, and health figures decide nothing. Everything else does."""
    assert (lookup._asked_for(url)[0] in (lookup.PINNED, lookup.FIGURES)) is day_old


def test_a_malformed_reply_is_not_kept(ctx):
    put_repo(ctx.fx, DATES)
    put_osv(ctx.fx, "dateparser", body={"error": "later"})
    assert check(ctx)["complete"] is False
    assert not ctx.db.query("SELECT 1 FROM http_cache WHERE url=?", (OSV,))
    put_osv(ctx.fx, "dateparser")
    assert (check(ctx)["depend"], check(ctx)["complete"]) == ("yes", True)


def test_a_store_that_failed_is_not_waited_for_again():
    class Locked:
        asked = 0

        def get_repo(self, _):
            self.asked += 1
            raise sqlite3.OperationalError("database is locked")

    db, problems = Locked(), []
    store = lookup._Store(db, problems)
    for _ in range(5):
        with pytest.raises(sqlite3.OperationalError):
            store.get_repo(1)
    assert db.asked == 1 and [p[0] for p in problems] == ["store"]


# ---------------------------------------------------------------------------
# Steps that fail after every request was answered
# ---------------------------------------------------------------------------


def _breaks(*_a, **_kw):
    raise ValueError("a bug")


def test_a_step_that_breaks_while_reading_is_told(ctx, monkeypatch):
    put_repo(ctx.fx, DATES)
    monkeypatch.setattr(read, "osv_vulns", _breaks)
    out = check(ctx)
    assert (out["depend"], out["advisories"], out["complete"]) == ("unknown", "not checked", False) and out["notes"]


def test_a_package_nobody_could_place_is_told(ctx, monkeypatch):
    put_repo(ctx.fx, DATES)
    real = lookup.read_repo

    def unsure(*a, **kw):
        rep = real(*a, **kw)
        for i in rep.identities:
            i.status, i.source = UNKNOWN, "none"
        return rep

    monkeypatch.setattr(lookup, "read_repo", unsure)
    out = check(ctx)
    assert (out["found"], out["depend"], out["install"], out["complete"]) == (True, "unknown", None, False) and out["notes"]


def test_a_latest_version_that_only_an_older_signature_speaks_for_is_unknown(ctx):
    """Neither yes nor no, and not npm's fault either: it answered."""
    put_repo(ctx.fx, DATES, manifest=("package.json", json.dumps({"name": "dateparser", "private": True})))
    npm, dd = "https://registry.npmjs.org/dateparser", "https://api.deps.dev/v3/systems/NPM/packages/dateparser"
    put_fixture(ctx.fx, f"{npm}/latest", {"name": "dateparser", "version": "2.0.0"})
    put_fixture(ctx.fx, f"{dd}/versions/2.0.0", {}, status=404)
    put_fixture(ctx.fx, dd, {"versions": [{"versionKey": {"version": "1.0.0"}, "isDefault": True}]})
    put_fixture(ctx.fx, f"{dd}/versions/1.0.0", {"versionKey": {"version": "1.0.0"}, "attestations": [
        {"verified": True, "sourceRepository": "https://github.com/good/dateparser"}]})
    out = check(ctx)
    assert (out["found"], out["depend"], out["install"], out["complete"]) == (True, "unknown", None, False)
    assert "older version" in out["why"] and "could not be asked" not in json.dumps(out) and "gave no answer" not in json.dumps(out)


def test_a_search_with_a_bug_is_told(ctx, monkeypatch):
    from puzzle.search import engine

    put_search(ctx.fx, "human dates", [])
    strategies = {name: _breaks for name in engine.STRATEGIES}
    monkeypatch.setattr(engine, "STRATEGIES", strategies)
    out = find(ctx)
    assert (out["suggestion"]["mode"], out["complete"]) == ("unknown", False) and out["notes"]


def test_a_license_that_was_not_read_allows_no_copy(ctx, monkeypatch):
    """GitHub's label says MIT, but no file was read that proves it."""
    put_repo(ctx.fx, DATES)
    real = lookup.read_repo
    monkeypatch.setattr(lookup, "read_repo", lambda *a, **kw: real(*a, **kw).model_copy(update={"license": None, "licenses": []}))
    out = check(ctx)
    assert out["copy"] == "no" and out["depend"] != "yes" and out["license"]["class"] == "unknown"


def test_missing_health_figures_take_the_plain_yes_away(ctx):
    put_repo(ctx.fx, DATES)
    assert check(ctx)["depend"] == "yes"
    ctx.db.clear_cache()
    ctx.db.execute("DELETE FROM facts")
    put_fixture(ctx.fx, f"{API}/repos/good/dateparser/contributors?per_page=1&anon=1", {"message": "down"}, status=503)
    out = check(ctx)
    assert (out["depend"], out["complete"]) == ("with care", False) and "evidence incomplete" in out["care_because"]


# ---------------------------------------------------------------------------
# Whose repo it is today, and who may see it
# ---------------------------------------------------------------------------


def test_a_name_that_belongs_to_another_repo_now_is_not_read(ctx):
    dates_world(ctx.fx)
    put_fixture(ctx.fx, f"{API}/repos/good/dateparser", DATES | {"id": 99})
    out = find(ctx)
    assert out["suggestion"]["mode"] == "unknown" and out["suggestion"].get("install") is None
    assert all(c["checked"] != "read" for c in out["candidates"])


def test_a_repo_that_is_gone_is_forgotten(ctx):
    put_repo(ctx.fx, DATES)
    assert check(ctx)["found"] is True
    ctx.db.clear_cache()
    put_fixture(ctx.fx, f"{API}/repos/good/dateparser", {"message": "Not Found"}, status=404)
    assert check(ctx)["found"] is False
    ctx.db.clear_cache()
    put_fixture(ctx.fx, f"{API}/repos/good/dateparser", {"message": "down"}, status=503)
    assert check(ctx)["found"] is None  # the store no longer vouches for it


def test_a_pick_that_turns_out_private_is_never_named(ctx):
    """The fourth is read only because the first three can't be used. By then its owner has made it private."""
    gpl = [repo_json(i, f"org{i}/human-dates", "Human dates", spdx="GPL-3.0", stars=9000) for i in (1, 2, 3)]
    mit = repo_json(4, "org4/human-dates", "Human dates", stars=800)
    ctx.cfg["decide"]["close_score_margin"] = 0.5
    put_search(ctx.fx, "human dates", [*gpl, mit])
    for r in (*gpl, mit):
        put_repo(ctx.fx, r, license_text=None)
    put_fixture(ctx.fx, f"{API}/repos/org4/human-dates", mit | {"private": True})
    out = find(ctx)
    assert "org1/human-dates" in json.dumps(out) and "org4" not in json.dumps(out)


def test_stored_facts_date_the_answer(ctx):
    put_repo(ctx.fx, DATES)
    check(ctx)
    ctx.db.clear_cache()
    ctx.db.execute("UPDATE repos SET fetched_at='2026-01-02T00:00:00+00:00'")
    put_fixture(ctx.fx, f"{API}/repos/good/dateparser", {"message": "down"}, status=503)
    out = check(ctx)
    assert out["as_of"] == "2026-01-02" and out["complete"] is False


def test_the_store_hides_a_repo_that_became_private(ctx):
    """Also in a normal run, and a cached reply from before can't bring it back."""
    ctx.db.upsert_repo(Repo(id=5, full_name="me/plans", private=False, fetched_at="2026-01-01T00:00:00+00:00"))
    put_fixture(ctx.fx, f"{API}/repos/me/plans", repo_json(5, "me/plans", "x", private=True))
    assert GitHub(ctx.fetcher, ctx.db).get_repo("me/plans") is None
    assert ctx.db.get_repo(5).private is True
    ctx.db.upsert_repo(Repo(id=5, full_name="me/plans", private=False, fetched_at="2026-02-01T00:00:00+00:00"))
    assert ctx.db.get_repo(5).private is True


def test_an_export_leaves_out_an_address_nobody_can_place(ctx, tmp_path):
    for name in ("good/dateparser", "who/knows"):
        ctx.db.log_call("core", f"{API}/repos/{name}", False, 200, 1, 1)
    ctx.db.upsert_repo(Repo(id=1, full_name="good/dateparser", private=False))
    assert ctx.db.export("api_calls", "csv", tmp_path / "x.csv") == (1, 1)
    assert "who/knows" not in (tmp_path / "x.csv").read_text()


# ---------------------------------------------------------------------------
# Packages and license names
# ---------------------------------------------------------------------------


def _package(name: str) -> PackageIdentity:
    return PackageIdentity(ecosystem="npm", name=name, status=CONFIRMED, source="registry+manifest", evidence=[])


def test_a_package_nobody_asked_advisories_for_is_not_vouched_for():
    rep = ReadReport(repo_id=1, full_name="a/dates", identities=[_package("dates")])
    assert "advisories" in not_vouched_for("JavaScript", "a/dates", rep)
    assert not_vouched_for("JavaScript", "a/dates", rep.model_copy(update={"vulns_checked": ["npm:dates"]})) is None


def test_several_packages_without_a_main_one_are_no_answer():
    rep = ReadReport(repo_id=1, full_name="a/mono", identities=[_package("one"), _package("two")], vulns_checked=["npm:one", "npm:two"])
    assert "several packages" in not_vouched_for("JavaScript", "a/mono", rep)


def test_a_package_that_links_to_a_private_repo_is_not_this_repos(ctx):
    """A plain no: GitHub did answer. It must not read as "ask again later"."""
    r = DATES | {"language": "JavaScript"}
    put_repo(ctx.fx, r, manifest=("package.json", '{"name": "dateparser", "version": "1.0.0", "license": "MIT"}'))
    put_npm(ctx.fx, "dateparser", "me/secret")
    put_fixture(ctx.fx, f"{API}/repos/me/secret", repo_json(5, "me/secret", "secret plans", private=True))
    out = check(ctx)
    assert (out["depend"], out["complete"]) == ("no", True) and "secret" not in json.dumps(out)


@pytest.mark.parametrize("name, expected", [
    ("MIT License", LicenseClass.PERMISSIVE), ("GNU General Public License v3.0", LicenseClass.STRONG_COPYLEFT),
    ("GNU Affero General Public License v3", LicenseClass.NETWORK_COPYLEFT), ("LGPL v2.1+", LicenseClass.WEAK_COPYLEFT)])
def test_a_license_has_one_class_however_it_is_written(name, expected):
    assert classify_spdx(name) == expected


def test_duties_do_not_depend_on_how_the_license_is_written():
    assert obligations("Apache License 2.0", Mode.COPY) == obligations("apache-2.0", Mode.COPY) == obligations("Apache-2.0", Mode.COPY)
    assert any("NOTICE" in x for x in obligations("apache-2.0", Mode.COPY))


# ---------------------------------------------------------------------------
# Which question the answer is about
# ---------------------------------------------------------------------------


def test_a_known_no_stays_a_no_when_something_else_is_missing(ctx):
    """Far below the star floor it can't be depended on, whatever OSV would have said."""
    put_repo(ctx.fx, DATES | {"stargazers_count": 3})
    put_osv(ctx.fx, "dateparser", status=503)
    out = check(ctx)
    assert (out["depend"], out["complete"]) == ("no", False)


def test_the_warning_is_about_the_package_for_this_language(ctx, monkeypatch):
    """It has a proven PyPI package too, but a JavaScript project installs the npm one, which nobody could confirm."""
    r = DATES | {"language": "JavaScript"}
    put_search(ctx.fx, "human dates", [r], language="javascript")
    put_repo(ctx.fx, r, manifest=("package.json", '{"name": "dateparser", "version": "1.0.0", "license": "MIT"}'))
    put_npm(ctx.fx, "dateparser", "good/dateparser")
    real = lookup.read_repo

    def both(*a, **kw):
        rep = real(*a, **kw)
        for i in rep.identities:
            i.status = UNCONFIRMED
        rep.identities.append(PackageIdentity(ecosystem="pypi", name="dateparser", status=CONFIRMED, source="registry+manifest", evidence=[]))
        rep.vulns_checked.append("pypi:dateparser")
        return rep

    monkeypatch.setattr(lookup, "read_repo", both)
    s = find(ctx, language="javascript")["suggestion"]
    assert s["mode"] == "depend" and s["install"].startswith("npm ") and any("unconfirmed" in x for x in s["risks"]), s


@pytest.mark.parametrize("reply, status", [({"message": "down"}, 503), ({"message": "Not Found"}, 404),
                                           (repo_json(9, "me/original", "x", private=True), 200)])
def test_a_forks_original_counts_only_when_github_shows_it(ctx, reply, status):
    from puzzle.search.engine import parent_lookup

    fork = Repo(id=6, full_name="some/fork", is_fork=True, private=False)
    ctx.db.upsert_repo(fork)
    ctx.db.put_fact(6, "fork_source", {"id": 9, "full_name": "me/original"}, "github:repo")
    ctx.fetcher.retries = 0
    put_fixture(ctx.fx, f"{API}/repositories/9", reply, status=status)
    assert parent_lookup(ctx)(fork) is None


def test_a_repo_in_another_language_is_told_once_that_copying_is_off(ctx):
    """GitHub couldn't name the license and the files say MIT, so the scorer had taken copy away for two reasons."""
    r = {**DATES, "language": "Go", "license": {"spdx_id": "NOASSERTION"}}
    put_repo(ctx.fx, r)
    put_search(ctx.fx, "human dates", [r])
    out = find(ctx, language="python")
    c = next(c for c in out["candidates"] if c["repo"] == "good/dateparser")
    assert "copy" not in c["modes"] and c["modes_why"].count("Copy is off") == 1, c["modes_why"]
