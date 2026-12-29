#!/usr/bin/env python3
"""PreToolUse guard for agents that may have read outside repos: no pushes, no GitHub writes.

Reads the hook payload on stdin; exit 2 blocks the command and tells the agent why. It stops
mistakes and simple prompt injection. It is not a sandbox: a script could still get around it.
"""
import json
import re
import shlex
import sys

READ_ONLY_GH = {"pr": {"view", "list", "diff", "checks", "status"}, "issue": {"view", "list", "status"},
                "run": {"view", "list", "watch", "download"}, "workflow": {"view", "list"},
                "repo": {"view", "list"}, "release": {"view", "list"}, "label": {"list"},
                "auth": {"status"}, "search": None, "status": None, "version": None, "help": None}
KEYWORDS = {"do", "then", "else", "elif", "if", "while", "until", "!", "{", "time", "exec", "command", "builtin"}
WRAPPERS = {"env", "sudo", "timeout", "gtimeout", "xargs", "nohup", "nice", "caffeinate", "script", "stdbuf"}
SHELLS = {"bash", "sh", "zsh", "dash", "eval"}
GIT_VALUE_FLAGS = {"-C", "-c", "--git-dir", "--work-tree", "--namespace", "--exec-path"}
OPERATORS = set("();<>|&\n")


def _segments(command: str) -> list[list[str]]:
    """Simple commands as token lists; quotes are honoured, so quoted text stays one token."""
    lex = shlex.shlex(command.replace("\\\n", " "), posix=True, punctuation_chars="();<>|&\n")
    lex.whitespace, lex.commenters, lex.whitespace_split = " \t\r", "", True
    try:
        tokens = list(lex)
    except ValueError:  # unbalanced quotes: fall back to a plain split
        tokens = re.sub(r"([();|&\n])", r" \1 ", command).split(" ")
    out: list[list[str]] = [[]]
    for t in tokens:
        if t and set(t) <= OPERATORS:
            out.append([])
        elif t:
            out[-1].append(t)
    return [s for s in out if s]


def _program(words: list[str]) -> list[str]:
    """Drop assignments, shell keywords and wrappers (with their arguments) in front of git, gh or curl."""
    wrapped = False
    for i, w in enumerate(words):
        name = w.rsplit("/", 1)[-1]
        if name in {"git", "gh", "curl", "wget"} | SHELLS:
            return [name, *words[i + 1:]]
        if name in WRAPPERS:
            wrapped = True
        elif not (wrapped or name in KEYWORDS or re.fullmatch(r"\w+=.*", w, re.S)):
            return []
    return []


def _method(args: list[str], default: str) -> str:
    for i, a in enumerate(args):
        m = re.fullmatch(r"(?:-X|--method=|--request=)(\w+)", a)
        if m:
            return m[1].upper()
        if a in {"-X", "--method", "--request"} and i + 1 < len(args):
            return args[i + 1].upper()
    return default


def _has(args: list[str], pattern: str) -> bool:
    return any(re.match(pattern, a) for a in args)


def blocked(command: str) -> str | None:
    for inner in re.findall(r"\$\(([^()]*)\)|`([^`]*)`", command):  # also inside double quotes
        why = blocked(inner[0] or inner[1]) if (inner[0] or inner[1]) != command else None
        if why:
            return why
    for words in _segments(command):
        prog = _program(words)
        if not prog:
            continue
        tool, args = prog[0], prog[1:]
        if tool in SHELLS:
            for a in args:
                why = blocked(a) if " " in a else None
                if why:
                    return why
            why = blocked(" ".join(args)) if tool == "eval" and args else None
            if why:
                return why
        elif tool == "git":
            i = 0
            while i < len(args) and args[i].startswith("-"):
                i += 2 if args[i] in GIT_VALUE_FLAGS else 1
            if args[i:i + 1] == ["push"]:
                return "git push"
        elif tool == "gh":
            rest = [a for a in args if not a.startswith("-")]
            if not rest:
                continue
            if rest[0] == "api":
                fields = _has(args, r"-[fF]|--field|--raw-field|--input")
                if _method(args, "POST" if fields else "GET") != "GET":
                    return "gh api write"
            elif rest[0] not in READ_ONLY_GH:
                return f"gh {rest[0]}"
            elif READ_ONLY_GH[rest[0]] is not None and (rest[1:2] or [""])[0] not in READ_ONLY_GH[rest[0]]:
                return " ".join(["gh", *rest[:2]])
        elif any("api.github.com" in a for a in args):
            data = _has(args, r"-d|--data|--json|-F|--form|-T|--upload-file|--post|--body")
            if _method(args, "POST" if data else "GET") not in {"GET", "HEAD"}:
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
