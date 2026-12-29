# Contributing

```bash
uv sync                      # project-local .venv
uv run ruff check src tests conftest.py   # lint
uv run pytest -q             # offline tests, replay recorded HTTP + LLM answers
PUZZLE_LIVE=1 uv run pytest -m live   # opt-in: hits the real GitHub API via your gh login
```

The full rules, for people and agents, are in [AGENTS.md](AGENTS.md). In short:

- Free tools only: GitHub through your existing `gh` login, deps.dev and OSV need no key.
- Never run cloned code on your machine. `sandbox/` holds clones for reading only.
- Puzzle recommends reuse; it does not copy third-party code into its own source.
- Respect rate limits. Limits live in `config/puzzle.yaml` and are enforced across processes.

Workflow: branch from `main` (or from the branch your work builds on while that is unmerged), keep commits small and topical, open a pull request,
let CI (lint + offline tests) go green. New network behaviour needs a recorded
fixture (`PUZZLE_RECORD=1 uv run pytest tests/test_x.py`) so CI stays offline.
Design changes get a numbered entry in `docs/DESIGN.md` under "Decisions I made".
