# Team board

The one shared status file. Only the team lead edits it; other sessions report through their PR
description or a comment on their issue. Public, so nothing private here. Rules: [AGENTS.md](../../AGENTS.md).

Updated: Jan 2, 2027 · First fair score: 60 of 78 · one session at a time. How to resume: [PROGRESS.md](../../PROGRESS.md)

## Now

| What | Where | State |
|---|---|---|
| First fair score: 60 of 78 on the held-out exam | [#2](https://github.com/chaim-goldberg/puzzle/issues/2), [PR #27](https://github.com/chaim-goldberg/puzzle/pull/27) | sealed and run; ready to merge |
| Install lines name the package extra a piece needs, like `markitdown[pdf]` | [#16](https://github.com/chaim-goldberg/puzzle/issues/16) | built and reviewed once; five fixes in progress |
| Prove the pick works, in an isolated sandbox | [#4](https://github.com/chaim-goldberg/puzzle/issues/4) | in `main`, off by default; the escape tests wait for the maintainer's yes to their first run on GitHub |

## Next

| What | Where | Needs |
|---|---|---|
| Let the person choose whether `puzzle prove` runs, and on which repos | [#25](https://github.com/chaim-goldberg/puzzle/issues/25) | #16 first |
| Search misses good repos on new plans, and says build too often | [#26](https://github.com/chaim-goldberg/puzzle/issues/26) | new practice pieces first |
| Test Swift picks as a separate macOS user | [#20](https://github.com/chaim-goldberg/puzzle/issues/20) | the sandbox's first run |
| Find the part inside the repo | [#5](https://github.com/chaim-goldberg/puzzle/issues/5) | scout first |
| One plan to working code, against a from-scratch build | [#6](https://github.com/chaim-goldberg/puzzle/issues/6) | the maintainer picks the project |
| Dataset of real dependency choices, then models | [#9](https://github.com/chaim-goldberg/puzzle/issues/9) | data and model lab, its own session |

## Blocked

Nothing. The headless `claude` login works again.

## Needs maintainer

| What | Where |
|---|---|
| Merge the first fair score | [PR #27](https://github.com/chaim-goldberg/puzzle/pull/27) |
| Say yes to the sandbox's first run on GitHub | [#4](https://github.com/chaim-goldberg/puzzle/issues/4) |
| Pick the project for the first full build | [#6](https://github.com/chaim-goldberg/puzzle/issues/6) |

## Done

| What | Where |
|---|---|
| Round 2: weak spots, verify stage, `puzzle skills` | [PR #1](https://github.com/chaim-goldberg/puzzle/pull/1) |
| Team setup: rules, agents, this board | [PR #10](https://github.com/chaim-goldberg/puzzle/pull/10) |
| Runs say so when the LLM didn't answer (#12) | [PR #13](https://github.com/chaim-goldberg/puzzle/pull/13) |
| Install hints name the repo's own package (#11) | [PR #14](https://github.com/chaim-goldberg/puzzle/pull/14) |
| Puzzle as a tool other agents can call, an MCP server (#7) | [PR #15](https://github.com/chaim-goldberg/puzzle/pull/15) |
| Exam runner, `puzzle exam` (part of #2) | [PR #17](https://github.com/chaim-goldberg/puzzle/pull/17) |
| Choose across pieces: share a dependency when one repo does both jobs (#3). Off by default until the exam measures it | [PR #18](https://github.com/chaim-goldberg/puzzle/pull/18) |
| Watch over time: snapshots and a what-changed report (#8) | [PR #19](https://github.com/chaim-goldberg/puzzle/pull/19) |
| Test sandbox and `puzzle prove` (part of #4). Off by default | [PR #21](https://github.com/chaim-goldberg/puzzle/pull/21) |
| Codex's review of wave 1: seven comments | [PR #23](https://github.com/chaim-goldberg/puzzle/pull/23) |
| Landing page: a shorter README, About text and topics | [PR #24](https://github.com/chaim-goldberg/puzzle/pull/24) |
| Codex's review of PR #1: package checks, skill licenses, safe install steps | [PR #22](https://github.com/chaim-goldberg/puzzle/pull/22) |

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
- A repo with an unknown license can still be a `depend`, so a restricted one can too.
- Strangers' dependents still count toward a repo's adoption score.
- A Python piece that picks a Rust repo can get a `cargo add` command.
- File lists that GitHub cuts short aren't treated as failed reads.
- Skill drafts written by the model (`kit/SKILL.md`) are saved unfiltered.
- Skills in lists: a relative link like `./.claude/skills/x` loses its dot, so that skill is never found.
- Skills: a folder's own `UNLICENSE` or `LICENSE-MIT` isn't recognised as its license, so the repo's is used.
- After verify downgrades a pick, its license text still reads as if it were a dependency.
- Strangers' skill descriptions go into the fit prompt with only a length limit.
- TypeScript searches miss libraries GitHub lists as JavaScript, such as Fuse.js. Part of #26.
- A cached search answer can overwrite newer facts about a repo.
- Two runs that create a new evidence store at the same moment can hit "database is locked".
- Normal runs save a failed GitHub call as a fact for 72 hours.
- `puzzle db export observations` fails.
- Go packages are always "with care": their latest version and deprecation aren't checked.

## Who works where

| Session | Branches | Writes to |
|---|---|---|
| Team lead | `team/*`, `feat/*` | everything, and this board |
| Data and model lab | `lab/*` | `lab/`, its own docs and tests |
| Repo manager | fixes on our branches | labels, issues, PR comments |
