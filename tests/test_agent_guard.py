"""The hook that keeps agents from writing to GitHub (.claude/hooks/no_github_writes.py)."""

import importlib.util
import json
import subprocess
import sys

import pytest

from puzzle.config import PROJECT_ROOT

HOOK = PROJECT_ROOT / ".claude" / "hooks" / "no_github_writes.py"
_spec = importlib.util.spec_from_file_location("no_github_writes", HOOK)
guard = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(guard)


@pytest.mark.parametrize("cmd", [
    "git push", "git push origin feat/x", "git -C /tmp/x push", "uv run pytest && git push",
    "gh pr create --title x", "gh issue comment 3 -b hi", "gh auth token", "GH_TOKEN=x gh release create v1",
    "gh api repos/o/r/issues -f title=x", "gh api -X DELETE repos/o/r", "gh api --method PATCH repos/o/r",
    "echo $(gh pr merge 1)", "curl -X POST https://api.github.com/repos/o/r/issues",
    "gh api repos/o/r/issues/3/comments \\\n  -f body=hi", "for b in a b; do git push origin $b; done",
    "if true; then git push; fi", "timeout 60 git push", 'bash -c "git push"', "ls | xargs -n1 gh issue close",
    'gh api -X "DELETE" repos/o/r', "gh api -XPOST repos/o/r", "/usr/bin/git push", 'echo "done: $(git push)"',
    # started by another program: uv, which this repo uses for everything, and any launcher nobody listed here
    "git send-pack origin main", "uv run git push origin HEAD", "uv run gh pr create --title x", "uv run --with x -- git push", "UV_OFFLINE=1 uv run gh api repos/o/r -f a=b",
    "uv run bash -c 'git push'", "uv tool run gh pr merge 1", "uvx gh issue close 3", "npx -y gh pr create", "poetry run git push", "setsid git push",
    "find . -maxdepth 0 -exec git push ;", "find . -name git -exec git push ;", "watch -n 60 git push", "some-new-launcher --flag git push",
    "uv run curl -X POST https://api.github.com/repos/o/r/issues", "env -i uv run /opt/homebrew/bin/gh pr create",
    "cd x\ngit push", "git -c user.name=x push", "curl https://api.github.com/repos/o/r/issues -d '{}'",
])
def test_writes_are_blocked(cmd):
    assert guard.blocked(cmd)


@pytest.mark.parametrize("cmd", [
    "git status", "git commit -m 'explain git push rules'", "git log --oneline", "gh pr view 1", "gh pr diff 1",
    "gh issue list", "gh api repos/o/r", "gh api -X GET search/repositories -f q=x", "uv run puzzle eval",
    "curl https://api.github.com/repos/o/r", "", "grep -rn push src",
    "git stash push -m wip", "git log --grep push", 'git commit -m "Block push commands"',
    "curl -s https://api.github.com/repos/o/r/readme | jq -r .content | base64 -d | head",
    "uv run git status", "uv run gh pr view 1", "uv run pytest -q tests/test_x.py -k git", "uv sync --extra mcp", "uv run python x.py push",
    "printf git push", "rg git push", "cat git push", "for t in git push; do echo $t; done", "which git gh", "find . -name git", "uv run ruff check src",
    'git commit -m "line one\ngit push is blocked"', "git branch push", "echo gh pr create", "ls -la",
])
def test_reads_and_local_work_are_allowed(cmd):
    assert guard.blocked(cmd) is None


def test_hook_protocol_exit_codes():
    def run(cmd):
        return subprocess.run([sys.executable, str(HOOK)], input=json.dumps({"tool_input": {"command": cmd}}),
                              text=True, capture_output=True)
    r = run("git push")
    assert r.returncode == 2 and "Blocked" in r.stderr
    assert run("git status").returncode == 0
    assert subprocess.run([sys.executable, str(HOOK)], input="not json", text=True).returncode == 0
