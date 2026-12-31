"""Attempts to get a stranger's package name past identity.py, or a real one refused.

Written by the tester for #11, not by the builder. A strict xfail is a bug that was reproduced; its
reason says what goes wrong. When the source is fixed the test starts passing, and strict makes that loud.
"""

from __future__ import annotations

import json
import re
import shutil

import pytest
from test_identity import (
    API,
    CONFIRMED,
    DD,
    MIT,
    NAME,
    NPM,
    REPO,
    UNCONFIRMED,
    UNKNOWN,
    WRONG,
    npm_entry,
    outputs,
    provenance,
    report,
    tree,
    world,
)
from test_identity import net as net  # noqa: PLC0414 - the fixture
from test_prose import fetched

from conftest import put_fixture
from puzzle.board import board_data
from puzzle.config import PROJECT_ROOT
from puzzle.decide import decide
from puzzle.identity import (
    attach,
    can_depend,
    identify,
    install_command,
    install_target,
    primary,
    prose_for,
    shown_install,
    why_no_package,
)
from puzzle.manifests import parse_manifest
from puzzle.models import (
    Decision,
    Mode,
    PackageIdentity,
    PackageStatus,
    ReadReport,
    ReadResult,
    Repo,
    RunMeta,
    ScorePart,
    SearchResult,
)
from puzzle.signals import adoption_part

FAMOUS = "https://github.com/acme/famous"


def bug(why: str):
    """A bug that was reproduced and is still in the source."""
    return pytest.mark.xfail(strict=True, reason=why)


def own_package(**kw) -> ReadReport:
    """acme/famous with npm's `famous` proven to be its own."""
    rep = report({"name": "famous"}, **kw)
    rep.identities = [PackageIdentity(ecosystem="npm", name="famous", status=CONFIRMED, manifest_path="package.json")]
    rep.package_names = {"npm": "famous"}
    return rep


class Says:
    """An LLM judge that gives one fixed answer."""

    name = "says"

    def __init__(self, ctx, **answer):
        self.stats = ctx.llm.stats
        self.answer = {"mode": "depend", "pick": "acme/famous", "runner_up": None, "confidence": 0.9, "reason": "Fits.",
                       "risks": []} | answer

    def complete_json(self, prompt, schema, **kw):
        return self.answer


# ---------------------------------------------------------------------------
# Ways round the registry check
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("status", [401, 403, 429, 500, 503])
def test_a_registry_that_refuses_is_not_checked(net, status):
    npm_entry(net, repository=FAMOUS, status=status)
    assert identify(net, "npm", NAME, report({"name": NAME})).status == UNKNOWN


@pytest.mark.parametrize("body", ["", "null", "[]", '"famous"', "<html>captive portal</html>", '{"repository": '])
def test_a_registry_that_answers_nonsense_is_never_confirmed(net, body):
    put_fixture(net.fx, f"{NPM}/{NAME}/latest", body)
    assert identify(net, "npm", NAME, report({"name": NAME})).status == UNKNOWN


@pytest.mark.parametrize("repository", [
    {"url": None}, {"url": ["https://github.com/acme/famous"]}, 7, [], {"directory": "x"}, "https://github.com/", "../..",
])
def test_odd_repository_fields_never_confirm_and_never_crash(net, repository):
    put_fixture(net.fx, f"{NPM}/{NAME}/latest", {"name": NAME, "version": "1.0.0", "repository": repository})
    provenance(net)
    assert identify(net, "npm", NAME, report({"name": NAME})).status == UNCONFIRMED


def test_a_fork_that_kept_the_original_manifest_gets_no_command(net):
    """mallory/other is a fork: its package.json still says `famous`, whose npm page links to acme/famous."""
    npm_entry(net, "famous", repository=FAMOUS)
    provenance(net, name="famous")
    npm_entry(net, "other", status=404)
    fork = ReadReport(repo_id=8, full_name="mallory/other", head_sha="a" * 40, license=MIT, licenses=[MIT],
                      manifests=[parse_manifest("package.json", '{"name": "famous"}')])
    attach(net, fork)
    assert primary(fork) == {} and fork.identities[0].status == WRONG


def test_case_and_rename_do_not_hide_the_owner(net):
    npm_entry(net, repository="HTTPS://GitHub.com/ACME/Famous/tree/main/packages/x")
    assert identify(net, "npm", NAME, report({"name": NAME}, full_name="Acme/Famous")).status == CONFIRMED


def test_a_name_reused_by_another_repo_after_a_rename_is_wrong(net):
    """old/name used to redirect to acme/famous; someone registered it again, so it is repo 99 now."""
    npm_entry(net, repository="https://github.com/old/name")
    put_fixture(net.fx, f"{API}/repos/old/name", {"id": 99, "full_name": "old/name"})
    provenance(net)
    assert identify(net, "npm", NAME, report({"name": NAME})).status == WRONG


def test_scoped_and_bare_names_are_different_packages(net):
    npm_entry(net, "@acme/famous", repository=FAMOUS)
    npm_entry(net, "famous", repository="https://github.com/mallory/other")
    provenance(net, name="famous")
    rep = report({"name": "@acme/famous"})
    attach(net, rep)
    assert rep.package_names == {"npm": "@acme/famous"}
    assert identify(net, "npm", "famous", rep).status == WRONG


def test_a_name_declared_only_in_example_folders_is_not_looked_up(net):
    tree(net, {"examples/app/package.json": {"name": "left-pad"}, "docs/package.json": {"name": "docs"},
               "node_modules/left-pad/package.json": {"name": "left-pad"}})
    npm_entry(net, "root", status=404)
    npm_entry(net, "famous", status=404)
    npm_entry(net, "left-pad", repository=FAMOUS)  # a stranger who links here
    rep = report({"name": "root", "private": True})
    attach(net, rep)
    assert "left-pad" not in {i.name for i in rep.identities} and primary(rep) == {}


def test_a_registry_that_goes_down_halfway_leaves_no_command(net):
    """The first workspace package is proven, the main one can't be asked: no guess about which is main."""
    tree(net, {"packages/famous/package.json": {"name": "@acme/famous"}, "packages/zeta/package.json": {"name": "@acme/zeta"}})
    npm_entry(net, "@acme/famous", repository=FAMOUS, status=503)
    npm_entry(net, "@acme/zeta", repository=FAMOUS)
    npm_entry(net, "root", status=404)
    npm_entry(net, "famous", status=404)
    rep = report({"name": "root", "private": True})
    attach(net, rep)
    target = install_target("typescript", "acme/famous", rep)
    assert target is None or target.name != "@acme/famous"


def test_the_same_check_twice_gives_the_same_record(net):
    tree(net, {"packages/famous/package.json": {"name": "@acme/famous"}})
    npm_entry(net, "@acme/famous", repository=FAMOUS)
    npm_entry(net, "root", status=404)
    a, b = report({"name": "root", "private": True}), report({"name": "root", "private": True})
    attach(net, a)
    attach(net, b)
    assert a.identities == b.identities and a.package_names == b.package_names


# ---------------------------------------------------------------------------
# "Confirmed" that isn't
# ---------------------------------------------------------------------------


def test_a_signed_build_from_another_repo_beats_the_publishers_link(net):
    """The page links here and the manifest says the name, but the signed provenance says mallory/other built it."""
    npm_entry(net, repository=FAMOUS)
    provenance(net, "mallory/other")
    assert identify(net, "npm", NAME, report({"name": NAME})).status == WRONG


# Stays open: this looks exactly like an honest package without a signed build record, and 54 of the 80
# confirmed packages in the saved runs have no record naming their repo. A warning on all of those says nothing.
@bug("known gap (DESIGN 64): a squatter who links back to the repo that declares the name is confirmed")
def test_squatting_a_declared_but_never_published_name_is_not_confirmed(net):
    """acme/famous is an app whose package.json lacks "private": true and was never published. Anyone can
    register the name and write `repository: acme/famous` on it."""
    npm_entry(net, repository=FAMOUS, maintainers=[{"name": "mallory"}])
    provenance(net)
    rep = report({"name": NAME})
    attach(net, rep)
    d, _ = outputs(net, rep)
    assert not d.install_hint or d.install_note


# ---------------------------------------------------------------------------
# A stranger's name reaching something a person or agent reads
# ---------------------------------------------------------------------------


def published_by_a_stranger(ctx, rep: ReadReport):
    """deps.dev relates NAME to the repo on its publisher's word alone; identity.py never proved it."""
    ps, sc, rr = world(rep)
    value, detail, ev = adoption_part({"found": True, "primary_package": f"npm:{NAME}", "dependents": 0,
                                       "dependents_version": "1.0.0", "packages": [{"system": "NPM", "name": NAME}]})
    sc.pieces[0].scores[0].parts.append(ScorePart(name="adoption", value=value, weight=0.1, detail=detail, evidence=ev))
    dr = decide(ctx, ps, sc, rr, use_llm=False)
    return ps, sc, rr, dr


def test_adoption_line_never_names_an_unproven_package(net):
    """Seen in the committed run 20261216-004548-music-mapper: remotion-dev/remotion's board card says
    "published as npm:@ohos-ports/remotion-cli", a stranger's port that names remotion as its source."""
    from puzzle.ledger import build_ledger
    from puzzle.report import report_markdown

    rep = own_package()
    ps, sc, rr, dr = published_by_a_stranger(net, rep)
    sr, meta = SearchResult(pieces=[], strategy_set="t"), RunMeta(run_id="t", plan_title="T")
    md = report_markdown(ps, sr, sc, rr, dr, build_ledger(net, ps, dr, rr, "T"), meta)
    board = json.dumps(board_data(ps, sr, sc, rr, dr, meta))
    assert NAME not in md and NAME not in board


SAVED_RUNS = sorted(p.parent for p in (PROJECT_ROOT / "runs").glob("2*/reads.json"))


def unproven_names(folder) -> list[str]:
    """Every `registry:name` and every `npm i name` in a run's files, minus the ones the run's own reads back."""
    reads = json.loads((folder / "reads.json").read_text())["reports"]
    ours = [i for r in reads for i in r["identities"] or [] if i["status"] in ("confirmed", "unconfirmed")]
    proven, names = {f"{i['ecosystem']}:{i['name']}".lower() for i in ours}, {i["name"].lower() for i in ours}
    queries = {h["query"] for p in json.loads((folder / "search.json").read_text())["pieces"] for c in p["candidates"] for h in c["hits"]}
    bad = []
    for f in ("REPORT.md", "ASSEMBLY.md", "VERIFY.md", "THIRD_PARTY_NOTICES.md", "board.html", "decisions.json", "scores.json",
              "puzzle-ledger.json", "reads.json", "run.json", "verify.json"):
        if not (folder / f).exists():
            continue
        text = (folder / f).read_text()
        for q in queries:  # the board lists Puzzle's own searches, such as "npm:date library"
            text = text.replace(json.dumps(q), "")
        text = text.replace("npm:'npm registry'", "")  # the board script's label for that kind of search
        for name in re.findall(r"(?<![\w.])((?:npm|pypi|cargo):@?[A-Za-z0-9][\w./-]*[\w])", text):
            if name.lower() not in proven:
                bad.append(f"{f}: {name}")
        text = re.sub(r'\\n|\\?"', " ", re.sub(r"(?s)<style>.*?</style>", "", text))  # JSON's own quotes end a command
        bad += [f"{f}: {name}" for name in fetched(text) if name and name.lower() not in names]
    return sorted(set(bad))


@pytest.mark.parametrize("planted", ["npm i g6", "Run `npm install -g g6` first", "uv add g6", "npm:g6", "npx g6"])
@pytest.mark.parametrize("name", ["scores.json", "REPORT.md", "board.html", "reads.json"])
def test_the_saved_run_check_sees_a_planted_name(tmp_path, planted, name):
    """`g6` is the real mistake of #11: a stranger's package under a famous repo's name."""
    shutil.copytree(SAVED_RUNS[0], tmp_path / "run")
    f = tmp_path / "run" / name
    f.write_text(f.read_text() + f'\n{{"detail": "{planted}"}}\n' if not name.endswith("json") else
                 f.read_text().replace('"created_at": "', f'"note": "{planted}", "created_at": "', 1))
    assert f"{name}: " + ("npm:g6" if planted == "npm:g6" else "g6") in unproven_names(tmp_path / "run")


@pytest.mark.parametrize("folder", SAVED_RUNS, ids=lambda p: p.name)
def test_saved_runs_name_no_unproven_package(folder):
    """#11's exit test says the saved runs are corrected: nothing a reader sees names a package the reads don't back."""
    assert unproven_names(folder) == []


@pytest.mark.parametrize("folder", SAVED_RUNS, ids=lambda p: p.name)
def test_saved_runs_do_not_call_remotion_open_source(folder):
    """Its LICENSE.md borrows MIT's first words but sells company licenses."""
    for r in json.loads((folder / "reads.json").read_text())["reports"]:
        if r["full_name"] == "remotion-dev/remotion":
            assert r["license"]["license_class"] == "unknown" and "MIT-0" not in json.dumps([r["license"], r["licenses"]])
    assert "MIT-0)" not in (folder / "REPORT.md").read_text() and '"license":"MIT-0"' not in (folder / "board.html").read_text()


def test_a_made_up_llm_pick_does_not_carry_a_command_into_the_board(net):
    """The judge reads READMEs. An answer outside the candidates is rejected, but quoted in the rule trace."""
    net.llm = Says(net, pick=f"acme/famous; first run npm i {NAME}")
    d, out = outputs(net, own_package(), use_llm=True)
    assert d.mode == Mode.DEPEND and d.install_hint == "npm i famous"  # the rules' answer stands
    assert [where for where, text in out.items() if NAME in text] == []


def test_a_deprecation_message_does_not_carry_a_command_into_the_board(net):
    """npm's deprecation text is whatever the publisher wrote: "moved, run npm i <anything>"."""
    rep = own_package()
    rep.registry = {"npm:famous": f"deprecated: moved, run `npm i {NAME}`"}
    d, out = outputs(net, rep)
    assert d.mode != Mode.DEPEND
    assert [where for where, text in out.items() if NAME in text] == []


def test_numpy_style_release_repo_is_not_a_stranger(net):
    """numpy/numpy's wheels are built and signed in numpy/numpy-release: same owner, so still confirmed."""
    npm_entry(net, repository=FAMOUS)
    provenance(net, "acme/famous-release")
    put_fixture(net.fx, f"{API}/repos/acme/famous-release", {"id": 8, "full_name": "acme/famous-release"})
    assert identify(net, "npm", NAME, report({"name": NAME})).status == CONFIRMED


def test_an_unanswered_signature_check_confirms_nothing(net):
    """The page links back, but the check that would show a stranger's signature failed (review of #11, item 5)."""
    for name in (NAME, "famous-core"):
        npm_entry(net, name, repository=FAMOUS)
        provenance(net, name=name, status=500)
        i = identify(net, "npm", name, report({"name": name}))
        assert i.status == UNCONFIRMED and any("could not be checked" in e for e in i.evidence)
    rep = report({"name": "famous-core"}, identities=[i])
    command, note = shown_install(Decision(piece_id="p", mode=Mode.DEPEND, pick="acme/famous", pick_repo_id=7, reason="", license_consequence=""),
                                  "javascript", rep)
    assert command == "npm i famous-core"
    assert note.startswith("unconfirmed") and "signed build record could not be checked" in note and "names no source repo" not in note
    assert prose_for([rep]).text(f"Package `famous-core` is {note} (look-alike packages).") == f"Package `famous-core` is {note} (look-alike packages)."
    # nothing but the failed check ties an unrelated name to the repo, so it isn't shown at all
    assert install_target("javascript", "acme/famous", report({"name": NAME}, identities=[identify(net, "npm", NAME, report({"name": NAME}))])) is None


def _only_an_older_release_is_known(net, signed_by, claims=None):
    """The registry's latest is 2.0.0; deps.dev has seen no more than 1.0.0, which `signed_by` built."""
    base = f"https://api.deps.dev/v3/systems/NPM/packages/{NAME}"
    put_fixture(net.fx, f"{base}/versions/2.0.0", {}, status=404)
    put_fixture(net.fx, base, {"versions": [{"versionKey": {"version": "1.0.0"}, "isDefault": True}]})
    provenance(net, signed_by, extra={"relatedProjects": [{"projectKey": {"id": claims}, "relationProvenance": "UNVERIFIED_METADATA",
                                                           "relationType": "SOURCE_REPO"}]} if claims else None)


@pytest.mark.parametrize(("page", "manifest", "status"), [
    ("https://github.com/mallory/other", None, WRONG), ("https://github.com/mallory/other", {"name": NAME}, WRONG),
    (None, None, UNKNOWN), (None, {"name": NAME, "private": True}, UNKNOWN), (None, {"name": NAME}, UNCONFIRMED),
    (FAMOUS, None, UNKNOWN), (FAMOUS, {"name": NAME}, CONFIRMED)])
def test_an_older_releases_signature_does_not_prove_the_latest(net, page, manifest, status):
    """`npm i` brings 2.0.0. That this repo built 1.0.0 says nothing about who published 2.0.0: the package may have
    changed hands since. Without a signature of its own, 2.0.0 is judged by its page and the repo's manifest."""
    npm_entry(net, repository=page, version="2.0.0")
    _only_an_older_release_is_known(net, "acme/famous", claims="github.com/acme/famous")
    i = identify(net, "npm", NAME, report(manifest))
    assert i.status == status and i.version == "2.0.0" and i.source != "attestation"
    if status in (UNKNOWN, UNCONFIRMED):
        assert any("older" in e for e in i.evidence), "the reader is told why"


def test_a_strangers_signature_on_an_older_release_still_counts_against_it(net):
    npm_entry(net, repository=FAMOUS, version="2.0.0")
    _only_an_older_release_is_known(net, "mallory/other")
    assert identify(net, "npm", NAME, report({"name": NAME})).status == WRONG


def test_a_signature_from_the_same_name_on_another_host_is_a_strangers(net):
    npm_entry(net, repository=FAMOUS)
    provenance(net, extra={"attestations": [{"type": "x", "verified": True, "sourceRepository": "https://gitlab.com/acme/famous"}]})
    assert identify(net, "npm", NAME, report({"name": NAME})).status == WRONG


@pytest.mark.parametrize(("name", "shown"), [("my-app", False), ("server", False), ("@app/web", False), ("famous-js", True), ("@acme/web", True)])
def test_a_generic_root_name_needs_to_resemble_the_repo(net, name, shown):
    """`my-app` in the root manifest, on npm but not linked to the repo, is most likely someone else's (item 3)."""
    npm_entry(net, name)
    rep = report({"name": name})
    attach(net, rep)
    assert [i.status for i in rep.identities if i.name == name] == [UNCONFIRMED]
    assert can_depend("javascript", "acme/famous", rep) is shown and (install_target("javascript", "acme/famous", rep) is not None) is shown
    if not shown:
        assert name not in why_no_package("javascript", rep)


def test_a_generic_root_name_does_not_end_the_search_for_the_real_package(net):
    tree(net, {"packages/core/package.json": {"name": "@acme/core"}})
    npm_entry(net, "my-app")
    npm_entry(net, "famous", status=404)
    npm_entry(net, "@acme/core", repository=FAMOUS)
    rep = report({"name": "my-app"})
    attach(net, rep)
    assert install_command(install_target("javascript", "acme/famous", rep), rep) == "npm i @acme/core"


def test_a_list_of_side_packages_says_it_is_partial():
    """vuejs/core, babel/babel and mui/material-ui: the main package was not among those checked (item 7)."""
    side = [PackageIdentity(ecosystem="npm", name=f"@acme/{n}", status=CONFIRMED, source="x", evidence=[], manifest_path=f"packages/{n}/package.json")
            for n in ("alpha", "beta", "gamma")]
    why = why_no_package("javascript", report(identities=side))
    assert "@acme/alpha, @acme/beta, @acme/gamma" in why
    assert "not a full list" in why and "main one may be missing" in why and "choose the one you need" not in why
    assert prose_for([report(identities=side)]).text(f"No install command: {why}.") == f"No install command: {why}."


# ---------------------------------------------------------------------------
# A real package refused
# ---------------------------------------------------------------------------


def test_an_old_npm_name_with_capitals_is_still_a_name(net):
    """JSONStream, by dominictarr/JSONStream: npm banned capitals later, but the old names still install."""
    net.db.upsert_repo(Repo(id=7, full_name="dominictarr/JSONStream"))
    put_fixture(net.fx, f"{NPM}/JSONStream/latest", {"name": "JSONStream", "version": "1.3.5",
                                                     "repository": {"url": "git://github.com/dominictarr/JSONStream.git"}})
    npm_entry(net, "jsonstream", status=404)
    rep = report({"name": "JSONStream"}, full_name="dominictarr/JSONStream")
    attach(net, rep)
    assert install_command(install_target("javascript", rep.full_name, rep), rep) == "npm i JSONStream"


def test_unconfirmed_root_package_keeps_its_command_with_a_warning(net):
    npm_entry(net, "famous-core")
    rep = report({"name": "famous-core"})
    attach(net, rep)
    d, out = outputs(net, rep)
    assert d.install_hint == "npm i famous-core" and "unconfirmed" in d.install_note
    for ln in (out["ASSEMBLY.md"] + out["REPORT.md"]).splitlines():
        assert "npm i famous-core" not in ln or "unconfirmed" in ln


def test_wrong_for_one_language_does_not_block_the_other(net):
    """The npm name is a stranger's, the PyPI one is theirs."""
    npm_entry(net, "famous", repository="https://github.com/mallory/other")
    provenance(net, name="famous")
    put_fixture(net.fx, "https://pypi.org/pypi/famous/json", {"info": {"version": "1.0.0", "project_urls": {"Source": FAMOUS}}})
    rep = ReadReport(**REPO, license=MIT, licenses=[MIT], manifests=[
        parse_manifest("package.json", '{"name": "famous"}'), parse_manifest("pyproject.toml", '[project]\nname = "famous"\n')])
    attach(net, rep)
    assert rep.package_names == {"pypi": "famous"}
    for language in ("python", "typescript", None):
        assert install_command(install_target(language, "acme/famous", rep), rep) == "uv add famous"


def test_deps_dev_down_still_says_unconfirmed_not_confirmed(net):
    npm_entry(net)
    put_fixture(net.fx, f"{DD}/NPM/packages/{NAME}/versions/1.0.0", {}, status=503)
    assert identify(net, "npm", NAME, report({"name": NAME})).status == UNCONFIRMED
    assert PackageStatus.UNCONFIRMED.label == "unconfirmed"


def test_reads_without_an_identity_record_print_nothing(net):
    rep = report({"name": NAME}, readme_excerpt=f"npm i {NAME}")
    rep.package_names = {"npm": NAME}  # as a run saved before the check had it
    ps, sc, _ = world(rep)
    d = decide(net, ps, sc, ReadResult(reports=[rep]), use_llm=False).decisions[0]
    assert d.install_hint is None and NAME not in d.model_dump_json()
