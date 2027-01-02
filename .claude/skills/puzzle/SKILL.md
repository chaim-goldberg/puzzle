---
name: puzzle
description: Find what to reuse before building. Use when starting a new project or feature from a plan, or when asked "is there a library/repo for X", "what can we reuse", "depend, copy or build"; also when asked which agent skills to set up for a role ("skills for a product marketer", "kit me out for this job"). Breaks a plan (or a role) into pieces, searches GitHub per piece, scores and reads candidates, and recommends depend / copy / adapt / reference / build for each (install / adapt / reference / build for skills), with a license ledger and an assembly plan.
---

# Puzzle: reuse before you build

Puzzle is a CLI in this repo (`puzzle`, run with `uv run --project <puzzle-dir> puzzle ...`).
This skill only drives it; all the logic lives in the CLI. Set `P` to the Puzzle
checkout (the folder that contains this `.claude/` directory), e.g.:

```bash
P=~/puzzle   # adjust if Puzzle lives elsewhere
```

**Only one piece, mid-task?** Skip the pipeline. If the `find_piece` and `check_repo` tools are
connected (Puzzle's MCP server, see "Ask from any agent session" in `$P/README.md`), call `find_piece`
with 1 to 3 plain words, judge which candidate fits, then `check_repo` on it before adding it.

## 1. Get a plan

You need a markdown plan: the project goal and its parts in plain language. If
the user has only an idea, write a short plan with them first (goal, parts,
target language, whether it will be published). Save it, e.g. `docs/plan.md`.

If the project will be private, or has a license other than MIT, write an
override file so license consequences are right:

```yaml
# puzzle-policy.yaml
policy:
  project_license: MIT        # the project's own license
  distribution: public        # public | private (publishing counts as distribution)
```

and pass it before the subcommand on every command below: `puzzle --config puzzle-policy.yaml run ...`.

## 2. Run the pipeline

```bash
uv run --project "$P" puzzle check        # gh login, rate limits, headless Claude
uv run --project "$P" puzzle run docs/plan.md --title "my project" --runs-dir puzzle-runs
```

`--runs-dir` keeps the run folder inside the current project (default: Puzzle's own `runs/`).

Stages: decompose (LLM) → search (GitHub, ~2–8 searches per piece, rate-limited,
cached) → score → read → decide (rules, then LLM within the rules) → report.
A first run of a 10-piece plan takes about ten minutes, mostly waiting on GitHub's 30 searches/min.

No LLM available, or the user wants control over the pieces? Write pieces by hand
(see `$P/examples/pieces/music-mapper.yaml` for the format) and run:

```bash
uv run --project "$P" puzzle run --pieces pieces.yaml --no-llm
```

## 3. Check the pieces before trusting the rest

Open the run's `pieces.json` (path printed at the end). For each piece check:
the short query is 1–3 plain words, the size class is sensible, and nothing
important is missing. If a piece is wrong, edit `pieces.json` and rerun from
search: `uv run --project "$P" puzzle run --resume <run-dir> --start-at search`.

## 4. Read the results

In the run folder:
- `REPORT.md`: per piece, the decision, pick, runner-up, reason, license consequence, risks.
- `board.html`: the same as a visual board (`uv run --project "$P" puzzle open --run <run-dir>`).
- `ASSEMBLY.md`: what to install / copy / adapt / build, in dependency order, with obligations.
- `puzzle-ledger.json` and `THIRD_PARTY_NOTICES.md`: provenance and notices.

Explain one piece in detail: `uv run --project "$P" puzzle explain <piece-id> --run <run-dir>`.

## 5. Act on it, with the user

- Show the user the summary table from `REPORT.md` and any **Risks** (GPL/AGPL/no
  license/star bursts). Ask before any copy or adapt; depend/build need no extra approval
  unless the user said otherwise.
- Follow `ASSEMBLY.md`. For copy/adapt, take code at the recorded commit SHA, keep
  the license and copyright notice, mark adapted files as modified, and then fill in
  `file_paths` and `line_ranges` for that piece in `puzzle-ledger.json`.
- For reference pieces, read the source to learn the approach, then write your own
  code without pasting or closely paraphrasing it.
- Never run code from Puzzle's `sandbox/` folder, and never install a cloned repo's
  dependencies outside the project venv.

## Skills for a role

To assemble agent skills for a role instead of code for a plan:

```bash
uv run --project "$P" puzzle skills "Product marketing lead at a B2B SaaS: launches, positioning, newsletter" --runs-dir puzzle-runs
uv run --project "$P" puzzle skills --capabilities "$P/examples/roles/indie-mac-dev.yaml" --no-llm   # no LLM
```

It indexes curated skill lists, skill collections and `filename:SKILL.md` code search,
matches each capability of the role, reads the top skills' folders (license from the
folder's own LICENSE first, risk scan of SKILL.md and scripts), and writes
`SKILLS_REPORT.md`, `skills-ledger.json` and `kit/` (install steps, plus original drafts for
capabilities nothing published covers). Show the user the table and every risk; never run
the install steps for them without asking, and read a skill's scripts before installing it.

## Rules

- Free tools only; GitHub via the existing `gh` login; public repos only.
- Don't push, publish, or create repos on the user's behalf.
- License verdicts come from Puzzle's tools (GitHub's license field, LICENSE text
  fingerprints, SPDX headers), not from your own reading. If Puzzle says the license is
  unknown, treat it as unknown.
