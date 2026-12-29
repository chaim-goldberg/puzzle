# Team board

The one shared status file. Only the team lead edits it; other sessions report through their PR
description or a comment on their issue. Public, so nothing private here. Rules: [AGENTS.md](../../AGENTS.md).

Updated: Dec 28, 2026 · Wave 1 · **Paused**, nothing is running. How to resume: [PROGRESS.md](../../PROGRESS.md)

## Now

In merge order. Each branch sits on the one above it.

| What | Where | State |
|---|---|---|
| Runs say so when the LLM didn't answer | [#12](https://github.com/chaim-goldberg/puzzle/issues/12) | [PR #13](https://github.com/chaim-goldberg/puzzle/pull/13), reviewed three times, ready to merge after #10 |
| Install hints name the repo's own package | [#11](https://github.com/chaim-goldberg/puzzle/issues/11) | tested: strangers' names still reached reports another way, and a paid license was read as MIT-0; fixes nearly done |
| Puzzle as a tool other agents can call (MCP server) | [#7](https://github.com/chaim-goldberg/puzzle/issues/7) | tested: a refused search could end in "build it"; fixes not started. The headless Claude check needs a login |
| Held-out exam: 78 pieces, frozen, new baseline | [#2](https://github.com/chaim-goldberg/puzzle/issues/2) | answers checked by a second session, ready to seal; the runner could publish a score while GitHub was down, fixes half done |
| Choose across pieces: share a dependency when one repo does both jobs | [#3](https://github.com/chaim-goldberg/puzzle/issues/3) | built, off by default; needs review, and the exit test needs the LLM |
| Watch over time: snapshots and a what-changed report | [#8](https://github.com/chaim-goldberg/puzzle/issues/8) | tested: old facts could get today's date; fixed, needs a second review |
| Prove the pick works, in an isolated sandbox | [#4](https://github.com/chaim-goldberg/puzzle/issues/4) | built; the escape tests are ready for their first run on GitHub, the pipeline stage needs fixes |

## Next

| What | Where | Needs |
|---|---|---|
| Find the part inside the repo | [#5](https://github.com/chaim-goldberg/puzzle/issues/5) | scout first |
| One plan to working code, against a from-scratch build | [#6](https://github.com/chaim-goldberg/puzzle/issues/6) | #3, #4 |
| Dataset of real dependency choices, then models | [#9](https://github.com/chaim-goldberg/puzzle/issues/9) | data and model lab, its own session |

## Blocked

- Every step that uses the LLM judge: the headless `claude` login on the maintainer's machine has expired.
  That holds back the exam baseline (#2), the exit test of #3, the last check of #7 and a rerun of Puzzle on its
  own backlog.

## Needs maintainer

| What | Where |
|---|---|
| Sign in again: `claude auth login` | terminal |
| Merge round 2 first: everything below is stacked on it | [PR #1](https://github.com/chaim-goldberg/puzzle/pull/1) |
| Then the team setup | [PR #10](https://github.com/chaim-goldberg/puzzle/pull/10) |
| Then the LLM warnings | [PR #13](https://github.com/chaim-goldberg/puzzle/pull/13) |

## Done

| What | Where |
|---|---|
| Round 2: weak spots, verify stage, `puzzle skills` | [PR #1](https://github.com/chaim-goldberg/puzzle/pull/1) |

## Backlog (no issue yet)

- Skills mode: weigh popularity and authenticity; the risk scan is regex, not a reader.
- No-LLM picks are weak (8 of 15): license, popularity floor and search rank decide ties.
- Star history from GH Archive's hourly files: the events feed covers only the last 90 days.
- Record accept and overrule marks from real runs and use them as labels.
- `puzzle db export` and `summary` don't know the new `observations` and `watched` tables; nothing schedules snapshots.
- deps.dev adoption for `request/request` counts a republished copy of the package.
- A full run can keep a partial star sample for 72 hours when account lookups fail.
- Say why the scorer took a mode away: `allowed_modes_for` drops the reason.
- Lookups without an LLM miss some well-known libraries: a Rust progress-bar search leaves its best answer out of the top 5.
- `exam.py` is about 1,000 lines and could be split.
- CI doesn't lint `prover/`.

## Who works where

| Session | Branches | Writes to |
|---|---|---|
| Team lead | `team/*`, `feat/*` | everything, and this board |
| Data and model lab | `lab/*` | `lab/`, its own docs and tests |
| Repo manager | fixes on our branches | labels, issues, PR comments |
