"""Runs inside the container and reports through the exit code. The codes are listed in run_one.py.

smoke.py load job.json   import the package
smoke.py use  job.json   run use() on the two cases and compare
smoke.py own  repo/      run the repo's own pytest suite
"""

import importlib
import json
import os
import re
import subprocess
import sys
import sysconfig
import tempfile
import traceback
import xml.etree.ElementTree as ET

STDLIB = tuple({sysconfig.get_path("stdlib"), sysconfig.get_path("platstdlib")})
NO_DISPLAY = re.compile(r"no display name|connect to (?:display|X server)|open display", re.I)


def finish(code, line):
    """os._exit, so nothing the package registered for shutdown can change the verdict."""
    print("prove: " + " ".join(line.split()), flush=True)
    sys.stderr.flush()
    os._exit(code)


def told(error):
    return f"{type(error).__name__}: {error}"[:400]


def surroundings(error):
    """The code for a failure caused by where we run the package, not by the package."""
    if "cannot open shared object file" in str(error):
        return 48
    return 47 if NO_DISPLAY.search(str(error)) else None


def raised_by_us(error):
    """True if the innermost frame outside the standard library is in our test code."""
    names = [f.filename for f in traceback.extract_tb(error.__traceback__)]
    names = [n for n in names if not n.startswith("<") and ("site-packages" in n or not n.startswith(STDLIB))]
    return not names or names[-1] in ("use.py", __file__)


def matches(got, case):
    if case["tolerance"] is None:
        return got == case["expected"].strip()
    try:
        return abs(float(got) - float(case["expected"])) <= case["tolerance"]  # False for nan
    except ValueError:
        return False


def load(job):
    planned = job["import_name"]
    try:
        importlib.import_module(planned)
    except BaseException as e:  # SystemExit too: quitting on import is a failure to load
        # The planned module itself isn't there: the plan got the name wrong. A missing dependency has another name.
        absent = isinstance(e, ModuleNotFoundError) and e.name and f"{planned}.".startswith(f"{e.name}.")
        finish(surroundings(e) or (45 if absent else 52), told(e))
    finish(42, "loaded")


def use(job):
    space = {"__name__": "use"}
    try:
        exec(compile(job["code"], "use.py", "exec"), space)
        run = space["use"]
    except BaseException as e:
        finish(45, told(e))
    for number, case in enumerate(job["cases"], 1):
        try:
            got = str(run(case["input"])).strip()
        except BaseException as e:
            finish(surroundings(e) or (45 if raised_by_us(e) else 44), f"case {number}: {told(e)}")
        if not matches(got, case):
            finish(43, f"case {number}: expected '{case['expected'][:100]}', got '{got[:100]}'")
    finish(42, "both cases match")


def own():
    report = os.path.join(tempfile.mkdtemp(), "report.xml")
    # -P: test the installed package, not the source folder. addopts: skip the project's coverage and lint plugins.
    code = subprocess.run([sys.executable, "-P", "-m", "pytest", "-q", "-p", "no:cacheprovider", "-o", "addopts=",
                           f"--junitxml={report}"]).returncode
    if code == 5:
        finish(49, "pytest found no tests")
    try:
        suites = ET.parse(report).getroot().iter("testsuite")
        total = {k: 0 for k in ("tests", "failures", "errors", "skipped")}
        for suite in suites:
            for k in total:
                total[k] += int(suite.get(k, 0))
    except (OSError, ET.ParseError, ValueError):
        finish(50, f"pytest stopped with exit code {code} and no report")
    ran = total["tests"] - total["skipped"]
    said = f"{ran - total['failures'] - total['errors']} passed, {total['failures']} failed, {total['errors']} errors, {total['skipped']} skipped"
    if code not in (0, 1):
        finish(50, f"pytest could not collect the tests: {said}")
    if not ran:
        finish(49, said)
    finish(51 if code or total["failures"] or total["errors"] else 42, said)


if __name__ == "__main__":
    phase, path = sys.argv[1:]
    if phase == "own":
        own()
    with open(path, encoding="utf-8") as f:
        {"load": load, "use": use}[phase](json.load(f))
