# Puzzle build progress

Read this first if you are resuming. Design and every decision: `docs/DESIGN.md`.
Original brief: `docs/history/build-prompt.md` (its Rules section is binding, except that
branches and PRs are now allowed: see `AGENTS.md`).

Live status, one line per task: `docs/team/BOARD.md`. Rules for every session: `AGENTS.md`.

## Paused on Dec 28, 2026, in the middle of wave 1

Nothing is running. Merge order so far: PR #1, PR #10, PR #13. The rest is on local branches in the maintainer's
checkout, each on top of the one before:

| Piece | Local branch | State |
|---|---|---|
| Real package names (#11) | `fix/names-2` | fixes in; the saved runs are half corrected (last commit is marked WIP, one test fails) |
| Lookup server (#7) | `feat/mcp` | needs fixes, on top of `fix/names-2` |
| Held-out exam runner (#2) | `test/exam` | fixes half done (last commit is marked WIP, 18 tests fail); the answers are checked and ready to seal |
| Shared dependencies (#3) | `feat/merge` | built, off by default; needs review and a working LLM for its exit test |
| Snapshots (#8) | `test/watch` | fixes done, 816 tests pass; needs a second review |
| Test sandbox and `puzzle prove` (#4) | `feat/prove` | escape tests ready to run; `prove.py` needs fixes |

Known wrong until #11 lands: saved reports read Remotion's paid company license as MIT-0.

## Status (Dec 16, 2026): round 2 complete, in PR #1

Repo: https://github.com/chaim-goldberg/puzzle (public since Dec 16). `main` has the first
prototype plus repo basics; branch `improve/weak-spots-and-skills` (PR #1) has round 2. CI runs
lint and the offline tests on every push and pull request.

| Round 2 | State |
|---|---|
| Fake-star check from the public events feed (stargazer lists are hidden) | done |
| Lexical fit: phrases, length discount, synonyms; pool weighting built but off (measured worse) | done |
| LLM fit: all eligible candidates, name order, 3 averaged passes | done |
| Escalation searches every language; other-language repos lose copy | done |
| Trap set with objective answers + `eval-run --expect` | done, 7/7 with and without LLM |
| npm deprecated / PyPI inactive → never a dependency | done |
| Verify stage: uv wheels-only resolve, deps.dev transitive licenses, unpublished-package downgrade | done |
| `puzzle skills`: role → published agent skills → install/adapt/reference/build + kit | done |

`uv run pytest -q` → 284 passed, 5 skipped (live tests opt-in with `PUZZLE_LIVE=1`).

## Results to compare against

Search eval (`evals/20261215-221531-tuned/SUMMARY.md`, 30 test pieces, top-5):
D+E reproduces search-run-1 exactly (21 union); default set `puzzle` → 25 fused / 28 union.
Rerun live on Dec 28 (`evals/20261228-185547-takestock-live`), same code: 24 fused / 28 union. One piece
(3b) went from rank 5 to 6 because GitHub now ranks sigma.js higher. So ±1 between two dates is drift
in GitHub's results, not a change in Puzzle: compare candidates on the same day or the same cache.

Pipeline eval on Music Mapper (`runs/*/TESTSET_CHECK.md`):

| Run | known-good picked | acceptable | note |
|---|---|---|---|
| `20261216-004548-music-mapper` (plan → LLM decompose, 17 pieces) | 13 | 0 | round 2 |
| `20261216-004548-music-mapper-handwritten` (15 YAML pieces, LLM) | 8 | 0 | scored with pool weighting on; 9 + 1 with it off (now the default) |
| `20261216-004548-music-mapper-no-llm` (15 YAML pieces, rules only) | 8 | 1 | round 2 |
| round 1, hand-written pieces + LLM (Dec 15) | 10 | 2 | for comparison; run in git history |

Run-to-run LLM variation on near-ties moves these by a pick or two; 15 pieces can't separate that
from real change. Trap runs: `runs/20261216-002136-traps` (LLM) and `runs/20261216-002730-traps`.
Skills runs: `runs/*-skills-*`. Round-1 miss analysis: `docs/history/round-1-notes.md`.

Round-1 runs and earlier iterations were removed from the tree on Dec 16 (still in git history at
`7498beb`); `runs/_sample/` is the report stage's hand-made fixture run.

## How to resume

```bash
cd ~/puzzle
uv sync
uv run pytest -q
uv run puzzle check
git log --oneline
```

Rerun any stage on a run: `uv run puzzle <search|score|read|decide|verify|report> --run runs/<id>`
(rerunning decide deletes the run's verify output; run `verify` after it).
Score always restarts from `search.first.json` (the pre-escalation search), so it is idempotent.

## Next

1. Set-cover decide across pieces (one repo can cover several pieces; verify already notes it).
2. Assembly loop in a container sandbox: run picks' own tests (verify covers metadata only).
3. Skills mode: weigh popularity/authenticity; the risk scan is regex, not a reader.
4. No-LLM picks are still weak (8/15): license, popularity floor and search rank decide ties.
5. Star history from GH Archive hourly files (the events feed covers 90 days).
6. More test pieces with objective answers, and more of Chaim's own picks.
