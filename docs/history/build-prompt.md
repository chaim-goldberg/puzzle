# Puzzle: first build (prompt for Claude Code)

> Kept for context: the original brief Puzzle's first prototype was built from (Dec 15, 2026).
> Its Rules section still applies to work on this repo; the rest describes the first build.

Paste everything below the line into Claude Code, run from a new empty folder such as `~/Puzzle`. Before you start, drop these four files from the puzzle channel into `~/Puzzle/docs/`: `research-notes.md`, `github-research-plan.md`, `test-set.md`, `search-run-1.md`.

---

You're building the first working prototype of **Puzzle**, an idea of mine. Usage isn't a concern this session: think hard, use subagents in parallel where pieces are independent, and be ambitious. The goal tonight is to see what Puzzle looks like as a real, runnable thing (prototype, tests, data, scraping) while keeping every part easy to swap out later. Treat it as a strong first draft, not a final architecture.

## The idea

You give Puzzle a project idea plus a rough plan. It breaks the plan into pieces, searches GitHub for repos that already do each piece (or something close), judges which candidates are trustworthy, reads just enough of them, and for each piece recommends one of: **depend** (install it), **copy**, **adapt**, **reference only** (learn the approach, write our own), or **build** (nothing fits). It records where every borrowed piece came from and under what license, then hands back an assembly plan. The point: save time and tokens and end up with better code than writing from scratch.

## Read first

Everything in `docs/` is research already done. Read all four files before you design anything. Key findings to build on:

- **No integrated tool exists.** Closest pieces: Ai-Eastern/reuse-before-build (Take/Borrow/Build/Blocked skill, 100 stars), lagebattoo/borrow-skill (per-capability Adopt/Adapt/Build with a reuse budget), and the UIUC LEGO paper (arXiv 2610.09079): decompose into capabilities, pull 2 candidates each, adapt them to the target, test. Adapted pieces beat both code shown as context and code copied unchanged. The gap Puzzle fills: live per-piece GitHub search + copy/adapt/reference decision + license record.
- **Search that works (search-run-1.md):** two short GitHub repo searches per piece. One plain search with 1 to 3 keywords (best match), one with the same words, a star floor, sorted by stars. That found a known-good repo in the top 5 for 21 of 30 test pieces at about 2 API calls per piece. Long queries did much worse (12 of 30). Web search found 17 of 30 at ~7x the tokens and kept ranking forks above originals.
- **Star floor scales with piece size (my decision):** 5,000+ for big pieces, about 500 for small one-job pieces, plus activity and license checks. Commodity helpers: obvious library or write it.
- **Practical limits:** 30 searches/min (10 for code search), 1,000 results max per query (filters go in the query), always trim responses (raw ~14k tokens, trimmed ~400), match repos by numeric ID because repos get renamed (prisma/prisma is now prisma/orm). Stars can be faked (CMU/ICSE 2026 study).
- **Licensing:** no license means reference only. MIT/BSD/ISC/Apache: copy or adapt, keep notices (Apache also NOTICE + mark changes). GPL/AGPL: fine privately, but copying in makes the project GPL once published. License checks should come from tools (GitHub's license field, SPDX headers, scancode), not the model's guess. Per-piece ledger fields are listed in research-notes.md section 3.
- **test-set.md** has 30 pieces across 6 plans with known-good answers (one of them, Archify for the Music Mapper demo, is my own pick). That's the eval set.

## What to build

A Python project (use `uv` and a project-local venv; Python 3.11+). One package, `puzzle`, with a CLI and a clean stage-by-stage pipeline. Each stage is a small module behind a simple interface, takes and returns plain data (pydantic models or dataclasses, saved as JSON), and can be rerun on its own from saved output.

1. **plan → pieces (decompose).** Input: a markdown plan. Output: a list of pieces, each with a short search query (1 to 3 words plus synonyms), size class (big standard / big unusual / small focused / commodity), language, and why it matters. Judgment steps call an LLM through one swappable backend. Default backend: Claude Code headless (`claude -p ... --output-format json`) so it runs on my existing subscription with no API key. Keep an interface so another model or provider can plug in later. Also add a "no LLM" mode that reads hand-written pieces from YAML, so search and eval never depend on the LLM step.
2. **search.** GitHub repo search via the `gh` CLI (`gh api`), using my existing `gh` login. Implement the D+E strategy from search-run-1 as the default, plus pluggable extra strategies (topic search, code search, deps.dev lookups, a web-search hook left as a stub). Rate limiter, retries, and a local cache so reruns cost nothing.
3. **data layer.** SQLite (one file in `data/`) storing repos by numeric GitHub ID: name history, stars, forks, license (SPDX), archived/fork flags, last push, topics, description, plus fetched README/manifest text and timestamps. Every scraped fact keeps its source and fetch date. Write a small `puzzle db` command to inspect it. Export to CSV/JSON so it's never locked into one tool.
4. **filter + score.** Hard gates (archived, fork, no license for copy/adapt) and a transparent score: fit to the piece, repo health (activity, contributors, issue response, dependents via deps.dev where free), star floor by size class, and a cheap fake-star check (star burst detection from stargazer dates, sampled). Every score is explainable: store the parts, not just the total. Weights live in a config file.
5. **read.** For the top few candidates per piece, cheapest first: README, LICENSE, manifest, file tree; then a repo map of function and class names (tree-sitter if it installs cleanly, otherwise a simple fallback); only then specific files. Shallow or sparse clones go into a throwaway `sandbox/` folder inside the project. Never run cloned code outside that sandbox, and never install a cloned repo's dependencies globally.
6. **decide.** Per piece: depend / copy / adapt / reference / build, with a one-paragraph reason, the candidate it picked, the runner-up, and the license consequence. Rules first (license + size class), LLM judgment second.
7. **ledger + report.** `puzzle-ledger.json` with the fields from research-notes.md section 3, a generated `THIRD_PARTY_NOTICES.md`, and a readable `REPORT.md` per run: pieces, picks, reasons, risks, what to build ourselves. Bonus if time allows: a single self-contained HTML page that shows a run as a board of pieces and candidates, opening from disk with no server.
8. **eval harness.** `puzzle eval` runs the test set (turn test-set.md into a YAML fixture) and reports top-1/top-5 hit rate per piece and size class, API calls, tokens where measurable, and run time. Compare strategies side by side (long query vs short, floors on/off, scaled floor) and reproduce search-run-1's numbers as a sanity check. Save each eval run with a timestamp so later changes can be compared against it.
9. **Claude Code skill.** A `/puzzle` skill (in `.claude/skills/puzzle/SKILL.md` inside this project) that walks an agent through the pipeline on a plan, so I can use Puzzle from inside any project later. Keep the skill thin: it calls the CLI.

## How to work

- Start by writing `docs/DESIGN.md`: the architecture, the data model, the stage interfaces, and what you'd change if this grew up. Then build. Don't wait for my approval between phases, just keep going.
- Keep `PROGRESS.md` updated after each phase: what's done, what's next, how to resume. I may hit a usage reset mid-build, and a fresh session must be able to pick up from that file alone.
- Run phases in this order and get each one working end to end before polishing: (a) project skeleton, models, data layer, cache; (b) search + eval harness reproducing search-run-1; (c) filter/score + read; (d) decompose + decide; (e) ledger, report, HTML view; (f) skill. Use parallel subagents for independent work (e.g. scoring vs. reading vs. eval fixtures).
- Write tests as you go (pytest): unit tests with recorded GitHub responses (no network), plus a small opt-in live test. `uv run pytest` must pass at the end of each phase.
- Then do a real end-to-end run on the Music Mapper plan from test-set.md (plans 1 to 3) and put the output in `runs/`. Note anywhere the pipeline picked something worse than the known-good answer and why.
- Make reasonable default choices yourself and log them in DESIGN.md under "Decisions I made", so I can revisit them.

## Rules

- Free tools only. No paid APIs, no sign-ups, no new accounts. GitHub via my existing `gh` login, deps.dev and OSV are free with no key.
- Install only well-known packages from PyPI into the project venv. Nothing system-wide without asking me. If something needs Homebrew, stop and ask.
- Public repos only. Respect rate limits; never hammer an API.
- Don't push to GitHub, publish, or create any repo. Local git commits in this folder are fine.
- Don't copy any third-party code into Puzzle's own source. Puzzle recommends reuse; it doesn't do it to itself tonight.
- When everything's done, finish with a short summary: what works, the eval numbers, the three weakest parts, and the next three things you'd build.
