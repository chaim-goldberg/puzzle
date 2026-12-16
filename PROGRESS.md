# Puzzle build progress

Read this first if you are resuming. Design and every decision: `docs/DESIGN.md`.
Original brief: `docs/claude-code-build-prompt.md` (its Rules section is binding).

## Status (Dec 15, 2026): first prototype complete

| Phase | State |
|---|---|
| (a) skeleton: models, config, SQLite evidence store, HTTP/LLM cache, network layer, GitHub client, LLM backends, CLI, pipeline | done |
| (b) search: 13 strategies, RRF fusion, fork→parent, per-query nomination; eval harness reproducing search-run-1 | done |
| (c) filter/score (gates, fit-gated explainable parts, deps.dev, fake-star check) + read (API-first, sparse clone, tree-sitter repo map, license verdicts, OSV) | done |
| (d) decompose (LLM or YAML) + decide (rules, then LLM within rules) | done |
| (e) ledger, notices, REPORT.md, ASSEMBLY.md, board.html | done |
| (f) `/puzzle` skill | done (`.claude/skills/puzzle/SKILL.md`) |
| extras: adaptive search escalation, pipeline eval (`eval-run`), `puzzle check`, offline end-to-end test | done |
| end-to-end Music Mapper runs in `runs/` | done (3 runs, see below) |

`uv run pytest -q` → all offline tests pass (count in the last commit message / run it).

## Results to compare against

Search eval (`evals/20261215-221531-tuned/SUMMARY.md`, 30 test pieces, top-5):
D+E reproduces search-run-1 exactly (21 union); default set `puzzle` → 25 fused / 28 union.

Pipeline eval on Music Mapper (15 pieces, `runs/*/TESTSET_CHECK.md`):

| Run | known-good picked | acceptable | miss |
|---|---|---|---|
| `20261215-224507-music-mapper` (plan → LLM decompose → all stages) | 10 | 2 | 3 |
| `20261215-224831-music-mapper-handwritten-pieces` (YAML pieces, LLM fit + decide) | 10 | 2 | 3 |
| `20261215-225021-music-mapper-no-llm` (YAML pieces, rules only) | 8 | 1 | 6 |

Where each run picked worse than the known-good answer, and why: `runs/20261215-224507-music-mapper/NOTES.md`.

Earlier iterations are in `runs/_archive/`; `runs/_sample/` is the report stage's hand-made fixture run.

## How to resume

```bash
cd ~/puzzle
uv sync
uv run pytest -q
uv run puzzle check
git log --oneline
```

Rerun any stage on a run: `uv run puzzle <search|score|read|decide|report> --run runs/<id>`.
Score always restarts from `search.first.json` (the pre-escalation search), so it is idempotent.

## Next (from DESIGN.md "If this grew up")

1. Set-cover decide across pieces (one repo can cover several pieces).
2. Assembly + verification loop in a container sandbox (LEGO's adapt-and-test).
3. Module-level search inside big repos (code search + embeddings over repo maps).
4. Star history from GH Archive (GitHub hides stargazer lists from this account).
5. More test pieces whose right answer is "build", and more of Chaim's own picks.
