# Team board

The one shared status file. Only the team lead edits it; other sessions report through their PR
description or a comment on their issue. Public, so nothing private here. Rules: [AGENTS.md](../../AGENTS.md).

Updated: Dec 31, 2026 · Wave 1 · running again, one session at a time. How to resume: [PROGRESS.md](../../PROGRESS.md)

## Now

In merge order. Each branch sits on the one above it.

| What | Where | State |
|---|---|---|
| Runs say so when the LLM didn't answer | [#12](https://github.com/chaim-goldberg/puzzle/issues/12) | [PR #13](https://github.com/chaim-goldberg/puzzle/pull/13), reviewed three times, ready to merge after #10 |
| Install hints name the repo's own package | [#11](https://github.com/chaim-goldberg/puzzle/issues/11) | [PR #14](https://github.com/chaim-goldberg/puzzle/pull/14), reviewed three times, ready to merge after #13 |
| Puzzle as a tool other agents can call (MCP server) | [#7](https://github.com/chaim-goldberg/puzzle/issues/7) | [PR #15](https://github.com/chaim-goldberg/puzzle/pull/15), four wrong answers found in review and fixed, ready to merge after #14 |
| Held-out exam: 78 pieces, frozen, new baseline | [#2](https://github.com/chaim-goldberg/puzzle/issues/2) | runner in [PR #17](https://github.com/chaim-goldberg/puzzle/pull/17), ready to merge after #15; the answers wait for the maintainer to start the sealing and baseline session |
| Choose across pieces: share a dependency when one repo does both jobs | [#3](https://github.com/chaim-goldberg/puzzle/issues/3) | [PR #18](https://github.com/chaim-goldberg/puzzle/pull/18), off by default, reviewed twice; both test plans went from 5 to 4 dependencies; ready to merge after #17 |
| Watch over time: snapshots and a what-changed report | [#8](https://github.com/chaim-goldberg/puzzle/issues/8) | [PR #19](https://github.com/chaim-goldberg/puzzle/pull/19), reviewed twice, ready to merge after #18 |
| Prove the pick works, in an isolated sandbox | [#4](https://github.com/chaim-goldberg/puzzle/issues/4) | [PR #21](https://github.com/chaim-goldberg/puzzle/pull/21), off by default, reviewed three times, ready to merge after #19; the escape tests wait for the maintainer's yes to their first run on GitHub |
| Codex's review of PR #1: package checks, skill licenses, safe install steps | [PR #1](https://github.com/chaim-goldberg/puzzle/pull/1) | [PR #22](https://github.com/chaim-goldberg/puzzle/pull/22), all four points fixed plus an unsafe install command, reviewed three times, ready to merge after #21 |

## Next

| What | Where | Needs |
|---|---|---|
| Install lines name the package extra a piece needs, like `markitdown[pdf]` | [#16](https://github.com/chaim-goldberg/puzzle/issues/16) | #4 |
| Test Swift picks as a separate macOS user | [#20](https://github.com/chaim-goldberg/puzzle/issues/20) | the sandbox's first run |
| Find the part inside the repo | [#5](https://github.com/chaim-goldberg/puzzle/issues/5) | scout first |
| One plan to working code, against a from-scratch build | [#6](https://github.com/chaim-goldberg/puzzle/issues/6) | #3, #4 |
| Dataset of real dependency choices, then models | [#9](https://github.com/chaim-goldberg/puzzle/issues/9) | data and model lab, its own session |

## Blocked

Nothing. The headless `claude` login works again.

## Needs maintainer

| What | Where |
|---|---|
| Merge round 2 first: everything below is stacked on it | [PR #1](https://github.com/chaim-goldberg/puzzle/pull/1) |
| Then the team setup | [PR #10](https://github.com/chaim-goldberg/puzzle/pull/10) |
| Then the LLM warnings | [PR #13](https://github.com/chaim-goldberg/puzzle/pull/13) |
| Then package names and licenses | [PR #14](https://github.com/chaim-goldberg/puzzle/pull/14) |
| Then the lookup server | [PR #15](https://github.com/chaim-goldberg/puzzle/pull/15) |
| Then the exam runner | [PR #17](https://github.com/chaim-goldberg/puzzle/pull/17) |
| Then shared dependencies | [PR #18](https://github.com/chaim-goldberg/puzzle/pull/18) |
| Then snapshots | [PR #19](https://github.com/chaim-goldberg/puzzle/pull/19) |
| Then the test sandbox | [PR #21](https://github.com/chaim-goldberg/puzzle/pull/21) |
| Then the fixes from the Codex review. Until it's in, don't paste install steps from `puzzle skills` | [PR #22](https://github.com/chaim-goldberg/puzzle/pull/22) |
| Say yes to the sandbox's first run on GitHub | [#4](https://github.com/chaim-goldberg/puzzle/issues/4) |
| Start the session that seals the exam and runs the baseline | [#2](https://github.com/chaim-goldberg/puzzle/issues/2) |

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
- A repo with an unknown license can still be a `depend`, so a restricted one can too.
- Strangers' dependents still count toward a repo's adoption score.
- A Python piece that picks a Rust repo can get a `cargo add` command.
- File lists that GitHub cuts short aren't treated as failed reads.
- Skill drafts written by the model (`kit/SKILL.md`) are saved unfiltered.
- Skills in lists: a relative link like `./.claude/skills/x` loses its dot, so that skill is never found.
- Skills: a folder's own `UNLICENSE` or `LICENSE-MIT` isn't recognised as its license, so the repo's is used.
- After verify downgrades a pick, its license text still reads as if it were a dependency.
- Strangers' skill descriptions go into the fit prompt with only a length limit.
- TypeScript searches miss libraries GitHub lists as JavaScript, such as Fuse.js. Measure on the exam's baseline first.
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
