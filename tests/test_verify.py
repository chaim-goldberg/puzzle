"""Stage 6b verify: depend packages, transitive license audit (synthetic deps.dev), uv resolution (live)."""

import os

import pytest

from conftest import put_fixture
from puzzle.models import Decision, DecisionResult, Mode, ReadReport, ReadResult
from puzzle.verify import audit_package, depend_packages, resolve_python, verify, verify_markdown, verify_summary

DD = "https://api.deps.dev/v3/systems"


def _dec(pid, mode, rid):
    return Decision(piece_id=pid, mode=mode, pick=f"o/r{rid}", pick_repo_id=rid, reason="r",
                    license_consequence="c", confidence=0.8)


def test_depend_packages_only_depend_with_known_registry():
    dr = DecisionResult(decisions=[_dec("a", Mode.DEPEND, 1), _dec("b", Mode.COPY, 2), _dec("c", Mode.DEPEND, 3)])
    rr = ReadResult(reports=[ReadReport(repo_id=1, full_name="o/r1", package_names={"pypi": "lib1", "swiftpm": "X"}),
                             ReadReport(repo_id=2, full_name="o/r2", package_names={"pypi": "lib2"}),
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


def test_verify_offline_skips_resolution_and_reports(synth_ctx):
    _graph(synth_ctx.fx)
    dr = DecisionResult(decisions=[_dec("a", Mode.DEPEND, 1), _dec("b", Mode.DEPEND, 2)])
    rr = ReadResult(reports=[ReadReport(repo_id=1, full_name="o/r1", package_names={"pypi": "mitlib"}),
                             ReadReport(repo_id=2, full_name="o/r2", package_names={"pypi": "mitlib"})])
    v = verify(synth_ctx, dr, rr)
    assert v.resolves[0].ok is None and "offline" in v.resolves[0].error
    assert any("one dependency covers them" in n for n in v.notes)
    assert "gpldep" in verify_markdown(v) and any("pulls in" in s for s in verify_summary(v))


@pytest.mark.skipif(os.environ.get("PUZZLE_LIVE") != "1", reason="live test; set PUZZLE_LIVE=1")
def test_live_resolve_python_conflict_and_success():
    ok = resolve_python(["rapidfuzz", "musicbrainzngs"])
    assert ok.ok and any(x.startswith("rapidfuzz==") for x in ok.resolved)
    bad = resolve_python(["numpy<1.20", "librosa>=0.10"])
    assert bad.ok is False and "No solution" in bad.error
