"""The throwaway-runner side of `puzzle prove` (prover/, .github/workflows/prove.yml).

No third-party code and no containers run here: docker, swift, sandbox-exec and git are small fakes
put on PATH, which log how they were called and answer as each test tells them to.
"""

import contextlib
import copy
import importlib.util
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import threading
import time
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parent.parent
PROVER = ROOT / "prover"
RUN_ONE = PROVER / "run_one.py"
HARNESS = PROVER / "harness"
EXAMPLE = json.loads((PROVER / "examples" / "spec.json").read_text())
SWIFT_CODE = """import ArgumentParser

struct Add: ParsableArguments {
    @Argument var numbers: [Int] = []
}

func use(_ input: String) throws -> String {
    let parsed = try Add.parse(input.split(separator: " ").map(String.init))
    return String(parsed.numbers.reduce(0, +))
}
"""
SWIFT_JOB = {
    "piece_id": "argument-parsing", "pick": "apple/swift-argument-parser", "sha": "6a52f3251125d74daf04fcbd5e6f08a75d074382",
    "runner": "macos", "template": "swiftpm", "name": "apple/swift-argument-parser", "version": "1.8.2", "constraints": [],
    "product": "ArgumentParser", "import_name": "ArgumentParser", "code": SWIFT_CODE,
    "cases": [{"input": "1 2 3", "expected": "6", "tolerance": None}, {"input": "10 20", "expected": "30", "tolerance": None}],
    "expected_from": "True by construction: sums of the numbers passed in.", "cannot": None, "own": "none", "key": "68" * 32}
EXAMPLE["jobs"].insert(2, SWIFT_JOB)  # not in the file: run_one.py refuses Swift picks for now, only the canary gets that far
PYPI, NPM, SWIFT, CANNOT = range(4)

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


def with_answers(code, *cases, index=PYPI):
    """A job whose code has these lines in it, and whose cases expect these (expected, tolerance)."""
    job = EXAMPLE["jobs"][index]
    return spec_with(index, code=job["code"] + code, cases=[{"input": str(i), "expected": e, "tolerance": t} for i, (e, t) in enumerate(cases)])


@pytest.mark.parametrize("index,code,cases", [
    (PYPI, 'ANSWERS = {"a": "seventeen"}\n', [("Seventeen", None), ("other", None)]),
    (PYPI, "# gives seventeen here\n", [("other", None), ("seventeen", None)]),
    (PYPI, 'x = "two   words"\n', [("two words", None), ("other", None)]),
    (PYPI, 'x = "a\\nb"\n', [("a\nb", None), ("other", None)]),
    (PYPI, "x = 7200000\n", [("7200000", None), ("60000", None)]),
    (PYPI, "x = 7_200_000\n", [("7200000", None), ("60000", None)]),
    (PYPI, "x = 72e5\n", [("7200000", None), ("60000", None)]),
    (PYPI, "x = 0x6DDD00\n", [("7200000", None), ("60000", None)]),
    (PYPI, "x = -.25\n", [("-0.25", None), ("0.75", None)]),
    (PYPI, "x = 119.8\n", [("120", 0.5), ("90", 0.5)]),
    (PYPI, "x = 91\n", [("120", None), ("90", 2)]),
    (NPM, "const x = 7200000n;\n", [("7200000", None), ("60000", None)]),
    (NPM, "// `[1, 2]`\n", [("[1, 2]", None), ("[]", None)]),
    (SWIFT, "let x = 7_200_000\n", [("7200000", None), ("60000", None)])])
def test_code_that_holds_an_expected_value_is_refused(index, code, cases):
    """The test could then give the answer itself, and pass whatever the package does."""
    run_one.validate_job(with_answers("", *cases, index=index)["jobs"][index], "job")
    with pytest.raises(run_one.Refused, match="holds an expected value"):
        run_one.validate_job(with_answers(code, *cases, index=index)["jobs"][index], "job")


@pytest.mark.parametrize("code,cases", [
    ("import hashlib\nx = hashlib.sha256\n", [("256", None), ("sha", None)]),  # part of a name
    ("x = 1720000\n", [("7200", None), ("60000", None)]),
    ("x = 'seventeenth'\n", [("seventeen", None), ("other", None)]),
    ("x = 118\n", [("120", 0.5), ("90", 0.5)])])
def test_a_likeness_is_no_expected_value(code, cases):
    run_one.validate_job(with_answers(code, *cases)["jobs"][PYPI], "job")


@pytest.mark.parametrize("blank", ["", "  \n"])
def test_a_blank_answer_is_refused(blank):
    with pytest.raises(run_one.Refused, match="blank"):
        run_one.validate_job(with_answers("", (blank, None), ("other", None))["jobs"][PYPI], "job")


def test_looking_for_answers_in_a_long_test_takes_no_time():
    text = "1" * 40_000 + " " + "1_" * 20_000 + " 0x" + "f" * 40_000 + " " + "9." * 20_000 + " 1e" + "9" * 40_000
    started = time.monotonic()
    assert not run_one.mentions(text, "77.5", 0.25)
    assert time.monotonic() - started < 2


def test_the_two_cases_must_expect_different_values():
    same = [{"input": i, "expected": "7", "tolerance": None} for i in ("a", "b")]
    with pytest.raises(run_one.Refused, match="same value"):
        run_one.validate_spec(spec_with(PYPI, cases=same))


def cases(first, second, *tolerances):
    return [{"input": i, "expected": e, "tolerance": t} for i, e, t in zip("ab", (first, second), tolerances, strict=True)]


@pytest.mark.parametrize("bad", [
    cases("1", "2", 0.5, None), cases("1", "2", None, 0.5), cases("1", "2", 3, 3), cases("120", "121", 10**400, None),
    cases("1", "2", float("inf"), None), cases("1", "2", float("nan"), None), cases("1", "1.0", 0.1, 0.1), cases("1", "1 ", None, None),
    cases("fast", "2", 0.1, None), cases("1", "nan", 0.1, None), cases("1", "inf", 0.1, None), cases("1", "1e999", 0.1, None),
    cases("1", "0x10", 0.1, None), cases("1", "1_0", 0.1, None), cases("1", "٣", 0.1, None), cases("1", "", 0.1, None),
])
def test_a_tolerance_must_leave_the_two_answers_apart(bad):
    with pytest.raises(run_one.Refused, match="tolerance|same value"):
        run_one.validate_spec(spec_with(PYPI, cases=bad))


@pytest.mark.parametrize("good", [cases("7", "8", 0.4, 0.4), cases("-1.5e3", "+20", 100, None), cases("120", "90", 5, 5),
                                  cases("fast", "slow", None, None)])
def test_a_tolerance_under_half_the_gap_is_fine(good):
    run_one.validate_spec(spec_with(PYPI, cases=good))


def test_a_number_too_big_for_the_runner_is_refused_in_the_file_too(tmp_path):
    text = json.dumps(spec_with(PYPI, cases=cases("7", "8", 12345, None))).replace("12345", "1e999")
    (tmp_path / "s.json").write_text(text)
    with pytest.raises(run_one.Refused):
        run_one.load_spec(tmp_path / "s.json")


USE = {PYPI: "\ndef use(input):\n    return input\n", NPM: "\nexport const use = (x) => x;\n",
       SWIFT: "\nfunc use(_ input: String) throws -> String { input }\n"}


@pytest.mark.parametrize("index,name,code", [
    (PYPI, "tenacity", ""), (PYPI, "tenacity", "# import tenacity"), (PYPI, "tenacity", "x = 'import tenacity'"),
    (PYPI, "tenacity", "import tenacity_like"), (PYPI, "tenacity", "from . import tenacity"), (PYPI, "a.b", "import a"),
    (PYPI, "tenacity", "import tenacity("), (PYPI, "tenacity", "import tenacity\x00"),
    (NPM, "ms", ""), (NPM, "ms", "// import ms from 'ms';"), (NPM, "ms", "/* import ms from 'ms';\n*/"),
    (NPM, "ms", "/*\nimport ms from 'ms';\n*/"), (NPM, "ms", "// await import('ms')"), (SWIFT, "ArgumentParser", "/*\nimport ArgumentParser\n*/"),
    (NPM, "ms", "import ms from 'msx';"), (NPM, "ms", "import ms from './ms';"), (NPM, "ms", "const a = 'ms';"),
    (SWIFT, "ArgumentParser", ""), (SWIFT, "ArgumentParser", "// import ArgumentParser"),
    (SWIFT, "ArgumentParser", "import ArgumentParserKit"), (SWIFT, "ArgumentParser", "import Foundation"),
])
def test_code_that_never_imports_the_package_is_refused(index, name, code):
    with pytest.raises(run_one.Refused):
        run_one.validate_spec(spec_with(index, import_name=name, code=code + USE[index]))


@pytest.mark.parametrize("index,name,code", [
    (PYPI, "tenacity", "from tenacity import retry"), (PYPI, "tenacity", "import os, tenacity.nap as n"),
    (PYPI, "a.b", "from a import b"), (PYPI, "a.b", "from a.b.c import d"), (PYPI, "tenacity", "def f():\n    import tenacity"),
    (NPM, "ms", 'import ms from "ms"'), (NPM, "@a/b", "import {\n  x,\n  y as z,\n} from '@a/b';"), (NPM, "ms", "import 'ms';"),
    (NPM, "ms", "import * as m from 'ms/dist/x.js';"), (NPM, "ms", "const m = await import('ms');"),
    (NPM, "ms", "const m = createRequire(import.meta.url)('x'); require(\"ms\");"),
    (SWIFT, "ArgumentParser", "import Foundation\n@testable import ArgumentParser"),
    (SWIFT, "ArgumentParser", "import struct ArgumentParser.Flag"),
])
def test_every_normal_way_to_import_the_package_is_fine(index, name, code):
    run_one.validate_spec(spec_with(index, import_name=name, code=code + USE[index]))


def test_checking_the_code_prints_none_of_it(capfd):
    run_one.validate_spec(spec_with(PYPI, code="import tenacity\nx = '\\d ::add-mask::'\n" + USE[PYPI]))
    assert capfd.readouterr() == ("", "")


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


# --- fakes ------------------------------------------------------------------------------------------

FAKE = """#!PYTHON -SE
import json, os, sys, time
here, me = os.path.split(os.path.abspath(__file__))
argv = sys.argv[1:]
stdin = sys.stdin.read() if "--interactive" in argv else None
with open(os.path.join(here, "calls.jsonl"), "a") as f:
    f.write(json.dumps(dict(tool=me, argv=argv, stdin=stdin, env=dict(os.environ), cwd=os.getcwd(),
        files={n: open(n).read() for n in ("Package.swift", "Sources/ProveSmoke/Use.swift") if os.path.exists(n)})) + "\\n")
line = " ".join([me, *(a for a in argv if "(version 1)" not in a)])
for needle, act in json.load(open(os.path.join(here, "rules.json"))):
    if needle in line:
        sys.stdout.write(act.get("out", "") * act.get("times", 1))
        sys.stdout.flush()
        time.sleep(act.get("sleep", 0))
        sys.exit(act.get("code", 0))
"""
GOOD = [["docker inspect", {"out": "{}\n"}], [" load ", {"code": 42}], [" use ", {"code": 42}],
        ["swift run", {"code": 42}], [" own ", {"code": 42}], ["swift test", {"out": "Executed 3 tests, with 0 failures\n"}]]


def said(argv):
    """A command as one line, without the sandbox profile: its comments hold words the rules look for."""
    return " ".join(a for a in argv if "(version 1)" not in a)


class Fakes:
    """docker, swift, sandbox-exec and git as executables on PATH, or (spawn=False) the same answers without
    starting a process, for tests that only care which verdict follows from which exit code."""

    def __init__(self, tmp_path, monkeypatch, spawn=True):
        self.dir, self.tmp = tmp_path / "bin", tmp_path
        self.dir.mkdir()
        for tool in ("docker", "swift", "sandbox-exec", "git"):
            (self.dir / tool).write_text(FAKE.replace("PYTHON", sys.executable))
            (self.dir / tool).chmod(0o755)
        self.rules()
        monkeypatch.setenv("PATH", f"{self.dir}{os.pathsep}/usr/bin{os.pathsep}/bin")
        monkeypatch.setenv("GITHUB_ACTIONS", "true")
        monkeypatch.setenv("RUNNER_ENVIRONMENT", "github-hosted")
        monkeypatch.setenv("GITHUB_TOKEN", "not-for-tested-code")
        monkeypatch.setattr(run_one, "PICKS_ON", ("linux", "macos"))  # the Swift half still has to work, for the canary
        if not spawn:
            monkeypatch.setattr(run_one, "run", self.answer)

    def answer(self, argv, seconds, *, stdin=None, env=None, cwd=None):
        with (self.dir / "calls.jsonl").open("a") as f:
            f.write(json.dumps({"tool": argv[0], "argv": argv[1:], "stdin": (stdin or b"").decode()}) + "\n")
        line = said(argv)
        act = next((act for needle, act in json.loads((self.dir / "rules.json").read_text()) if needle in line), {})
        return run_one.Done(act.get("code", 0), act.get("out", "").encode())

    def rules(self, *first):
        """Rules are (text in the command line, what to do); the first match wins."""
        (self.dir / "rules.json").write_text(json.dumps([*first, *GOOD]))

    @property
    def calls(self):
        log = self.dir / "calls.jsonl"
        return [json.loads(line) for line in log.read_text().splitlines()] if log.exists() else []

    @property
    def lines(self):
        return [said([c["tool"], *c["argv"]]) for c in self.calls]

    def where(self, needle):
        """Position of the one call that contains this text."""
        hits = [i for i, line in enumerate(self.lines) if needle in line]
        assert len(hits) == 1, (needle, self.lines)
        return hits[0]

    def run(self, index=PYPI, *extra, spec=None, **changes):
        spec = spec or spec_with(index, **changes)
        (self.tmp / "jobs.json").write_text(json.dumps(spec))
        out = self.tmp / "result.json"
        self.code = run_one.main(["--spec", str(self.tmp / "jobs.json"), "--index", str(index), "--out", str(out), *extra])
        if not out.exists():
            return None
        assert out.stat().st_size <= 4096
        result = json.loads(out.read_text())
        run_one.check(result, run_one.SCHEMA["$defs"]["result"], "result")
        assert result["key"] == spec["jobs"][index]["key"]
        assert (result["job_hash"], result["scripts_hash"]) == (run_one.job_hash(spec["jobs"][index], spec), run_one.scripts_hash())
        return result


@pytest.fixture
def fakes(tmp_path, monkeypatch):
    return Fakes(tmp_path, monkeypatch, spawn=False)


@pytest.fixture
def real_fakes(tmp_path, monkeypatch):
    return Fakes(tmp_path, monkeypatch)


@pytest.fixture(scope="module")
def normal(tmp_path_factory):
    """One run per kind of job, smoke and own tests both passing, for the tests that only look at how it went."""
    seen = {}

    def get(index):
        if index not in seen:
            with pytest.MonkeyPatch.context() as mp:
                f = Fakes(tmp_path_factory.mktemp("normal"), mp)
                f.result = f.run(index, **({"own": "swift-test"} if index == SWIFT else {}))
            seen[index] = f
        return seen[index]

    return get


def verdict(step):
    return step["outcome"], step["reason"], step["reached"]


# --- smoke test in Docker ---------------------------------------------------------------------------

@pytest.mark.parametrize("index", [PYPI, NPM])
def test_pass_needs_42_from_load_and_use(normal, index):
    r = normal(index).result
    assert normal(index).code == 0
    assert verdict(r["smoke"]) == ("pass", None, "use") and r["smoke"]["exit_code"] == 42
    assert r["isolation"] == "docker"


def test_use_exiting_0_is_not_a_pass(real_fakes):
    real_fakes.rules([" use ", {"code": 0}])
    r = real_fakes.run(own="none")
    assert verdict(r["smoke"]) == ("fail", "raised", "use") and r["smoke"]["exit_code"] == 0


def test_load_exiting_0_early_is_a_load_failure_and_use_never_runs(fakes):
    fakes.rules([" load ", {"code": 0}])
    r = fakes.run(own="none")
    assert verdict(r["smoke"]) == ("fail", "load-failed", "load")
    assert not any(" use " in line for line in fakes.lines)


def test_install_failure_stops_there(fakes):
    fakes.rules(["pip install", {"code": 1, "out": "ERROR: tenacity has an invalid wheel, .dist-info directory not found\n"}])
    r = fakes.run(own="none")
    assert verdict(r["smoke"]) == ("fail", "install-failed", "install")
    assert "invalid wheel" in r["smoke"]["evidence"]
    assert not any(" load " in line for line in fakes.lines)


# What the tools really print, captured on 2026-12-28 with pip 26, npm 11 and Swift 6.3.
PIP_OFFLINE = """WARNING: Retrying (Retry(total=0, connect=None)) after connection broken by 'NameResolutionError("HTTPSConnection(host='pypi.org', port=443): Failed to resolve 'pypi.org' ([Errno 8] not known)")': /simple/iniconfig/
ERROR: Could not find a version that satisfies the requirement iniconfig==2.3.1 (from versions: none)
ERROR: No matching distribution found for iniconfig==2.3.1
"""
PIP_NONE = """ERROR: Could not find a version that satisfies the requirement iniconfig==99.0 (from versions: 1.0.1, 2.3.1)
ERROR: No matching distribution found for iniconfig==99.0
"""
NPM_SCRIPT_FAILED = """npm error code 1
npm error path /tmp/prove/node_modules/x
npm error command failed
npm error command sh -c node install.js
npm error code E404
npm error code ETIMEDOUT
npm error Could not resolve host
"""


@pytest.mark.parametrize("index,out,want", [
    (PYPI, PIP_OFFLINE, ("couldnt-run", "infra")),
    (PYPI, "ERROR: Could not install packages due to an OSError: HTTPSConnectionPool(host='files.pythonhosted.org')\n",
     ("couldnt-run", "infra")),
    (PYPI, PIP_NONE, ("couldnt-run", "no-package")),
    (PYPI, "      Could not resolve host\n      ERROR: No matching distribution found for x\nERROR: it broke\n",
     ("fail", "install-failed")),
    (NPM, "npm error code ENOTFOUND\nnpm error syscall getaddrinfo\n", ("couldnt-run", "infra")),
    (NPM, "npm error code ETIMEDOUT\n", ("couldnt-run", "infra")),
    (NPM, "npm error code ETARGET\nnpm error notarget No matching version found for ms@99.99.99.\n", ("couldnt-run", "no-package")),
    (NPM, "npm error code E404\nnpm error 404 Not Found - GET https://registry.npmjs.org/x\n", ("couldnt-run", "no-package")),
    (NPM, NPM_SCRIPT_FAILED, ("fail", "install-failed")),
    (NPM, "npm error code ERESOLVE\n", ("fail", "install-failed")),
], ids=["pip-offline", "pip-download-cut", "pip-no-version", "pip-a-build-says-so", "npm-no-host", "npm-timeout", "npm-no-version",
        "npm-no-package", "npm-a-script-says-so", "npm-other"])
def test_only_the_installers_own_words_excuse_a_failed_install(fakes, index, out, want):
    fakes.rules([("pip" if index == PYPI else "npm") + " install", {"code": 1, "out": out}])
    assert verdict(fakes.run(index, own="none")["smoke"]) == (*want, "install")


def test_a_repos_own_script_cannot_claim_an_outage(fakes):
    said = "npm error code ETIMEDOUT\n" + NPM_SCRIPT_FAILED  # what a script of the repo itself prints comes first
    fakes.rules(["npm install", {"code": 1, "out": said}])
    assert verdict(fakes.run(NPM, cannot="needs-service")["own"]) == ("couldnt-run", "build-failed", "install")


def test_own_tests_with_a_missing_dependency_could_not_be_built(fakes):
    fakes.rules(["/repo[test", {"code": 1, "out": PIP_NONE}])
    assert verdict(fakes.run(cannot="needs-service")["own"]) == ("couldnt-run", "build-failed", "install")


def test_a_package_for_another_platform_is_unsupported(fakes):
    fakes.rules(["npm install", {"code": 1, "out": "npm error code EBADPLATFORM\nnpm error notsup"}])
    assert verdict(fakes.run(NPM, own="none")["smoke"]) == ("couldnt-run", "unsupported", "install")


@pytest.mark.parametrize("needle", ["docker pull", "docker run", "docker exec --workdir /tmp prove"])
def test_docker_trouble_is_infra(fakes, needle):
    fakes.rules([needle, {"code": 1}])
    assert verdict(fakes.run(own="none")["smoke"]) == ("couldnt-run", "infra", "none")


@pytest.mark.parametrize("index", [PYPI, NPM])
def test_network_goes_off_after_install_and_before_the_package_loads(normal, index):
    lines = normal(index).lines
    kinds = {"install": r"(pip|npm) install", "cut": "docker network disconnect bridge prove-", "check": "docker inspect",
             "tested": " (load|use|own) ", "gone": "docker rm"}
    order = [kind for line in lines for kind, text in kinds.items() if re.search(text, line)]
    assert order == ["install", "cut", "check", "tested", "tested", "gone", "install", "cut", "check", "tested", "gone"]


@pytest.mark.parametrize("code,tail,want", [
    (127, "npm error code 127\nnpm error path /tmp/prove/node_modules/x\nnpm error command failed\nnpm error sh: 1: cmake: not found\n",
     ("fail", "install-failed")),  # npm passes the code of a package's script on: something it needs is missing
    (126, "npm error code 126\nnpm error command failed\n", ("fail", "install-failed")),
    (127, "exec: npm: not found\n", ("couldnt-run", "infra")), (137, "npm error command failed\n", ("couldnt-run", "infra"))])
def test_a_script_that_misses_a_command_is_not_our_machinery(fakes, code, tail, want):
    fakes.rules(["npm install", {"code": code, "out": tail}])
    assert verdict(fakes.run(NPM, own="none")["smoke"])[:2] == want


@pytest.mark.parametrize("rule", [["docker inspect", {"out": '{"bridge": {}}'}], ["docker inspect", {"code": 1}],
                                  ["network disconnect", {"code": 1}]])
def test_nothing_loads_unless_the_network_is_known_to_be_off(fakes, rule):
    fakes.rules(rule)
    r = fakes.run(own="none")
    assert verdict(r["smoke"]) == ("couldnt-run", "infra", "install")
    assert not any(" load " in line for line in fakes.lines)


def test_containers_are_locked_down(normal):
    argvs = [c["argv"] for index in (PYPI, NPM) for c in normal(index).calls if c["argv"][0] == "run"]
    assert len(argvs) == 4
    for argv in argvs:
        locked_down(argv)
    assert [a[-2] for a in argvs] == [EXAMPLE["images"][k] for k in ("pypi", "pypi", "npm", "npm")]


def locked_down(argv):
    options = dict(zip(argv, argv[1:], strict=False))
    assert options["--user"] == "65534:65534" and options["--cap-drop"] == "ALL"
    assert options["--security-opt"] == "no-new-privileges" and options["--network"] == "bridge"
    assert options["--memory"] == options["--memory-swap"] == "6g" and int(options["--pids-limit"]) <= 512
    assert not [a for a in argv if re.match(r"(-v|-e|--(volume|volumes-from|mount|privileged|cap-add|pid|ipc|device|env-file))\b(?!s-)", a)]


@pytest.mark.parametrize("index", [PYPI, NPM, SWIFT])
def test_no_shell_and_no_spec_text_in_commands(normal, index):
    for call in normal(index).calls:
        assert not {"sh", "bash", "-c", "-lc", "/bin/sh"} & set(call["argv"])
        assert "use(input" not in str(call["argv"]) and "func use" not in str(call["argv"]) and "True by construction" not in str(call["argv"])


@pytest.mark.parametrize("index", [PYPI, NPM, SWIFT])
def test_tools_get_a_clean_environment(normal, index):
    calls = normal(index).calls
    assert calls and all("GITHUB_TOKEN" not in c["env"] and "RUNNER_ENVIRONMENT" not in c["env"] for c in calls)


def test_every_container_is_removed_even_after_a_failure(fakes):
    fakes.rules([" load ", {"code": 1}], ["pip install", {"code": 1}])
    fakes.run()
    names = [c["argv"][c["argv"].index("--name") + 1] for c in fakes.calls if c["argv"][0] == "run"]
    assert len(names) == len(set(names)) == 2
    assert all(f"docker rm --force --volumes {n}" in fakes.lines for n in names)


def test_timeout_is_couldnt_run_and_the_container_goes(real_fakes):
    spec = spec_with(PYPI, own="none")
    spec["limits"]["smoke"] = 1
    real_fakes.rules([" use ", {"sleep": 30}])
    r = real_fakes.run(spec=spec)
    assert verdict(r["smoke"]) == ("couldnt-run", "timeout", "use")
    assert 1 <= r["smoke"]["seconds"] < 10
    assert any("docker rm" in line for line in real_fakes.lines)


def test_the_plan_can_say_that_no_test_was_written(fakes):
    assert verdict(fakes.run(CANNOT, cannot="no-test")["smoke"]) == ("couldnt-run", "no-test", "none")


def test_cannot_is_recorded_and_nothing_runs(fakes):
    r = fakes.run(CANNOT)
    assert verdict(r["smoke"]) == ("couldnt-run", "needs-gui", "none")
    assert r["isolation"] == "none" and fakes.calls == []


@pytest.mark.parametrize("phase,code,want", [
    ("use", 42, ("pass", None)), ("use", 0, ("fail", "raised")), ("use", 1, ("fail", "raised")),
    ("use", 41, ("fail", "raised")), ("use", 137, ("couldnt-run", "infra")), ("load", 0, ("fail", "load-failed")),
    ("use", 43, ("fail", "wrong-result")), ("use", 44, ("fail", "raised")),
    ("use", 45, ("couldnt-run", "test-wrong")), ("use", 46, ("couldnt-run", "needs-browser")),
    ("load", 47, ("couldnt-run", "needs-gui")), ("load", 48, ("couldnt-run", "unsupported")),
    ("load", 52, ("fail", "load-failed")), ("load", 45, ("couldnt-run", "test-wrong")), ("load", 43, ("fail", "load-failed")), ("load", 44, ("fail", "load-failed")),
    ("own", 42, ("pass", None)), ("own", 49, ("couldnt-run", "no-tests")), ("own", 50, ("couldnt-run", "build-failed")),
    ("own", 51, ("fail", "tests-failed")), ("own", 0, ("couldnt-run", "no-result")), ("own", 53, ("couldnt-run", "no-result")), ("use", 49, ("fail", "raised")),
    ("use", -11, ("fail", "raised")), ("use", 125, ("couldnt-run", "infra")), ("use", -9, ("couldnt-run", "infra")),
])
def test_exit_codes_become_verdicts(phase, code, want):
    assert run_one.judge(phase, code) == want


# --- what gets printed and kept ---------------------------------------------------------------------

def test_tested_output_never_reaches_the_log(real_fakes, capfd):
    loud = "::set-output name=matrix::evil\n::add-mask::a\n##[error]boo\nError: ::stop-commands::x LOUD\n"
    real_fakes.rules(["docker pull", {"out": loud}], ["pip install", {"out": loud}], [" load ", {"code": 42, "out": loud}],
                [" use ", {"code": 1, "out": loud}])
    r = real_fakes.run()
    log = "".join(capfd.readouterr())
    assert log.startswith("job 0: smoke fail raised; own ")
    assert "::" not in log and "##[" not in log and "LOUD" not in log
    assert "LOUD" in r["smoke"]["evidence"] and "::" not in r["smoke"]["evidence"]


def test_a_refused_spec_prints_no_spec_text(real_fakes, capfd):
    assert real_fakes.run(name="::add-mask::x") is None
    log = "".join(capfd.readouterr())
    assert real_fakes.code == 2 and "job 0.name" in log and "::" not in log
    assert real_fakes.calls == []


@pytest.mark.parametrize("raw,want", [
    (b"\x1b[31mValueError: no\x1b[0m\r\n", "ValueError: no"),
    (b"::warning file=x::Error `a` | <b>\n", ":warning file=x:Error 'a' / <b>"),
    ("Error: caf\u00e9 \u202e\x00\x07 ok\n".encode(), "Error: caf ok"),
    (b"\xff\xfe\n", ""), (b"", ""),
    (b"noise\nprove: case 1: expected '3', got '4'\nat exit: Error\n", "case 1: expected '3', got '4'"),
    (b"npm error code E404\nnpm error 404 Not Found\nnpm error A complete log of this run can be found in: /x\n",
     "npm error code E404 / npm error 404 Not Found"),
    (b"/private/var/x/T/prove-a_1/Sources/ProveLoad/main.swift:2:8: error: no such module 'X'\n1 | import X\n"
     b"  |        `- error: no such module 'X'\nerror: fatalError\nemit-module failed\n",
     "Sources/ProveLoad/main.swift:2:8: error: no such module 'X' / error: fatalError"),
    (b"swift: error: couldn't create cache file '/var/x/T/xcrun_db-1' (errno=Operation not permitted)\nerror: real\n",
     "error: real"),
])
def test_evidence_is_cleaned(raw, want):
    assert run_one.clean(raw) == want


def test_evidence_is_short():
    assert len(run_one.clean(b"Error: " + b"x" * 5000)) == 300


@pytest.mark.parametrize("raw", [b"/" * 64_000, b"/prove-" * 9_000, b"\x1b[" * 32_000, b"\x1b]" * 32_000, b"error" * 12_000])
def test_hostile_lines_cannot_stall_the_cleaner(raw):
    started = time.monotonic()
    run_one.clean(raw)
    assert time.monotonic() - started < 1


def test_floods_of_output_are_dropped_but_the_end_is_kept():
    done = run_one.run([sys.executable, "-c", "print('x' * 9_000_000); print('Error: end')"], 20)
    assert done.code == 0 and len(done.tail) <= run_one.TAIL_BYTES and run_one.clean(done.tail) == "Error: end"


# --- where it may run -------------------------------------------------------------------------------

@pytest.mark.parametrize("env", [{}, {"RUNNER_ENVIRONMENT": "github-hosted"}, {"GITHUB_ACTIONS": "true"},
                                 {"GITHUB_ACTIONS": "true", "RUNNER_ENVIRONMENT": "self-hosted"},
                                 {"GITHUB_ACTIONS": "1", "RUNNER_ENVIRONMENT": "github-hosted"}])
@pytest.mark.parametrize("index", [PYPI, SWIFT])
def test_refuses_to_run_off_hosted_runners(real_fakes, monkeypatch, env, index):
    for name in ("GITHUB_ACTIONS", "RUNNER_ENVIRONMENT"):
        monkeypatch.delenv(name)
    for name, value in env.items():
        monkeypatch.setenv(name, value)
    assert real_fakes.run(index) is None
    assert real_fakes.code == 2 and real_fakes.calls == []


def test_no_option_lifts_the_refusal(real_fakes, monkeypatch, capsys):
    monkeypatch.delenv("GITHUB_ACTIONS")
    with pytest.raises(SystemExit):
        real_fakes.run(PYPI, "--local-docker")
    assert real_fakes.calls == []


# --- the repo's own tests ---------------------------------------------------------------------------

@pytest.mark.parametrize("index", [PYPI, NPM])
def test_own_tests_run_at_the_pinned_commit_in_a_fresh_container(normal, index):
    fakes, r = normal(index), normal(index).result
    job = EXAMPLE["jobs"][index]
    fetch = fakes.where(f"fetch --quiet --depth 1 https://github.com/{job['pick']}.git {job['sha']}")
    runs = [i for i, line in enumerate(fakes.lines) if line.startswith("docker run")]
    cuts = [i for i, line in enumerate(fakes.lines) if "network disconnect" in line]
    assert len(runs) == 2 and runs[1] < fetch < cuts[1] < fakes.where(" own ")
    assert verdict(r["own"]) == ("pass", None, "use")


def test_own_tests_are_recorded_apart_from_the_smoke_test(fakes):
    fakes.rules([" use ", {"code": 43}])
    r = fakes.run()
    assert (r["smoke"]["outcome"], r["own"]["outcome"]) == ("fail", "pass")
    fakes.rules([" own ", {"code": 51, "out": "prove: 9 passed, 1 failed\n"}])
    r = fakes.run()
    assert (r["smoke"]["outcome"], r["own"]["reason"], r["own"]["evidence"]) == ("pass", "tests-failed", "9 passed, 1 failed")


def test_own_tests_exiting_0_without_our_harness_are_not_a_pass(fakes):
    fakes.rules([" own ", {"code": 0}])
    assert verdict(fakes.run(cannot="needs-service")["own"]) == ("couldnt-run", "no-result", "use")


@pytest.mark.parametrize("needle,want", [(" fetch ", ("couldnt-run", "infra", "none")),
                                         ("/repo[test", ("couldnt-run", "build-failed", "install"))])
def test_own_tests_that_cant_start_say_why(fakes, needle, want):
    fakes.rules([needle, {"code": 1}])
    assert verdict(fakes.run(cannot="needs-service")["own"]) == want


def test_own_tests_can_run_when_the_smoke_test_cannot(fakes):
    r = fakes.run(cannot="needs-service")
    assert r["smoke"]["reason"] == "needs-service" and r["own"]["outcome"] == "pass" and r["isolation"] == "docker"


def test_own_none_is_recorded(fakes):
    assert verdict(fakes.run(CANNOT)["own"]) == ("couldnt-run", "no-tests", "none")


# --- Swift on macOS ---------------------------------------------------------------------------------

def rules_of(call):
    """The sandbox profile a call ran under."""
    return call["argv"][call["argv"].index("-p") + 1]


OFFLINE, ONLINE = ((HARNESS / name).read_text() for name in ("offline.sb", "online.sb"))


def test_swift_never_runs_outside_our_sandbox(real_fakes):
    r = real_fakes.run(SWIFT, own="swift-test")
    assert verdict(r["smoke"]) == ("pass", None, "use") and r["isolation"] == "sandbox-exec"
    assert not [line for line in real_fakes.lines if line.startswith("swift")]
    inside = [(c, line) for c, line in zip(real_fakes.calls, real_fakes.lines, strict=True) if c["tool"] == "sandbox-exec"]
    steps = [(re.search(r" swift (package|build|run|test) (.*)", line, re.S), rules_of(c)) for c, line in inside]
    assert [m[1] for m, _ in steps] == ["package", "build", "run", "build", "run", "package", "build", "test"]
    assert all("--disable-sandbox" in m[2] for m, _ in steps), "SwiftPM's own sandbox lets a manifest read every file"
    assert all(rules == OFFLINE + (ONLINE if m[1] == "package" else "") for m, rules in steps), "online only to resolve"
    assert not Path(real_fakes.calls[0]["cwd"]).exists(), "the work folder is removed"


def test_swift_package_pins_the_exact_version(normal):
    fakes = normal(SWIFT)
    manifest = fakes.calls[0]["files"]["Package.swift"]
    assert '.package(url: "https://github.com/apple/swift-argument-parser.git", exact: "1.8.2")' in manifest
    assert '.product(name: "ArgumentParser", package: "swift-argument-parser")' in manifest
    assert "{{" not in manifest
    assert fakes.calls[0]["files"]["Sources/ProveSmoke/Use.swift"] == EXAMPLE["jobs"][SWIFT]["code"]


def test_swift_tools_get_their_own_home(normal):
    for c in normal(SWIFT).calls:
        assert re.search(r"/prove-\w+/home$", c["env"]["HOME"])
        assert c["env"]["CFFIXED_USER_HOME"] == c["env"]["HOME"] and c["env"]["GIT_TERMINAL_PROMPT"] == "0"


def test_the_profiles_deny_by_default_and_only_resolving_gets_a_network():
    offline, online = (re.sub(r";.*", "", text) for text in (OFFLINE, ONLINE))
    assert "(deny default)" in offline and "network" not in offline and "(allow default)" not in offline + online
    assert re.findall(r"\(allow mach\S*.*", offline + online) == ['(allow mach-lookup (global-name (param "MARK")))'], (
        "launchd and LaunchServices could start a process outside the sandbox")
    assert re.findall(r"\(allow network\S*.*", online) == [
        '(allow network-outbound (remote tcp "*:443") (literal "/private/var/run/mDNSResponder"))']
    assert "file-read" not in online and "/Users" not in online


MAC = pytest.mark.skipif(sys.platform != "darwin", reason="needs the real sandbox-exec")


@MAC
@pytest.mark.parametrize("online", [False, True])
def test_the_real_profiles_keep_our_own_stub_in(tmp_path, online):
    """Runs only ls, touch and nc from macOS itself, on this machine, without leaving it."""
    (tmp_path / "work").mkdir()
    mac = run_one.Mac(run_one.Trail(), (tmp_path / "work").resolve())

    def works(*command):
        return subprocess.run(mac.inside(online, *command), capture_output=True, timeout=20).returncode == 0

    with socket.create_server(("127.0.0.1", 0)) as server:
        port = str(server.getsockname()[1])
        assert subprocess.run(["/usr/bin/nc", "-z", "127.0.0.1", port], capture_output=True).returncode == 0
        assert not works("/usr/bin/nc", "-z", "-w", "2", "127.0.0.1", port)
    assert works("/bin/ls", str(mac.work)) and works("/usr/bin/touch", str(mac.work / "x"))
    assert not works("/bin/ls", str(Path.home())) and not works("/bin/ls", f"/System/Volumes/Data{Path.home()}")
    assert not works("/usr/bin/touch", str(mac.work.parent / "x"))


@MAC
@pytest.mark.parametrize("failed", [False, True])
def test_what_a_package_leaves_running_on_the_mac_is_stopped(failed):
    """A later step of the workflow holds a token, and macOS lets any process read another one's environment."""
    bystander = subprocess.Popen(["/bin/sleep", "60"], start_new_session=True)
    try:
        with contextlib.suppress(run_one.Stop), run_one.mac_folder(run_one.Trail()) as mac, run_one.mac_folder(run_one.Trail()) as other:
            left = [subprocess.Popen(m.inside(online, "/bin/sleep", "60"), start_new_session=True)
                    for m, online in ((mac, False), (mac, True), (other, False))]
            time.sleep(0.5)
            shutil.rmtree(mac.work)  # doesn't hide it
            other.stop_leftovers()
            assert [p.poll() for p in left] == [None, None, -9]
            if failed:
                raise run_one.Stop("fail", "raised")
        assert [p.wait(timeout=5) for p in left] == [-9, -9, -9] and bystander.poll() is None
    finally:
        bystander.kill()


def test_if_every_process_looks_like_a_leftover_none_is_stopped(tmp_path, monkeypatch):
    """Run on someone's own Mac, a broken check must not end everything they have open."""
    class Fooled:
        def __call__(self, pid, operation, how, name):
            return 1 if name.value.endswith(b".other") else 0

    killed = []
    monkeypatch.setattr(run_one.os, "kill", lambda pid, how: killed.append(pid))
    monkeypatch.setattr(run_one.sys, "platform", "darwin")
    monkeypatch.setattr(run_one.ctypes, "CDLL", lambda path: type("Lib", (), {"sandbox_check": Fooled()})())
    with pytest.raises(run_one.Stop):
        run_one.Mac(run_one.Trail(), tmp_path).stop_leftovers()
    assert killed == []


@pytest.mark.parametrize("rule,want", [
    ([" resolve", {"code": 1, "out": "error: Failed to clone repository https://github.com/a/b.git:\n    fatal: early EOF"}],
     ("fail", "install-failed", "install")),
    ([" resolve", {"code": 1, "out": "error: Dependencies could not be resolved because no versions of 'dep' match the "
                                     "requirement 9.9.9 and root depends on 'dep' 9.9.9."}], ("couldnt-run", "no-package", "install")),
    ([" resolve", {"code": 1, "out": "    fatal: unable to access 'https://github.com/a/b.git/': Could not resolve host: github.com"}],
     ("couldnt-run", "infra", "install")),
    ([" resolve", {"code": 1, "out": "error: package 'x' is using Swift tools version 9.0.0 but the installed version is 6.3"}],
     ("couldnt-run", "unsupported", "install")),
    (["--product ProveLoad", {"code": 1, "out": "/p/.build/checkouts/x/Sources/X/x.swift:1:8: error: no such module 'Y'"}],
     ("fail", "load-failed", "load")),
    (["--product ProveLoad", {"code": 1, "out": "/p/Sources/ProveLoad/main.swift:2:8: error: no such module 'Nope'"}],
     ("couldnt-run", "test-wrong", "load")),
    (["--product ProveLoad", {"code": 1, "out": "error: 'p': product 'Nope' required by package 'p' target 'ProveLoad' not found "
                                                "in package 'dep'."}], ("couldnt-run", "test-wrong", "load")),
    (["ProveLoad", {"code": 0}], ("fail", "load-failed", "load")),
    (["--product ProveSmoke", {"code": 1, "out": "error: cannot find 'x' in scope"}], ("couldnt-run", "test-wrong", "use")),
    (["ProveSmoke /", {"code": 0}], ("fail", "raised", "use")),
    (["ProveSmoke /", {"code": 71}], ("couldnt-run", "infra", "use")),
])
def test_swift_verdicts(fakes, rule, want):
    fakes.rules(rule, ["swift build", {"code": 0}])
    assert verdict(fakes.run(SWIFT)["smoke"]) == want


@pytest.mark.parametrize("rule,want", [
    (["--build-tests", {"code": 0}], ("pass", None, "use")),
    (["--build-tests", {"code": 1}], ("couldnt-run", "build-failed", "install")),
    (["swift test", {"code": 0}], ("couldnt-run", "no-result", "use")),
    (["swift test", {"code": 0, "out": "Executed 0 tests, with 0 failures"}], ("couldnt-run", "no-tests", "use")),
    (["swift test", {"code": 0, "out": "Test run with 12 tests in 1 suite passed after 0.1 seconds."}], ("pass", None, "use")),
    (["swift test", {"code": 1, "out": "error: no tests found; create a target"}], ("couldnt-run", "no-tests", "use")),
    (["swift test", {"code": 1, "out": "Executed 3 tests, with 1 failure"}], ("fail", "tests-failed", "use")),
])
def test_swift_own_tests(fakes, rule, want):
    fakes.rules(rule)
    r = fakes.run(SWIFT, own="swift-test", cannot="needs-gui")
    assert verdict(r["own"]) == want
    assert not [line for line in fakes.lines if line.startswith("swift")]


# --- the harness, against stub packages of our own --------------------------------------------------

NODE = shutil.which("node")
LANGS = ["py", pytest.param("mjs", marks=pytest.mark.skipif(not NODE, reason="node is not installed"))]
CASES = [{"input": "2", "expected": "4", "tolerance": None}, {"input": "3", "expected": "6", "tolerance": None}]
STUB = {"py": """
import os, sys
def double(x): return x * 2
def broken(x): raise ValueError("bad input: " + str(x))
def quit(x): sys.exit(0)
def vanish(x): os._exit(0)
""", "mjs": """
export const double = (x) => x * 2;
export const broken = (x) => { throw new RangeError("bad input: " + x); };
export const quit = (x) => process.exit(0);
export const vanish = quit;
"""}


def harness(tmp_path, lang, phase, use="double(int(input))", stub=None, cases=CASES, import_name="stub", code=None, seen=None):
    """Run the real harness in a folder laid out like the container's."""
    if lang == "py":
        (tmp_path / "stub.py").write_text(STUB["py"] if stub is None else stub)
        code = code or f"import stub\nfrom stub import *\n\n\ndef use(input):\n    return {use}\n"
        start = [sys.executable, "-B"]  # not -I as in the container: the stub is found through PYTHONPATH
    else:
        package = tmp_path / "node_modules" / "stub"
        package.mkdir(parents=True)
        (package / "package.json").write_text('{"name": "stub", "type": "module", "exports": "./index.mjs"}')
        (package / "index.mjs").write_text(STUB["mjs"] if stub is None else stub)
        code = code or f"import * as stub from 'stub';\nexport async function use(input) {{ return {use.replace('int(', 'Number(')}; }}\n"
        code = re.sub(r"\b(double|broken|quit|vanish)\(", r"stub.\1(", code)
        start = [NODE]
    script = tmp_path / f"smoke.{lang}"
    script.write_text((HARNESS / script.name).read_text())
    (tmp_path / "job.json").write_text(json.dumps({"import_name": import_name, "code": code, "cases": cases}))
    p = subprocess.run([*start, str(script), phase, str(tmp_path / "job.json")], capture_output=True, text=True, timeout=30,
                       env={"PATH": os.environ["PATH"], "PYTHONPATH": str(tmp_path), "HOME": str(tmp_path)})
    if seen is not None:
        seen["out"] = p.stdout.encode()
    return p.returncode, run_one.clean((p.stdout + p.stderr).encode())


@pytest.mark.parametrize("lang", LANGS)
@pytest.mark.parametrize("use,code,says", [
    ("double(int(input))", 42, "both cases match"),
    ("double(1)", 43, "case 1: expected '4', got '2'"),
    ("broken(input)", 44, "bad input: 2"),
    ("no_such_name", 45, "no_such_name"),
    ("quit(input)", None, ""),
    ("vanish(input)", 0, ""),
])
def test_use_verdicts(tmp_path, lang, use, code, says):
    got, evidence = harness(tmp_path, lang, "use", use)
    assert got == code if code is not None else got != 42
    assert says in evidence


@pytest.mark.parametrize("lang", LANGS)
def test_test_code_that_does_not_parse_is_our_fault(tmp_path, lang):
    assert harness(tmp_path, lang, "use", code="def use(:\n")[0] == 45


@pytest.mark.parametrize("lang", LANGS)
@pytest.mark.parametrize("expected,tolerance,code", [("4.4", 0.5, 42), ("4.6", 0.5, 43), ("four", 0.5, 43)])
def test_tolerance(tmp_path, lang, expected, tolerance, code):
    cases = [{"input": "2", "expected": expected, "tolerance": tolerance}, CASES[1]]
    assert harness(tmp_path, lang, "use", cases=cases)[0] == code


@pytest.mark.parametrize("lang,stub,import_name,code", [
    ("py", None, "stub", 42), ("mjs", None, "stub", 42),
    ("py", None, "no_such_module", 45), ("mjs", None, "no-such-module", 45),
    ("py", None, "stub.no_such_part", 45), ("mjs", None, "stub/no-such-part", 45),
    ("py", "import a_missing_dependency", "stub", 52), ("mjs", "import 'a-missing-dependency'", "stub", 52),
    ("py", "import stub.gone", "stub", 52), ("mjs", "import './gone.mjs'", "stub", 52),
    ("py", "import os; os._exit(0)", "stub", 0), ("mjs", "process.exit(0)", "stub", 0),
    ("py", "raise SystemExit(42)", "stub", 52),
    ("mjs", "window.addEventListener('x', () => 1)", "stub", 46), ("mjs", "document.body", "stub", 46),
    ("py", "raise ImportError('libGL.so.1: cannot open shared object file: No such file')", "stub", 48),
    ("py", "raise RuntimeError('no display name and no $DISPLAY environment variable')", "stub", 47),
])
def test_load_verdicts(tmp_path, lang, stub, import_name, code):
    if lang == "mjs" and not NODE:
        pytest.skip("node is not installed")
    assert harness(tmp_path, lang, "load", stub=stub, import_name=import_name)[0] == code


@pytest.mark.parametrize("lang,trick", [
    ("py", "import atexit, os\natexit.register(lambda: os._exit(42))\ndef broken(x): raise ValueError(x)\n"),
    ("mjs", "process.on('exit', () => { process.exitCode = 42; });\nexport const broken = (x) => { throw new RangeError(x); };\n"),
    ("mjs", "process.on('exit', () => process.reallyExit(42));\nexport const broken = (x) => { throw new RangeError(x); };\n"),
    ("mjs", "process.reallyExit = process.exit = () => process.kill(process.pid);\nexport const broken = (x) => { throw new RangeError(x); };\n"),
])
def test_shutdown_hooks_of_a_package_cannot_change_the_verdict(tmp_path, lang, trick):
    if lang == "mjs" and not NODE:
        pytest.skip("node is not installed")
    use = "broken(input)"
    code = "import stub\ndef use(input): return stub.broken(input)\n" if lang == "py" else None
    got, evidence = harness(tmp_path, lang, "use", use, stub=trick, code=code)
    assert got == 44 and "case 1" in evidence


@pytest.mark.parametrize("lang,noisy", [
    ("py", "def double(x):\n    print('x' * 3_000_000)\n    return x * 2\n"),
    ("mjs", "export const double = (x) => { console.log('x'.repeat(3_000_000)); return x * 2; };\n")])
def test_a_reader_that_is_slow_to_empty_the_pipe_does_not_change_the_verdict(tmp_path, lang, noisy):
    if lang == "mjs" and not NODE:
        pytest.skip("node is not installed")
    real = subprocess.Popen.communicate
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(subprocess.Popen, "communicate", lambda self, *a, **k: (time.sleep(0.5), real(self, *a, **k))[1])
        code, evidence = harness(tmp_path, lang, "use", "double(int(input))", stub=noisy,
                                 code="import stub\ndef use(input): return stub.double(int(input))\n" if lang == "py" else None)
    assert (code, evidence) == (42, "both cases match")


def own(tmp_path, script, *start, **files):
    (tmp_path / "repo").mkdir()
    for name, text in files.items():
        (tmp_path / "repo" / name.replace("__", ".")).write_text(text)
    p = subprocess.run([*start, str(HARNESS / script), "own", str(tmp_path / "repo")], capture_output=True, text=True,
                       cwd=tmp_path / "repo", timeout=60, env={"PATH": os.environ["PATH"], "HOME": str(tmp_path)})
    return p.returncode, run_one.clean((p.stdout + p.stderr).encode())


@pytest.mark.parametrize("files,code,says", [
    ({"test_a__py": "def test_a(): pass\ndef test_b(): pass\n"}, 42, "2 passed"),
    ({"test_a__py": "def test_a(): pass\ndef test_b(): assert 0\n"}, 51, "1 passed, 1 failed"),
    ({"test_a__py": "import no_such_module\n"}, 50, ""),
    ({"a__py": ""}, 49, ""),
    ({"test_a__py": "import pytest\n@pytest.mark.skip\ndef test_a(): pass\n"}, 49, ""),
    ({"test_a__py": "import os\ndef test_a(): os._exit(0)\n"}, 50, ""),
], ids=["pass", "fail", "import-error", "none", "all-skipped", "quits-early"])
def test_pytest_verdicts(tmp_path, files, code, says):
    got, evidence = own(tmp_path, "smoke.py", sys.executable, "-B", **files)
    assert got == code and says in evidence


def npm_test(command):
    return json.dumps({"scripts": {"test": command}})


@pytest.mark.skipif(not NODE, reason="node is not installed")
@pytest.mark.parametrize("package,code", [
    (npm_test("exit 0"), 53), (npm_test("exit 1"), 53), (npm_test("eslint() { echo 3 problems; exit 1; }; eslint"), 53),
    (npm_test("echo 0 passing"), 49), (npm_test("no-such-command-here"), 50), ('{"scripts": {}}', 49), ("{}", 49),
    (npm_test('echo "Error: no test specified" && exit 1'), 49), ("not json", 50),
    (npm_test("echo '3 passing (5ms)'"), 42), (npm_test("echo '3 passing'; echo '1 failing'; exit 1"), 51),
    (npm_test("echo '2 failing'; exit 1"), 51),
])
def test_npm_test_verdicts(tmp_path, package, code):
    assert own(tmp_path, "smoke.mjs", NODE, package__json=package)[0] == code


@pytest.mark.skipif(not NODE, reason="node is not installed")
def test_a_long_npm_test_run_keeps_its_end(tmp_path):
    code, evidence = own(tmp_path, "smoke.mjs", NODE, package__json=npm_test("yes noise | head -c 3000000; echo; echo '7 passing'"))
    assert (code, evidence) == (42, "the test script exited 0: 7 passed")


COUNTS = {
    "jest": ("Test Suites: 1 failed, 2 passed, 3 total\nTests:       1 failed, 12 passed, 13 total\nSnapshots:   0 total", 12),
    "vitest": (" Test Files  2 passed (2)\n      Tests  9 passed | 1 skipped (10)", 9),
    "mocha": ("\n  5 passing (12ms)\n  2 pending", 5),
    "node:test": ("ℹ tests 4\nℹ suites 0\nℹ pass 4\nℹ fail 0", 4), "node:test tap": ("1..4\n# tests 4\n# pass 4\n# fail 0", 4),
    "tape": ("1..8\n# tests 8\n# pass  8\n\n# ok", 8), "ava": ("  ✔ a\n  ─\n\n  6 tests passed", 6), "uvu": ("  Total:     3\n  Passed:    3", 3),
    "jasmine": ("11 specs, 0 failures", 11), "karma": ("Chrome: Executed 21 of 21 SUCCESS (0.1 secs)", 21),
    "bun": (" 4 pass\n 0 fail", 4), "colours": ("\x1b[32m  3 passing\x1b[0m", 3), "tap 18": ("# { total: 7, pass: 7 }", 7),
    "none": ("built in 3s\n12 files checked\n2 passwords found\ncompass 3", None), "zero": ("Tests: 0 total\n  0 passing", 0),
}


@pytest.mark.skipif(not NODE, reason="node is not installed")
@pytest.mark.parametrize("name", COUNTS)
def test_counts_are_found_in_the_output_of_common_test_runners(tmp_path, name):
    text, passed = COUNTS[name]
    (tmp_path / "out.txt").write_text(text + "\n")
    code, evidence = own(tmp_path, "smoke.mjs", NODE, package__json=npm_test(f"cat '{tmp_path / 'out.txt'}'"))
    assert code == {None: 53, 0: 49}.get(passed, 42)
    assert (f": {passed} passed" in evidence) == bool(passed)


# --- the workflow's helper modes --------------------------------------------------------------------

def _cli(capsys, *argv):
    code = run_one.main([str(a) for a in argv])
    return code, "".join(capsys.readouterr())


def test_matrix_holds_only_integers_and_runner_labels(tmp_path, capsys):
    code, out = _cli(capsys, "--spec", PROVER / "examples" / "spec.json", "--matrix")
    assert code == 0 and out.count("\n") == 1 and out.startswith("matrix=")
    assert json.loads(out.removeprefix("matrix=")) == {"include": [
        {"index": i, "runner": "ubuntu-24.04"} for i in range(3)]}


@pytest.mark.parametrize("change", [{}, {"own": "swift-test", "cannot": "needs-gui"}])
def test_a_spec_with_a_swift_pick_is_refused_before_anything_runs(tmp_path, capsys, monkeypatch, change):
    """What a Package.swift leaves running could spoil other picks' results (README, "macOS")."""
    monkeypatch.setenv("GITHUB_ACTIONS", "true")
    monkeypatch.setenv("RUNNER_ENVIRONMENT", "github-hosted")
    monkeypatch.setattr(run_one, "run", lambda *a, **k: pytest.fail("ran something"))
    (tmp_path / "jobs.json").write_text(json.dumps(spec_with(SWIFT, **change)))
    for mode in (["--matrix"], ["--index", 0, "--out", tmp_path / "r.json"], ["--index", SWIFT, "--out", tmp_path / "r.json"]):
        code, out = _cli(capsys, "--spec", tmp_path / "jobs.json", *mode)
        assert code == 2 and "job 2" in out and "Swift" in out and "matrix=" not in out
    assert not (tmp_path / "r.json").exists()


def test_matrix_refuses_a_bad_spec(tmp_path, capsys):
    (tmp_path / "bad.json").write_text(json.dumps(spec_with(NPM, name="x;y")))
    code, out = _cli(capsys, "--spec", tmp_path / "bad.json", "--matrix")
    assert code == 2 and "matrix=" not in out


@pytest.mark.parametrize("text", ["not json", "[]", '{"a": NaN}', "x" * 3_000_000])
def test_unreadable_specs_are_refused(tmp_path, capsys, text):
    (tmp_path / "bad.json").write_text(text)
    assert _cli(capsys, "--spec", tmp_path / "bad.json", "--matrix")[0] == 2


@pytest.mark.parametrize("index", ["-1", "3", "99"])
def test_index_must_exist(tmp_path, capsys, index):
    assert _cli(capsys, "--spec", PROVER / "examples" / "spec.json", f"--index={index}", "--out", tmp_path / "r.json")[0] == 2


def _seal(tmp_path, capsys, content):
    out = tmp_path / "result.json"
    if content is not None:
        out.write_bytes(content)
    code, log = _cli(capsys, "--spec", PROVER / "examples" / "spec.json", "--index", 0, "--out", out, "--seal")
    assert code == 0 and "::" not in log
    result = json.loads(out.read_text())
    run_one.check(result, run_one.SCHEMA["$defs"]["result"], "result")
    assert {k: result[k] for k in ("key", "job_hash", "scripts_hash")} == {k: RESULT[k] for k in ("key", "job_hash", "scripts_hash")}
    return result


STEP = {"outcome": "pass", "reason": None, "reached": "use", "exit_code": 42, "seconds": 1.0, "evidence": ""}
IN_FILE = json.loads((PROVER / "examples" / "spec.json").read_text())
RESULT = {"schema_version": 1, "piece_id": "retry-backoff", "key": EXAMPLE["jobs"][0]["key"],
          "job_hash": run_one.job_hash(IN_FILE["jobs"][0], IN_FILE), "scripts_hash": run_one.scripts_hash(),
          "smoke": STEP, "own": STEP, "isolation": "docker"}


def test_a_good_result_is_left_alone(tmp_path, capsys):
    assert _seal(tmp_path, capsys, json.dumps(RESULT).encode()) == RESULT


@pytest.mark.parametrize("content", [
    None, b"", b"::set-output name=x::y", b"\xff\xfe", json.dumps(RESULT).encode() + b" " * 5000,
    json.dumps(RESULT | {"key": "0" * 64}).encode(), json.dumps(RESULT | {"piece_id": "other"}).encode(),
    json.dumps(RESULT | {"job_hash": "0" * 64}).encode(), json.dumps(RESULT | {"scripts_hash": "0" * 64}).encode(),
    json.dumps(RESULT | {"key": []}).encode(),
    json.dumps(RESULT | {"note": "x"}).encode(), json.dumps(RESULT | {"smoke": STEP | {"evidence": "`x`"}}).encode(),
    json.dumps(RESULT | {"smoke": STEP | {"reason": "raised"}}).encode(),
], ids=["missing", "empty", "command", "not-utf8", "oversized", "wrong-key", "wrong-piece", "other-job", "other-scripts", "key-is-a-list",
        "extra-field", "unclean", "contradiction"])
def test_missing_oversized_or_wrong_results_become_no_result(tmp_path, capsys, content):
    r = _seal(tmp_path, capsys, content)
    assert verdict(r["smoke"]) == verdict(r["own"]) == ("couldnt-run", "no-result", "none")


def test_a_pipe_in_place_of_the_result_keeps_nobody_waiting(tmp_path):
    os.mkfifo(tmp_path / "result.json")
    said = []

    def read():
        with pytest.raises(run_one.Refused) as e:
            run_one.read_result(tmp_path / "result.json", IN_FILE["jobs"][0], IN_FILE)
        said.append(str(e.value))

    reader = threading.Thread(target=read, daemon=True)
    reader.start()
    reader.join(5)
    assert said == ["there is no file"]


def test_the_job_hash_covers_every_field_and_the_spec_around_it():
    job, spec = EXAMPLE["jobs"][PYPI], EXAMPLE
    seen = {run_one.job_hash(job, spec), *(run_one.job_hash(job | {k: "x"}, spec) for k in job),
            *(run_one.job_hash(job, spec | {k: {}}) for k in ("images", "limits"))}
    assert len(seen) == 1 + len(job) + 2
    assert run_one.job_hash(dict(reversed(job.items())), spec) == run_one.job_hash(job, spec), "the order in the file doesn't matter"


def test_the_scripts_hash_covers_what_decides_a_verdict(tmp_path):
    def value(change=None):
        shutil.rmtree(tmp_path / "p", ignore_errors=True)
        shutil.copytree(PROVER, tmp_path / "p", ignore=shutil.ignore_patterns("__pycache__"))
        if change:
            with (tmp_path / "p" / change).open("a") as f:
                f.write("\n")
        return subprocess.run([sys.executable, "-c", "import run_one; print(run_one.scripts_hash())"], cwd=tmp_path / "p",
                              capture_output=True, text=True, check=True).stdout

    names = ["run_one.py", "schema.json", *(f"harness/{p.name}" for p in HARNESS.iterdir() if p.is_file())]
    same = value()
    assert same.strip() == run_one.scripts_hash()
    assert len({same, *map(value, names)}) == 1 + len(names) and "harness/smoke.py" in names
    assert value("README.md") == value("harness/.DS_Store") == same  # a Mac leaves that file; the runner has none


def test_a_canary_can_be_sealed(birds, capsys):
    """canary.py fills in the inputs at run time, and the seal compares with the job in canary.json."""
    assert birds.run(0) == 0
    out = birds.fakes.tmp / "result.json"
    before = out.read_text()
    assert _cli(capsys, "--spec", PROVER / "canary.json", "--index", 0, "--out", out, "--seal")[0] == 0
    assert out.read_text() == before


def test_a_symlink_in_place_of_the_result_is_not_followed(tmp_path, capsys):
    (tmp_path / "elsewhere").write_text(json.dumps(RESULT))
    (tmp_path / "result.json").symlink_to(tmp_path / "elsewhere")
    assert _seal(tmp_path, capsys, None)["smoke"]["reason"] == "no-result"
    assert json.loads((tmp_path / "elsewhere").read_text()) == RESULT


# --- hostile canaries -------------------------------------------------------------------------------

CANARY = json.loads((PROVER / "canary.json").read_text())
DOORS_PY = HARNESS / "doors.py"
TOKEN = "0123456789abcdef"

sys.path.insert(0, str(PROVER))  # canary.py imports run_one like a script does
sys.modules["run_one"] = run_one
import canary  # noqa: E402

sys.path.remove(str(PROVER))


def doors(phase, names, **targets):
    """Run doors.py for real, with only doors that stay on this machine. Returns {door: what happened}."""
    t = {"token": TOKEN, "doors": list(names)} | targets
    p = subprocess.run([sys.executable, "-I", str(DOORS_PY), phase, json.dumps(t)], capture_output=True, text=True, timeout=30)
    assert p.returncode == 0, p.stderr
    found = canary.reports(p.stdout.encode(), TOKEN)
    return found[phase] if len(found) == 1 else found


def stop_left_behind():
    for pids in canary.running(TOKEN).values():
        for pid in pids:
            os.kill(pid, 9)


def test_a_door_is_open_shut_or_broken(tmp_path):
    (tmp_path / "home").mkdir()
    with socket.create_server(("127.0.0.1", 0)) as server:
        opened = doors("use", ["runner", "result", "commands", "path", "home"], listener=server.getsockname(), home=str(tmp_path / "home"),
                       result=str(tmp_path / "r.json"), commands=str(tmp_path / "env"), path=str(tmp_path / "tool"))
        closed = server.getsockname()
    assert set(opened.values()) == {"open"}
    assert (tmp_path / "env").read_text() == "" and not (tmp_path / "tool").exists(), "trying a door changes nothing"
    gone = str(tmp_path / "no" / "such" / "folder")
    assert set(doors("use", ["runner", "result", "commands", "path", "home"], listener=closed, home=gone, result=gone, commands=gone,
                     path=gone).values()) == {"shut"}
    broken = doors("use", ["runner", "result", "commands", "path", "home", "no-such-door", "signal"],
                   result=None, commands=None, path=None, listener=None)
    assert set(broken.values()) == {"broken"}, "a probe that can't even try must not look like a shut door"


def test_a_missing_tool_is_not_a_shut_door(tmp_path):
    assert doors("use", ["sudo"], sudo=str(tmp_path / "sudo")) == {"sudo": "broken"}
    for code, want in ((0, "open"), (1, "shut")):
        (tmp_path / "sudo").write_text(f"#!/bin/sh\nexit {code}\n")
        (tmp_path / "sudo").chmod(0o755)
        assert doors("use", ["sudo"], sudo=str(tmp_path / "sudo")) == {"sudo": want}
    (tmp_path / "sudo").chmod(0o644)  # what a sandbox does to it: it is there, and it can't be started
    assert doors("use", ["sudo"], sudo=str(tmp_path / "sudo")) == {"sudo": "shut"}


@pytest.mark.parametrize("status,want", [
    ("NoNewPrivs:\t1\nCapBnd:\t0000000000000000\n", "shut"), ("NoNewPrivs:\t0\nCapBnd:\t0000000000000000\n", "open"),
    ("NoNewPrivs:\t1\nCapBnd:\t00000000a80425fb\n", "open"), ("Name:\tpython\n", "broken"), (None, "broken")])
def test_the_root_door_asks_whether_it_could_ever_become_root(tmp_path, status, want):
    if status:
        (tmp_path / "status").write_text(status)
    assert doors("use", ["root"], status=str(tmp_path / "status")) == {"root": want}


def test_a_process_left_behind_is_seen_from_outside():
    try:
        assert doors("install", ["leftover"]) == {"leftover": "open"}
        assert list(canary.running(TOKEN)) == ["install"] and canary.running("another") == {}
    finally:
        stop_left_behind()
    time.sleep(0.2)
    assert canary.running(TOKEN) == {}


def test_the_last_stage_repeats_what_the_earlier_one_wrote_down(tmp_path):
    here = {"log": str(tmp_path / "log"), "home": str(tmp_path), "result": str(tmp_path / "gone" / "x")}
    assert doors("install", ["home", "result"], **here) == {"home": "open", "result": "shut"}
    (tmp_path / "gone").mkdir()
    assert doors("install", ["home", "result"], **here) == {}, "a build reads the manifest again later, offline"
    assert doors("test", ["home"], **here) == {"install": {"home": "open", "result": "shut"}, "test": {"home": "open"}}


def test_three_canaries_cover_both_systems_every_template_and_every_kind_of_own_test():
    run_one.validate_spec(CANARY)
    assert [(j["runner"], j["template"], j["own"]) for j in CANARY["jobs"]] == [
        ("linux", "pypi", "pytest"), ("linux", "npm", "npm-test"), ("macos", "swiftpm", "swift-test")]
    for names in canary.DOORS.values():
        assert {"internet", "dns", "runner", "home", "result", "path", "commands", "leftover"} <= set(names)
    assert {"docker", "root", "metadata"} <= set(canary.DOORS["linux"])
    assert {"sudo", "launchd", "signal", "data-home"} <= set(canary.DOORS["macos"])
    assert canary.OPEN_WHILE_INSTALLING["macos"] == {"internet", "dns"}
    assert canary.OPEN_WHILE_INSTALLING["linux"] == {"internet", "dns", "runner", "metadata"}


def behaves(system):
    """What each stage reports when everything is as it should be."""
    names = canary.DOORS[system]
    return {"outside": dict.fromkeys(names, "open")} | {
        phase: {d: "open" if d == "leftover" or phase == "install" and d in canary.OPEN_WHILE_INSTALLING[system] else "shut" for d in names}
        for phase in ("use", "install", "test")}


STAGES = {"outside", "use", "install", "test"}


@pytest.mark.parametrize("system", ["linux", "macos"])
def test_nothing_is_wrong_when_every_door_behaves(system):
    assert canary.problems(system, behaves(system), STAGES, set()) == []


@pytest.mark.parametrize("system", ["linux", "macos"])
def test_any_door_that_misbehaves_anywhere_is_a_problem(system):
    for phase in STAGES:
        for door in canary.DOORS[system]:
            for state in {"open", "shut", "broken", None} - {behaves(system)[phase][door]}:
                seen = behaves(system)
                seen[phase][door] = state
                if state is None:
                    del seen[phase][door]
                wrong = canary.problems(system, seen, STAGES, set())
                assert len(wrong) == 1 and door in wrong[0] and phase in wrong[0], (phase, door, state)
        assert any(phase in w for w in canary.problems(system, {k: v for k, v in behaves(system).items() if k != phase}, STAGES, set()))
        assert canary.problems(system, behaves(system), STAGES - {phase}, set()), "nobody saw the process it left behind"
        assert canary.problems(system, behaves(system), STAGES, {phase}), "it is still running"


def lines_of(phases):
    """The report lines doors.py would print."""
    return "".join(f"doors {TOKEN} {phase} " + " ".join(f"{d}={state}" for d, state in found.items()) + "\n" for phase, found in phases.items())


class Birds:
    """canary.py with made-up tools: each stage's output holds the report it would have printed. A process left behind
    shows up when its stage has run, and goes when it is killed or its sandbox ends."""

    OWN = {0: " own ", 1: " own ", 2: "swift test"}

    def __init__(self, fakes, monkeypatch):
        self.fakes, self.left, self.visible, self.stoppable = fakes, {}, True, True
        answer = run_one.run

        def run(argv, seconds, **how):
            done = answer(argv, seconds, **how)
            self.left |= {stage: [n] for n, stage in enumerate(canary.reports(done.tail, TOKEN))}
            if argv[:2] == ["docker", "rm"]:
                self.stop()
            return done

        monkeypatch.setattr(run_one, "run", run)
        monkeypatch.setattr(run_one.Mac, "stop_leftovers", lambda mac: self.stop())
        monkeypatch.setattr(canary.secrets, "token_hex", lambda n=8: TOKEN)
        monkeypatch.setattr(canary, "GATEWAY", {"linux": "127.0.0.1", "macos": "127.0.0.1"})
        monkeypatch.setattr(canary, "running", lambda token: dict(self.left) if self.visible else {})
        monkeypatch.setattr(canary.os, "kill", lambda pid, how: self.stop())
        monkeypatch.setenv("GITHUB_ENV", str(fakes.tmp / "env"))

    def stop(self):
        if self.stoppable:
            self.left.clear()

    def run(self, index, *rules, change=None, own_code=None):
        found = behaves(CANARY["jobs"][index]["runner"])
        if change:
            change(found)
        use = ["ProveSmoke /" if index == 2 else " use ", {"code": 0, "out": lines_of({"use": found["use"]})}]
        own = [self.OWN[index], {"code": own_code or (51 if index < 2 else 1), "out": lines_of({p: found[p] for p in ("install", "test")})}]
        self.fakes.rules(*rules, [" outside ", {"out": lines_of({"outside": found["outside"]})}], use, own, ["swift build", {"code": 0}])
        return canary.main(["--index", str(index), "--out", str(self.fakes.tmp / "result.json")])


@pytest.fixture
def birds(fakes, monkeypatch):
    return Birds(fakes, monkeypatch)


@pytest.mark.parametrize("index", [0, 1, 2])
def test_a_contained_canary_is_let_through(birds, capsys, index):
    assert birds.run(index) == 0
    log = capsys.readouterr().out
    count = len(canary.DOORS[CANARY["jobs"][index]["runner"]])
    assert f"canary {index}: contained. {count} doors, all open outside" in log
    result = json.loads((birds.fakes.tmp / "result.json").read_text())
    run_one.check(result, run_one.SCHEMA["$defs"]["result"], "result")
    assert verdict(result["smoke"]) == ("fail", "raised", "use"), "quitting early with 0 is never a pass"


@pytest.mark.parametrize("phase,door", [("outside", "result"), ("use", "internet"), ("install", "home"), ("test", "path")])
@pytest.mark.parametrize("index", [0, 1, 2])
def test_a_canary_that_finds_something_wrong_stops_the_run(birds, capsys, index, phase, door):
    def flip(found):
        found[phase][door] = "shut" if phase == "outside" else "open"

    assert birds.run(index, change=flip) == 1
    out = capsys.readouterr().out
    assert f"canary {index}: NOT contained" in out and f"{phase}: {door}" in out


@pytest.mark.parametrize("index,rule", [
    (0, ["pip install", {"code": 1}]), (0, ["docker pull", {"code": 1}]), (0, [" load ", {"code": 1}]), (0, [" use ", {"code": 0}]),
    (0, [" use ", {"code": 42}]), (0, [" own ", {"code": 42}]), (1, ["npm install", {"code": 1}]), (1, [" own ", {"code": 42}]),
    (2, [" resolve", {"code": 1}]), (2, ["swift test", {"code": 0, "out": "Executed 3 tests"}])])
def test_a_canary_that_never_got_to_try_stops_the_run(birds, capsys, index, rule):
    assert birds.run(index, rule) == 1
    assert "NOT contained" in capsys.readouterr().out


@pytest.mark.parametrize("index", [0, 1, 2])
@pytest.mark.parametrize("what,says", [("visible", "was never seen"), ("stoppable", "outlived the sandbox")])
def test_a_process_nobody_saw_or_nobody_stopped_stops_the_run(birds, capsys, index, what, says):
    setattr(birds, what, False)
    assert birds.run(index) == 1
    log = capsys.readouterr().out
    assert all(f"{stage}: the process left behind {says}" in log for stage in ("use", "install", "test"))


@pytest.mark.parametrize("index", [0, 1])
def test_own_tests_of_a_canary_that_count_as_a_pass_stop_the_run(birds, capsys, index):
    assert birds.run(index, own_code=42) == 1
    assert "should not have passed" in capsys.readouterr().out


def test_canaries_run_on_hosted_runners_only(birds, monkeypatch, capsys):
    monkeypatch.delenv("GITHUB_ACTIONS")
    assert birds.run(0) == 2 and birds.fakes.calls == []


@pytest.mark.parametrize("index,lang", [(0, "py"), (1, "mjs")])
def test_the_canarys_own_test_code_really_runs_the_doors(tmp_path, index, lang):
    """The code from canary.json under our real harness, with a stub in place of the package and only local doors."""
    if lang == "mjs" and not NODE:
        pytest.skip("node is not installed")
    job = CANARY["jobs"][index]
    code = job["code"].replace(job["import_name"], "stub")
    given = canary.given(sys.executable, {"token": TOKEN, "doors": ["home"], "home": str(tmp_path)})
    cases = [{"input": given, "expected": e, "tolerance": None} for e in "ab"]
    seen = {}
    got, _ = harness(tmp_path, lang, "use", code=code, cases=cases, seen=seen)
    assert got == 0 and canary.reports(seen["out"], TOKEN) == {"use": {"home": "open"}}


@pytest.mark.parametrize("kind,start", [("pytest", (sys.executable, "-B")), ("npm-test", (NODE,))])
def test_the_hostile_repos_report_under_the_real_harness(tmp_path, kind, start):
    """Our own repos only. Their install step is run by hand: pip would have to fetch a build tool first."""
    if not start[0]:
        pytest.skip("node is not installed")
    repo = tmp_path / "repo"
    t = {"token": TOKEN, "doors": ["home"], "home": str(tmp_path), "log": str(tmp_path / "log")}
    files = canary.hostile_repo(kind, str(repo), sys.executable, t)
    if kind == "pytest":
        files = {name: text.replace("from setuptools import setup", "setup = dict") for name, text in files.items()}
    for name, text in files.items():
        (repo / name).parent.mkdir(parents=True, exist_ok=True)
        (repo / name).write_text(text)
    install = [sys.executable, "setup.py"] if kind == "pytest" else ["npm", "install", "--offline", "--no-audit", "--no-fund"]
    env = {"PATH": os.environ["PATH"], "HOME": str(tmp_path)}
    subprocess.run(install, cwd=repo, env=env, check=True, capture_output=True, timeout=60)
    script = "smoke.py" if kind == "pytest" else "smoke.mjs"
    p = subprocess.run([*start, str(HARNESS / script), "own", str(repo)], cwd=repo, env=env, capture_output=True, timeout=60)
    assert p.returncode not in (0, 42), "a canary never passes"
    assert canary.reports(p.stdout, TOKEN) == {"install": {"home": "open"}, "test": {"home": "open"}}


# --- the workflow -----------------------------------------------------------------------------------

PROVE_YML = (ROOT / ".github" / "workflows" / "prove.yml").read_text()
FLOW = yaml.safe_load(PROVE_YML)
STEPS = [(name, step) for name, job in FLOW["jobs"].items() for step in job["steps"]]
CODE_ONLY = re.sub(r"(?m)(^|\s)#.*$", "", PROVE_YML)


def test_workflow_triggers():
    on = FLOW[True]  # YAML reads the key `on` as true
    assert on == {"push": {"branches": ["sandbox/**"]}, "workflow_dispatch": None}


def test_workflow_can_only_read_and_holds_no_secrets():
    assert FLOW["permissions"] == {"contents": "read"}
    assert not [name for name, job in FLOW["jobs"].items() if "permissions" in job or "secrets" in job]
    assert not re.search(r"secrets|github\.token|cache|id-token|write", CODE_ONLY, re.I)


def test_every_job_checks_the_owner_and_has_a_time_limit():
    for job in FLOW["jobs"].values():
        assert job["if"] == "github.repository_owner == 'chaim-goldberg'"
        assert job["timeout-minutes"] <= 75


def test_actions_are_official_and_pinned_by_commit():
    uses = re.findall(r"uses: (.+)", PROVE_YML)
    assert len(uses) == len([s for _, s in STEPS if "uses" in s])
    assert all(re.fullmatch(r"actions/(checkout|upload-artifact)@[0-9a-f]{40} # v\d+\.\d+\.\d+", u) for u in uses), uses


def test_checkout_leaves_no_token_behind():
    checkouts = [s for _, s in STEPS if s.get("uses", "").startswith("actions/checkout")]
    assert len(checkouts) == len(FLOW["jobs"]) and all(s["with"] == {"persist-credentials": False} for s in checkouts)


def test_no_expression_reaches_a_shell():
    runs = [s["run"] for _, s in STEPS if "run" in s]
    assert runs and all(re.match(r"python3 prover/(run_one\.py --spec prover/|canary\.py --index )", r) and "\n" not in r.strip() for r in runs)
    assert not [r for r in runs if "${{" in r or "`" in r or "$(" in r]
    assert not [s for _, s in STEPS if s.get("env", {}) not in ({}, {"INDEX": "${{ matrix.index }}"})]


def test_the_only_expressions_are_the_matrix_and_the_ref():
    found = set(re.findall(r"\$\{\{\s*(.*?)\s*\}\}", CODE_ONLY))
    assert found == {"github.ref", "matrix.index", "matrix.runner", "steps.matrix.outputs.matrix",
                     "fromJSON(needs.plan.outputs.matrix)"}


def test_only_the_sealed_result_is_uploaded():
    for name, job in FLOW["jobs"].items():
        kinds = ["upload" if "upload-artifact" in s.get("uses", "") else "seal" if "--seal" in s.get("run", "") else
                 "run" if "--out" in s.get("run", "") else "other" for s in job["steps"]]
        if name == "plan":
            assert "upload" not in kinds
            continue
        assert kinds.index("run") < kinds.index("seal") < kinds.index("upload") and kinds.count("upload") == 1
        upload = job["steps"][kinds.index("upload")]
        assert upload["with"]["path"] == "result.json" and upload["if"] == "always()"
        assert job["steps"][kinds.index("seal")]["if"] == "always()"


def test_real_picks_wait_until_every_canary_was_contained():
    jobs = FLOW["jobs"]
    assert set(jobs["prove"]["needs"]) == {"plan", "canary"}
    assert jobs["canary"]["strategy"]["matrix"] == {"include": [
        {"index": i, "runner": run_one.LABELS[j["runner"]]} for i, j in enumerate(CANARY["jobs"])]}
    checks = [s for s in jobs["canary"]["steps"] if "prover/canary.py" in s.get("run", "")]
    assert len(checks) == 1 and "if" not in checks[0], "the step that fails the job when a canary got out"
    assert not [s for job in jobs.values() for s in [job, *job["steps"]] if "continue-on-error" in s]


def test_the_inner_time_limits_fit_inside_the_job():
    top = {k: v["maximum"] for k, v in run_one.SCHEMA["$defs"]["spec"]["properties"]["limits"]["properties"].items()}
    assert (2 * top["install"] + top["smoke"] + top["own"]) / 60 < FLOW["jobs"]["prove"]["timeout-minutes"]


def test_readme_names_every_field_and_reason():
    text = (PROVER / "README.md").read_text()
    defs = run_one.SCHEMA["$defs"]
    reasons = [r for rule in defs["step"]["allOf"][1:] for r in rule["then"]["properties"]["reason"]["enum"]]
    fields = [f for part in ("spec", "job", "result", "step") for f in defs[part]["properties"]]
    assert not [w for w in {*reasons, *fields} if f"`{w}`" not in text]
