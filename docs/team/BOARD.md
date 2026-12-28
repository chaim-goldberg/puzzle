# Team board

The one shared status file. Only the team lead edits it; other sessions report through their PR
description or a comment on their issue. Public, so nothing private here. Rules: [AGENTS.md](../../AGENTS.md).

Updated: Dec 28, 2026 · Wave 1

## Now

| What | Where | Who |
|---|---|---|
| Held-out exam: 60+ new pieces, frozen, new baseline | [#2](https://github.com/chaim-goldberg/puzzle/issues/2) | lead |

## Next

In the order I expect to take them. The exam comes first because the rest is judged on it.

| What | Where | Needs |
|---|---|---|
| Choose across pieces: decide the whole plan at once | [#3](https://github.com/chaim-goldberg/puzzle/issues/3) | #2 for the final score |
| Prove the pick works: run its tests in isolation | [#4](https://github.com/chaim-goldberg/puzzle/issues/4) | – |
| Watch over time: snapshots and a what-changed report | [#8](https://github.com/chaim-goldberg/puzzle/issues/8) | – |
| Puzzle as a tool other agents can call (MCP server) | [#7](https://github.com/chaim-goldberg/puzzle/issues/7) | – |
| Find the part inside the repo | [#5](https://github.com/chaim-goldberg/puzzle/issues/5) | scout first |
| One plan to working code, against a from-scratch build | [#6](https://github.com/chaim-goldberg/puzzle/issues/6) | #3, #4 |
| Dataset of real dependency choices, then models | [#9](https://github.com/chaim-goldberg/puzzle/issues/9) | data and model lab, its own session |

## Blocked

Nothing.

## Needs maintainer

| What | Where |
|---|---|
| Merge round 2 first: everything below is stacked on it | [PR #1](https://github.com/chaim-goldberg/puzzle/pull/1) |

## Done

| What | Where |
|---|---|
| Round 2: weak spots, verify stage, `puzzle skills` | [PR #1](https://github.com/chaim-goldberg/puzzle/pull/1) |

## Backlog (no issue yet)

- Skills mode: weigh popularity and authenticity; the risk scan is regex, not a reader.
- No-LLM picks are weak (8 of 15): license, popularity floor and search rank decide ties.
- Star history from GH Archive's hourly files: the events feed covers only the last 90 days.
- Record accept and overrule marks from real runs and use them as labels.

## Who works where

| Session | Branches | Writes to |
|---|---|---|
| Team lead | `team/*`, `feat/*` | everything, and this board |
| Data and model lab | `lab/*` | `lab/`, its own docs and tests |
| Repo manager | fixes on our branches | labels, issues, PR comments |
