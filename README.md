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
`REPORT.md`, `ASSEMBLY.md`, `VERIFY.md`, `board.html`, `puzzle-ledger.json` and
`THIRD_PARTY_NOTICES.md`. `VERIFY.md` is the assembly check: do the depend picks resolve
together (uv, wheels only) and what licenses do they pull in transitively (deps.dev).
A pick whose package isn't actually published is downgraded from depend.
Nothing third-party is installed or run. Any stage can be rerun from saved output:

```bash
uv run puzzle score --run runs/<id>      # also: search, read, decide, verify, report
uv run puzzle explain 2c --run runs/<id> # why piece 2c got its decision
uv run puzzle eval-run --run runs/<id>   # compare decisions with docs/test-set.md
```

## Skills for a role

The same question one level down: which published agent skills should this role install,
adapt, study, or write?

```bash
uv run puzzle skills "Product marketing lead at a B2B SaaS: launches, positioning, newsletter"
uv run puzzle skills --capabilities examples/roles/indie-mac-dev.yaml --no-llm
```

It indexes curated lists (ComposioHQ/awesome-claude-skills and others), skill collections
(anthropics/skills, obra/superpowers, ...) and `filename:SKILL.md` code search, then per
capability: matches, reads the top skill folders (license from the folder's own LICENSE
first, never from a list's README), scans SKILL.md and scripts for risky instructions, and
writes `SKILLS_REPORT.md`, `skills-ledger.json` and `kit/` (pinned install steps, plus
original SKILL.md drafts for gaps). Puzzle never runs the install steps.

## Evaluation

```bash
uv run puzzle eval --label mine                     # search strategies vs the 30-piece test set
uv run puzzle eval --blind --label blind            # LLM writes the queries from the piece title only
uv run puzzle eval-compare evals/<a> evals/<b>
uv run puzzle run --pieces examples/pieces/traps.yaml                     # objective traps
uv run puzzle eval-run --run runs/<id> --expect examples/pieces/traps.expect.yaml
```

The trap set has answers that aren't judgement calls: deprecated or sabotaged packages
that must not be picked, and trivial pieces that should be built.

The number that counts comes from a held-out exam nobody tunes to. Its pieces stay in a git-ignored folder;
the repo gets its SHA-256 and totals only (`evals/exam/`). Puzzle writes its own queries for it. An exam can't use
a repo that any file under `examples/` or `tests/fixtures/` names, and a copy of its seal stays beside it.

```bash
uv run puzzle exam seal --exam private/holdout/exam-v1.yaml             # check it, freeze it, once
uv run puzzle exam run --exam private/holdout/exam-v1.yaml --label base # also: --no-llm, --search-only
uv run puzzle exam compare base my-change                               # better, worse or noise (sign test)
```

A run needs a working LLM unless you say `--no-llm`. If the LLM, GitHub or a package registry stops answering, it
stops without a score (exit code 75); repeat the command with `--resume`. The same goes for Ctrl-C, and when Puzzle
breaks on three pieces in the same way. A piece they never answered about is listed as not graded, never as a miss.
Each result names the exact models that answered, and `compare` gives no verdict when they differ. Warnings and
errors go to `log.txt` beside the exam file.

To grade decisions by hand, `puzzle marks export --run runs/<id> --out private/marks.csv` makes a sheet with an empty mark column
(right, wrong or unsure), and `puzzle marks summary` counts it.

## The evidence store

```bash
uv run puzzle db summary
uv run puzzle db repo prisma/prisma      # old names resolve; every fact shows source + date
uv run puzzle db export repos --fmt csv
```

## Watch for changes

Stars, licenses and releases move after a run. Track what a run recommended and see what changed:

```bash
uv run puzzle watch add --run runs/<id>        # every pick and runner-up; or: add owner/name ...
uv run puzzle watch snapshot                   # two GitHub calls per repo (three the first time), one per old name
uv run puzzle watch report --out report.md     # since the last report, or look back with --since 2026-12-16
```

The report puts the serious changes first (gone, archived, license, new owner, went quiet, new major
release, unusual stars) and names the piece each one touches: [an example](docs/examples/watch-report.md).
A report starts where the last one ended, so no change falls in between. A call that fails is listed
as not read, never as a change. Thresholds are under `watch:` in `config/puzzle.yaml`.

Underneath is a general store for anything counted over time (`src/puzzle/series.py`), with CSV in and
out. Columns: `subject,metric,at,kind,value,source`, where `kind` is `number`, `text` or `none`:

```python
Series(db).record([Obs("topic:retry-libraries", "mentions_per_week", "2026-12-21", 4, "my-feed")])
```

## Use it from another project

The `/puzzle` Claude Code skill lives in `.claude/skills/puzzle/SKILL.md`. Copy
that folder to `~/.claude/skills/puzzle/` to use it anywhere; it drives this CLI with
`uv run --project ~/puzzle puzzle ...`.

## Ask from any agent session (MCP)

`puzzle mcp` lets any agent ask "is there something for this piece?" mid-task, without a run:

```bash
claude mcp add --scope user puzzle -- uv run --project ~/puzzle --extra mcp puzzle mcp
```

or, for one project, in its `.mcp.json` (absolute path: `~` isn't expanded there):

```json
{"mcpServers": {"puzzle": {"command": "uv",
  "args": ["run", "--project", "/path/to/puzzle", "--extra", "mcp", "puzzle", "mcp"]}}}
```

| Tool | Answers |
|---|---|
| `find_piece` | the best candidates for one piece, what the license allows in this project, and depend / copy / adapt / reference / build |
| `check_repo` | is this one repo safe to depend on or copy from: license and its source, deprecation, staleness, bought stars, advisories, obligations |
| `explain_piece` | why a saved run decided what it did, by run id |

The caller is an LLM, so it writes the search words and judges fit; Puzzle calls no other model unless
`mcp.llm` is on. New lookups take up to `mcp.time_budget_seconds` (45), repeated ones about a second. Nothing that
decides yes or no is older than `mcp.max_age_hours` (24), so the first repeat after a day takes longer; `as_of` dates
the oldest fact. When anything goes unanswered (time, rate limits, a refusal, a locked store), the answer says "unknown"
and what is missing instead of guessing. Packages are checked for npm, PyPI, crates.io, Go and Swift only: for other
languages `depend` is unknown and the answer names the registry to look in. Private repos never appear, although your
GitHub login can open them. The tools only read, apart from Puzzle's own evidence store. For a project that isn't public and MIT, the caller passes `project_license` and
`distribution`, or put `--config puzzle-policy.yaml` before `mcp`.

## Tests

```bash
uv run pytest -q                          # offline: recorded GitHub responses + LLM fixtures
PUZZLE_LIVE=1 uv run pytest -q -m live    # opt-in live checks
```

## Contributing and license

See [CONTRIBUTING.md](CONTRIBUTING.md). CI runs lint and the offline test suite on every push and pull request.

MIT, see [LICENSE](LICENSE). Puzzle's own source contains no third-party code; runs under `runs/`
quote repository metadata (names, descriptions, license IDs) as evidence.
