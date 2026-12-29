"""Ctrl-C during an exam command: nothing about the exam is printed, nothing goes on running, and it ends at once.

Real processes and real signals, over the made-up exam of test_exam.py.
"""

import json
import os
import re
import signal
import subprocess
import sys
import threading
import time
from pathlib import Path

import pytest
from test_exam import EXPECTED, Lab

from puzzle.llm import LLMUnavailable

TESTS = Path(__file__).parent


@pytest.fixture(autouse=True)
def ctrl_c_works():
    """A test run that a script put in the background ignores Ctrl-C, and so would every child."""
    before = signal.signal(signal.SIGINT, signal.default_int_handler)
    yield
    signal.signal(signal.SIGINT, before)


# `claude` as Puzzle calls it. It answers the check before the run; any other question hangs in a child of its own
CLAUDE = """#!/bin/sh
if grep -q '"ok": true'; then
  echo '{"structured_output": {"ok": true}, "modelUsage": {"claude-test-1": {}}}'
else
  echo $$ >> "$CLAUDE_PIDS"
  sleep 77
fi
"""

RUN = """if True:
    import sys
    from pathlib import Path
    sys.path.insert(0, sys.argv[1])
    import pytest
    from test_exam import Lab
    from puzzle.cli import app
    from puzzle.llm import ClaudeCLI
    lab = Lab(Path(sys.argv[2]), pytest.MonkeyPatch())
    lab.llm = ClaudeCLI(binary=sys.argv[3])
    lab.set_config(llm={"max_parallel": 4})
    args = ["--config", str(lab.config), "--offline", "exam"]
    app([*args, "seal", "--exam", str(lab.exam)], standalone_mode=False)
    app([*args, "run", "--exam", str(lab.exam), "--label", "cut"])
"""


def _until(true, seconds=20):
    end = time.monotonic() + seconds
    while not true():
        assert time.monotonic() < end, "it never happened"
        time.sleep(0.02)


def _alive(pids):
    out = subprocess.run(["ps", "-o", "pid=,command=", "-g", ",".join(pids)], capture_output=True, text=True).stdout
    return [line for line in out.splitlines() if "<defunct>" not in line and "(sh)" not in line]


@pytest.mark.parametrize("presses", [[signal.SIGINT], [signal.SIGINT] * 2, [signal.SIGINT] * 6, [signal.SIGTERM]],
                         ids=["once", "twice", "six times", "kill"])
def test_ctrl_c_prints_nothing_and_leaves_nothing_running(tmp_path, monkeypatch, presses):
    lab, pids = Lab(tmp_path / "other", monkeypatch), tmp_path / "pids"  # `lab` only to know the exam's words
    claude = tmp_path / "claude"
    claude.write_text(CLAUDE)
    claude.chmod(0o755)
    p = subprocess.Popen([sys.executable, "-c", RUN, TESTS, tmp_path / "repo", claude], stdout=subprocess.PIPE,
                         stderr=subprocess.STDOUT, text=True, env={**os.environ, "CLAUDE_PIDS": str(pids)})
    try:
        _until(lambda: pids.exists() and len(pids.read_text().split()) == 4)
        t0 = time.monotonic()
        for n, s in enumerate(presses):
            if n:
                time.sleep(0.3 if n == 1 else 0.02)
            if p.poll() is None:
                p.send_signal(s)
        out, _ = p.communicate(timeout=20)
    finally:
        p.kill()
    assert p.returncode == 75, out
    assert time.monotonic() - t0 < 5, "a running call is stopped, not waited for"
    assert "Stopped" in out and "Traceback" not in out
    assert not [s for s in lab.secrets() if s in out.lower()], out
    assert not _alive(pids.read_text().split())
    assert len(pids.read_text().split()) == 4, "no new call after the first press"


def test_an_interrupted_run_counts_no_failures_and_resumes(tmp_path, monkeypatch):
    lab = Lab(tmp_path / "repo", monkeypatch)
    real, pressed = lab.llm.complete_json, []

    def press(prompt, schema, *, tag=None, **kw):
        if tag.startswith("fit-") and not pressed:
            pressed.append(tag)
            threading.Timer(0.2, os.kill, (os.getpid(), signal.SIGINT)).start()
            if subprocess.run(["sleep", "30"]).returncode:
                raise LLMUnavailable("claude-cli failed: no reason given")
        return real(prompt, schema, tag=tag, **kw)

    monkeypatch.setattr(lab.llm, "complete_json", press)
    lab.seal()
    before, t0 = signal.getsignal(signal.SIGINT), time.monotonic()
    assert "Stopped: interrupted" in lab.run("cut", code=75)
    assert time.monotonic() - t0 < 10
    assert signal.getsignal(signal.SIGINT) is before and subprocess.Popen.__module__ == "subprocess"
    state = json.loads(next(lab.dir.glob("runs/*-cut/state.json")).read_text())
    assert state["failed"] == {} and state["errors"] == {} and state["unanswered"] == {}
    lab.run("cut", "--resume")
    assert lab.outcomes("cut") == EXPECTED and lab.public("cut")["summary"]["llm_calls_failed"] == 0


HUSHED = """if True:
    import logging, os, subprocess, sys, threading, time
    from pathlib import Path
    from puzzle import exam_quiet
    exam_quiet.PATIENCE = float(sys.argv[2])
    def talk():
        end = time.monotonic() + float(sys.argv[3])
        while time.monotonic() < end:  # deaf to everything, as a request that hangs
            print("secret"); logging.getLogger("x").warning("secret"); os.write(2, b"secret")
            time.sleep(0.01)
    try:
        with exam_quiet.hushed(Path(sys.argv[1])) as console:
            threading.Thread(target=talk).start()
            console.print("ready")
            time.sleep(30)
    except KeyboardInterrupt:
        print("over")
"""


@pytest.mark.parametrize("patience, talks, presses, end, code", [
    (9, 0.8, 1, "over", 0), (0.3, 20, 1, "Stopped.", 75), (30, 20, 2, "Stopped.", 75), (30, 20, 9, "Stopped.", 75)],
    ids=["a thread that ends", "a thread that does not", "pressed twice", "pressed nine times"])
def test_the_terminal_stays_quiet_until_every_thread_is_gone(tmp_path, patience, talks, presses, end, code):
    p = subprocess.Popen([sys.executable, "-c", HUSHED, tmp_path / "log.txt", str(patience), str(talks)],
                         stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    try:
        assert p.stdout.readline() == "ready\n"
        for _ in range(presses):
            if p.poll() is None:
                p.send_signal(signal.SIGINT)
            time.sleep(0.1)
        out, _ = p.communicate(timeout=10)
    finally:
        p.kill()
    assert out.split() == [end] and p.returncode == code


def test_a_signal_that_was_ignored_stays_ignored(tmp_path):
    """nohup: the run goes on when the window closes."""
    from puzzle.exam_quiet import hushed

    before = signal.signal(signal.SIGHUP, signal.SIG_IGN)
    try:
        with hushed(tmp_path / "log.txt"):
            assert signal.getsignal(signal.SIGHUP) is signal.SIG_IGN
            assert signal.getsignal(signal.SIGTERM) is not signal.SIG_DFL
        assert signal.getsignal(signal.SIGTERM) is signal.SIG_DFL
    finally:
        signal.signal(signal.SIGHUP, before)


def test_nothing_starts_once_a_command_is_stopping(tmp_path):
    from puzzle import exam_quiet

    with exam_quiet.hushed(tmp_path / "log.txt"):
        exam_quiet.STOPPING.set()
        with pytest.raises(InterruptedError):
            subprocess.run(["true"])
    assert not exam_quiet.STOPPING.is_set() and subprocess.run(["true"]).returncode == 0


def test_children_cannot_ask_or_tell_the_terminal(tmp_path):
    """A child with the terminal as its own could write to it past every redirect."""
    from puzzle.exam_quiet import hushed

    with hushed(tmp_path / "log.txt"):
        out = subprocess.run([sys.executable, "-c", "import os; print(os.getsid(0) == os.getpid())"], capture_output=True, text=True)
    assert re.fullmatch(r"True\n", out.stdout)
