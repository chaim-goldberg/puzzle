"""Keeps an exam command quiet until it is really over.

Puzzle's stages log what failed, by name. So a whole exam command runs hushed: the terminal shows only what the
command itself prints. That has to outlast Ctrl-C: threads go on after it, and what they say must not reach a
terminal that was already handed back.
"""

from __future__ import annotations

import contextlib
import logging
import os
import signal
import subprocess
import sys
import threading
import time
from pathlib import Path

from rich.console import Console

TEMPFAIL = 75  # exit code of a command that stopped and can be repeated (sysexits EX_TEMPFAIL)
PATIENCE = 10.0  # seconds a stopped command waits for its threads before it takes them down with it
STOPPING = threading.Event()  # set by the first Ctrl-C: nothing new may start


@contextlib.contextmanager
def hushed(log: Path | None):
    """Yield the only console that still reaches the terminal. Everything else that would (logging, print,
    warnings, child processes) goes to `log`, or nowhere without one.

    Around the whole command, and down to the file descriptors, so it also holds for a call added later.
    """
    root, out, err, before = logging.getLogger(), sys.stdout, sys.stderr, set(threading.enumerate())
    out.flush()
    err.flush()
    handlers, saved = root.handlers, [os.dup(1), os.dup(2)]
    try:
        terminal = out.fileno() == 1
    except (OSError, ValueError):  # not a real file: a test's
        terminal = False
    with (open(log or os.devnull, "a", encoding="utf-8", errors="replace", buffering=1) as f,
          open(os.dup(1), "w", encoding=out.encoding, errors="replace") if terminal else contextlib.nullcontext(out) as shown,
          _stoppable(saved[0])):
        handler = logging.StreamHandler(f)
        handler.setFormatter(logging.Formatter("%(asctime)s %(name)s: %(message)s"))
        try:
            root.handlers, sys.stdout, sys.stderr = [handler], f, f
            for fd in (1, 2):
                os.dup2(f.fileno(), fd)
            yield Console(file=shown)
        finally:
            shown.flush()
            _wait_for_threads(before, saved[0])
            for fd, old in enumerate(saved, 1):
                os.dup2(old, fd)
                os.close(old)
            root.handlers, sys.stdout, sys.stderr = handlers, out, err


def _wait_for_threads(before: set[threading.Thread], terminal: int) -> None:
    """The pools wait for theirs, but not when Ctrl-C cuts that wait short."""
    end = time.monotonic() + PATIENCE
    for t in set(threading.enumerate()) - before:
        while t.is_alive() and not t.daemon:
            t.join(0.1)
            if STOPPING.is_set() and time.monotonic() > end:
                _end_now(terminal)


def _end_now(terminal: int) -> None:
    """Without handing the terminal back. What is on disk is whole: state.json is replaced, never rewritten."""
    os.write(terminal, b"Stopped.\n")
    os._exit(TEMPFAIL)


@contextlib.contextmanager
def _stoppable(terminal: int):
    """The first Ctrl-C (or kill, or closed window) kills every child process and raises KeyboardInterrupt; from
    then on nothing new starts. The second one ends the program on the spot."""
    children: set[subprocess.Popen] = set()
    real = subprocess.Popen

    class Popen(real):  # type: ignore[misc, valid-type]
        """In a session of its own: killed with its own children, and with no terminal to ask or tell anything."""

        def __init__(self, *a, **kw):
            if STOPPING.is_set():
                raise InterruptedError("the command is stopping")
            super().__init__(*a, **{**kw, "start_new_session": True})
            for p in [p for p in list(children) if p.returncode is not None]:
                children.discard(p)
            children.add(self)
            if STOPPING.is_set():
                kill(self)

    def kill(p: subprocess.Popen) -> None:
        if p.returncode is None:
            with contextlib.suppress(OSError):  # it just ended
                os.killpg(p.pid, signal.SIGKILL)

    def stop(*_) -> None:
        again = STOPPING.is_set()
        STOPPING.set()
        for p in list(children):
            kill(p)
        if again:
            _end_now(terminal)
        raise KeyboardInterrupt

    STOPPING.clear()
    old = {}
    if threading.current_thread() is threading.main_thread():
        # one that is ignored stays ignored: nohup, or a job a script put in the background
        old = {s: signal.getsignal(s) for s in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP)
               if signal.getsignal(s) not in (signal.SIG_IGN, None)}
    subprocess.Popen = Popen  # type: ignore[misc]
    try:
        for s in old:
            signal.signal(s, stop)
        yield
    finally:
        subprocess.Popen = real  # type: ignore[misc]
        for s, handler in old.items():
            signal.signal(s, handler)
        STOPPING.clear()
