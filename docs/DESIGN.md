# Puzzle: design

Dec 15, 2026 · first prototype. This file explains the shape of the code, why it
is that shape, and where I departed from the build prompt. "Decisions I made"
near the end lists every default worth revisiting.

## The idea, restated

You hand Puzzle a plan. It answers one question per piece of the plan:
**"what is the cheapest trustworthy way to get this piece?"** The answer is one
of depend / copy / adapt / reference / build, with the repo it came from, the
runner-up, the license consequence, and a record of provenance.

I found it useful to frame Puzzle as **evidence first, verdict second**:

- Every stage adds *facts* (search ranks, repo stats, license findings, README
  excerpts, stargazer samples) to an evidence store with source + fetch date.
- Verdicts (scores, modes) are computed *from* the evidence by transparent rules,
  with an LLM only choosing among options the rules allow and writing the prose.
- So any verdict can be explained ("why did you pick X?") and recomputed when
  rules change, without re-fetching anything.

That framing drives the architecture: a SQLite evidence store, stage functions
that read and write plain JSON, and rules that live in a config file.

## Shape

```
plan.md ──decompose──▶ pieces.json ──search──▶ search.json ──score──▶ scores.json
                         (LLM or YAML)   (strategies + RRF)     (gates + parts)
                                                                     │
ASSEMBLY.md ◀─┐                                                   read (cheapest first)
REPORT.md   ◀─┼─report── puzzle-ledger.json ◀─ledger── decisions.json ◀─decide── reads.json
board.html  ◀─┘          THIRD_PARTY_NOTICES.md         (rules → LLM within rules)
```

Each arrow is a function `stage(ctx, inputs...) -> Model` in its own module.
Each box is a JSON file in `runs/<run-id>/`. `puzzle <stage> --run <dir>` reruns
one stage from the saved output of the previous one.

| Module | Job | Swappable part |
|---|---|---|
| `models.py` | Every data shape (pydantic). The contract between stages. | – |
| `config.py` + `config/puzzle.yaml` | All weights, floors, budgets, policy, TTLs | override file / `--config` |
| `db.py` | SQLite evidence store + HTTP cache + call log | export to CSV/JSON |
| `net.py` | Transports, cache, cross-process rate limiter, retries, accounting | `http` / `gh` / `recorded` transport |
| `github.py` | Trimmed GitHub API calls; upserts repos by numeric id | – |
| `llm.py` | `complete_json(prompt, schema)` | `claude-cli` / `fixture` / `none` |
| `decompose.py` | plan → pieces | LLM backend, or hand-written YAML |
| `search/` | per-piece strategies, fused by reciprocal rank fusion | named strategy sets |
| `score.py` | hard gates + explainable weighted parts | weights in config |
| `read.py` | README/LICENSE/manifest/tree, then repo map, then files | tree-sitter or regex map |
| `licenses.py` | SPDX classes, license→modes table, text fingerprints | scancode hook |
| `decide.py` | rules narrow modes; LLM picks within them | LLM optional |
| `ledger.py`, `report.py`, `board.py` | provenance, notices, report, HTML board, assembly plan | – |
| `evaluate.py` | test set → hit rates, cost, per strategy set | fixture YAML |
| `pipeline.py`, `cli.py` | orchestration and the `puzzle` command | – |

## Data model

See `src/puzzle/models.py`; it is the single source of truth. Key shapes:

- **Piece**: id, title, size class, language, `QuerySet` (short query + alternates
  + long + topics), why, depends_on, central.
- **Repo**: keyed by numeric GitHub id; name history in its own table.
- **Candidate**: a repo found for a piece, with every strategy hit (strategy, query,
  rank) and a fused score. Dropped candidates stay in the file with the reason.
- **CandidateScore**: gates (hard/soft, pass/fail, detail) + parts (name, value
  0..1, weight, human detail, raw evidence) + allowed modes. Stores the parts, not
  just the total.
- **ReadReport**: head SHA, README excerpt, all license findings plus the resolved
  one, manifests, install names, file counts, repo map, tokens spent.
- **Decision**: mode, pick, runner-up, reason, license consequence, risks, install
  hint, rule trace, who decided (rules or rules+LLM).
- **LedgerEntry**: the research-notes §3 fields (component, source URL, commit
  SHA, file paths + line ranges, SPDX root + per-file, copyright, mode, modified,
  date) plus obligations.

### SQLite tables (`data/puzzle.sqlite`)

`repos` (by id) · `repo_names` (every name seen, for renames) · `documents`
(README/LICENSE/manifest/tree/repomap text with sha + source + date) · `facts`
(JSON facts with source + date: contributors, stargazer sample, scorecard,
dependents, fork parent…) · `http_cache` · `api_calls` (every call, cached or not,
for cost accounting). `puzzle db` inspects it; `puzzle db export` dumps any table.

## Stage notes

### 1. Decompose
LLM prompt carries the lessons of search-run-1: short queries (1–3 words), a few
plain alternates, topic slugs, size class by the area-6 table, and whether the
language qualifier should be strict (a Swift app's graph view can use a JS
library; a Python engine's MusicBrainz client should be Python). The "no LLM"
path reads the same `PieceSet` shape from YAML, so search/eval never need an LLM.

### 2. Search
Default strategy set **`puzzle`**, built from search-run-1's findings:

| Strategy | What | Why |
|---|---|---|
| D | short query, best match | best single method (20/30) |
| E | short query + **size-scaled** star floor, by stars | strong for big pieces; scaled floor keeps small ones |
| alt | D on N alternate phrasings (N by size class) | "try a couple of plain phrasings" |
| topic | `topic:<slug>` by stars | marketing descriptions hide repos; topics don't |
| awesome | mine curated awesome-lists for the language, match lines to the piece | human curation finds what search ranking buries (new idea, see below) |
| readme | `<query> in:readme` | hits repos whose description is marketing copy |
| npm | npm registry search → repo URL (JS/TS only) | registries rank by real usage |

Results are fused with **reciprocal rank fusion** (score = Σ w_s / (k + rank)),
forks are dropped and replaced by their parent, and the top N survive. Named sets
(`A`, `B`, `C`, `D`, `E`, `DE`, `DE-scaled`, `puzzle`, …) let the eval compare
strategies side by side and reproduce search-run-1.

### 3. Data layer
Above. The cache key is method + URL + Accept + body hash; TTLs per kind live in
config (search 1 week, content 30 days). Rate limits are enforced across processes
with a lock file, so parallel runs can't add up to more than 30 searches/min.

### 4. Filter + score
Hard gates: archived, fork, template, not-a-library heuristics. Soft gates restrict
modes rather than drop: no license → reference only; star floor by size class.
Parts (each 0..1): **fit** (lexical match of piece text to name/description/topics
+ fused rank; optionally an LLM rating per piece), **health** (push recency,
releases, issue closing), **popularity** (log stars relative to the size floor),
**adoption** (deps.dev dependents / OpenSSF scorecard where free), **license**
(class vs policy), **authenticity** (sampled stargazer dates: burst ratio, ghost
accounts). Deep checks (stargazers, contributors, deps.dev) run only for the top
few per piece to stay cheap.

### 5. Read
Cheapest first, all through the API (no clone): README → LICENSE (GitHub field +
our text fingerprint + SPDX headers) → manifests (pyproject, package.json,
Package.swift, Cargo.toml, go.mod) → recursive file tree. Then for the top
candidate only, a shallow sparse clone into `sandbox/` and a repo map of
function/class names (tree-sitter when installed, regex fallback). Cloned code is
never executed and its dependencies are never installed.

### 6. Decide
Rules first, as a visible trace:
1. no eligible candidate, or best fit below threshold → **build**
2. license class × policy → allowed modes (`licenses.license_modes`)
3. size class → preferred modes (big → depend; small focused → copy/adapt;
   commodity → depend; big unusual → reference several, build)
4. code size → copy only if source is small enough to read in full
Then the LLM (if enabled) picks the mode **from the allowed set** and the repo,
writes the paragraph, and names risks. If it answers outside the allowed set, the
rules win and the override is logged.

### 7. Ledger + report
`puzzle-ledger.json`, `THIRD_PARTY_NOTICES.md`, `REPORT.md`, plus two things the
prompt didn't ask for:
- **`ASSEMBLY.md`**: instructions for the implementing agent, in dependency order:
  install commands for depend pieces, what to copy/adapt from where (with commit
  SHA), what to build, and the obligations. This is the "hands back an assembly
  plan" step made concrete.
- **`board.html`**: a self-contained page that shows the plan as a puzzle board:
  one tile per piece colored by mode, candidates and score breakdowns on click.

### 8. Eval
`tests/fixtures/testset.yaml` is test-set.md as data (with search-run-1's exact
queries and the acceptable alternatives it noted). `puzzle eval` reports top-1 /
top-5 per piece and size class, calls, bytes/tokens, run time, for any number of
strategy sets, and saves each run under `evals/<timestamp>/`. Two hit metrics:
**union** (search-run-1's "either query found it", for comparability) and
**fused** (rank in the single list the pipeline actually uses: the honest one).
A **blind** mode has the LLM write queries from the piece text alone, addressing
search-run-1's fairness note that queries were written knowing the answers.

### 9. Skill
`.claude/skills/puzzle/SKILL.md`: thin; tells the agent to call the CLI stage by
stage, check the board, and where to step in.

## Decisions I made

(Filled in as the build proceeds; each is easy to revisit.)

1. **Python 3.12 via uv**, pydantic v2 models, typer CLI. 3.12 was already installed by uv.
2. **Direct HTTPS with the `gh` token** (`gh auth token`) as the default transport,
   `gh api` subprocess as an alternative. Same login; direct HTTP gives response
   headers (Link, rate-limit) cleanly and is ~10x faster than spawning `gh`.
3. **HTTP cache and evidence in one SQLite file**, separate tables; cache clearable alone.
4. **Recorded-response transport** doubles as the test fixture mechanism and a
   "record" mode, so fixtures come from real responses.
5. **Headless Claude with a replaced system prompt**, tools and MCP off: a call
   costs ~3k tokens of overhead instead of ~240k with the default prompt.
6. **RRF fusion** over strategies rather than "union of top-5s": the pipeline needs
   one ranked list per piece. Union is still reported for comparison.
7. **Forks are replaced by their parent**, not just dropped.
8. **Size-scaled star floor** (5,000 big / 500 small) as a *soft* gate: it restricts
   modes and lowers popularity but does not delete a niche repo that is the only fit.
9. **Policy file** (`policy:` in config) describes the target project (license,
   public/private). License consequences are computed from it, not from the LLM.

### Decompose
10. Language qualifiers never go in query text; they live in `QuerySet.language` +
    `language_strict`, so the search stage decides when to apply them.
11. Queries the LLM makes too long are clamped to 3 words; the cut tail is kept as an alternate.
12. Topic slugs must name a category, not a project (the LLM proposed "sparkle" once, the
    known answer's own name, which would make the eval circular).

### Score
13. Below the size-scaled star floor is a **flag**, not a gate. "Depend" is removed only under
    0.25× the floor, so musicbrainzngs (296 stars) stays usable for a small piece.
14. Popularity is log-scaled around the floor: floor/10 → 0, floor → 0.5, floor×10 → 1.
15. Small and commodity pieces get a gentler staleness curve: finished libraries rarely change.
16. A star burst alone only lowers authenticity (viral launches look like bursts); it takes
    ghost stargazer accounts to raise the `star-burst` flag.
17. deps.dev: missing data scores a neutral 0.5, not 0. A package only counts as the repo's own
    if its name resembles the repo's (deps.dev links republished copies like `aubio-ledfx`).
18. LLM fit (one batched call per piece on the fast model) is 65% of fit when available;
    lexical fit is the fallback.
19. Expensive checks only for the top 3 per piece; every result is a stored fact reused for 72h.

### Read
20. Official per-language tree-sitter grammar packages, not `tree-sitter-language-pack`
    (its 2.x downloads grammar binaries at runtime). Swift/Kotlin/C use the regex fallback.
21. Clone with no checkout, then check out only regular files ≤1 MB: no symlinks, no LFS,
    no submodules, hooks off. Cloned code is never executed; pytest is configured to never
    collect `sandbox/`.
22. License verdict weights by source: scancode 1.0, GitHub 0.9, LICENSE text fingerprint 0.9,
    manifest 0.6, README sentence 0.5, file header 0.3. Vendored licenses never decide the root.
23. The tree and manifests are read at the head SHA that the ledger records, not the branch.

### Decide
24. The read stage's license verdict beats the scorer's (GitHub field only); reference is always allowed.
25. A GPL/AGPL/unlicensed top pick in a public project falls to a permissive runner-up when
    it is within `decide.close_score_margin` (0.08); otherwise reference.
26. The LLM may choose any mode/pick the rules allow (logged); outside that set, rules win and
    the override is recorded in the rule trace.

### Report
27. Board JSON is escaped so it can't close its script tag, and the page never uses `innerHTML`;
    repo descriptions are untrusted input.
28. ASSEMBLY.md orders pieces topologically by `depends_on`; cycles produce warnings, not errors.
