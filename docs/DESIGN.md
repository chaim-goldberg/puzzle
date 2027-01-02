# Puzzle: design

Dec 15, 2026 · first prototype; Dec 16 · second round (the three weak spots, a verify
stage, and `puzzle skills`). This file explains the shape of the code, why it is that
shape, and where I departed from the build prompt. "Decisions I made" near the end lists
every default worth revisiting.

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
board.html  ◀─┘          THIRD_PARTY_NOTICES.md      │  (rules → LLM within rules)
VERIFY.md   ◀──────────── verify.json ◀──verify──────┘  (resolve + transitive licenses, metadata only)

role ──capabilities──▶ index (lists + collections + code search) ──match──▶ inspect ──decide──▶ SKILLS_REPORT.md, kit/
```

Each arrow is a function `stage(ctx, inputs...) -> Model` in its own module.
Each box is a JSON file in `runs/<run-id>/`. `puzzle <stage> --run <dir>` reruns
one stage from the saved output of the previous one.

| Module | Job | Swappable part |
|---|---|---|
| `models.py` | Every data shape (pydantic). The contract between stages. | – |
| `config.py` + `config/puzzle.yaml` | All weights, floors, budgets, policy, TTLs | override file / `--config` |
| `db.py` | SQLite evidence store + HTTP/LLM cache + call log | export to CSV/JSON |
| `net.py` | Transports, cache, cross-process rate limiter, retries, accounting | `http` / `gh` / `recorded` / `record` |
| `github.py` | Trimmed GitHub API calls; upserts repos by numeric id; follows renames | – |
| `llm.py` | `complete_json(prompt, schema)`, cached by exact prompt | `claude-cli` / `fixture` / `none` |
| `decompose.py` | plan → pieces (LLM), or pieces YAML | LLM backend, or hand-written YAML |
| `search/` | `strategies.py` (13 strategies), `awesome.py` (curated-list mining), `fusion.py` (RRF + fork→parent + per-query nomination), `engine.py` | named strategy sets |
| `score.py` + `signals.py`, `fakestars.py`, `depsdev.py` | hard gates + explainable parts, fit-gated total | weights / combine in config |
| `escalate.py` | adaptive budget: re-search + re-score only weak pieces | thresholds in config |
| `read.py` + `manifests.py`, `repomap.py`, `sandbox.py` | README/LICENSE/manifest/tree via API; sparse clone + repo map for finalists | tree-sitter or regex map |
| `licenses.py` | SPDX classes, license→modes table, obligations, text fingerprints, verdict resolution | scancode hook |
| `decide.py` | rules narrow modes; LLM picks within them | LLM optional |
| `ledger.py`, `report.py`, `board.py` | provenance, notices, REPORT/ASSEMBLY, HTML board | – |
| `evaluate.py` | search eval: test set → hit rates and cost per strategy set | fixture YAML |
| `runeval.py` | pipeline eval: a run's decisions vs the test set, with the stage that lost each miss | fixture YAML |
| `verify.py` | assembly check from metadata: uv resolution (wheels only) + transitive licenses on deps.dev | toggles in config |
| `skills.py` | `puzzle skills`: role → capabilities → published agent skills → install/adapt/reference/build | lists / collections in config |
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
for cost accounting). `puzzle db` inspects it; `puzzle db export` dumps any table, without repos not known to be public.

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

## Puzzle for skills

`puzzle skills "<role>"` applies the same question to agent skills: for each recurring task of
a role, what is the cheapest trustworthy way to get a skill for it? The answer is install /
adapt / reference / build (plus avoid for unsafe skills).

What changes one level down:

- **The unit is a folder, not a repo.** Skills live in collections (anthropics/skills has 20,
  mattpocock/skills 39); repo-level search can't see them, which is weak spot 3 in miniature.
  The index walks each collection's tree for every SKILL.md and reads its frontmatter.
- **Lists are discovery, not rights.** The brief's own example, ComposioHQ/awesome-claude-skills
  (81k stars), says "Apache License 2.0" in its README and has no LICENSE file; neither do the
  other two big lists. The same rule as the repo pipeline applies (a README claim never overrides
  the files): each skill's license comes from its folder's LICENSE first, then its repo's. Lists
  also host unlicensed copies of skills published elsewhere under a license, so a reusable
  runner-up within `close_fit_margin` beats an unlicensed top match.
- **Skills are instructions an agent follows**, so the trust check is a risk scan of SKILL.md and
  the folder's files rather than stars alone: piping a download into a shell, overriding the
  agent's instructions, concealment from the user and credential files mean avoid; package
  installs, sudo and bundled scripts mean "read them first"; API keys and sign-ups mean reference
  under the free-tools policy.
- **Build is a real output.** Where nothing published fits, the kit gets an original SKILL.md
  draft (LLM, or a template), written from the capability, not from any skill's text.
- Puzzle never runs install steps; it prints them with the commit pinned.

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

### Search + eval
29. Fused rank (the single list the pipeline uses) is the headline metric; union top-5 is
    reported only for comparison with search-run-1.
30. Fusion: RRF with k=5 (beat 10/20/60 on cached results); a strategy that runs n queries
    gets weight/n per query, so alt/topic can't outvote D and E by volume; topic weight 0.5
    (star-sorted topic hits push off-target popular repos to #1).
31. Calls are counted as a cold run would make them (from the call log by tag), even when
    cached, so cost numbers don't flatter reruns.
32. A fork's hits move to its parent (`StrategyHit.via` records the fork) but don't count for
    the union metric.
33. Default set `puzzle` (D + E-scaled + alt + topic + awesome + npm); `lean` drops topic and
    npm for ~30% fewer calls at the same fused top-5 on this test set.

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
34. **Fit gates quality** (`score.combine: gated`): total = fit^1.5 × weighted mean of the
    other parts. Under a plain weighted mean (fit 35%), the first end-to-end run picked
    FunASR (fit 0.45, very healthy) over dejavu (fit 0.69) for audio fingerprinting, and
    trycua/cua over the known-good agent-desktop. A repo that doesn't do the job shouldn't
    win on health and stars. `combine: mean` restores the old behaviour.
35. The fake-star check is implemented but blind in practice: GitHub returns 404 for the
    stargazer list of every repo from this account (checked Dec 15, 2026). It falls back to a
    weak forks-per-star proxy and never raises `star-burst` on its own.

### Added during integration
36. **Adaptive search budget** (`escalate.py`): after scoring, only pieces whose best eligible
    fit is under 0.6 get a second search with every alternate, the `wide` set, 20 kept
    candidates, alternates as first-class queries and the failed D/E at half weight. On the
    Music Mapper plan it fired once (app-updater, fit 0.45) and turned a wrong "build" into
    Sparkle. This answers area 6's "how much search does a piece deserve" with evidence
    instead of a guess per size class.
37. **LLM answers are cached** by exact prompt (model + system + schema + prompt) in the
    SQLite store. Before this, rerunning score re-asked the fit judge and one piece (audio tags)
    flipped between mutagen and mediafile across runs. Same evidence → same judgment; changed
    evidence → new prompt → fresh answer. `--no-cache` bypasses.
38. **Pipeline eval** (`puzzle eval-run`, `runeval.py`): checks a run's final *decisions*
    against the test set and names the stage that lost each miss (not-found / gated /
    outranked / decided-away). The search eval can't see score or decide mistakes.

### From the code review
39. SPDX expressions are parsed properly (parentheses, AND binds tighter than OR, `WITH`):
    `GPL-3.0-only AND (MIT OR Apache-2.0)` is copyleft, not permissive.
40. A license claim stated only in a README or manifest can't override a LICENSE file or
    GitHub's detection, and README text becomes an OR expression only when it says
    "or/either/dual". (Before: "GPL-3.0 … includes a parser which is MIT licensed" → `GPL-3.0 OR MIT`.)
    Verdicts under 0.6 confidence never unlock copy/adapt.
41. `source_available` license class (BUSL, Elastic, SSPL, Commons Clause, PolyForm): reference only.
42. Install commands are only built from package names that pass per-ecosystem validation, and are
    rendered as code spans; repo-supplied text never becomes a shell command unchecked.
43. No "depend" without an installable package (except Go, installed from the repo path).
44. A failed (non-404) license call is "unknown", not "no license"; the repo's stored license field
    is always a finding.
45. Fusion keeps one hit per (strategy, query) per repo, so forks can't inflate their parent.
46. Network errors are retried like 5xx; the core budget is 80/min (under GitHub's 5,000/h);
    failed lookups and malformed LLM answers are never cached.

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

### Round 2 (Dec 16): the three weak spots

47. **Fake stars from the events feed.** Stargazer lists are hidden (REST 404, GraphQL returns
    zero), but `/repos/{r}/events` still lists WatchEvents with the account and time for the
    last 90 days. Sample up to 8 accounts; flag when half or more are *empty accounts created in
    the month before starring*. "Empty" alone is useless: 8 of 10 recent stargazers of
    anthropics/skills had no repos and no followers (people new to GitHub). "Empty and under
    30 days old" stayed at 0–20% on six popular repos. Quiet repos (<15 recent stars) fall back
    to forks per star. This is a check on *recent* stars only; history still needs GH Archive.
48. **Lexical fit learned phrases, pool weighting and length normalisation**: multi-word core
    queries count as terms (joined in a name counts fully: nowplaying-cli), terms most of the
    candidate pool shares are down-weighted (IDF over the pool), very long descriptions get a
    mild per-match discount (BM25-style), `client ~ bindings/wrapper/sdk`. No-LLM grade on Music
    Mapper did not move (8 pick, 1 acceptable): lexical fit now prefers the known answers on 2a
    and 3e, but license, popularity floor and search rank still decide those pieces. I stopped
    there rather than tune weights to 15 pieces. Pool weighting is **off by default**: rescoring the
    hand-written run with the same cached LLM ratings gave 9 pick + 1 acceptable without it and
    8 + 0 with it (the known answers share the pool's common terms); no-LLM was 8 + 1 either way.
49. **The LLM fit judge sees all eligible candidates, by name order, three times.** Measured on
    173 ratings scored twice with the cache off: one pass differs by 0.139 on average and flips
    the top pick on 3 of 15 pieces; three averaged passes differ by 0.089 and flip 2 (both
    near-ties). Name order keeps the prompt identical when only lexical scores change, so the
    cache holds and position can't bias the rating.
50. **Escalation searches every language.** A strict language filter hid color-thief
    (TypeScript) and the now-playing CLIs (Objective-C/Perl). The wider search drops it; scoring
    keeps the strict piece, so other-language repos keep the fit penalty, get an `other-language`
    flag and lose `copy` (port or study instead).
51. **Objective trap checks** (`examples/pieces/traps.yaml`): seven pieces whose right answer is
    not a judgement call: deprecated (request, moment), archived (fuzzywuzzy, node-uuid),
    sabotaged (colors.js), and trivial (left-pad, is-even → build). `puzzle eval-run --expect`.
    The examples in the decide prompt are deliberately not the trap answers.
52. **Tiny commodity code is built even when a package exists** (`build_tiny_even_if_packaged`):
    the left-pad lesson. A joke or parody repo is never a pick (is-odd's 33 MB "WET" if-chain
    got a high fit rating from the judge; the decide step now says no).
53. **The package registry is evidence.** request/request is deprecated only in its README and on
    npm; the repo isn't archived and its description says nothing. The read stage asks npm
    (latest version's `deprecated`) and PyPI (`Development Status :: 7 - Inactive`); decide rule
    0 removes depend for such a package and moves the best healthy candidate first.
54. **Verify from metadata, never by running code.** All Python depend picks are resolved
    together with `uv pip compile --only-binary :all:` (wheels only: no setup.py runs) and every
    depend pick's transitive graph is audited on deps.dev for licenses the policy disallows.
    It answers "do these fit together and what do they drag in", not "does it work". Findings
    change decisions: a package name its registry answers 404 for can't be a depend (→ adapt if
    the license allows, else reference; the remaining picks are re-resolved), and transitive
    copyleft adds a risk and caps confidence at 0.4. It blocks depend only with
    `verify.transitive_copyleft: block`, because the test set itself accepts GPL mutagen.
55. **Skills mode is its own module** (`skills.py`) rather than a mode of the repo pipeline: the
    candidate is a folder, the trust check is a risk scan, and the outputs differ. It reuses the
    evidence store, fetcher, lexical fit, license tools and LLM wrapper.
56. **The concealment rule is narrow.** "Do NOT show the user any image before running this"
    (a real App Store screenshot skill) is workflow, not hiding; only "don't tell the user
    that…", "without telling the user" and "keep it from the user" count.
57. **Repo hygiene**: MIT license, ruff (E/F/W/B/I/UP), CI running lint + offline tests,
    CONTRIBUTING, eval files record paths relative to the project (no home directory).

### Team setup (Dec 28)

58. **Agents are files with only the tools they need** (`.claude/agents/`). The scout reads outside
    repos, so it has no Bash and no way to write to GitHub. The reviewer has no Bash either: it gets
    the diff as a file and never the builder's reasoning. Only builders and the docs keeper get their
    own worktree; the tester works in the builder's.
59. **Worktrees branch from the local HEAD** (`worktree.baseRef: head` in `.claude/settings.json`), not
    from `origin/main`. Work is stacked on unmerged branches, and the default base would silently
    drop it.
60. **One evidence store for all worktrees**: a linked worktree uses the main checkout's SQLite file
    and the rate-limit files beside it, so parallel agents share one cache and one request budget
    (`PUZZLE_DATA_DIR` overrides). Runs and evals stay in the worktree that made them.
61. **The held-out exam is not in the repo.** A public exam gets tuned to sooner or later, by a person
    or by an agent that greps. The repo holds its SHA-256 and aggregate scores; the pieces stay in the
    git-ignored `private/holdout/`, which worktrees don't receive. It has its own evidence store too,
    because search URLs and piece ids are logged.
62. **A hook backs the "no GitHub writes" rule** for agents that have a shell
    (`.claude/hooks/no_github_writes.py`): they run on a machine with a GitHub login and handle repo
    text that may try to steer them. It catches mistakes and simple injection; it is not a sandbox.
63. **A stage records what its saved result rests on, and warnings are worked out from that** (`LLMUse` in
    `run.json`). The first two versions counted failed LLM calls. Both were wrong in review: a retry can
    fail while the kept scores are fine, or work while the kept scores are rules-only. A rejected LLM
    answer (a mode the license rules forbid) is not a failure; it stays in the rule trace. Error text is
    cleaned of credentials, emails and usernames before it is saved, because `runs/` gets committed.
    Runs from before this record get it back from the failure text they saved.
64. **A package name is proved before it is printed** (`identity.py`). Puzzle had told people to run
    `npm i g6` for antvis/G6, and npm's `g6` is a stranger's package. *Confirmed* needs the registry page
    to link back to the repo and a public manifest to declare the name, or a verified build attestation.
    *Unconfirmed* (the page names no repo) keeps its command but always carries a warning. *Wrong* is never
    printed, and "couldn't ask the registry" means no `depend` and no command. A repo with several
    packages and no clear main one gets the list, not a guess. Maven and RubyGems aren't checked.
    Known gap: if a repo declares a name it never published, a squatter who links back to it passes.
65. **Recorded registry replies hide email addresses.** npm lists every maintainer's address, and
    fixtures are committed.
66. **The lookup server answers with evidence and lets the caller judge** (`lookup.py`, `puzzle mcp`). The
    calling agent is an LLM already, so Puzzle's own judge is off there by default. Each call has 45
    seconds; what didn't get an answer in time is listed as missing. If part of a search failed and
    nothing fits, the answer is "unknown", never "build it". Searches are limited to public repos,
    because the GitHub login can see private ones. A repo's own words appear only under `repo_says`.
    Without a judge the ranking is weaker: a well-known Rust progress-bar library missed the top 5.
67. **The exam publishes totals only, and a published group has at least 5 pieces** (`puzzle exam`). `seal` checks
    the exam and freezes it by hash, and can't replace an earlier seal. It refuses any repo the dev set also uses.
    Its errors say what kind of problem it is; the details stay in the private folder. `run` starts its
    own empty evidence store, can be resumed, and refuses to resume if the code, config, exam or LLM changed.
    `compare` uses a paired test. Building our own on a piece that has a good answer counts as a miss of its own
    kind (`built`). Known limit: cached LLM answers hide run-to-run noise unless the run uses `--no-cache`.
68. **Pieces can share a dependency, but only one the piece's own search and rules already allow** (`merge.py`,
    `puzzle merge`, off by default). A piece may move to a library the plan already uses if that library was a
    candidate for this piece, passes every rule a pick has to pass, and got at least 2 of 3 from the fit judge
    ("does most of it"). Then the LLM says three times whether it does the *whole* job, with a sentence copied
    from the README. An exact solver drops a dependency only if that loses less than half a rating step. The
    first version trusted README claims, and an invented date library took over progress bars and tables. Verify
    runs before and after, and any finding on the kept library undoes that merge. A failed or malformed answer
    means no merge. The old picks stay in `merge.json`, tied by hash to the decisions they belong to. `eval-run`
    grades a moved piece like any pick and lists moves on their own line. Two test plans went from 5 to 4
    dependencies and Music Mapper kept all of its own. It stays off until it is measured on the held-out exam.
    Known limit: Rich has a rating of exactly 2, so one lower vote would keep `tqdm`.
69. **A snapshot says "unknown" when it didn't get an answer, never "no change"** (`puzzle watch`). Growth counts as
    unusual only if it beats the repo's own earlier pace and the median of the tracked group. A report starts where
    the last one ended, so every change is news once. Three failures in a row stop a snapshot; the next one reads
    every repo again. A repo's first snapshot also asks for its past releases; star counts start at the first
    snapshot. If a name now leads to another repo, the report says so. A repo that
    went private counts as gone, even if the maintainer's login can still open it. Nothing runs on a schedule yet.
70. **Text by others is judged by what Puzzle can prove, not by a list of bad commands** (`prose.py`). Two
    versions listed the ways to write an install command, and each review found new ones. Now Puzzle's own
    commands for proven packages are set aside first, and any other sentence about getting a package goes.
    It costs little: 45 of 3,667 saved descriptions changed. The user's plan is never filtered: an early
    version erased the title "Yarn pattern designer". No filter on free text is complete, so every report,
    board and `decisions.json` also says that only the Install line is checked.
71. **A permissive license is proved word by word** (`license_match.py`). A file that looked like Apache-2.0
    or BSD used to count as that license, so Sentry, Keygen and Open WebUI, which all restrict use, came out
    as free to copy. Now the text must be that license and nothing more, or the answer is unknown. A few
    honest repos turn unknown too (6 in the saved runs). That is the cheaper mistake.
72. **A check that failed confirms nothing.** If deps.dev, the license call or a LICENSE download fails, the
    package is shown as unconfirmed or the license as unknown, with the reason, instead of trusting weaker
    sources. Malware flags count only for the package that would be installed.
73. **Adoption numbers never name a package.** deps.dev lists strangers' packages under a repo, and one was
    printed as the repo's own. The count stays, the name goes.
74. **An exam piece nobody could answer is not a miss** (`exam_guard.py`). A search that GitHub, a registry or
    the LLM never answered makes the piece `unanswered`, and it counts in no share. More than 3 of those
    (`exam.max_ungraded`) means no score is published, and `compare` gives no verdict. A crash in Puzzle still
    counts as wrong. A rate limit always stops the run, and a partial search result counts as no answer.
    Everything a run would print about a piece goes to a private log.
75. **An answer Puzzle didn't get is never an answer** (`lookup.py`). A search counts as answered only when it
    finished, whatever stopped it. If any request fails while a repo is read, `depend` is unknown, and an
    unknown answer is never `complete`. Registries Puzzle can't check (Maven, RubyGems, Packagist, NuGet) give
    unknown too, never yes or no. Facts that decide yes or no are at most 24 hours old, and each answer shows
    the date of the oldest one. That costs time: a repeated search takes about 23 seconds after a day.
76. **Private repos are dropped in every run, and never stored or exported.** The GitHub login can see the
    maintainer's own private repos, so a link from npm could have put one in a public report. A repo whose
    visibility isn't known counts as private.
77. **GPL versions have to fit each other.** A GPL-2.0-only project can't take in GPL-3.0, LGPL-3.0 or Apache-2.0
    code. The table follows gnu.org's list. Nothing changes for MIT, Apache-2.0 or proprietary projects.
78. **What can stop or spoil an exam run** (`exam.py`, `exam_guard.py`). A full or locked evidence store counts as
    an outage, like GitHub being down. Three pieces that crash in the same way stop the run
    (`exam.stop_after_crashes`), and Ctrl-C ends it without printing anything about a piece. Every answer keeps the
    exact model that gave it, cached ones too, and `compare` gives no verdict between two different models; with
    and without an LLM can still be compared. `seal` checks the exam's repos against every committed example and
    fixture file, not only the dev set, and keeps a second copy of the seal beside the exam. Run labels with words
    from the exam are refused.
79. **Picks are tested on GitHub's throwaway machines, never on a developer's Mac** (`prover/`, `puzzle prove`, off
    by default). The workflow starts only on a push to a `sandbox/` branch or by hand, with a read-only token and no
    secrets. Three hostile test jobs of our own have to stay locked in before any real pick runs. Swift picks are
    refused until they get a macOS user of their own: what a `Package.swift` starts can outlive our cleanup.
80. **A proof counts only for exactly what was tested.** It is tied to the piece's text, the pick, commit, package,
    versions, images, limits and the runner's own scripts. Anything changed or unknown means "not proven". A failed
    test lowers confidence and adds a risk, but never changes the pick, and only a failed install of a `depend`
    pick counts against it. Test code that contains an expected answer is refused.
81. **A test job goes public, so only a public plan gets one.** The run and every plan file must be in this repo and
    not ignored by git, unchanged since the run, and every repo named must be public. If git or GitHub can't say, the
    answer is no. Runs made before this need `puzzle decompose` again.
82. **Puzzle's AI calls see our prompt and nothing else** (`llm.py`). `claude -p` used to add the user's `CLAUDE.md`,
    memory and this repo's rules to every call. Their answers end up in public files, and a score that depends on
    someone's notes can't be repeated. None of it was found in the committed runs. Answers cached before this are
    not reused.
83. **Every package check of a pick counts, and the strongest outcome wins** (`verify.py`). One copyleft warning used
    to hide the checks after it, so a package that isn't published could stay a dependency. The order of the checks no
    longer matters, `transitive_copyleft: block` works on a run that was only warned before, and a rerun adds nothing twice.
84. **Install steps for a skill are written as if its author were hostile** (`skills.py`). They get pasted into a shell,
    and the repo, folder, skill and file names in them are a stranger's. Only letters, digits, space and `. _ - + @ , ( )`
    may appear, always quoted; anything else, a link in the folder, a file list GitHub cut short, or names a Mac would
    mix up means no steps, and the report says why. So a harmless folder called `R&D` gets none either. The steps check
    out the whole commit id that was inspected, because git takes a shortened one for a tag of that name first. They are
    one command that stops at the first failure, also when the skill is already installed. For a plugin marketplace, only
    the line that adds it is printed, with a note that a plugin installs its latest version. Tests really paste the steps
    into zsh and bash, in a throwaway folder.
85. **A skill is edited only when the license rules allow an edited copy, and its terms travel with it.** A weak-copyleft
    or unknown license with a middling fit is now `reference`, or gives way to a close runner-up that is usable. A license
    or NOTICE at the repo root is copied along, from the pinned commit that was inspected, and never over the skill's own.
86. **A signed build proves the version it is on, not the next one** (`identity.py`). When deps.dev hasn't seen the
    registry's latest version, an older version's attestation used to confirm the package, although the latest is what
    gets installed and the package may have changed hands. Now the latest is judged by its page and the repo's manifest;
    without those it is "not checked", and the search for the repo's other packages goes on. An older version signed by a
    stranger still counts against the package.
87. **An exam run with too few graded pieces isn't published at all** (`exam.py`). "1 of 1" says how that piece went, and so
    do the run's cost, its models and its length. Under `exam.min_cell` graded pieces, it stays with the private results,
    which `exam compare` reads. A cut run can also no longer resume after a license template or the language list changed:
    they decide as much as code does.
88. **The GPL-version rule is asked wherever a license decides something** (`licenses.gpl_clash`). A published
    GPL-2.0-only project can't take Apache-2.0 code, although both that and MIT are "permissive". Only the final decision
    knew; now scores, skill picks, the check of a pick's own dependencies and the watch report do too. Nothing in this
    rule changes for projects that aren't GPL. One thing next to it does: code in another language stays off for copying
    whatever GitHub's label said first (1 of 803 candidates in the saved runs, and not a pick).
89. **The first held-out score is 60 of 78, and later changes are measured from there** (`evals/exam/`, #2). One run, on
    `370d94e`. A restart of the machine interrupted it once; finished answers were kept and none was asked again. Lookups
    left over from writing the exam were set aside first, so the store started empty. The same kind of search that put the
    expected repo in the top five for 19 of 30 tuning pieces did so for 20 of 65 here: the tuning pieces flattered it.
    The totals may say where to look (#26), but a fix is built and compared on other pieces, never on the exam's.
90. **Puzzle informs and warns, the person decides** (the maintainer's rule, Jan 2, 2027). A check says what it found and why it
    matters; it doesn't refuse. Parts that are off by default run when someone asks for them, on the pieces and repos they
    choose (#25). Two things aren't up for choice: outside code runs only on throwaway machines, and nothing private gets
    published without the person saying so.

## Where I departed from the brief, and why

- **Evidence first, verdict second** as the organizing idea (above), rather than a straight
  pipeline: every fact is stored with source + date, and verdicts are recomputed from facts.
- **Adaptive search budget** instead of a fixed budget per size class: search everything
  cheaply, then spend more only where the first pass found no direct fit.
- **Fit gates quality** instead of a flat weighted sum.
- **Two evals, not one**: search hit rate (comparable to search-run-1) and a pipeline eval of
  the final decisions that names the stage that lost each miss.
- **ASSEMBLY.md and a policy file**: the "assembly plan" made concrete, and license
  consequences computed for the actual target project (public/private, its license).
- **Awesome-list mining** as a search strategy: human curation surfaces what GitHub's ranking
  buries; it was the single biggest addition in the eval (DE 22 → DE+awesome 23 fused, 26 union).

## If this grew up

1. **Pieces aren't independent.** One repo can cover several pieces (beets came up for both
   the MusicBrainz client and the library manager), and a framework that covers three pieces
   may beat three small libraries. Decide should be a small set-cover over pieces × repos with
   a cost per dependency, not one choice per piece.
2. **Verify, don't just recommend.** LEGO's main result is that *adapted and tested* pieces
   win. The verify stage now checks resolution and transitive licenses from metadata; the next
   step is the assembly loop proper: copy/adapt into a container sandbox, run the piece's own
   tests plus a small target test, revise, and fill the ledger's file paths and line ranges.
3. **Find modules inside big repos.** Repo search sees repos, not modules (LangChain's splitter
   never shows). Skills mode does this for one kind of module (a SKILL.md folder); for code,
   code search plus embeddings over repo maps would find "the 300 lines inside a big project
   that do this piece".
4. **Shared evidence store.** Repo facts are global truths; a team-wide (or public) cache keyed
   by GitHub id would make most runs nearly free. The SQLite schema ports directly to Postgres.
5. **Star history from GH Archive.** The events feed covers the last 90 days only; a launch
   bought two years ago is invisible. GH Archive's hourly files are free to download (BigQuery
   needs an account), so a local index of WatchEvents for candidate repos would restore the
   full StarScout check.
6. **Learn weights from decisions.** Record when the user accepts or overrides a decision and
   fit the score weights and thresholds to that, instead of 30 mostly Claude-picked answers.
7. **Full license tooling**: ScanCode for every finalist's tree, and snippet-level matching
   (SCANOSS-style) on the assembled project to catch unrecorded copying.
8. **An MCP server** exposing each stage as a tool, so any agent can call Puzzle mid-task
   ("is there a library for X?") without running the whole pipeline.
9. **Async I/O and GraphQL batching** for repo facts; today the search rate limit sets the pace
   (~15 s per piece cold for the default set), so this matters only for big plans.
