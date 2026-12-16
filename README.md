# Puzzle

Give Puzzle a plan. For each piece of it, Puzzle searches GitHub, judges which
candidates are trustworthy, reads just enough of them, and recommends one of
**depend · copy · adapt · reference · build**, with the license consequence and a
provenance ledger. Then it hands back an assembly plan.

First prototype, Dec 2026. Design and rationale: [docs/DESIGN.md](docs/DESIGN.md).
Build status and how to resume: [PROGRESS.md](PROGRESS.md).

## Quick start

```bash
uv sync
uv run puzzle check                                   # gh login, rate limits, headless Claude
uv run puzzle run examples/plans/music-mapper.md      # full pipeline, LLM decompose
uv run puzzle open                                    # board.html of the latest run
```

No LLM? Write the pieces yourself:

```bash
uv run puzzle run --pieces examples/pieces/music-mapper.yaml --no-llm
```

Each run writes a folder in `runs/` with one JSON file per stage plus
`REPORT.md`, `ASSEMBLY.md`, `board.html`, `puzzle-ledger.json` and
`THIRD_PARTY_NOTICES.md`. Any stage can be rerun from saved output:

```bash
uv run puzzle score --run runs/<id>      # also: search, read, decide, report
uv run puzzle explain 2c --run runs/<id> # why piece 2c got its decision
uv run puzzle eval-run --run runs/<id>   # compare decisions with docs/test-set.md
```

## Evaluation

```bash
uv run puzzle eval --label mine                     # search strategies vs the 30-piece test set
uv run puzzle eval --blind --label blind            # LLM writes the queries from the piece title only
uv run puzzle eval-compare evals/<a> evals/<b>
```

## The evidence store

```bash
uv run puzzle db summary
uv run puzzle db repo prisma/prisma      # old names resolve; every fact shows source + date
uv run puzzle db export repos --fmt csv
```

## Use it from another project

The `/puzzle` Claude Code skill lives in `.claude/skills/puzzle/SKILL.md`. Copy
that folder to `~/.claude/skills/puzzle/` to use it anywhere; it drives this CLI with
`uv run --project ~/puzzle puzzle ...`.

## Tests

```bash
uv run pytest -q                          # offline: recorded GitHub responses + LLM fixtures
PUZZLE_LIVE=1 uv run pytest -q -m live    # opt-in live checks
```

## Contributing and license

See [CONTRIBUTING.md](CONTRIBUTING.md). CI runs lint and the offline test suite on every push and pull request.

MIT, see [LICENSE](LICENSE). Puzzle's own source contains no third-party code; runs under `runs/`
quote repository metadata (names, descriptions, license IDs) as evidence.
