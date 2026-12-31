#!/usr/bin/env python3
"""Run one job of a `puzzle prove` spec on a throwaway runner and write a small result.

    run_one.py --spec jobs.json --index N --out result.json

Everything in the spec, and everything a tested package prints, is hostile input:

- Every field is checked against prover/schema.json before anything runs.
- Commands are argv lists built from the fixed templates below. No shell, no command from the spec.
- Nothing from the spec or from tested code is printed. GitHub Actions obeys log lines that start
  with `::`, so the log gets a job number and words from our own lists, nothing else.

Standard library only. See README.md for the threat model and the result format.
"""

from __future__ import annotations

import argparse
import ast
import contextlib
import ctypes
import hashlib
import json
import math
import os
import re
import secrets
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
import warnings
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import NamedTuple

HERE = Path(__file__).resolve().parent
SCHEMA = json.loads((HERE / "schema.json").read_text(encoding="utf-8"))
HARNESS = HERE / "harness"
MAX_SPEC_BYTES = 2_000_000
MAX_RESULT_BYTES = 4096
TAIL_BYTES = 64_000          # of a command's output, kept for the evidence line
SETUP_SECONDS = 600          # our own steps: image pull, container start, clone
LABELS = {"linux": "ubuntu-24.04", "macos": "macos-26"}
PICKS_ON = ("linux",)        # not macOS: only canary.py runs there until Swift has a user of its own, see README.md


class Refused(Exception):
    """The input isn't acceptable. The message is ours and never quotes the input."""


# --- validation -------------------------------------------------------------------------------------

_TYPES = {"object": dict, "array": list, "string": str, "null": type(None)}
_NOTES = {"$schema", "$id", "$defs", "title", "description"}


def _is_type(value: object, name: str) -> bool:
    if name in ("integer", "number"):  # bool is an int in Python, not in JSON
        return isinstance(value, int if name == "integer" else (int, float)) and not isinstance(value, bool)
    return isinstance(value, _TYPES[name])


def _same(a: object, b: object) -> bool:
    return type(a) is type(b) and a == b


def _matches(value: object, schema: dict, where: str) -> bool:
    try:
        check(value, schema, where)
    except Refused:
        return False
    return True


def check(value: object, schema: dict, where: str) -> None:
    """Validate against the part of JSON Schema that schema.json uses. An unknown keyword is refused, not skipped."""
    types = schema.get("type")
    if types and not any(_is_type(value, t) for t in ([types] if isinstance(types, str) else types)):
        raise Refused(f"{where}: wrong type")
    for word, rule in schema.items():
        if word in _NOTES or word in ("type", "then"):
            continue
        ok = True
        if word == "$ref":
            check(value, SCHEMA["$defs"][rule.removeprefix("#/$defs/")], where)
        elif word == "allOf":
            for part in rule:
                check(value, part, where)
        elif word == "if":
            if _matches(value, rule, where):
                check(value, schema["then"], where)
        elif word == "const":
            ok = _same(value, rule)
        elif word == "enum":
            ok = any(_same(value, r) for r in rule)
        elif word == "pattern":
            ok = not isinstance(value, str) or re.fullmatch(rule, value) is not None
        elif word in ("minLength", "maxLength"):
            ok = not isinstance(value, str) or (len(value) >= rule if word == "minLength" else len(value) <= rule)
        elif word in ("minItems", "maxItems"):
            ok = not isinstance(value, list) or (len(value) >= rule if word == "minItems" else len(value) <= rule)
        elif word in ("minimum", "maximum"):
            ok = not _is_type(value, "number") or (value >= rule if word == "minimum" else value <= rule)
        elif word == "items":
            for i, item in enumerate(value if isinstance(value, list) else []):
                check(item, rule, f"{where}[{i}]")
        elif word == "required":
            ok = not isinstance(value, dict) or set(rule) <= set(value)
        elif word == "additionalProperties":
            ok = not isinstance(value, dict) or set(value) <= set(schema["properties"])
        elif word == "properties":
            for name, sub in rule.items():
                if isinstance(value, dict) and name in value:
                    check(value[name], sub, f"{where}.{name}")
        else:
            raise Refused(f"schema.json uses {word}, which this validator doesn't know")
        if not ok:
            raise Refused(f"{where}: breaks the {word} rule")


_COMMENT = re.compile(r"/\*.*?\*/|^\s*//[^\n]*", re.S | re.M)
_NUMBER = re.compile(r"[+-]?[0-9]{1,40}(?:\.[0-9]{1,40})?(?:[eE][+-]?[0-9]{1,3})?")


def imports(template: str, code: object, name: str) -> bool:
    """True if the test code imports the package. It can still ignore what it imported: a person has to read it."""
    if not isinstance(code, str):
        return False
    if template == "pypi":
        try:
            with warnings.catch_warnings(action="ignore"):  # a warning would print a piece of the code
                nodes = list(ast.walk(ast.parse(code)))
        except (SyntaxError, ValueError, RecursionError, MemoryError):
            return False
        found = [a.name for n in nodes if isinstance(n, ast.Import) for a in n.names]
        found += [f"{n.module}.{a.name}" for n in nodes if isinstance(n, ast.ImportFrom) and not n.level for a in n.names]
        return any(f"{f}.".startswith(f"{name}.") for f in found)
    code, name = _COMMENT.sub("", code), re.escape(name)
    if template == "npm":
        quoted = rf"""\s*["']{name}(?:/[^"']*)?["']"""
        return re.search(rf"""^\s*import\b(?:[^;"'`]*?\bfrom)?{quoted}|\b(?:import|require)\({quoted}""", code, re.M) is not None
    kind = r"(?:(?:typealias|struct|class|enum|protocol|let|var|func)\s+)?"
    return re.search(rf"^\s*(?:@\w+\s+)?(?:\w+\s+)?import\s+{kind}{name}(?!\w)", code, re.M) is not None


_LITERAL = re.compile(r"(?<![\w.$])(?:(0[xX][0-9a-fA-F_]+|0[oO][0-7_]+|0[bB][01_]+)"
                      r"|((?:[0-9][0-9_]*\.?[0-9_]*|\.[0-9][0-9_]*)(?:[eE][+-]?[0-9]+)?))")


def mentions(text: str, expected: str, tolerance: float | None = None) -> bool:
    """Does this text hold that answer, as whole words in any case, or as a number (signs aside) within the tolerance?"""
    def plain(s: str) -> str:
        return " ".join(s.split()).casefold()

    text_, whole = plain(text), []
    for said in {expected, json.dumps(expected)[1:-1], json.dumps(expected, ensure_ascii=False)[1:-1]}:  # as is, or as in a string
        want = plain(said)
        if want:
            whole.append((r"(?<!\w)" if re.match(r"\w", want) else "") + re.escape(want) + (r"(?!\w)" if re.search(r"\w$", want) else ""))
    if any(re.search(w, text_) for w in whole):
        return True
    if not _NUMBER.fullmatch(expected.strip()):
        return False
    for based, number in _LITERAL.findall(text):
        with contextlib.suppress(OverflowError, ValueError):
            value = float(int(based.replace("_", ""), 0)) if based else float(number.replace("_", ""))
            if abs(value - abs(float(expected))) <= (tolerance or 0):
                return True
    return False


def validate_job(job: object, where: str) -> None:
    """The schema, plus the rules that compare two fields."""
    check(job, SCHEMA["$defs"]["job"], where)
    if job["template"] == "swiftpm" and job["name"] != job["pick"]:
        raise Refused(f"{where}: name must equal pick for swiftpm")
    if job["code"] is not None and not imports(job["template"], job["code"], job["import_name"]):
        raise Refused(f"{where}: the code must import import_name")
    if len(job["cases"]) == 2:
        first, second = (c["expected"].strip() for c in job["cases"])
        if first == second:
            raise Refused(f"{where}: the two cases expect the same value")
        allowed = [c["tolerance"] for c in job["cases"] if c["tolerance"] is not None]
        if allowed and not (_NUMBER.fullmatch(first) and _NUMBER.fullmatch(second)):
            raise Refused(f"{where}: a tolerance needs two expected values that are numbers")
        gap = abs(float(first) - float(second)) if allowed else 0
        if allowed and not (math.isfinite(gap) and max(allowed) < gap / 2):  # also refuses infinity and nan
            raise Refused(f"{where}: a tolerance must be under half the gap between the two expected values")
        if not (first and second):
            raise Refused(f"{where}: an expected value is blank")
        if any(mentions(job["code"] or "", c["expected"], c["tolerance"]) for c in job["cases"]):
            raise Refused(f"{where}: the code holds an expected value, so it could answer without the package")


def validate_spec(spec: object) -> None:
    if isinstance(spec, dict) and isinstance(spec.get("jobs"), list):  # name the job in the message
        for i, job in enumerate(spec["jobs"]):
            validate_job(job, f"job {i}")
    check(spec, SCHEMA["$defs"]["spec"], "spec")
    seen = set()
    for i, job in enumerate(spec["jobs"]):
        if job["piece_id"] in seen:
            raise Refused(f"job {i}: piece_id is used twice")
        seen.add(job["piece_id"])


def load_spec(path: Path) -> dict:
    def no_constants(_: str) -> None:
        raise ValueError

    try:
        raw = path.read_bytes()
        if len(raw) > MAX_SPEC_BYTES:
            raise Refused("spec: too big")
        spec = json.loads(raw.decode("utf-8"), parse_constant=no_constants)
    except (OSError, ValueError, RecursionError):
        raise Refused("spec: missing or not valid JSON") from None
    validate_spec(spec)
    return spec


# --- running commands -------------------------------------------------------------------------------

class Done(NamedTuple):
    code: int
    tail: bytes
    timed_out: bool = False


class Stop(Exception):
    """This test is over, and it isn't a pass."""

    def __init__(self, outcome: str, reason: str, note: str = ""):
        super().__init__(reason)
        self.outcome, self.reason, self.note = outcome, reason, note


def run(argv: list[str], seconds: float, *, stdin: bytes | None = None, env: dict | None = None,
        cwd: Path | None = None) -> Done:
    """Run one command without a shell. Keeps only the end of its output, and never prints any of it."""
    exe = shutil.which(argv[0])
    if not exe:
        raise Stop("couldnt-run", "infra", f"{Path(argv[0]).name} is not on this machine")
    if env is None:
        env = {k: os.environ[k] for k in ("PATH", "HOME") if k in os.environ}
    proc = subprocess.Popen([exe, *argv[1:]], stdin=subprocess.DEVNULL if stdin is None else subprocess.PIPE,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env, cwd=cwd, start_new_session=True)
    tail = bytearray()

    def drain() -> None:
        with contextlib.suppress(OSError, ValueError):
            while chunk := proc.stdout.read1(65536):
                tail.extend(chunk)
                del tail[:-TAIL_BYTES]

    reader = threading.Thread(target=drain, daemon=True)
    reader.start()
    timed_out = False
    try:
        if stdin is not None:
            with contextlib.suppress(OSError):
                proc.stdin.write(stdin)
                proc.stdin.close()
        proc.wait(timeout=max(seconds, 0.1))
    except subprocess.TimeoutExpired:
        timed_out = True
    finally:
        with contextlib.suppress(OSError):  # the whole group: a leftover child must not hold the pipe open
            os.killpg(proc.pid, signal.SIGKILL)
        proc.wait()
        reader.join(timeout=5)
    return Done(proc.returncode, bytes(tail), timed_out)


_ANSI = re.compile(r"\x1b(?:\[[0-9;?]*[ -/]*[@-~]|\][^\x07\x1b]*(?:\x07|\x1b\\)?|.)")
_ERROR = re.compile(r"\berror:|\w+Error:|fatal:|npm error|exception:", re.I)
_NOISE = re.compile(r"complete log of this run|xcrun_db|log files were not written|^/ ", re.I)  # "/ " was a "| " code frame
_FOLDER = re.compile(r"/\S*/prove-\w+/")


def clean(raw: bytes) -> str:
    """One short line of evidence from hostile output: printable ASCII, no markup, no Actions commands."""
    text = _ANSI.sub("", raw.decode("utf-8", "ignore")).replace("`", "'").replace("|", "/")
    # The cut comes before the other patterns: some of them take quadratic time on one huge line.
    lines = [" ".join(re.sub(r"[^ -~]", " ", line[:600]).split()) for line in text.splitlines()]
    lines = [re.sub(r"##+\[", "#[", re.sub(r":{2,}", ":", _FOLDER.sub("", line))) for line in lines if line]
    ours = [line.removeprefix("prove: ") for line in lines if line.startswith("prove: ")]
    errors = [line for line in lines if _ERROR.search(line) and not _NOISE.search(line)]
    return (ours[-1] if ours else " / ".join(errors[:2]) if errors else lines[-1] if lines else "")[:300].strip()


# --- verdicts ---------------------------------------------------------------------------------------

# Our harness exits with one of these. Anything else means it never got to report.
OK = 42
SAID = {43: ("fail", "wrong-result"), 44: ("fail", "raised"), 45: ("couldnt-run", "test-wrong"),
        46: ("couldnt-run", "needs-browser"), 47: ("couldnt-run", "needs-gui"), 48: ("couldnt-run", "unsupported"),
        49: ("couldnt-run", "no-tests"), 50: ("couldnt-run", "build-failed"), 51: ("fail", "tests-failed"),
        52: ("fail", "load-failed"), 53: ("couldnt-run", "no-result")}
MAY_SAY = {"load": {45, 46, 47, 48, 52}, "use": {43, 44, 45, 46, 47, 48}, "own": {48, 49, 50, 51, 53}}
SILENT = {"load": ("fail", "load-failed"), "use": ("fail", "raised"), "own": ("couldnt-run", "no-result")}
# docker: 125 daemon error, 126/127 command missing, 137 killed (memory limit). sandbox-exec: 65/71 profile trouble.
INFRA = {125, 126, 127, 137, -9, 65, 71}

# Failed installs that say nothing about the package. Only the installers' own lines count: pip indents what a build
# prints, and npm always says "command failed" when it was a script. The first match wins: offline, pip says both.
EXCUSES = [(reason, re.compile(words, re.M)) for reason, words in (
    ("infra", rb"^WARNING: Retrying \(|^ERROR: .*HTTPS?ConnectionPool\(|^\s*fatal: unable to access 'https://"),
    ("no-package", rb"^ERROR: No matching distribution found for |^error: .* because no versions of .* match the requirement "),
    ("unsupported", rb"^error: .* is using Swift tools version"))]
NPM_CODE = re.compile(rb"^npm error code (\w+)$", re.M)
NPM_SCRIPT = re.compile(rb"^npm error command failed$", re.M)
NPM_EXCUSES = dict.fromkeys((b"ETIMEDOUT", b"ECONNRESET", b"EAI_AGAIN", b"ENOTFOUND", b"ENETUNREACH"), "infra") | {
    b"E404": "no-package", b"ETARGET": "no-package", b"EBADPLATFORM": "unsupported"}
# The plan named a module or product that isn't there. Only errors about our own load program count.
WRONG_NAME = re.compile(rb"/ProveLoad/main\.swift:\d+:\d+: error: no such module '|target 'ProveLoad' not found in package '")


def excuse(tail: bytes) -> str | None:
    """Why a failed install isn't the package's fault, or None."""
    if code := None if NPM_SCRIPT.search(tail) else NPM_CODE.search(tail):
        return NPM_EXCUSES.get(code[1])
    return next((reason for reason, words in EXCUSES if words.search(tail)), None)


def judge(phase: str, code: int) -> tuple[str, str | None]:
    """The verdict for a finished harness step, from its exit code alone."""
    if code == OK:
        return "pass", None
    if code in MAY_SAY[phase]:
        return SAID[code]
    return ("couldnt-run", "infra") if code in INFRA else SILENT[phase]


class Trail:
    """How far one test got, and the last command it ran."""

    def __init__(self) -> None:
        self.reached, self.done, self.started = "none", None, time.monotonic()

    def run(self, argv: list[str], seconds: float, **how) -> Done:
        self.done = None
        self.done = run(argv, seconds, **how)
        return self.done

    def setup(self, argv: list[str], **how) -> Done:
        """One of our own steps. If it breaks, that says nothing about the package."""
        done = self.run(argv, SETUP_SECONDS, **how)
        if done.code or done.timed_out:
            raise Stop("couldnt-run", "infra")
        return done

    def install(self, argv: list[str], seconds: float, blame: tuple[str, str], **how) -> None:
        self.reached = "install"
        done = self.run(argv, seconds, **how)
        if done.timed_out:
            raise Stop("couldnt-run", "timeout")
        if done.code:
            script = done.code in (125, 126, 127) and NPM_SCRIPT.search(done.tail)  # npm passes its script's code on
            reason = "infra" if done.code in INFRA and not script else excuse(done.tail)
            if reason == "no-package" and blame[0] != "fail":  # own tests: something they need is missing, not the pick
                reason = None
            raise Stop(*(("couldnt-run", reason) if reason else blame))

    def harness(self, phase: str, argv: list[str], seconds: float, **how) -> None:
        self.reached = "use" if phase == "own" else phase
        done = self.run(argv, seconds, **how)
        if done.timed_out:
            raise Stop("couldnt-run", "timeout")
        outcome, reason = judge(phase, done.code)
        if reason:
            raise Stop(outcome, reason)


def step(outcome: str, reason: str | None, reached: str = "none", code: int | None = None, seconds: float = 0,
         evidence: str = "") -> dict:
    return {"outcome": outcome, "reason": reason, "reached": reached, "exit_code": code,
            "seconds": round(seconds, 1), "evidence": evidence}


def record(test: Callable[[Trail], None]) -> dict:
    trail, outcome, reason, note = Trail(), "pass", None, ""
    try:
        test(trail)
    except Stop as s:
        outcome, reason, note = s.outcome, s.reason, s.note
    done = trail.done
    evidence = note or (clean(done.tail) if done and outcome != "pass" else "")
    return step(outcome, reason, trail.reached, done.code if done else None, time.monotonic() - trail.started, evidence)


class Budget:
    """Seconds shared by several commands. Only the time inside `with` counts."""

    def __init__(self, seconds: float):
        self.left = float(seconds)

    def __enter__(self) -> None:
        self.start = time.monotonic()

    def __exit__(self, *_) -> None:
        self.left -= time.monotonic() - self.start


# --- Linux: Docker ----------------------------------------------------------------------------------

W = "/tmp/prove"
PY, PIP = f"{W}/venv/bin/python", ["-m", "pip", "install", "--no-input", "--disable-pip-version-check", "--no-cache-dir"]
CONTAINER_ENV = {"HOME": f"{W}/home", "LANG": "C.UTF-8", "CI": "true", "MPLBACKEND": "Agg", "GIT_TERMINAL_PROMPT": "0",
                 "npm_config_cache": f"{W}/npm", "npm_config_update_notifier": "false", "npm_config_audit": "false",
                 "npm_config_fund": "false", "npm_config_logs_max": "0"}


class Box:
    """One throwaway container: no mounts, no root, no capabilities, and no network once cut() returns."""

    def __init__(self, trail: Trail, name: str):
        self.trail, self.name = trail, name

    def argv(self, command: list[str], cwd: str = W, stdin: bool = False) -> list[str]:
        return ["docker", "exec", *(["--interactive"] if stdin else []), "--workdir", cwd, self.name, *command]

    def write(self, name: str, content: str) -> None:
        self.trail.setup(self.argv(["tee", f"{W}/{name}"], stdin=True), stdin=content.encode())

    def cut(self) -> None:
        self.trail.setup(["docker", "network", "disconnect", "bridge", self.name])
        left = self.trail.setup(["docker", "inspect", "--format", "{{json .NetworkSettings.Networks}}", self.name])
        if left.tail.strip() not in (b"{}", b"null"):
            raise Stop("couldnt-run", "infra", "the container still had a network after install")


@contextlib.contextmanager
def container(trail: Trail, image: str, memory_gb: int) -> Iterator[Box]:
    name = f"prove-{secrets.token_hex(8)}"
    env = [part for k, v in CONTAINER_ENV.items() for part in ("--env", f"{k}={v}")]
    trail.setup(["docker", "pull", "--quiet", image])
    try:
        trail.setup(["docker", "run", "--detach", "--name", name, "--network", "bridge", "--user", "65534:65534",
                     "--cap-drop", "ALL", "--security-opt", "no-new-privileges", "--memory", f"{memory_gb}g",
                     "--memory-swap", f"{memory_gb}g", "--pids-limit", "512", "--ulimit", "core=0", "--log-driver", "none",
                     *env, "--entrypoint", "sleep", image, "7200"])
        box = Box(trail, name)
        trail.setup(box.argv(["mkdir", "-p", f"{W}/home"], cwd="/tmp"))
        yield box
    finally:
        with contextlib.suppress(Stop):
            run(["docker", "rm", "--force", "--volumes", name], 60)


def harness_job(job: dict) -> str:
    return json.dumps({k: job[k] for k in ("import_name", "code", "cases")})


def smoke_docker(trail: Trail, job: dict, spec: dict) -> None:
    limits, pypi = spec["limits"], job["template"] == "pypi"
    with container(trail, spec["images"][job["template"]], limits["memory_gb"]) as box:
        blame = ("fail", "install-failed")
        if pypi:
            trail.setup(box.argv(["python", "-m", "venv", f"{W}/venv"]))
            box.write("constraints.txt", "".join(f"{c}\n" for c in job["constraints"]))
            trail.install(box.argv([PY, *PIP, "--only-binary", ":all:", "--constraint", f"{W}/constraints.txt",
                                    f"{job['name']}=={job['version']}"]), limits["install"], blame)
        else:
            box.write("package.json", '{"name": "prove-job", "private": true, "type": "module"}')
            trail.install(box.argv(["npm", "install", f"{job['name']}@{job['version']}"]), limits["install"], blame)
        box.cut()
        script = "smoke.py" if pypi else "smoke.mjs"
        box.write(script, (HARNESS / script).read_text(encoding="utf-8"))
        box.write("job.json", harness_job(job))
        start, running = [PY, "-I"] if pypi else ["node"], Budget(limits["smoke"])
        for phase in ("load", "use"):
            with running:
                trail.harness(phase, box.argv([*start, f"{W}/{script}", phase, f"{W}/job.json"]), running.left)


def clone(trail: Trail, job: dict, repo: str, wrap: Callable[[list[str]], list[str]], **how) -> None:
    """The pinned commit only, by its hash, so a moved branch or tag can't change what runs. No submodules."""
    trail.setup(wrap(["git", "init", "--quiet", repo]), **how)
    trail.setup(wrap(["git", "-C", repo, "fetch", "--quiet", "--depth", "1", f"https://github.com/{job['pick']}.git",
                      job["sha"]]), **how)
    trail.setup(wrap(["git", "-C", repo, "checkout", "--quiet", "--detach", "FETCH_HEAD"]), **how)


def own_docker(trail: Trail, job: dict, spec: dict) -> None:
    limits, pytest, repo = spec["limits"], job["own"] == "pytest", f"{W}/repo"
    with container(trail, spec["images"]["pypi" if pytest else "npm"], limits["memory_gb"]) as box:
        clone(trail, job, repo, box.argv)
        blame = ("couldnt-run", "build-failed")
        if pytest:  # pip warns about extras a project doesn't have and carries on
            trail.setup(box.argv(["python", "-m", "venv", f"{W}/venv"]))
            trail.install(box.argv([PY, *PIP, f"{repo}[test,tests,testing]", "pytest"]), limits["install"], blame)
        else:
            trail.install(box.argv(["npm", "install"], cwd=repo), limits["install"], blame)
        box.cut()
        script = "smoke.py" if pytest else "smoke.mjs"
        box.write(script, (HARNESS / script).read_text(encoding="utf-8"))
        start = [PY, "-I"] if pytest else ["node"]
        trail.harness("own", box.argv([*start, f"{W}/{script}", "own", repo], cwd=repo), limits["own"])


# --- macOS: sandbox-exec ----------------------------------------------------------------------------

class Mac:
    """A temp folder, and the only way to run `swift`: under our own sandbox rules, offline except to fetch packages."""

    def __init__(self, trail: Trail, work: Path):
        self.trail, self.work, self.mark = trail, work, f"puzzle.{work.name}"
        for name in ("home", "tmp"):
            (work / name).mkdir()
        home = str(work / "home")
        self.how = {"cwd": work, "env": {
            "PATH": os.environ.get("PATH", "/usr/bin:/bin"), "HOME": home, "CFFIXED_USER_HOME": home, "TMPDIR": str(work / "tmp"),
            "LANG": "en_US.UTF-8", "CI": "true", "GIT_TERMINAL_PROMPT": "0", "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_CONFIG_GLOBAL": "/dev/null"}}
        self.cache = ["--cache-path", str(work / "cache")]

    def inside(self, online: bool, *command: str) -> list[str]:
        rules = "".join((HARNESS / name).read_text(encoding="utf-8") for name in ("offline.sb", "online.sb")[:1 + online])
        user_tmp = os.path.realpath(os.confstr(65537)) if sys.platform == "darwin" else "/nonexistent"  # _CS_DARWIN_USER_TEMP_DIR
        return ["sandbox-exec", "-D", f"WORK={self.work}", "-D", f"USERTMP={user_tmp}", "-D", f"MARK={self.mark}", "-p", rules,
                *command]

    def swift(self, command: str, *rest: str, online: bool = False) -> list[str]:
        """--disable-sandbox: SwiftPM's own one can't start inside ours, and it lets a Package.swift read every file."""
        return self.inside(online, "swift", command, "--disable-sandbox", *self.cache, *rest)

    def resolve(self, seconds: float, blame: tuple[str, str], **how) -> None:
        """Fetches the packages. Each Package.swift is outside code, and it runs here with a network."""
        self.trail.install(self.swift("package", "--disable-keychain", "--disable-netrc", "--disable-dependency-cache",
                                      "resolve", online=True),
                           seconds, blame, **self.how | how)


    def stop_leftovers(self) -> None:
        """Ends whatever the package left running, also outside its process group. macOS lets any process read the
        environment of another one of the same user, sandboxed or not, and the upload step has a token in its own."""
        if sys.platform != "darwin":
            return
        lib = ctypes.CDLL("/usr/lib/libSystem.B.dylib")
        lib.sandbox_check.argtypes = [ctypes.c_int, ctypes.c_char_p, ctypes.c_int]  # and then the name: it is variadic

        def may_look_up(pid: int, name: str) -> bool:  # 2: by service name, 0x40000000: don't log it
            return lib.sandbox_check(pid, b"mach-lookup", 0x40000002, ctypes.c_char_p(name.encode())) == 0

        for _ in range(100):
            pids = [int(p) for p in run(["ps", "-axo", "pid="], 60).tail.split()]
            left = [p for p in pids if may_look_up(p, self.mark) and not may_look_up(p, f"{self.mark}.other")]
            if not left:
                return
            if os.getpid() in left:  # this process isn't in the sandbox, so the check is broken: end nothing
                break
            for pid in left:
                with contextlib.suppress(ProcessLookupError):
                    os.kill(pid, signal.SIGKILL)
            time.sleep(0.05)
        raise Stop("couldnt-run", "infra", "something the package started could not be stopped")


@contextlib.contextmanager
def mac_folder(trail: Trail) -> Iterator[Mac]:
    work = Path(tempfile.mkdtemp(prefix="prove-")).resolve()  # the profile compares real paths
    mac = Mac(trail, work)
    try:
        yield mac
    finally:
        try:
            mac.stop_leftovers()
        finally:
            shutil.rmtree(work, ignore_errors=True)


def fill(template: str, **values: str) -> str:
    text = (HARNESS / template).read_text(encoding="utf-8")
    for name, value in values.items():
        text = text.replace("{{" + name + "}}", value)
    return text


def smoke_swift(trail: Trail, job: dict, spec: dict) -> None:
    with mac_folder(trail) as mac:
        files = {
            "Package.swift": fill("Package.swift.in", REPO=job["pick"], VERSION=job["version"], PRODUCT=job["product"],
                                  PACKAGE=job["pick"].split("/")[1]),
            "Sources/ProveLoad/main.swift": fill("load.swift.in", MODULE=job["import_name"]),
            "Sources/ProveSmoke/main.swift": fill("smoke.swift"),
            "Sources/ProveSmoke/Use.swift": job["code"],
            "job.json": harness_job(job),
        }
        for name, content in files.items():
            (mac.work / name).parent.mkdir(parents=True, exist_ok=True)
            (mac.work / name).write_text(content, encoding="utf-8")
        building, running = Budget(spec["limits"]["install"]), Budget(spec["limits"]["smoke"])
        with building:
            mac.resolve(building.left, ("fail", "install-failed"))
        # Load is a program that only imports the package, so a compile error there is the package's.
        # Once that works, a compile error in the second program is in our test code.
        for phase, target, blame in (("load", "ProveLoad", ("fail", "load-failed")),
                                     ("use", "ProveSmoke", ("couldnt-run", "test-wrong"))):
            trail.reached = phase
            with building:
                done = trail.run(mac.swift("build", "--product", target), building.left, **mac.how)
            if done.timed_out:
                raise Stop("couldnt-run", "timeout")
            if done.code:
                raise Stop(*(("couldnt-run", "infra") if done.code in INFRA
                             else ("couldnt-run", "test-wrong") if WRONG_NAME.search(done.tail) else blame))
            with running:
                trail.harness(phase, mac.swift("run", "--skip-build", target, str(mac.work / "job.json")), running.left,
                              **mac.how)


_RAN = re.compile(rb"Executed (\d+) tests?|Test run with (\d+) tests?")


def own_swift(trail: Trail, job: dict, spec: dict) -> None:
    limits = spec["limits"]
    with mac_folder(trail) as mac:
        repo = mac.work / "repo"
        repo.mkdir()
        clone(trail, job, str(repo), lambda argv: argv, **mac.how)
        how = mac.how | {"cwd": repo}
        blame = ("couldnt-run", "build-failed")
        building = Budget(limits["install"])
        with building:
            mac.resolve(building.left, blame, cwd=repo)
        with building:
            trail.install(mac.swift("build", "--build-tests"), building.left, blame, **how)
        trail.reached = "use"
        done = trail.run(mac.swift("test", "--skip-build"), limits["own"], **how)
        if done.timed_out:
            raise Stop("couldnt-run", "timeout")
        if done.code in INFRA:
            raise Stop("couldnt-run", "infra")
        if b"no tests found" in done.tail:
            raise Stop("couldnt-run", "no-tests")
        if done.code:
            raise Stop("fail", "tests-failed")
        counts = [int(a or b) for a, b in _RAN.findall(done.tail)]
        if not any(counts):  # exit 0 alone proves nothing: the test program may have quit early
            raise Stop("couldnt-run", "no-tests" if counts else "no-result")


# --- one job ----------------------------------------------------------------------------------------

def run_job(job: dict, spec: dict) -> dict:
    mac = job["runner"] == "macos"
    smoke = step("couldnt-run", job["cannot"], evidence="set by the plan, not tried") if job["cannot"] else record(
        lambda trail: (smoke_swift if mac else smoke_docker)(trail, job, spec))
    own = step("couldnt-run", "no-tests", evidence="the plan asked for none") if job["own"] == "none" else record(
        lambda trail: (own_swift if mac else own_docker)(trail, job, spec))
    ran = not job["cannot"] or job["own"] != "none"
    return result_for(job, spec, smoke, own, ("sandbox-exec" if mac else "docker") if ran else "none")


def job_hash(job: dict, spec: dict) -> str:
    """Of everything that decides how a job runs: all its fields, and the spec's images and limits. `key` is only what
    the planner says; a job edited afterwards still has the old one."""
    return hashlib.sha256(json.dumps([job, spec["images"], spec["limits"]], sort_keys=True).encode()).hexdigest()


def scripts_hash() -> str:
    """Of our own files that decide a verdict."""
    files = [HERE / "run_one.py", HERE / "schema.json", *sorted(p for p in HARNESS.iterdir() if p.is_file() and p.name[0] != ".")]
    return hashlib.sha256(b"".join(hashlib.sha256(x).digest() for p in files for x in (p.name.encode(), p.read_bytes()))).hexdigest()


def result_for(job: dict, spec: dict, smoke: dict, own: dict, isolation: str) -> dict:
    return {"schema_version": 1, "piece_id": job["piece_id"], "key": job["key"], "job_hash": job_hash(job, spec),
            "scripts_hash": scripts_hash(), "smoke": smoke, "own": own, "isolation": isolation}


def write_result(path: Path, result: dict) -> None:
    check(result, SCHEMA["$defs"]["result"], "result")
    fresh = path.with_name(f".{path.name}.{secrets.token_hex(8)}")
    fresh.write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")
    fresh.replace(path)  # replaces a planted symlink instead of writing through it


def read_json(path: Path) -> object:
    """What a result file holds, or Refused. Nothing in it can be trusted yet."""
    if path.is_symlink() or not path.is_file():  # a pipe would keep us waiting
        raise Refused("there is no file")
    try:
        if path.stat().st_size > MAX_RESULT_BYTES:
            raise Refused("it is too big")
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError, RecursionError):
        raise Refused("it can't be read") from None


def read_result(path: Path, job: dict, spec: dict) -> dict:
    """The result if it is intact and made for exactly this job by exactly these scripts, else Refused."""
    result = read_json(path)
    try:
        check(result, SCHEMA["$defs"]["result"], "result")
    except Refused:
        raise Refused("it isn't a valid result") from None
    if (result["key"], result["piece_id"]) != (job["key"], job["piece_id"]):
        raise Refused("it is about another job")
    if result["job_hash"] != job_hash(job, spec):
        raise Refused("the job was edited after it was planned")
    if result["scripts_hash"] != scripts_hash():
        raise Refused("it was made by other runner scripts than the ones here")
    return result


def seal(path: Path, job: dict, spec: dict) -> dict:
    try:
        return read_result(path, job, spec)
    except Refused:
        nothing = step("couldnt-run", "no-result", evidence="the runner left no usable result")
        result = result_for(job, spec, nothing, nothing, "none")
        write_result(path, result)
        return result


def only_on_a_hosted_runner() -> None:
    if (os.environ.get("GITHUB_ACTIONS"), os.environ.get("RUNNER_ENVIRONMENT")) != ("true", "github-hosted"):
        raise Refused("refusing to run third-party code: this isn't a GitHub-hosted runner")


def no_picks_on_a_mac(spec: dict) -> None:
    """A process that a Package.swift starts can outlive our cleanup there, and then reach other picks' results."""
    for i, job in enumerate(spec["jobs"]):
        if job["runner"] not in PICKS_ON:
            raise Refused(f"job {i}: Swift packages aren't run yet, see README.md")


def say(index: int, result: dict) -> None:
    parts = [" ".join(filter(None, (name, result[name]["outcome"], result[name]["reason"]))) for name in ("smoke", "own")]
    print(f"job {index}: {'; '.join(parts)}", flush=True)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Run one job of a prove spec on a throwaway runner.")
    ap.add_argument("--spec", type=Path, required=True)
    ap.add_argument("--index", type=int)
    ap.add_argument("--out", type=Path)
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--matrix", action="store_true", help="print the workflow matrix: job numbers and runner labels")
    mode.add_argument("--seal", action="store_true", help="replace a missing, oversized or wrong result with no-result")
    args = ap.parse_args(argv)
    try:
        spec = load_spec(args.spec)
        if not args.seal:
            no_picks_on_a_mac(spec)
        if args.matrix:
            rows = [{"index": i, "runner": LABELS[job["runner"]]} for i, job in enumerate(spec["jobs"])]
            print("matrix=" + json.dumps({"include": rows}, separators=(",", ":")))
            return 0
        if args.index is None or args.out is None or not 0 <= args.index < len(spec["jobs"]):
            raise Refused("--index must name a job in the spec, and --out a file")
        job = spec["jobs"][args.index]
        if args.seal:
            seal(args.out, job, spec)
            return 0
        only_on_a_hosted_runner()
        args.out.unlink(missing_ok=True)
        result = run_job(job, spec)
        write_result(args.out, result)
        say(args.index, result)
        return 0
    except Refused as e:
        print(f"run_one: {e}", file=sys.stderr)
        return 2
    except Exception as e:  # a traceback could quote tested output, and Actions reads the log
        print(f"run_one: internal error ({type(e).__name__})", file=sys.stderr)
        return 3


if __name__ == "__main__":
    sys.exit(main())
