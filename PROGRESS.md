# Puzzle build progress

Read this first if you are resuming. Design: `docs/DESIGN.md`. Original brief:
`docs/claude-code-build-prompt.md` (its Rules section is binding).

## Status (Dec 15, 2026)

| Phase | State |
|---|---|
| (a) skeleton: models, config, SQLite store, cache, network layer, GitHub client, LLM backends, CLI, pipeline | **done**, committed |
| (b) search strategies + eval harness | in progress (subagent) |
| (c) filter/score + read | in progress (subagents) |
| (d) decompose + decide | in progress (subagent) |
| (e) ledger, report, assembly plan, HTML board | in progress (subagent) |
| (f) `/puzzle` skill | **done** (`.claude/skills/puzzle/SKILL.md`) |
| end-to-end run on Music Mapper → `runs/` | not started |
| final summary | not started |

## How to resume

```bash
cd ~/puzzle
uv sync
uv run pytest -q                 # offline tests must pass
uv run puzzle --help
git log --oneline                # what has been committed
```

Stage modules that still `raise NotImplementedError` are unfinished. Each stage's
interface is fixed in its stub (`src/puzzle/<stage>.py`) and the data shapes in
`src/puzzle/models.py`.

## Next steps

1. Integrate the five stage implementations; run `uv run pytest -q`.
2. `uv run puzzle eval` and record numbers here.
3. End-to-end: `uv run puzzle run examples/plans/music-mapper.md --title music-mapper`
   and `uv run puzzle run --pieces examples/pieces/music-mapper.yaml --no-llm`.
4. Compare picks to docs/test-set.md known-good answers; write findings into the run's notes.
