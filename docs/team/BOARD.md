# Team board

The one shared status file. Only the team lead edits it; other sessions report through their PR
description or a comment on their issue. Public, so nothing private here. Rules: [AGENTS.md](../../AGENTS.md).

Updated: Dec 28, 2026 · Wave 1

## Now

| What | Where | State |
|---|---|---|
| Runs say so when the LLM didn't answer | [#12](https://github.com/chaim-goldberg/puzzle/issues/12) | built, second review round |
| Install hints name the repo's own package | [#11](https://github.com/chaim-goldberg/puzzle/issues/11) | being built |
| Held-out exam: 79 pieces, frozen, new baseline | [#2](https://github.com/chaim-goldberg/puzzle/issues/2) | written and harness built; answers need an independent check, then it's sealed and run |
| Watch over time: snapshots and a what-changed report | [#8](https://github.com/chaim-goldberg/puzzle/issues/8) | built, waiting for test and review |
| Puzzle as a tool other agents can call (MCP server) | [#7](https://github.com/chaim-goldberg/puzzle/issues/7) | built, waiting for test and review; the headless Claude check needs a login |
| Prove the pick works: isolated test runner | [#4](https://github.com/chaim-goldberg/puzzle/issues/4) | runner being built; the pipeline stage comes after #11 |

## Next

In the order I expect to take them.

| What | Where | Needs |
|---|---|---|
| Choose across pieces: decide the whole plan at once | [#3](https://github.com/chaim-goldberg/puzzle/issues/3) | #11; the answer key was committed before any merge run |
| Find the part inside the repo | [#5](https://github.com/chaim-goldberg/puzzle/issues/5) | scout first |
| One plan to working code, against a from-scratch build | [#6](https://github.com/chaim-goldberg/puzzle/issues/6) | #3, #4 |
| Dataset of real dependency choices, then models | [#9](https://github.com/chaim-goldberg/puzzle/issues/9) | data and model lab, its own session |

## Blocked

- Every step that uses the LLM judge: the headless `claude` login on the maintainer's machine has expired.
  That holds back the exam baseline (#2), the last check of #7 and a rerun of Puzzle on its own backlog.

## Needs maintainer

| What | Where |
|---|---|
| Sign in again: `claude auth login` | terminal |
| Merge round 2 first: everything below is stacked on it | [PR #1](https://github.com/chaim-goldberg/puzzle/pull/1) |
| Then the team setup | [PR #10](https://github.com/chaim-goldberg/puzzle/pull/10) |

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

## Who works where

| Session | Branches | Writes to |
|---|---|---|
| Team lead | `team/*`, `feat/*` | everything, and this board |
| Data and model lab | `lab/*` | `lab/`, its own docs and tests |
| Repo manager | fixes on our branches | labels, issues, PR comments |
