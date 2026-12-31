"""Stage 6b verify: depend packages, transitive license audit (synthetic deps.dev), uv resolution (live)."""

import itertools
import os

import pytest

from conftest import proven, put_fixture
from puzzle.models import Decision, DecisionResult, Mode, PackageCheck, ReadReport, ReadResult, RuleStep, VerifyResult
from puzzle.verify import (
    apply_verify,
    audit_package,
    depend_packages,
    resolve_python,
    verify,
    verify_markdown,
    verify_summary,
)

DD = "https://api.deps.dev/v3/systems"


def _dec(pid, mode, rid):
    return Decision(piece_id=pid, mode=mode, pick=f"o/r{rid}", pick_repo_id=rid, reason="r",
                    license_consequence="c", confidence=0.8)


def test_depend_packages_only_depend_with_known_registry():
    dr = DecisionResult(decisions=[_dec("a", Mode.DEPEND, 1), _dec("b", Mode.COPY, 2), _dec("c", Mode.DEPEND, 3)])
    rr = ReadResult(reports=[ReadReport(repo_id=1, full_name="o/r1", **proven({"pypi": "lib1", "swiftpm": "https://github.com/o/r1"})),
                             ReadReport(repo_id=2, full_name="o/r2", **proven({"pypi": "lib2"})),
                             ReadReport(repo_id=3, full_name="o/r3")])
    assert depend_packages(dr, rr) == [("a", "pypi", "lib1")]


def _graph(fx):
    put_fixture(fx, f"{DD}/PYPI/packages/mitlib", {"versions": [{"versionKey": {"version": "1.0"}, "isDefault": True}]})
    put_fixture(fx, f"{DD}/PYPI/packages/mitlib/versions/1.0:dependencies", {"nodes": [
        {"versionKey": {"name": "mitlib", "version": "1.0"}, "relation": "SELF"},
        {"versionKey": {"name": "gpldep", "version": "2.0"}, "relation": "DIRECT"},
        {"versionKey": {"name": "okdep", "version": "3.0"}, "relation": "INDIRECT"},
        {"versionKey": {"name": "mystery", "version": "0.1"}, "relation": "INDIRECT"}]})
    put_fixture(fx, f"{DD}/PYPI/packages/gpldep/versions/2.0", {"licenses": ["GPL-3.0-only"]})
    put_fixture(fx, f"{DD}/PYPI/packages/okdep/versions/3.0", {"licenses": ["MIT OR Apache-2.0"]})
    put_fixture(fx, f"{DD}/PYPI/packages/mystery/versions/0.1", {"licenses": []})


def test_audit_flags_gpl_dependency_of_mit_library(synth_ctx):
    _graph(synth_ctx.fx)
    chk = audit_package(synth_ctx, "p", "pypi", "mitlib", {"allow_gpl_dependencies": False})
    assert chk.version == "1.0" and chk.transitive == 3
    assert chk.flagged == ["gpldep 2.0: GPL-3.0-only (strong_copyleft)"] and chk.unknown == ["mystery 0.1"]
    # a GPL-friendly project: nothing to flag
    assert audit_package(synth_ctx, "p", "pypi", "mitlib", {"allow_gpl_dependencies": True}).flagged == []


def test_audit_flags_a_dependency_our_gpl_version_cannot_take(synth_ctx):
    _graph(synth_ctx.fx)
    put_fixture(synth_ctx.fx, f"{DD}/PYPI/packages/okdep/versions/3.0", {"licenses": ["Apache-2.0"]})
    ours = {"project_license": "GPL-2.0-only", "distribution": "public", "allow_gpl_dependencies": True}
    flagged = audit_package(synth_ctx, "p", "pypi", "mitlib", ours).flagged
    assert flagged == [f"{x} (can't be combined with GPL-2.0-only)" for x in ("gpldep 2.0: GPL-3.0-only", "okdep 3.0: Apache-2.0")]
    assert audit_package(synth_ctx, "p", "pypi", "mitlib", {**ours, "distribution": "private"}).flagged == []
    rr = ReadResult(reports=[ReadReport(repo_id=1, full_name="o/r1", **proven({"pypi": "mitlib"}))])
    ours_too = {**ours, "allow_gpl_dependencies": False}
    copyleft, clash = "(copyleft/source-available)", "(licenses our GPL version can't take)"
    for gpl, policy, says in (("GPL-3.0-only", {"project_license": "MIT"}, [f"pulls in gpldep 2.0 {copyleft}"]),
                              ("GPL-3.0-only", ours, [f"pulls in gpldep 2.0, okdep 3.0 {clash}"]),
                              ("GPL-2.0-only", ours_too, [f"pulls in okdep 3.0 {clash}", f"pulls in gpldep 2.0 {copyleft}"])):
        put_fixture(synth_ctx.fx, f"{DD}/PYPI/packages/gpldep/versions/2.0", {"licenses": [gpl]})
        synth_ctx.db.clear_cache()
        synth_ctx.cfg["policy"] = policy
        dr = DecisionResult(decisions=[_dec("a", Mode.DEPEND, 1)])
        checked = verify(synth_ctx, dr, rr)
        assert apply_verify(dr, checked) and not apply_verify(dr, checked), "a second look adds nothing"
        said = dr.decisions[0].license_consequence
        assert all(s in said for s in says) and said.count("pulls in") == len(says), "each is blamed for its own license only"


def test_verify_offline_skips_resolution_and_reports(synth_ctx):
    _graph(synth_ctx.fx)
    dr = DecisionResult(decisions=[_dec("a", Mode.DEPEND, 1), _dec("b", Mode.DEPEND, 2)])
    rr = ReadResult(reports=[ReadReport(repo_id=1, full_name="o/r1", **proven({"pypi": "mitlib"})),
                             ReadReport(repo_id=2, full_name="o/r2", **proven({"pypi": "mitlib"}))])
    v = verify(synth_ctx, dr, rr)
    assert v.resolves[0].ok is None and "offline" in v.resolves[0].error
    assert any("one dependency covers them" in n for n in v.notes)
    assert "gpldep" in verify_markdown(v) and any("pulls in" in s for s in verify_summary(v))


def _depend(pid, allowed=(Mode.DEPEND, Mode.ADAPT, Mode.REFERENCE)):
    d = _dec(pid, Mode.DEPEND, 1)
    d.allowed_modes, d.install_hint = list(allowed), "uv add x"
    return d


def test_unpublished_package_is_found_and_downgrades_depend(synth_ctx):
    put_fixture(synth_ctx.fx, "https://pypi.org/pypi/cua-workspace/json", {"message": "Not Found"}, status=404)
    chk = audit_package(synth_ctx, "1b", "pypi", "cua-workspace", {})
    assert chk.published is False and "not published" in chk.error
    chk.piece_ids = ["1b", "1x"]
    dr = DecisionResult(decisions=[_depend("1b"), _depend("1x", (Mode.DEPEND, Mode.REFERENCE))])
    changes = apply_verify(dr, VerifyResult(packages=[chk]))
    assert [(c.piece_id, c.after) for c in changes] == [("1b", "adapt"), ("1x", "reference")]
    d = dr.decisions[0]
    assert d.install_hint is None and Mode.DEPEND not in d.allowed_modes and d.confidence <= 0.5
    assert d.rule_trace[-1].rule == "verify: unpublished package"


def test_transitive_copyleft_warns_by_default_and_blocks_when_asked():
    chk = PackageCheck(piece_id="2a", ecosystem="pypi", package="beets", piece_ids=["2a"],
                       flagged=["mutagen 1.48.1: GPL-2.0-or-later (strong_copyleft)"])
    dr = DecisionResult(decisions=[_depend("2a")])
    changes = apply_verify(dr, VerifyResult(packages=[chk]))
    d = dr.decisions[0]
    assert changes[0].after == "depend (review)" and d.mode == Mode.DEPEND and d.confidence == 0.4
    assert "mutagen" in d.risks[-1] and "mutagen" in d.license_consequence
    assert apply_verify(dr, VerifyResult(packages=[chk])) == []  # rerun: applied once only
    dr2 = DecisionResult(decisions=[_depend("2a")])
    apply_verify(dr2, VerifyResult(packages=[chk]), {"transitive_copyleft": "block"})
    assert dr2.decisions[0].mode == Mode.ADAPT


GPL = "mutagen 1.48.1: GPL-2.0-or-later (strong_copyleft)"


def _check(eco="pypi", *, flagged=(), published=True, package="x"):
    return PackageCheck(piece_id="p", piece_ids=["p"], ecosystem=eco, package=package, flagged=list(flagged), published=published)


def _applied(checks, vcfg=None, unproven=None, allowed=(Mode.DEPEND, Mode.REFERENCE)):
    dr = DecisionResult(decisions=[_depend("p", allowed)])
    changes = apply_verify(dr, VerifyResult(packages=list(checks), unproven=unproven or {}), vcfg)
    return dr.decisions[0], changes


def test_a_warning_does_not_hide_a_later_unpublished_package():
    d, changes = _applied([_check(flagged=[GPL]), _check("npm", published=False)])
    assert d.mode == Mode.REFERENCE and d.install_hint is None and Mode.DEPEND not in d.allowed_modes
    assert [c.after for c in changes] == ["reference"]
    assert "not published" in changes[0].why and "mutagen" in changes[0].why  # every check counts


@pytest.mark.parametrize("policy", ["warn", "block"])
def test_the_order_of_the_checks_does_not_matter(policy):
    checks = [_check(flagged=[GPL]), _check("npm", published=False), _check("cargo", flagged=["gpldep 2.0: GPL-3.0 (strong_copyleft)"]),
              _check("go")]
    seen = {(d.model_dump_json(), tuple(c.model_dump_json() for c in changes))
            for order in itertools.permutations(checks)
            for d, changes in [_applied(order, {"transitive_copyleft": policy})]}
    assert len(seen) == 1


def test_two_warnings_are_both_kept():
    d, changes = _applied([_check(flagged=[GPL]), _check("npm", flagged=["gpldep 2.0: GPL-3.0 (strong_copyleft)"])])
    assert d.mode == Mode.DEPEND and d.confidence == 0.4 and [c.after for c in changes] == ["depend (review)"]
    for text in (" ".join(d.risks), d.license_consequence, changes[0].why):
        assert "mutagen" in text and "gpldep" in text


def test_blocking_after_a_run_that_only_warned():
    v = VerifyResult(packages=[_check(flagged=[GPL])])
    dr = DecisionResult(decisions=[_depend("p")])
    apply_verify(dr, v, {"transitive_copyleft": "warn"})
    changes = apply_verify(dr, v, {"transitive_copyleft": "block"})
    d = dr.decisions[0]
    assert [c.after for c in changes] == ["adapt"] and d.mode == Mode.ADAPT and d.install_hint is None
    assert len([r for r in d.risks if "mutagen" in r]) == 1  # said once, not once per run
    assert apply_verify(dr, v, {"transitive_copyleft": "block"}) == []


@pytest.mark.parametrize("policy", ["warn", "block"])
def test_applying_the_same_checks_again_changes_nothing(policy):
    v = VerifyResult(packages=[_check(flagged=[GPL]), _check("npm", flagged=["gpldep 2.0: GPL-3.0 (strong_copyleft)", GPL]),
                               _check(flagged=[GPL])])
    dr = DecisionResult(decisions=[_depend("p")])
    assert len(apply_verify(dr, v, {"transitive_copyleft": policy})) == 1
    once = dr.model_dump_json()
    assert apply_verify(dr, v, {"transitive_copyleft": policy}) == [] and dr.model_dump_json() == once


def _run_from_before(store, warned):
    """A run whose verify warned about `warned`, as Puzzle wrote it before every check counted."""
    why = f"pulls in {', '.join(warned)} (copyleft/source-available)"
    d = _depend("p")
    d.rule_trace.append(RuleStep(rule="verify: transitive copyleft", effect=f"{why}; confidence capped at 0.4"))
    d.risks.append(why)
    d.license_consequence += f" Transitively {why}: check these before distributing."
    d.confidence, d.install_hint = 0.4, "uv add mitlib"
    store.save("read", ReadResult(reports=[ReadReport(repo_id=1, full_name="o/r1", **proven({"pypi": "mitlib"}))]))
    store.save("decide", DecisionResult(decisions=[d]))


# the dependency's version may have moved on since, and prose.py cuts a name like npm out of the stored text
@pytest.mark.parametrize("dep,warned", [("gpldep", "gpldep 2.0"), ("gpldep", "gpldep 1.9"), ("npm", "npm 2.0")])
def test_a_run_from_before_reruns_without_a_second_warning(synth_ctx, tmp_path, dep, warned):
    from puzzle.pipeline import stage_verify
    from puzzle.runstore import RunStore

    fx = synth_ctx.fx
    put_fixture(fx, "https://pypi.org/pypi/mitlib/json", {"info": {}})
    put_fixture(fx, f"{DD}/PYPI/packages/mitlib", {"versions": [{"versionKey": {"version": "1.0"}, "isDefault": True}]})
    put_fixture(fx, f"{DD}/PYPI/packages/mitlib/versions/1.0:dependencies", {"nodes": [
        {"versionKey": {"name": dep, "version": "2.0"}, "relation": "DIRECT"}]})
    put_fixture(fx, f"{DD}/PYPI/packages/{dep}/versions/2.0", {"licenses": ["GPL-3.0-only"]})
    store = RunStore.create(tmp_path / "runs", "t")
    _run_from_before(store, [warned])
    before = store.file("decisions.json").read_text()
    for _ in range(2):
        v = stage_verify(synth_ctx, store)
        assert v.packages[0].flagged and v.changes == []
        assert store.file("decisions.json").read_text() == before


@pytest.mark.parametrize("earlier,flagged,again", [
    (["npm 2.0"], ["npm 2.0"], []),  # prose.py leaves nothing of this name: still the same warning
    (["npm 2.0"], ["gpldep 2.0"], ["depend (review)"]),
    (["a 1", "npm 2.0"], ["a 1", "npm 2.0"], []),
    (["a 1", "npm 2.0"], ["a 1", "gpldep 2.0"], ["depend (review)"]),
])
def test_a_warning_that_was_cut_short_hides_no_other_one(earlier, flagged, again):
    from puzzle.prose import Prose

    v, w = ([_check(flagged=[f"{x}: GPL-3.0 (strong_copyleft)" for x in names])] for names in (earlier, flagged))
    dr = DecisionResult(decisions=[_depend("p")])
    apply_verify(dr, VerifyResult(packages=v))
    saved = Prose().clean(dr)
    assert saved != dr
    assert [c.after for c in apply_verify(saved, VerifyResult(packages=w))] == again


def test_unknown_registry_answer_changes_nothing():
    chk = PackageCheck(piece_id="p", ecosystem="pypi", package="x", piece_ids=["p"], published=None)
    dr = DecisionResult(decisions=[_depend("p")])
    assert apply_verify(dr, VerifyResult(packages=[chk])) == [] and dr.decisions[0].mode == Mode.DEPEND
    assert dr.decisions[0].rule_trace == [] or isinstance(dr.decisions[0].rule_trace[0], RuleStep)


@pytest.mark.skipif(os.environ.get("PUZZLE_LIVE") != "1", reason="live test; set PUZZLE_LIVE=1")
def test_live_resolve_python_conflict_and_success():
    ok = resolve_python(["rapidfuzz", "musicbrainzngs"])
    assert ok.ok and any(x.startswith("rapidfuzz==") for x in ok.resolved)
    bad = resolve_python(["numpy<1.20", "librosa>=0.10"])
    assert bad.ok is False and "No solution" in bad.error


def test_stage_verify_rerun_keeps_its_record_of_changes(synth_ctx, tmp_path):
    from puzzle.pipeline import stage_verify
    from puzzle.runstore import RunStore

    put_fixture(synth_ctx.fx, "https://pypi.org/pypi/ghost/json", {"message": "Not Found"}, status=404)
    store = RunStore.create(tmp_path / "runs", "t")
    store.save("decide", DecisionResult(decisions=[_depend("p")]))
    store.save("read", ReadResult(reports=[ReadReport(repo_id=1, full_name="o/r1", **proven({"pypi": "ghost"}))]))
    for _ in range(2):  # second pass: decision is already adapt, the record must survive
        v = stage_verify(synth_ctx, store)
        assert [(c.piece_id, c.after) for c in v.changes] == [("p", "adapt")]
    assert store.load("decide").decisions[0].mode == Mode.ADAPT
    assert "Decisions changed" in store.file("VERIFY.md").read_text()


def test_verify_corrects_the_command_stored_in_an_old_run(synth_ctx, tmp_path):
    from puzzle.pipeline import stage_verify
    from puzzle.runstore import RunStore

    synth_ctx.cfg["verify"]["deps_dev"] = False
    store = RunStore.create(tmp_path / "runs", "t")
    a, b = _depend("a"), _depend("b")
    b.pick, b.pick_repo_id = "o/r2", 2
    a.install_hint = b.install_hint = "npm i stranger"
    a.reason = "Best fit. Install: npm i stranger."
    store.save("decide", DecisionResult(decisions=[a, b]))
    store.save("read", ReadResult(reports=[
        ReadReport(repo_id=1, full_name="o/r1", **proven({"npm": "@o/r1"})),
        ReadReport(repo_id=2, full_name="o/r2", **proven({"npm": "stranger"}, "wrong"))]))
    stage_verify(synth_ctx, store)
    got = {d.piece_id: d for d in store.load("decide").decisions}
    assert got["a"].mode == Mode.DEPEND and got["a"].install_hint == "npm i @o/r1"
    assert got["b"].mode != Mode.DEPEND and got["b"].install_hint is None
    assert "stranger" not in store.file("decisions.json").read_text()


def test_a_failed_resolve_does_not_save_home_paths_or_logins(monkeypatch):
    import subprocess

    from puzzle import verify as v

    err = "error: failed\n\n  in /Users/qzuser/.cache/uv\n  at https://bob:hunter2@pypi.corp/simple\n"
    monkeypatch.setattr(v.shutil, "which", lambda name: name)
    monkeypatch.setattr(v.subprocess, "run", lambda *a, **k: subprocess.CompletedProcess(a, 1, "", err))
    chk = v.resolve_python(["x"])
    assert "error: failed" in chk.error and "qzuser" not in chk.error and "hunter2" not in chk.error
