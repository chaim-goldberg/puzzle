#!/usr/bin/env python3
"""PreToolUse guard for agents that may have read outside repos: no pushes, no GitHub writes.

Reads the hook payload on stdin; exit 2 blocks the command and tells the agent why. It stops
mistakes and simple prompt injection. It is not a sandbox: a script could still get around it.
"""
import json
import re
import sys

READ_ONLY_GH = {"pr": {"view", "list", "diff", "checks", "status"}, "issue": {"view", "list", "status"},
                "run": {"view", "list", "watch", "download"}, "workflow": {"view", "list"},
                "repo": {"view", "list"}, "release": {"view", "list"}, "label": {"list"},
                "search": None, "auth": {"status"}, "status": None}


def blocked(command: str) -> str | None:
    for part in re.split(r"[;&|\n()`]+|\$\(", command):
        words = part.split()
        while words and (re.fullmatch(r"\w+=\S*", words[0]) or words[0] in {"env", "command", "sudo", "time", "xargs"}):
            words = words[1:]
        if not words:
            continue
        tool = words[0].rsplit("/", 1)[-1]
        rest = [w for w in words[1:] if not w.startswith("-")]
        if tool == "git" and "push" in rest[:3]:
            return "git push"
        if tool == "gh" and rest:
            if rest[0] == "api":
                writes = re.search(r"\s(-X|--method)[ =]?(?!GET\b)\w+", part, re.I)
                fields = re.search(r"\s(-f|-F|--field|--raw-field|--input)\b", part)
                get = re.search(r"\s(-X|--method)[ =]?GET\b", part, re.I)
                if writes or (fields and not get):
                    return "gh api write"
            elif rest[0] not in READ_ONLY_GH or (READ_ONLY_GH[rest[0]] is not None
                                                 and (rest[1:2] or [""])[0] not in READ_ONLY_GH[rest[0]]):
                return "gh " + " ".join(rest[:2])
    if re.search(r"(curl|wget|httpie|http)\b.*api\.github\.com", command) and \
            re.search(r"-X\s*(POST|PUT|PATCH|DELETE)|--data|\s-d\s|--json", command, re.I):
        return "GitHub API write"
    return None


if __name__ == "__main__":
    try:
        cmd = json.load(sys.stdin).get("tool_input", {}).get("command", "")
    except (ValueError, AttributeError):
        sys.exit(0)
    why = blocked(cmd)
    if why:
        print(f"Blocked: {why}. This agent has no GitHub write access (AGENTS.md). Commit locally and "
              "report; the lead pushes.", file=sys.stderr)
        sys.exit(2)
