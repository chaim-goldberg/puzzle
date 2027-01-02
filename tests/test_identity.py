"""Whose package is it? A name is only printed once the registry and the repo agree on it.

The bug these tests pin down (run 20261216-004548-music-mapper): for npm repos whose root
manifest is private, Puzzle printed an install command for a stranger's package:
antvis/G6 -> `npm i g6`, getopenscreen/openscreen -> `npm i openscreen`,
heygen-com/hyperframes -> `npm i hyperframes-monorepo` (404).

Recorded responses (Dec 28, 2026) are real; the monorepo file lists are cut down to the
manifests that matter, since a full GitHub tree is megabytes.
"""

from __future__ import annotations

import itertools
import json

import pytest

from conftest import put_fixture
from puzzle import identity
from puzzle.board import board_html
from puzzle.decide import decide
from puzzle.identity import attach, ensure, identify, install_target, primary, published_names, repo_link
from puzzle.ledger import build_ledger, notices_markdown
from puzzle.manifests import parse_manifest
from puzzle.models import (
    CandidateScore,
    LicenseClass,
    LicenseFinding,
    Mode,
    PackageIdentity,
    PackageStatus,
    Piece,
    PieceScores,
    PieceSearch,
    PieceSet,
    QuerySet,
    ReadReport,
    ReadResult,
    Repo,
    RunMeta,
    ScorePart,
    ScoreResult,
    SearchResult,
    SizeClass,
)
from puzzle.net import Response, fixture_key, fixture_name
from puzzle.prose import Prose
from puzzle.report import assembly_markdown, report_markdown
from puzzle.verify import apply_verify, verify, verify_markdown, verify_summary

CONFIRMED, UNCONFIRMED, WRONG, UNKNOWN = (PackageStatus.CONFIRMED, PackageStatus.UNCONFIRMED, PackageStatus.WRONG,
                                          PackageStatus.UNKNOWN)
MIT = LicenseFinding(spdx="MIT", license_class=LicenseClass.PERMISSIVE, source="license-file-match")

G6 = dict(repo_id=81810486, full_name="antvis/G6", head_sha="875fd0508f7cfcdc2f214d935f38ff8e45f56f3b")
OPENSCREEN = dict(repo_id=1181567753, full_name="getopenscreen/openscreen",
                  head_sha="211cfab73c777d37fb39f1400e1170b10bd1cb71")
HYPERFRAMES = dict(repo_id=1177402105, full_name="heygen-com/hyperframes",
                   head_sha="5cbd5ef030284ca0bcb43fbf746e8427b165b994")
MUSICBRAINZ = dict(repo_id=1353407, full_name="alastair/python-musicbrainzngs",
                   head_sha="1638c6271e0beb9560243c2123d354461ec9f842")


def recorded(ctx, repo: dict, manifest: str, tree: list[str] = ()) -> ReadReport:
    """What the read stage has before names are checked: the root manifest and the file tree."""
    ctx.db.upsert_repo(Repo(id=repo["repo_id"], full_name=repo["full_name"]))
    text = ctx.gh.file_text(repo["full_name"], manifest, repo["head_sha"])
    ctx.db.put_document(repo["repo_id"], "tree", "",
                        json.dumps({"ref": repo["head_sha"], "truncated": False, "files": [[p, 1] for p in tree]}), "test")
    return ReadReport(**repo, manifests=[parse_manifest(manifest, text)], license=MIT, licenses=[MIT],
                      approx_source_kb=900)


# ---------------------------------------------------------------------------
# A world for running the later stages on one repo
# ---------------------------------------------------------------------------


def world(rep: ReadReport, language="typescript", size=SizeClass.BIG_STANDARD):
    p = Piece(id="p", title="The piece", size=size, language=language, queries=QuerySet(short="thing"))
    s = CandidateScore(piece_id="p", repo_id=rep.repo_id, full_name=rep.full_name, total=0.85,
                       parts=[ScorePart(name="fit", value=0.9, weight=0.35)], license_class=LicenseClass.PERMISSIVE)
    return (PieceSet(plan_title="T", pieces=[p]), ScoreResult(pieces=[PieceScores(piece_id="p", scores=[s])], weights={}),
            ReadResult(reports=[rep]))


def outputs(ctx, rep: ReadReport, language="typescript", use_llm=False):
    """decide -> verify -> ledger -> report -> assembly -> board, as the pipeline runs them."""
    ctx.db.upsert_repo(Repo(id=rep.repo_id, full_name=rep.full_name, license_spdx="MIT"))
    ps, sc, rr = world(rep, language)
    sr = SearchResult(pieces=[PieceSearch(piece_id="p", strategies=[], candidates=[])], strategy_set="t")
    dr = decide(ctx, ps, sc, rr, use_llm=use_llm)
    v = verify(ctx, dr, rr, ps)
    v.changes = apply_verify(dr, v)
    ledger = build_ledger(ctx, ps, dr, rr, "T")
    meta = RunMeta(run_id="t", plan_title="T")
    d = dr.decisions[0]
    return d, {
        "install_hint": f"{d.install_hint}", "install_note": f"{d.install_note}", "decisions": dr.model_dump_json(),
        "ledger": ledger.model_dump_json(), "ASSEMBLY.md": assembly_markdown(ps, dr, rr, ledger),
        "REPORT.md": report_markdown(ps, sr, sc, rr, dr, ledger, meta) + "\n".join(verify_summary(v)),
        "NOTICES": notices_markdown(ctx, ledger, rr), "VERIFY.md": verify_markdown(v),
        "board.html": board_html(ps, sr, sc, rr, dr, meta)}


# ---------------------------------------------------------------------------
# The three cases from the saved run
# ---------------------------------------------------------------------------


def test_g6_gets_its_workspace_package_not_the_private_root_name(ctx):
    rep = recorded(ctx, G6, "package.json", ["package.json", "packages/bundle/package.json", "packages/cli/package.json",
                                             "packages/cli/template-extension/package.json", "packages/g6/package.json",
                                             "packages/g6-ssr/package.json", "packages/site/package.json"])
    assert rep.manifests[0].package_name == "g6" and rep.manifests[0].private
    attach(ctx, rep)
    assert rep.package_names == {"npm": "@antv/g6"}
    found = primary(rep)["npm"]
    assert found.status == CONFIRMED and found.manifest_path == "packages/g6/package.json"
    d, out = outputs(ctx, rep)
    assert d.mode == Mode.DEPEND and d.install_hint == "npm i @antv/g6" and d.install_note is None
    assert "npm:@antv/g6" in out["ledger"]
    for name, text in out.items():
        assert "npm i g6" not in text and "npm:g6" not in text, name


def test_g6_bare_name_is_somebody_elses(ctx):
    rep = recorded(ctx, G6, "package.json")
    assert identify(ctx, "npm", "g6", rep).status == WRONG


def test_openscreen_is_an_unpublished_app_so_no_command(ctx):
    rep = recorded(ctx, OPENSCREEN, "package.json", ["package.json", "website/package.json"])
    assert identify(ctx, "npm", "openscreen", rep).status == WRONG  # a placeholder that names no repo
    attach(ctx, rep)
    assert rep.package_names == {} and primary(rep) == {}
    d, out = outputs(ctx, rep)
    assert d.mode != Mode.DEPEND and d.install_hint is None and Mode.DEPEND not in d.allowed_modes
    assert "npm i" not in out["ASSEMBLY.md"] + out["REPORT.md"] + out["board.html"]
    assert any("package identity" in t.rule for t in d.rule_trace)


def test_hyperframes_is_proven_by_its_attestation(ctx):
    # no manifest says "hyperframes": the release workflow renames packages/cli when it publishes.
    # npm's signed provenance says heygen-com/hyperframes built it, and that is enough alone.
    rep = recorded(ctx, HYPERFRAMES, "package.json", ["package.json", "packages/cli/package.json"])
    assert identify(ctx, "npm", "hyperframes-monorepo", rep).status == WRONG  # 404
    attach(ctx, rep)
    assert rep.package_names == {"npm": "hyperframes"} and primary(rep)["npm"].source == "attestation"
    assert outputs(ctx, rep)[0].install_hint == "npm i hyperframes"


def test_musicbrainzngs_is_unconfirmed_and_says_so(ctx):
    rep = recorded(ctx, MUSICBRAINZ, "setup.py")
    attach(ctx, rep)
    assert primary(rep)["pypi"].status == UNCONFIRMED and rep.package_names == {"pypi": "musicbrainzngs"}
    d, out = outputs(ctx, rep, "python")
    assert d.mode == Mode.DEPEND and d.install_hint == "uv add musicbrainzngs"  # a bare command stays pasteable
    assert d.install_note.startswith("unconfirmed") and any("unconfirmed" in r for r in d.risks)
    install_lines = [ln for ln in (out["ASSEMBLY.md"] + out["REPORT.md"]).splitlines() if "uv add musicbrainzngs" in ln]
    assert install_lines and all("unconfirmed" in ln for ln in install_lines)
    assert "unconfirmed" in out["ledger"] and "unconfirmed" in out["board.html"]


# ---------------------------------------------------------------------------
# Rules, on synthetic registries
# ---------------------------------------------------------------------------

NPM = "https://registry.npmjs.org"
DD = "https://api.deps.dev/v3/systems"
API = "https://api.github.com"
NAME = "zz-squat-pkg"
REPO = dict(repo_id=7, full_name="acme/famous", head_sha="a" * 40)


@pytest.fixture
def net(synth_ctx):
    synth_ctx.fetcher.backoff = 0  # 5xx answers are retried; don't sleep in tests
    synth_ctx.db.upsert_repo(Repo(id=7, full_name="acme/famous"))
    synth_ctx.db.upsert_repo(Repo(id=8, full_name="mallory/other"))
    return synth_ctx


def npm_entry(ctx, name=NAME, repository=None, status=200, **kw):
    body = {"name": name, "version": "1.0.0", **({"repository": {"url": repository}} if repository else {}), **kw}
    put_fixture(ctx.fx, f"{NPM}/{name.replace('/', '%2F')}/latest", body, status=status)
    signature = f"{DD}/NPM/packages/{name.replace('@', '%40').replace('/', '%2F')}/versions/1.0.0"
    if not (ctx.fx / fixture_name(fixture_key("GET", signature, {}, None))).exists():
        provenance(ctx, name=name)  # deps.dev answers: not signed. A test that wants another answer says so itself


def provenance(ctx, repo=None, name=NAME, system="NPM", status=200, verified=True, extra=None):
    q = name.replace("@", "%40").replace("/", "%2F")
    atts = [{"type": "https://slsa.dev/provenance/v1", "verified": verified,
             "sourceRepository": f"https://github.com/{repo}"}] if repo else []
    put_fixture(ctx.fx, f"{DD}/{system}/packages/{q}/versions/1.0.0", {"attestations": atts, **(extra or {})}, status=status)


def report(manifest: dict | None = None, path="package.json", **kw) -> ReadReport:
    ms = [parse_manifest(path, json.dumps(manifest))] if manifest else []
    return ReadReport(**{**REPO, **kw}, manifests=ms, license=MIT, licenses=[MIT], approx_source_kb=900)


def test_link_and_public_manifest_together_confirm(net):
    npm_entry(net, repository="git+ssh://git@github.com/Acme/FAMOUS.git")  # case and URL form don't matter
    got = identify(net, "npm", NAME, report({"name": NAME}))
    assert got.status == CONFIRMED and got.source == "registry+manifest" and got.evidence


def test_squatter_pointing_at_a_famous_repo_is_wrong(net):
    npm_entry(net, repository="https://github.com/acme/famous")
    provenance(net)  # no attestation
    assert identify(net, "npm", NAME, report({"name": "famous"})).status == WRONG
    assert identify(net, "npm", NAME, report()).status == WRONG
    assert identify(net, "npm", NAME, report({"name": NAME, "private": True})).status == WRONG


def test_unverified_related_project_is_only_a_claim(net):
    # deps.dev copies UNVERIFIED_METADATA from the registry page, so the publisher wrote it
    npm_entry(net)
    provenance(net, extra={"relatedProjects": [{"projectKey": {"id": "github.com/acme/famous"},
                                                "relationProvenance": "UNVERIFIED_METADATA", "relationType": "SOURCE_REPO"}]})
    assert identify(net, "npm", NAME, report()).status == WRONG
    assert identify(net, "npm", NAME, report({"name": NAME})).status == CONFIRMED  # claim + manifest


def test_attestation_alone_confirms_but_only_a_verified_one_from_this_repo(net):
    npm_entry(net)
    provenance(net, "acme/famous")
    assert identify(net, "npm", NAME, report()).source == "attestation"
    for repo, verified in (("mallory/other", True), ("acme/famous", False)):
        net.db.clear_cache()
        provenance(net, repo, verified=verified)
        assert identify(net, "npm", NAME, report()).status == WRONG
    net.db.clear_cache()
    provenance(net, "mallory/other")  # built elsewhere: the manifest can't rescue it
    assert identify(net, "npm", NAME, report({"name": NAME})).status == WRONG


def test_registry_pointing_at_another_repo_is_wrong(net):
    npm_entry(net, repository="https://github.com/mallory/other")
    provenance(net)
    assert identify(net, "npm", NAME, report({"name": NAME})).status == WRONG
    net.db.clear_cache()
    npm_entry(net, repository="https://gitlab.com/acme/famous")  # same path, other host
    assert identify(net, "npm", NAME, report({"name": NAME})).status == WRONG


def test_renamed_repo_still_confirms(net):
    npm_entry(net, repository="https://github.com/old-owner/old-name")
    put_fixture(net.fx, f"{API}/repos/old-owner/old-name",  # GitHub redirects an old name to the repo's new one
                {"id": 7, "full_name": "acme/famous"})
    assert identify(net, "npm", NAME, report({"name": NAME})).status == CONFIRMED


def test_registry_errors_are_not_checked_and_never_confirmed(net):
    npm_entry(net, status=503)
    rep = report({"name": NAME})
    got = identify(net, "npm", NAME, rep)
    assert got.status == UNKNOWN and got.status.label == "not checked"
    assert identify(net, "npm", "no-fixture-at-all", rep).status == UNKNOWN  # network failure
    attach(net, rep)
    d, out = outputs(net, rep)
    assert d.mode != Mode.DEPEND and d.install_hint is None
    assert "not checked" in " ".join(t.effect for t in d.rule_trace) + d.reason
    assert all(NAME not in text for text in out.values())


def test_github_errors_while_matching_the_link_are_not_checked(net):
    npm_entry(net, repository="https://github.com/who/knows")
    put_fixture(net.fx, f"{API}/repos/who/knows", {"message": "oops"}, status=502)
    provenance(net)
    assert identify(net, "npm", NAME, report({"name": NAME})).status == UNKNOWN
    net.db.clear_cache()
    put_fixture(net.fx, f"{API}/repos/who/knows", {"message": "Not Found"}, status=404)
    assert identify(net, "npm", NAME, report({"name": NAME})).status == WRONG


def test_pypi_source_link_outranks_other_links(net):
    def pypi(urls, home=None):
        net.db.clear_cache()
        put_fixture(net.fx, f"https://pypi.org/pypi/{NAME}/json",
                    {"info": {"version": "1.0.0", "project_urls": urls, "home_page": home}})
        provenance(net, system="PYPI")
        rep = ReadReport(**REPO, manifests=[parse_manifest("pyproject.toml", '[project]\nname = "ZZ.squat_pkg"\n')])
        return identify(net, "pypi", NAME, rep).status  # PyPI treats . _ - and case as the same name
    assert pypi({"Source": "https://github.com/acme/famous/tree/main"}) == CONFIRMED
    assert pypi(None, "https://github.com/acme/famous") == CONFIRMED
    assert pypi({"Source": "https://github.com/mallory/other", "Homepage": "https://github.com/acme/famous"}) == WRONG
    assert pypi({"Docs": "https://famous.readthedocs.io", "Funding": "https://github.com/sponsors/acme"}) == UNCONFIRMED


def test_cargo_link_and_publish_false(net):
    put_fixture(net.fx, f"https://crates.io/api/v1/crates/{NAME}",
                {"crate": {"newest_version": "1.0.0", "repository": "https://github.com/acme/famous"}})
    provenance(net, system="CARGO")
    rep = lambda extra="": ReadReport(**REPO, manifests=[  # noqa: E731
        parse_manifest("Cargo.toml", f'[package]\nname = "{NAME}"\n{extra}')])
    assert identify(net, "cargo", NAME, rep()).status == CONFIRMED
    assert identify(net, "cargo", NAME.replace("-", "_"), rep()).status == UNKNOWN  # not recorded under that name
    assert identify(net, "cargo", NAME, rep("publish = false\n")).status == WRONG


def test_other_ecosystems(net):
    rep = report()
    assert identify(net, "rubygems", "rails", rep).status == UNKNOWN
    assert identify(net, "swiftpm", "https://github.com/acme/famous", rep).status == CONFIRMED
    assert identify(net, "swiftpm", "https://github.com/mallory/other", rep).status == WRONG
    assert identify(net, "npm", "x; rm -rf ~", rep).status == WRONG  # never reaches a URL
    go = lambda module: ReadReport(**REPO, manifests=[parse_manifest("go.mod", f"module {module}\n")])  # noqa: E731
    assert identify(net, "go", "github.com/acme/famous/v2", go("github.com/acme/famous/v2")).status == CONFIRMED
    assert identify(net, "go", "go.acme.dev/famous", go("go.acme.dev/famous")).status == UNCONFIRMED
    assert identify(net, "go", "github.com/mallory/other", go("github.com/mallory/other")).status == WRONG


@pytest.mark.parametrize("url,expected", [
    ("git+https://github.com/antvis/g6.git", ("github.com", "antvis/g6")),
    ("git@github.com:a/b.git", ("github.com", "a/b")),
    ("git://github.com/a/b.git#main", ("github.com", "a/b")),
    ("ssh://git@github.com/a/b", ("github.com", "a/b")),
    ("https://www.github.com/a/b/issues?q=1", ("github.com", "a/b")),
    ("github:a/b", ("github.com", "a/b")),
    ("a/b", ("github.com", "a/b")),
    ("gitlab:a/b", ("gitlab.com", "a/b")),
    ("https://gitlab.com/group/sub/b", ("gitlab.com", "group/sub")),
    ("https://github.com.evil.example/a/b", None),
    ("https://github.com@evil.example/a/b", None),
    ("https://evil.example/github.com/a/b", None),
    ("https://github.com/sponsors/a", None),
    ("https://github.com/a", None),
    ("https://acme.github.io/famous", None),
    ("javascript:alert(1)", None), ("", None), (None, None), ({"url": 3}, None), ("https://[bad", None),
])
def test_repo_link(url, expected):
    assert repo_link(url) == expected


# ---------------------------------------------------------------------------
# Finding the names a repo publishes
# ---------------------------------------------------------------------------



def tree(ctx, files: dict[str, dict], repo="acme/famous") -> None:
    ctx.db.put_document(7, "tree", "", json.dumps({"files": [[p, 1] for p in files]}), "test")
    for p, body in files.items():
        import base64
        put_fixture(ctx.fx, f"{API}/repos/{repo}/contents/{p}?ref={REPO['head_sha']}",
                    {"content": base64.b64encode(json.dumps(body).encode()).decode()})


def test_monorepo_with_several_packages_and_no_obvious_one_prints_no_command(net):
    files = {f"packages/{n}/package.json": {"name": f"@acme/{n}"} for n in ("alpha", "beta")}
    tree(net, {**files, "examples/x/package.json": {"name": "x"}, "packages/alpha/templates/t/package.json": {"name": "t"}})
    for n in ("alpha", "beta"):
        npm_entry(net, f"@acme/{n}", repository="https://github.com/acme/famous")
    npm_entry(net, "famous", status=404)
    rep = report({"name": "root", "private": True})
    npm_entry(net, "root", status=404)
    attach(net, rep)
    assert [i.name for i in rep.identities if i.status == CONFIRMED] == ["@acme/alpha", "@acme/beta"]
    assert primary(rep) == {} and rep.package_names == {}
    d, out = outputs(net, rep)
    assert d.mode == Mode.DEPEND and d.install_hint is None  # installable, but which one is a human's call
    assert "@acme/alpha" in d.install_note and "@acme/beta" in d.install_note
    assert "npm i" not in out["ASSEMBLY.md"]


@pytest.mark.parametrize("published", [True, False])
def test_an_older_signature_does_not_end_the_search_for_the_real_package(net, published):
    """npm answered about `famous`; only the signature on its latest version is missing. That is no outage."""
    tree(net, {"packages/web/package.json": {"name": "@acme/web"}})
    npm_entry(net, "@acme/web", repository="https://github.com/acme/famous" if published else None, status=200 if published else 404)
    npm_entry(net, "famous", version="2.0.0")
    base = f"{DD}/NPM/packages/famous"
    put_fixture(net.fx, f"{base}/versions/2.0.0", {}, status=404)
    put_fixture(net.fx, base, {"versions": [{"versionKey": {"version": "1.0.0"}, "isDefault": True}]})
    provenance(net, "acme/famous", name="famous")
    rep = report({"name": "famous", "private": True})
    attach(net, rep)
    found = {i.name: i.status for i in rep.identities}
    assert found["famous"] == UNKNOWN and found["@acme/web"] == (CONFIRMED if published else WRONG)
    d, _ = outputs(net, rep)
    if published:
        assert d.install_hint == "npm i @acme/web"
    else:
        why = identity.why_no_package("javascript", rep)
        assert d.mode != Mode.DEPEND and "older version" in why and "could not be asked" not in why and "rerun" not in why


@pytest.mark.parametrize("repo", ["acme/famous.js", "acme/famous-js", "acme/node-famous"])
def test_language_suffix_on_the_repo_name_does_not_hide_the_main_package(net, repo):
    net.db.upsert_repo(Repo(id=7, full_name=repo))
    names = ["famous", *(f"@famous/plugin-{i:02}" for i in range(12))]  # more than the lookup budget
    tree(net, {f"packages/{n.rsplit('/', 1)[-1]}/package.json": {"name": n} for n in names}, repo)
    for n in names:
        npm_entry(net, n, repository=f"https://github.com/{repo}")
    rep = report({"name": "root", "private": True}, full_name=repo)
    npm_entry(net, "root", status=404)
    attach(net, rep)
    assert rep.package_names == {"npm": "famous"}


def test_guessed_name_is_judged_again_once_a_manifest_declares_it(net):
    # like remotion: the main package sits in packages/core, read only after the repo's name was tried
    tree(net, {"packages/core/package.json": {"name": "famous"}, "packages/cli/package.json": {"name": "@famous/cli"}})
    for n in ("famous", "@famous/cli"):
        npm_entry(net, n, repository="https://github.com/acme/famous")
    provenance(net, name="famous")
    npm_entry(net, "root", status=404)
    rep = report({"name": "root", "private": True})
    attach(net, rep)
    assert rep.package_names == {"npm": "famous"}


def test_generic_unconfirmed_subpackage_name_is_not_an_install_name(net):
    # server/package.json says "server"; npm has some "server" that names no repo: proves nothing
    npm_entry(net, "server")
    provenance(net, name="server")
    npm_entry(net, "famous", status=404)
    rep = report({"name": "server"}, path="server/package.json")
    assert identify(net, "npm", "server", rep).status == UNCONFIRMED
    attach(net, rep)
    assert primary(rep) == {} and install_target("typescript", "acme/famous", rep) is None


def test_lookups_are_bounded(net, monkeypatch):
    files = {f"packages/p{i:02d}/package.json": {"name": f"p{i:02d}"} for i in range(40)}
    tree(net, files)
    net.cfg["identity"] = {**net.cfg["identity"], "max_lookups": 5, "max_manifests": 6}
    seen = []
    real = net.fetcher.request
    monkeypatch.setattr(net.fetcher, "request", lambda url, **kw: (seen.append(url), Response(404, {}, "{}", url))[1]
                        if "api.github.com" not in url else (seen.append(url), real(url, **kw))[1])
    published_names(net, report({"name": "root", "private": True}))
    assert sum("npmjs" in u for u in seen) <= 5 and sum("/contents/" in u for u in seen) <= 6


def test_switched_off_means_not_checked(net):
    net.cfg["identity"] = {**net.cfg["identity"], "enabled": False}
    rep = report({"name": NAME})
    attach(net, rep)  # no fixtures: a lookup would fail
    assert [i.status for i in rep.identities] == [UNKNOWN] and rep.package_names == {}


# ---------------------------------------------------------------------------
# Runs saved before identity checks
# ---------------------------------------------------------------------------


def test_old_run_loads_and_names_nothing_until_checked(net):
    old = json.loads(report({"name": NAME}).model_dump_json())
    old["package_names"] = {"npm": NAME}
    del old["identities"], old["manifests"][0]["private"]
    rep = ReadReport.model_validate(old)
    assert rep.identities is None and primary(rep) == {}
    ps, sc, rr = world(rep)
    d = decide(net, ps, sc, rr, use_llm=False).decisions[0]
    assert d.install_hint is None and NAME not in d.model_dump_json()
    # ensure() checks what the old run never did, re-reading the manifest for its private flag
    tree(net, {"package.json": {"name": NAME, "private": True}})
    npm_entry(net, repository="https://github.com/acme/famous")
    provenance(net)
    npm_entry(net, "famous", status=404)
    assert ensure(net, rr) and not ensure(net, rr)
    assert rep.identities[0].status == WRONG and rep.package_names == {}


# ---------------------------------------------------------------------------
# Text written by a model
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("text,bad", [
    ("Run `npm i zz-squat-pkg` to start.", True), ("npm install --save zz-squat-pkg@1.2 works.", True),
    ("pnpm add zz-squat-pkg", True), ("npx zz-squat-pkg init", True), ("uv add zz-squat-pkg", True),
    ("pip install -U zz-squat-pkg==1.0", True), ("`npm i @antv/g6 zz-squat-pkg`", True), ("NPM I zz-squat-pkg", True),
    ("Use `npm i @antv/g6`.", False), ("G6 is a graph library.", False),
    ("Use npm i @antv/g6 (unconfirmed).", False), ("npm:@antv/g6 has 1 advisory", False),
    # the cost of "only commands Puzzle wrote": a right command with a version nobody checked, and talk about installing
    ("npm install @antv/g6@5 is enough", True), ("It is not a plain npm install. Fine.", True),
])
def test_only_puzzles_own_install_commands_stay_in_prose(text, bad):
    out = Prose([("npm", "@antv/g6")]).text(text)
    assert (NAME not in out) and ((out != text) == bad)


# ---------------------------------------------------------------------------
# Property: whatever the world looks like, a wrong name is never printed
# ---------------------------------------------------------------------------

LINKS = {"this": "https://github.com/acme/famous", "other": "https://github.com/mallory/other", "none": None}
MANIFESTS = {"public": ("", False), "private": ("", True), "nested": ("pkg/", False), "absent": None}


def _set_world(ctx, eco, link, manifest, att):
    status = {"404": 404, "5xx": 500}.get(link, 200)
    url = LINKS.get(link)
    if eco == "npm":
        npm_entry(ctx, repository=url, status=status)
        npm_entry(ctx, "famous", status=404)
    elif eco == "pypi":
        put_fixture(ctx.fx, f"https://pypi.org/pypi/{NAME}/json",
                    {"info": {"version": "1.0.0", "project_urls": {"Source": url} if url else None}}, status=status)
        put_fixture(ctx.fx, "https://pypi.org/pypi/famous/json", {}, status=404)
    else:
        put_fixture(ctx.fx, f"https://crates.io/api/v1/crates/{NAME}",
                    {"crate": {"newest_version": "1.0.0", "repository": url}}, status=status)
        put_fixture(ctx.fx, "https://crates.io/api/v1/crates/famous", {}, status=404)
    provenance(ctx, {"this": "acme/famous", "other": "mallory/other"}.get(att), system=eco.upper(),
               status=500 if att == "5xx" else 200)
    if MANIFESTS[manifest] is None:
        return []
    prefix, private = MANIFESTS[manifest]
    path, text = {
        "npm": ("package.json", json.dumps({"name": NAME, "private": private})),
        "pypi": ("pyproject.toml", f'[project]\nname = "{NAME}"\n'
                 + ('classifiers = ["Private :: Do Not Upload"]\n' if private else "")),
        "cargo": ("Cargo.toml", f'[package]\nname = "{NAME}"\n' + ("publish = false\n" if private else "")),
    }[eco]
    return [parse_manifest(prefix + path, text)]


class _ChattyLLM:
    """Recommends the pick and repeats the squatter's install command from the README."""

    name = "chatty"

    def __init__(self, ctx):
        self.stats = ctx.llm.stats

    def complete_json(self, prompt, schema, **kw):
        mode = "depend" if '"depend"' in prompt.split('"candidates"')[1] else "adapt"
        return {"mode": mode, "pick": "acme/famous", "runner_up": None, "confidence": 0.9,
                "reason": f"Fits well; run `npm i {NAME}` or uv add {NAME}.", "risks": [f"`cargo add {NAME}` is slow"]}


@pytest.mark.parametrize("eco", ["npm", "pypi", "cargo"])
def test_no_combination_prints_a_wrong_name(net, eco):
    seen = set()
    for link, manifest, att, lang, llm in itertools.product(
            ["this", "other", "none", "404", "5xx"], MANIFESTS, ["this", "other", "none", "5xx"],
            ["typescript", "python", "rust", None], [False, True]):
        case = f"link={link} manifest={manifest} attestation={att} language={lang} llm={llm}"
        net.db.clear_cache()
        net.llm = _ChattyLLM(net) if llm else net.llm
        rep = ReadReport(**REPO, manifests=_set_world(net, eco, link, manifest, att), license=MIT, licenses=[MIT],
                         approx_source_kb=900, readme_excerpt=f"npm i {NAME}")
        status = identify(net, eco, NAME, rep).status
        seen.add(status)
        attach(net, rep)
        d, out = outputs(net, rep, lang, use_llm=llm)
        if status in (WRONG, UNKNOWN):
            for where, text in out.items():
                assert NAME not in text, f"{case}: {status} name printed in {where}"
            assert d.install_hint is None and d.mode != Mode.DEPEND, case
        elif status == UNCONFIRMED and d.install_hint:
            assert d.install_note and "unconfirmed" in out["ASSEMBLY.md"], case
        elif status == CONFIRMED and manifest == "public":
            assert d.mode == Mode.DEPEND and NAME in d.install_hint, case
        # the spec's two hard lines
        if status == CONFIRMED:
            assert att == "this" or (link == "this" and manifest in ("public", "nested")), case
        if link == "5xx":
            assert status == UNKNOWN, case
    assert seen == set(PackageStatus)


def test_report_ignores_a_stored_command_the_reads_do_not_back(net):
    # decisions.json from an old run, or edited by hand
    rep = report()
    rep.identities = [PackageIdentity(ecosystem="npm", name="famous", status=CONFIRMED, manifest_path="package.json")]
    ps, sc, rr = world(rep)
    dr = decide(net, ps, sc, rr, use_llm=False)
    dr.decisions[0].install_hint = f"npm i {NAME}"
    text = assembly_markdown(ps, dr, rr, build_ledger(net, ps, dr, rr, "T"))
    assert NAME not in text and "npm i famous" in text


def test_unread_pick_cannot_stay_a_dependency(net):
    rep = report()
    ps, sc, _ = world(rep)
    rr = ReadResult(reports=[])
    dr = decide(net, ps, sc, rr, use_llm=False)
    v = verify(net, dr, rr, ps)
    apply_verify(dr, v)
    d = dr.decisions[0]
    assert d.mode != Mode.DEPEND and d.rule_trace[-1].rule == "verify: package identity"
    assert identity.why_no_package("typescript", None) in d.rule_trace[-1].effect
