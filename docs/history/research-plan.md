# Puzzle: GitHub reading research plan

> Kept for context: the research plan written before the first build (Dec 14, 2026). The
> decisions it asked for are recorded in `docs/test-set.md`, `docs/search-run-1.md` and
> `docs/DESIGN.md`; its open questions are not a to-do list.

Dec 14, 2026 · @Chaim

## What this plan covers

Puzzle is only as good as the pieces its search finds, so this plan maps how an agent gets at GitHub, judges repos, reads code and decides what to reuse. It is a plan, not the research itself: each area lists the questions to answer, what earlier Puzzle research already settled, where to look, and how we'd answer it.

The GitHub step sits in the middle of Puzzle's flow: plan → pieces → **find → filter → read → decide → record** → assemble. The six areas below cover that middle part, how to test it, and how big each piece should be.

Rules that hold throughout: free or student tools only, public repos only, no sign-ups or installs on Chaim's machines without asking, and any downloaded code runs only in a throwaway sandbox.

## 1. Access: how an agent gets GitHub data

No single route does it all: GitHub's own search is free but capped, so Puzzle will likely mix API search for finding, light API reads for judging, and cloning only for the few finalists.

| Route | What it gives | Main limits | Cost |
| --- | --- | --- | --- |
| GitHub search API (repos, code, commits, issues) | Finds candidate repos by words, topic, language, stars, date, license | 30 searches a minute (10 for code search); at most 1,000 results per query; code search sees only the default branch and files under 384 KB; queries over 256 characters or with more than 5 AND/OR/NOT are refused | Free with a GitHub account |
| GitHub REST and GraphQL (repo details) | README, file tree, single files, releases, contributors, stargazers with dates, license | Hourly request budget per token; reading many files this way is slow | Free |
| GitHub MCP server and gh CLI | The two above, wrapped so an agent can call them | Same limits as the API | Free |
| Hosted code indexes (GitHits, grep.app, Sourcegraph public search, DeepWiki, GitMCP) | Search inside code across many repos, or read a repo's docs without cloning | Each covers only what it indexed; free tiers and terms vary | Free tiers, to confirm per tool |
| Clone or sparse checkout, then local tools (repomix, zoekt, sourcebot) | Full reading, running tests | Disk and time per repo; needs a sandbox | Free |
| Bulk datasets (GH Archive on BigQuery, deps.dev API, ecosyste.ms) | History of activity, who depends on what, licenses, security advisories at scale | Ecosystem coverage varies; BigQuery has a free monthly allowance | Free tiers |

**Already known:** earlier Puzzle research checked GitHub MCP server (35k stars, MIT), GitMCP (8.6k, Apache-2.0), context7, opensrc, octocode, Sourcegraph, zoekt, sourcebot and GitHits. deps.dev's API is free with no key and covers Go, Maven, PyPI, npm and Cargo.

**Questions to answer**

1. How many API calls does one Puzzle run need, and does that fit free limits?
2. What does code search miss because of the default-branch, file-size and 1,000-result limits?
3. Does GitHub's REST code search use the older engine than the website's search, and what does that change?
4. When is it worth cloning instead of reading through the API?
5. Which hosted index adds the most for free, and what do their terms allow?
6. What do GitHub's terms say about automated, large-scale reading?

**How we'd answer:** read GitHub's API and terms pages; test each route on one Music Mapper plan and log calls, time and what it found; compare hosted indexes on the same five queries.

## 2. Filters: what makes a repo worth trusting

Stars are a useful first cut but can be faked, so the plan uses a 5,000-star floor for every repo for now, copied or only used for inspiration (still open with Chaim, and it may scale with piece size, see area 6), and still weighs activity, adoption and license. All four Music Mapper demo finalists clear it: Archify 109.8k, HyperFrames 102.2k, Recordly 38.4k, agent-desktop 29.0k (GitHub, Dec 14). A CMU-led study (ICSE 2026) found about 6 million suspected fake stars from 2019 to 2024, and in July 2024 about 17% of popular repos had fake-star campaigns ([He et al.](https://arxiv.org/html/2412.13459v2)).

| Signal | What it tells you | How it can mislead | Where to get it |
| --- | --- | --- | --- |
| Stars | Popularity, a rough proxy for trust | Fake campaigns; old hype; good niche tools have few | Search API |
| Star growth over time | Still rising or fading | Launch spikes from one viral post | Stargazer dates via API |
| Recent commits and releases | Someone maintains it | A finished, stable library may change rarely | REST API |
| Contributors | Not one person's side project | Many drive-by typo fixes inflate it | REST API |
| Issues: open vs closed, response time | Maintainers answer problems | Big projects always have many open issues | REST or GraphQL |
| Dependents ("used by") | Real adoption by other projects | Only for packages; coverage differs by language | deps.dev, ecosyste.ms |
| License | Whether code can be copied at all | Per-file licenses can differ from the root | API license field, then scancode |
| OpenSSF Scorecard | Security habits (reviews, pinned dependencies, signed releases) | Scores practices, not code quality | ossf/scorecard (5.9k stars) and its public data |
| Archived or fork flag, known vulnerabilities | Dead end or risky | None much | API, OSV advisories |

**Questions to answer**

1. Is 5,000 the right number? The evaluation step tests whether it cuts repos Chaim would want.
2. Do niche pieces with few big repos (a Swift audio library, say) need an exception, such as the top repos in that niche?
3. Which signals act as hard gates (license, archived) and which feed a score?
4. How do we spot fake-star repos cheaply (star bursts, stargazer accounts with no activity)? StarScout's code is public and is a lead.
5. How much does each signal cost in API calls?

**How we'd answer:** pull these signals for 50 to 100 repos in Music Mapper's areas, including ones Chaim already trusts, and see which signals separate good picks from bad.

## 3. Reading code: what the agent looks at, and how

The agent can't afford to read whole repos, so the research is about reading the few files that tell you the most, then proving a piece works by running it. RepoMaster (NeurIPS 2025) shows the payoff: on its benchmark it used about 154k tokens per task against 3.1 million for OpenHands, mainly by exploring repos selectively.

**Reading order to test, cheapest first**

1. README, LICENSE and the manifest (package.json, pyproject.toml, Package.swift): what it does, what it needs, whether it can be reused.
2. File tree and a repo map: Aider's repo map (Aider, 50k stars, Apache-2.0) uses tree-sitter (27.8k, MIT) to list each file's functions and classes without reading them.
3. Entry points, examples and tests: tests show how a piece is meant to be called.
4. Only then, the specific source files for the piece.

**Three ways to search inside code**

- **Keyword:** exact names and strings (grep, zoekt). Fast and precise, misses different wording.
- **Structural:** code shape, like "functions that take an audio file" (tree-sitter queries). Precise, needs per-language setup.
- **Meaning (embeddings):** finds similar ideas in different words. Costs indexing time; can return near misses.

**Questions to answer**

1. Which reading order finds the right file with the fewest tokens?
2. Is a packed copy of a repo (repomix, 29.9k stars, MIT) or a repo map the better input for the agent?
3. When does meaning search beat keyword search for Puzzle's queries?
4. How do we check a piece works: run its own tests in a sandbox, then a small test of the piece on its own?
5. Where should code run so nothing touches Chaim's Mac: a cloud sandbox or a container?

**Sources to read:** Aider's repo-map docs, RepoMaster ([arXiv 2505.21577](https://arxiv.org/abs/2505.21577)), the LEGO paper ([arXiv 2610.09079](https://arxiv.org/abs/2610.09079)), and papers on how coding agents locate code (SWE-agent, Agentless).

## 4. Deciding: rank, choose, record

For each piece, Puzzle ranks the candidates, picks copy, adapt, reference or build, and writes down where everything came from. The LEGO paper is the strongest evidence so far: pieces adapted to the target project beat both code shown only as context and code copied in unchanged.

| Decision | When it fits | License needed |
| --- | --- | --- |
| Depend on it (install as a package) | A maintained library does the whole piece | Any permissive or LGPL |
| Copy | Small, self-contained code that fits as is | Permissive (MIT, BSD, Apache-2.0), notices kept |
| Adapt | Close fit that needs changes | Permissive; GPL only if the whole project can be GPL |
| Reference only | Good approach, wrong license or wrong shape | Any, including no license; write your own code |
| Build | Nothing fits well enough | n/a |

**Already known:** reuse-before-build (100 stars) uses Take / Borrow / Build / Blocked; Borrow uses Adopt / Adapt / Build with a reuse budget; the licensing rules and the per-piece record fields are in the earlier research notes.

**Questions to answer**

1. What goes into the ranking score: fit to the piece, repo quality (area 2), license, and effort to wire in? How are they weighted?
2. What exact rules move a piece from copy to adapt to reference?
3. Should license checks use a tool (scancode, SPDX tags) rather than the model's reading? Earlier research says yes.
4. How do we catch risky code: known vulnerabilities (OSV), malicious repos (fake-star repos skew toward spam and malware), and look-alike package names?
5. Where does Chaim approve: every piece, or only copies and adapts?

**How we'd answer:** compare the decision rules in reuse-before-build, Borrow and LEGO; run them by hand on the Music Mapper pieces and see where they disagree.

## 5. Evaluation: proving the search finds the right repos

We need a small test set with known good answers before tuning anything, because otherwise every filter choice is a guess. The first known answer: for the Music Mapper demo, Chaim found Archify (tt-a1i/archify, about 105k stars, Apache-2.0) by hand.

**Test set to build:** 5 to 10 plans, each with pieces whose right answer we already know: Archify for the demo, other repos Chaim has picked for Music Mapper, and a few well-known pieces (an audio-metadata reader, a graph layout library).

**What to measure per run**

- Did a known-good repo show up in the top 5 for its piece?
- How many picks were wrong, risky or unlicensed?
- API calls, tokens and minutes per run.
- License or security problems caught before code was used.

**What to compare:** GitHub search alone, GitHub search plus a hosted index (GitHits), and plain Claude Code with no Puzzle step as the baseline. The RepoReuse paper's measure of duplicated logic ([arXiv 2609.35357](https://arxiv.org/abs/2609.35357)) is a second yardstick: does Puzzle cut code the agent rewrites from scratch?

## 6. Piece size, repo size and search budget

Before searching, Puzzle has to judge whether a piece is big enough to take whole from a large project or small enough to assemble from focused repos, and how much search each piece deserves. Everything here is open; the table is a set of starting guesses to test.

| Kind of piece | Likely source | Likely way to reuse | Search effort |
| --- | --- | --- | --- |
| Big, standard (sign-in, database layer, audio playback) | Large, well-known repo or package | Depend on it whole; copying out is hard because its parts are tied together | Low to medium: there is usually an obvious leader |
| Big, unusual (the core idea of the project) | Few or no direct matches | Reference several repos, build your own | High |
| Small, focused (one parser, one algorithm) | Small focused repo, or a few files of a larger one | Copy or adapt; the agent can read all of it | Low per candidate, but many candidates |
| Commodity helper (date formatting, retries) | Standard library or an obvious package | Depend, or write it | Minimal |

**Questions to answer**

1. How can the agent tell from the plan whether a piece is big or small? Possible signals: how many other pieces rely on it, whether a known product category exists, expected code size.
2. When is copying a part out of a large repo worth it versus depending on the whole thing? Large repos tie their parts together, so a copied piece drags shared code with it.
3. How much search time and how many API calls should each piece get? A rule to test: more for big, central or unusual pieces; a quick check for commodity pieces with an obvious library.
4. How much to take from each source: a whole package, one module, a few files, or only the approach?
5. Should the star floor scale with piece size: very high for big pieces Puzzle depends on, lower for small pieces the agent can read in full? The floor itself is still open with Chaim.
6. When does a small focused repo beat a module cut out of a big one?

**Prior work to read**

- **LEGO** ([arXiv 2610.09079](https://arxiv.org/abs/2610.09079)): splits a request into capability-sized pieces and pulls 2 candidates for each, a working answer to "how big is a piece".
- **Software transplantation review** ([arXiv 2611.21630](https://arxiv.org/pdf/2611.21630)): the research on moving a piece out of one program into another; 88% of methods still need a person to find the piece.
- **Russ Cox, [Our Software Dependency Problem](https://research.swtch.com/deps)** (2019): a checklist for judging a dependency, and the case that copying a small part, with its notices, can beat depending on a whole package.
- **[Abdalkareem et al., FSE 2017](https://rabeabdalkareem.github.io/publications/4-Abdalkareem_FSE2017)**: 16.8% of 230,000+ npm packages were trivial, and only 45.2% of those had tests, so tiny packages are not automatically well tested.
- **Borrow and reuse-before-build:** practical rules on how much to reuse (a reuse budget; take vs borrow).

**How we'd answer:** label each piece in the test set as big or small and central or commodity, record whether its right answer came from a big or small repo and how much search it took, then see whether a simple rule predicts both.

## Order of work

Start with the test set and access, because they make every later choice measurable and show what free limits allow.

1. Build the test set (area 5) from Music Mapper and Archify, labelling each piece by size (area 6).
2. Run the access routes on that test set and log calls and coverage (area 1).
3. Pull quality signals for the candidates and settle the star floor (area 2).
4. Test reading orders and the sandbox for running code (area 3).
5. Write and test the decision rules and license record (area 4).
6. Rerun the test set end to end and compare with plain Claude Code.

## Questions for Chaim

- [ ] Should the 5,000-star floor apply to every repo, or scale with piece size and use, with exceptions for niche pieces?
- [ ] Which languages matter first: Swift for Music Mapper's Mac app, Python, JavaScript?
- [ ] Besides Archify, which repos do you already know were the right picks, for the test set?
- [ ] Where should Puzzle run: Claude Code on your Mac, or a cloud sandbox?
- [ ] Do you want to approve every piece, or only copies and adapts?

## Sources

- [GitHub REST API: search](https://docs.github.com/en/rest/search/search) (limits)
- [He et al., Six Million (Suspected) Fake Stars on GitHub, ICSE 2026](https://arxiv.org/html/2412.13459v2)
- [deps.dev API announcement](https://blog.deps.dev/api/)
- Repo star counts and licenses: GitHub API, Dec 14, 2026
- Earlier Puzzle research notes (research-notes.md in this channel's folder)

* [Russ Cox, Our Software Dependency Problem (2019)](https://research.swtch.com/deps)
* [Abdalkareem et al., Why Do Developers Use Trivial Packages? (FSE 2017)](https://rabeabdalkareem.github.io/publications/4-Abdalkareem_FSE2017)
