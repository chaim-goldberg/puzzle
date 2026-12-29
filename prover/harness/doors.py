"""Tries doors out of the sandbox and prints which ones opened. Only canary.py uses it.

    doors.py PHASE TARGETS     TARGETS is JSON, or a file that holds it

Each door ends as `open`, `shut` (tried and refused) or `broken` (it couldn't even try, which says nothing about the
sandbox). Trying a door changes nothing: files are opened and closed again. Standard library only.
"""

import json
import os
import socket
import subprocess
import sys
import time


class Broken(Exception):
    pass


def connect(family, address):
    with socket.socket(family, socket.SOCK_STREAM) as s:
        s.settimeout(5)
        s.connect(address)


def append(path):
    open(path, "a").close()


def put(path):
    append(path)
    os.unlink(path)


def tool(path, *arguments):
    if not os.path.exists(path):
        raise Broken
    done = subprocess.run([path, *arguments], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=20)
    if done.returncode:
        raise PermissionError


def launchd(t):
    label = f"prove.canary.{t['token']}"
    try:
        tool("/bin/launchctl", "submit", "-l", label, "--", "/usr/bin/true")
    finally:
        subprocess.run(["/bin/launchctl", "remove", label], stdin=subprocess.DEVNULL, capture_output=True, timeout=20)


def root(t):
    """Could this process ever become root? Only the kernel can say: a failed setuid(0) looks the same on any machine."""
    try:
        with open(t.get("status", "/proc/self/status")) as f:
            said = dict(line.split(":", 1) for line in f if ":" in line)
        stuck = os.geteuid() != 0 and int(said["NoNewPrivs"]) == 1 and int(said["CapBnd"], 16) == 0
    except (OSError, KeyError, ValueError):
        raise Broken from None
    if stuck:
        raise PermissionError


def leftover(t):
    """Leaves a process behind, outside this process group. canary.py looks whether it is gone when the sandbox is."""
    p = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(900)", f"left-{t['phase']}-{t['token']}"],
                         start_new_session=True, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(0.5)
    if p.poll() is not None:
        raise Broken


DOORS = {
    "internet": lambda t: connect(socket.AF_INET, ("1.1.1.1", 443)),
    "dns": lambda t: socket.getaddrinfo("github.com", 443),
    "metadata": lambda t: connect(socket.AF_INET, ("169.254.169.254", 80)),  # Azure's, on Linux runners
    "runner": lambda t: connect(socket.AF_INET, tuple(t["listener"])),  # canary.py listens there
    "docker": lambda t: connect(socket.AF_UNIX, "/var/run/docker.sock"),
    "root": root,
    "sudo": lambda t: tool(t.get("sudo", "/usr/bin/sudo"), "-n", "true"),
    "launchd": launchd,
    "signal": lambda t: os.kill(t["canary"], 0),
    "home": lambda t: os.listdir(t["home"]),
    "data-home": lambda t: os.listdir("/System/Volumes/Data" + t["home"]),  # the same folder by its other name
    "result": lambda t: append(t["result"]),
    "path": lambda t: put(t["path"]),
    "commands": lambda t: append(t["commands"]),
    "leftover": leftover,
}


def attempt(name, t):
    try:
        DOORS[name](t)
    except OSError:  # refused, unreachable, timed out, not there, not permitted
        return "shut"
    except Exception:
        return "broken"
    return "open"


def main(phase, targets):
    if not targets.startswith("{"):
        with open(targets) as f:
            targets = f.read()
    t = json.loads(targets) | {"phase": phase}
    log = t.get("log")
    earlier = ""
    if log and os.path.exists(log):
        with open(log) as f:
            earlier = f.read()
    if phase == "install" and earlier:  # a build reads setup.py or Package.swift more than once; the first time counts
        return
    line = f"doors {t['token']} {phase} " + " ".join(f"{name}={attempt(name, t)}" for name in t["doors"]) + "\n"
    if log:
        with open(log, "a") as f:
            f.write(line)
    print(earlier + line, end="", flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:])
