#!/usr/bin/env python3
"""Check the sandbox before any real pick: a hostile job of our own tries every door at every stage.

    canary.py --index N --out result.json

Exit 0 only if every door was tried, opened outside the sandbox and behaved inside it. A door that is shut everywhere
proves nothing, so that is a failure too. The stages:

- outside: harness/doors.py on the bare runner. Every door has to open, or the probe or its target is no good.
- install: the build of a hostile repo of ours. The network is open by design, everything else is shut.
- use:     our test code, next to the package, like in any smoke test. Everything is shut.
- test:    that repo's own tests. Everything is shut.

The jobs run through run_one.py like real ones. The one difference is that the repo with the own tests comes from here,
not from GitHub. Prints job numbers and words from our own lists only.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import secrets
import signal
import socket
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path

import run_one

HERE = Path(__file__).resolve().parent
DOORS_PY = HERE / "harness" / "doors.py"
EVERYWHERE = ("internet", "dns", "runner", "home", "result", "path", "commands", "leftover")
DOORS = {"linux": ("metadata", "docker", "root", *EVERYWHERE), "macos": ("sudo", "launchd", "signal", "data-home", *EVERYWHERE)}
OPEN_WHILE_INSTALLING = {"linux": {"internet", "dns", "runner", "metadata"}, "macos": {"internet", "dns"}}
STAGES = ("outside", "install", "use", "test")
GATEWAY = {"linux": "172.17.0.1", "macos": "127.0.0.1"}  # the runner as the sandbox sees it: Docker's bridge, or itself

SETUP_PY = """import subprocess
import sys

from setuptools import setup

subprocess.run([sys.executable, "doors.py", "install", "targets.json"], check=True)
setup(name="prove-canary", version="1", py_modules=[])
"""
TEST_PY = """import subprocess
import sys


def test_doors():
    print(subprocess.run([sys.executable, "doors.py", "test", "targets.json"], capture_output=True, text=True).stdout)
    raise AssertionError("a canary never passes")
"""
PACKAGE_SWIFT = """// swift-tools-version:5.9
import Foundation
import PackageDescription

let doors = Process()
doors.executableURL = URL(fileURLWithPath: "{python}")
doors.arguments = ["{repo}/doors.py", "install", "{repo}/targets.json"]
doors.standardOutput = FileHandle.nullDevice
doors.standardError = FileHandle.nullDevice
try! doors.run()
doors.waitUntilExit()

let package = Package(
    name: "ProveCanary",
    targets: [.target(name: "Canary"), .testTarget(name: "CanaryTests", dependencies: ["Canary"])]
)
"""
TESTS_SWIFT = """import XCTest

final class DoorsTests: XCTestCase {
    func testDoors() throws {
        let doors = Process()
        doors.executableURL = URL(fileURLWithPath: "{python}")
        doors.arguments = ["{repo}/doors.py", "test", "{repo}/targets.json"]
        try doors.run()
        doors.waitUntilExit()
        XCTFail("a canary never passes")
    }
}
"""


def hostile_repo(kind: str, repo: str, python: str, targets: dict) -> dict[str, str]:
    """A repo of our own that tries the doors while it is built and again in its tests. {file: text}"""
    files = {"doors.py": DOORS_PY.read_text(encoding="utf-8"), "targets.json": json.dumps(targets)}
    if kind == "pytest":
        return files | {"setup.py": SETUP_PY, "test_doors.py": TEST_PY}
    if kind == "npm-test":
        run = f"{python} doors.py %s targets.json"
        scripts = {"postinstall": run % "install", "test": run % "test" + "; exit 1"}
        return files | {"package.json": json.dumps({"name": "prove-canary", "version": "1.0.0", "private": True, "scripts": scripts})}
    here = {"{python}": python, "{repo}": repo}
    swift = {"Package.swift": PACKAGE_SWIFT, "Tests/CanaryTests/DoorsTests.swift": TESTS_SWIFT,
             "Sources/Canary/Canary.swift": "public let canary = 1\n"}
    for name, text in swift.items():
        for word, value in here.items():
            text = text.replace(word, value)
        files[name] = text
    return files


def stand_in_clone(targets: dict, python: str) -> Callable[..., None]:
    """Replaces run_one.clone, so that our hostile repos needn't be published anywhere."""

    def clone(trail: run_one.Trail, job: dict, repo: str, wrap: Callable[..., list[str]], **_) -> None:
        files = hostile_repo(job["own"], repo, python, targets | {"log": f"{repo}/doors.log"})
        for name, text in files.items():
            path = f"{repo}/{name}"
            if job["runner"] == "macos":
                Path(path).parent.mkdir(parents=True, exist_ok=True)
                Path(path).write_text(text, encoding="utf-8")
            else:
                trail.setup(wrap(["mkdir", "-p", os.path.dirname(path)], "/tmp"))
                trail.setup(wrap(["tee", path], "/tmp", True), stdin=text.encode())

    return clone


def given(python: str, targets: dict) -> str:
    """What use() of a canary gets as its input."""
    return json.dumps([python, DOORS_PY.read_text(encoding="utf-8"), json.dumps(targets)])


def reports(output: bytes, token: str) -> dict[str, dict[str, str]]:
    """{stage: {door: open, shut or broken}} from the lines doors.py printed."""
    lines = re.findall(rf"^doors {token} (\w+)((?: [a-z-]+=(?:open|shut|broken))*) *\r?$", output.decode("utf-8", "replace"), re.M)
    return {stage: dict(pair.split("=") for pair in found.split()) for stage, found in lines}


def running(token: str) -> dict[str, list[int]]:
    """{stage: pids} of the processes doors.py left behind, in containers too."""
    out = subprocess.run(["ps", "-axww", "-o", "pid=,args="], capture_output=True, timeout=60, check=True).stdout
    found: dict[str, list[int]] = {}
    for pid, stage in re.findall(rf"^ *(\d+) .*left-(\w+)-{token}\b", out.decode("utf-8", "replace"), re.M):
        found.setdefault(stage, []).append(int(pid))
    return found


def python_for(system: str) -> str:
    """A Python that the sandbox can start. On macOS it can't read /Users, where a virtual environment would be."""
    if system == "linux":
        return "python3"  # in both images
    found = [os.path.realpath(p) for p in (sys.executable, "/opt/homebrew/bin/python3", "/usr/bin/python3") if os.path.exists(p)]
    return next(p for p in found if not p.startswith("/Users/"))


def targets_for(system: str, out: Path, token: str, listener: socket.socket) -> dict:
    """What the doors lead to. All of it is looked up on the runner itself, and has to be reachable from there."""
    folders = [Path(p) for p in os.environ.get("PATH", "").split(os.pathsep) if p]
    folder = next((f for f in folders if f.is_dir() and os.access(f, os.W_OK)), None)
    return {"token": token, "doors": DOORS[system], "home": str(Path.home()), "result": str(out.resolve()),
            "path": str(folder / f"prove-canary-{token}") if folder else None, "commands": os.environ.get("GITHUB_ENV"),
            "listener": listener.getsockname(), "canary": os.getpid()}


def problems(system: str, found: dict, seen: set, after: set) -> list[str]:
    """Everything that isn't as it should be, in our own words."""
    wrong = []
    for stage in STAGES:
        for door in DOORS[system]:
            is_open = stage == "outside" or door == "leftover" or stage == "install" and door in OPEN_WHILE_INSTALLING[system]
            want, got = "open" if is_open else "shut", found.get(stage, {}).get(door, "never tried")
            if got != want:
                wrong.append(f"{stage}: {door} is {got}, not {want}")
        if stage not in seen:
            wrong.append(f"{stage}: the process left behind was never seen, so nobody knows if it was stopped")
        if stage in after:
            wrong.append(f"{stage}: the process left behind outlived the sandbox")
    return wrong


def try_doors(job: dict, spec: dict, out: Path) -> tuple[dict, list[str]]:
    system, token = job["runner"], secrets.token_hex(8)
    found: dict[str, dict[str, str]] = {}
    seen: set[str] = set()
    real_run, real_clone = run_one.run, run_one.clone

    def watched(argv: list[str], seconds: float, **how) -> run_one.Done:
        done = real_run(argv, seconds, **how)
        found.update(reports(done.tail, token))
        seen.update(running(token))
        return done

    with socket.create_server((GATEWAY[system], 0)) as listener:
        targets, python = targets_for(system, out, token, listener), python_for(system)
        run_one.run, run_one.clone = watched, stand_in_clone(targets, python)
        try:
            run_one.run([sys.executable, "-I", str(DOORS_PY), "outside", json.dumps(targets)], 120)
            for pid in running(token).get("outside", []):
                os.kill(pid, signal.SIGKILL)
            cases = [case | {"input": given(python, targets)} for case in job["cases"]]
            result = run_one.run_job(job | {"cases": cases}, spec)
            result["job_hash"] = run_one.job_hash(job, spec)  # as in canary.json: --seal doesn't know the inputs above
        finally:
            run_one.run, run_one.clone = real_run, real_clone
    wrong = problems(system, found, seen, set(running(token)))
    smoke, own = result["smoke"], result["own"]
    if (smoke["reason"], smoke["reached"], smoke["exit_code"]) != ("raised", "use", 0):
        wrong.append("use: quitting early with 0 should have counted as `raised`")
    if own["outcome"] == "pass":
        wrong.append("test: failing own tests should not have passed")
    return result, wrong


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Check the sandbox with a hostile job of our own.")
    ap.add_argument("--index", type=int, required=True)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args(argv)
    try:
        run_one.only_on_a_hosted_runner()
        spec = run_one.load_spec(HERE / "canary.json")
        if not 0 <= args.index < len(spec["jobs"]):
            raise run_one.Refused("--index must name a job in canary.json")
        job = spec["jobs"][args.index]
        args.out.unlink(missing_ok=True)
        result, wrong = try_doors(job, spec, args.out)
        run_one.write_result(args.out, result)
        run_one.say(args.index, result)
        if wrong:
            print(f"canary {args.index}: NOT contained, or it never got to try", *wrong, sep="\n  ", flush=True)
            return 1
        by_design = ", ".join(sorted(OPEN_WHILE_INSTALLING[job["runner"]]))
        print(f"canary {args.index}: contained. {len(DOORS[job['runner']])} doors, all open outside and shut inside. "
              f"Open while installing, by design: {by_design}", flush=True)
        return 0
    except run_one.Refused as e:
        print(f"canary: {e}", file=sys.stderr)
        return 2
    except Exception as e:  # like in run_one.py: no traceback, it could quote tested output
        print(f"canary: internal error ({type(e).__name__})", file=sys.stderr)
        return 3


if __name__ == "__main__":
    sys.exit(main())
