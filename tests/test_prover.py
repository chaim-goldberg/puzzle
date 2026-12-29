"""The throwaway-runner side of `puzzle prove` (prover/, .github/workflows/prove.yml).

No third-party code and no containers run here: docker, swift, sandbox-exec and git are small fakes
put on PATH, which log how they were called and answer as each test tells them to.
"""

import copy
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parent.parent
PROVER = ROOT / "prover"
RUN_ONE = PROVER / "run_one.py"
HARNESS = PROVER / "harness"
EXAMPLE = json.loads((PROVER / "examples" / "spec.json").read_text())
PYPI, NPM, SWIFT, CANNOT = range(4)  # jobs in the example spec

_mod = importlib.util.spec_from_file_location("run_one", RUN_ONE)
run_one = importlib.util.module_from_spec(_mod)
_mod.loader.exec_module(run_one)


def spec_with(index=PYPI, **changes):
    """The example spec with some fields of one job changed."""
    spec = copy.deepcopy(EXAMPLE)
    spec["jobs"][index].update(changes)
    return spec


# --- validation -------------------------------------------------------------------------------------

def test_example_spec_is_valid():
    run_one.validate_spec(EXAMPLE)


HOSTILE_NAMES = ["", "-r", "--index-url=https://evil.example", "a b", "a;id", "$(id)", "`id`", "../x", "/etc/passwd",
                 "a\n", "a\nb", "a==1", "git+https://evil.example/x", "a[extra]", "a@1", "naïve", "a" * 300, 7, None]


@pytest.mark.parametrize("index", [PYPI, NPM, SWIFT])
@pytest.mark.parametrize("name", HOSTILE_NAMES)
def test_hostile_names_are_rejected(index, name):
    with pytest.raises(run_one.Refused):
        run_one.validate_spec(spec_with(index, name=name))


@pytest.mark.parametrize("index", [PYPI, NPM, SWIFT])
@pytest.mark.parametrize("version", ["", "latest", ">=1.0", "1.0.0 --pre", "1.0.0\n", "1.0.0;id", "file:../x", "*",
                                     "npm:evil@1.0.0", "1.0.0\", from: \"0.0.1", "-1.0.0", "1٠.0.0", 1.0, None])
def test_hostile_versions_are_rejected(index, version):
    with pytest.raises(run_one.Refused):
        run_one.validate_spec(spec_with(index, version=version))


@pytest.mark.parametrize("index", [PYPI, NPM, SWIFT, CANNOT])
@pytest.mark.parametrize("sha", ["", "main", "HEAD", "a" * 39, "a" * 41, "A" * 40, "a" * 40 + "\n", "--upload-pack=id", None])
def test_hostile_shas_are_rejected(index, sha):
    with pytest.raises(run_one.Refused):
        run_one.validate_spec(spec_with(index, sha=sha))


@pytest.mark.parametrize("pick", ["", "a", "a/b/c", "../..", "a/..", "a/.", "-a/b", "a/-b", "a/b?x", "a/b#x", "a/b\n",
                                  "evil.example/a/b", "a/b\", from: \"1", "https://github.com/a/b", None])
def test_hostile_repos_are_rejected(pick):
    for index, extra in ((PYPI, {}), (SWIFT, {"name": pick})):
        with pytest.raises(run_one.Refused):
            run_one.validate_spec(spec_with(index, pick=pick, **extra))


@pytest.mark.parametrize("field", ["product", "import_name"])
@pytest.mark.parametrize("value", ["", "A B", "A\")", "A\nimport Evil", "A;", "-A", "A/../B", "A\\", "é", None])
def test_hostile_swift_products_and_modules_are_rejected(field, value):
    with pytest.raises(run_one.Refused):
        run_one.validate_spec(spec_with(SWIFT, **{field: value}))


@pytest.mark.parametrize("index,value", [(PYPI, "os; import evil"), (PYPI, "a..b"), (PYPI, "a-b"), (NPM, "../../etc"),
                                         (NPM, "ms/../../x"), (NPM, "node:fs"), (NPM, "/abs"), (NPM, "data:text/javascript,1")])
def test_hostile_import_names_are_rejected(index, value):
    with pytest.raises(run_one.Refused):
        run_one.validate_spec(spec_with(index, import_name=value))


@pytest.mark.parametrize("constraints", [["tenacity"], ["-r /etc/passwd"], ["a==1\n--index-url x"], ["a @ file:///x"], [1]])
def test_hostile_constraints_are_rejected(constraints):
    with pytest.raises(run_one.Refused):
        run_one.validate_spec(spec_with(PYPI, constraints=constraints))


@pytest.mark.parametrize("image", ["python:3.12", "evil/python:3@sha256:" + "a" * 64, "--privileged",
                                   "evil.example/python:3@sha256:" + "a" * 64, "node:24@sha256:" + "a" * 64])
def test_only_official_images_pinned_by_digest(image):
    spec = copy.deepcopy(EXAMPLE)
    spec["images"]["pypi"] = image
    with pytest.raises(run_one.Refused):
        run_one.validate_spec(spec)


@pytest.mark.parametrize("index,changes", [
    (PYPI, {"runner": "macos"}), (SWIFT, {"runner": "linux"}), (PYPI, {"runner": "self-hosted"}),
    (PYPI, {"own": "swift-test"}), (SWIFT, {"own": "pytest"}), (PYPI, {"template": "none"}),
    (PYPI, {"template": "cargo"}), (NPM, {"constraints": ["a==1"]}), (PYPI, {"product": "X"}),
    (PYPI, {"cases": []}), (PYPI, {"code": None}), (PYPI, {"code": "x" * 8001}), (CANNOT, {"cannot": None}),
    (CANNOT, {"cannot": "infra"}), (PYPI, {"key": "abc"}), (PYPI, {"piece_id": "a b"}), (PYPI, {"extra": 1}),
    (SWIFT, {"name": "other/repo"}), (PYPI, {"piece_id": "duration-text"}),
])
def test_fields_must_fit_together(index, changes):
    with pytest.raises(run_one.Refused):
        run_one.validate_spec(spec_with(index, **changes))


def test_the_two_cases_must_expect_different_values():
    same = [{"input": i, "expected": "1", "tolerance": None} for i in ("a", "b")]
    with pytest.raises(run_one.Refused):
        run_one.validate_spec(spec_with(PYPI, cases=same))


@pytest.mark.parametrize("limits", [{"install": 0}, {"smoke": 10**9}, {"own": True}, {"memory_gb": 1.5}, {"x": 1}])
def test_limits_are_bounded(limits):
    spec = copy.deepcopy(EXAMPLE)
    spec["limits"].update(limits)
    with pytest.raises(run_one.Refused):
        run_one.validate_spec(spec)


def test_missing_field_is_rejected():
    spec = copy.deepcopy(EXAMPLE)
    del spec["jobs"][0]["sha"]
    with pytest.raises(run_one.Refused):
        run_one.validate_spec(spec)


def test_refusal_message_never_quotes_the_spec():
    spec = spec_with(PYPI, name="::set-output name=x::y", **{"::add-mask::k": 1})
    with pytest.raises(run_one.Refused) as e:
        run_one.validate_spec(spec)
    assert "::" not in str(e.value) and "job 0" in str(e.value)


def test_validator_refuses_schema_words_it_does_not_know():
    with pytest.raises(run_one.Refused):
        run_one.check("a", {"type": "string", "format": "uri"}, "x")
