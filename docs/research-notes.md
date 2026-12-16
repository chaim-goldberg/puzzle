# Puzzle research notes (raw)

Started Dec 13, 2026 from report 1 (puzzle/report-1-deep-research.pdf). Processed write-up lives on the Notion Puzzle page.
Tags: [V] = verified by me today at the source; [R] = report's claim, not re-checked; [I] = my inference.

## 1. Report check (stats from GitHub search API, Dec 13 2026)

| Repo | Stars | License | Last push | Notes |
|---|---|---|---|---|
| shimo4228/search-first | 4 | MIT | 2026-11-13 | [V] Current description: adopt a candidate / adopt one piece / build, writes dated sourced report. Older stored README copy (Sep) used Adopt/Extend/Compose/Build, so labels changed over time. No plan decomposition, no source reading or copying described. Report's "May 20 release" is outdated; repo pushed Nov 13. |
| r14dd/patent | 570 | Apache-2.0 (GitHub detection); README says MIT OR Apache-2.0 | 2026-12-07 | [V] Rust CLI/TUI, 19 sources, local embeddings, Open/Crowded/Saturated verdict, JSON output, library crate. Whole-idea level; no decomposition, no reuse advice, no MCP. Report correct. |
| scodge-24/cba-searching | 4 | none (no LICENSE file) | 2026-06-09 | [V] Report said recent late-2026 activity: wrong, quiet since June. README says tested only once, on itself. Reads docs/manifests, not code line by line. No license = can't legally copy it. |
| haveard/spec-kit-decompose | 3 | MIT | 2026-05-19 | [V] PRD -> dependency-ordered feature map (.specify/decompose/feature-map.md), Feature 000 = shared infra. No external search. Report correct; license now known (MIT). |
| LpcPaul/tool-scout-skill | 1 | MIT | 2026-05-30 | [V stats] |
| will702/find-repo | 2 | MIT | 2026-09-13 | [V stats] report said 0 stars |
| bendrucker/claude (prior-art skill) | 18 | MIT | 2026-12-13 | [V stats] whole repo |
| ghspain/github-build-or-reuse | 3 | MIT | 2026-12-10 | [V] Notion said 0 stars; now 3, active |
| github/github-mcp-server | 35.2k | MIT | 2026-12-11 | [V] |
| exa-labs/exa-mcp-server | 5.3k | MIT | 2026-12-13 | [V] Exa API itself is a paid service (free tier not checked) |
| context4ai/sourcegraph | 2 | MIT | 2026-12-11 | [V] |
| GitMCP | report cited jzumwalt/git-mcp | | | [I] the well-known GitMCP is idosal/git-mcp: 8.6k, Apache-2.0, last push 2026-05-08 [V]. Report likely pointed at a different/fork project. |
| Sourcegraph MCP, Morph WarpGrep, Grep by Vercel, Greptile | commercial/hosted | | | [R] not re-checked |
| Research papers (AthenaRec, RepoCoder, Repoformer, DraCo, CatCoder, TraceDev, github-repo-research...) | | | | [R] not re-checked; all repository-local or project-level, none do end-to-end reuse |

## 2. What the report missed

### Biggest miss: LEGO / CodeFace paper [V]
- "Large-Scale Repository Engineering via Agent-Native Reusable Code Primitives", Jin, Kuang, Yu, Wang, Wu, Haohan Wang (UIUC). arXiv 2610.09079 (Oct 2026). https://arxiv.org/abs/2610.09079
- Decomposes a request into capability requirements -> retrieves top-2 candidate "code primitives" per requirement from a library (CodeFace, 1,424 entries: 871 mined from GitHub repos, 343 from verified runs, 210 web-sourced) -> each candidate judges its own relevance -> compatible ones are activated and rewrite themselves for the target -> integrated with task code -> run against tests, revise up to 5 rounds, re-activating only the implicated primitives.
- Each primitive bundles implementation, interface contract, dependencies, tests and provenance.
- Results: best backbone 0.318 -> 0.513 with LEGO (+61%); helps all 13 backbones; beats OpenHands and Claude Code by ~56-57% with matched models. Key finding for Puzzle: ADAPTED pieces beat retrieved code used only as context AND beat code vendored unchanged.
- Small model (GPT-OSS-20B) for adaptation kept 95% of score at 24% lower cost -> supports "save tokens".
- No code repo for LEGO/CodeFace named; only benchmark inventory released. Companion paper 2611.07461 ("The Last Mile to the Real World", same lab) mentions a heelo.dev platform + MCP server; whether that is a product is unverified (search found nothing).
- Difference from Puzzle [I]: curated pre-mined library, not live GitHub search per project; research system, not a tool he can use; license gating not described (provenance is stored).

### Agent skills close to Puzzle's decision step [V]
- lagebattoo/borrow-skill ("Borrow", 借物): 1 star, MIT, v0.1.1, pushed 2026-09-21. Codex skill. Breaks a feature into capabilities and assigns ADOPT / ADAPT / BUILD to each, with a reuse budget (Conservative -> Maximum Reuse), writes REUSE_PLAN.md and AGENTS.md rules for the implementing agent. No built-in search ("uses whatever research tools the host agent has"), doesn't read candidate source, no license/provenance process. Evaluated only on synthetic projects. Closest skill to Puzzle's per-piece decision model.
- AstralEX1/reuse-first: 0 stars, MIT, pushed 2026-12-06. Reuse / Adapt / Compose / Build verdict. Script queries GitHub, npm/registries, Hugging Face, fal.ai, skills.sh, MCP Registry, 21st.dev, shadcn, n8n templates, Show HN in parallel. "Adapt only if license allows." One verdict per need, no plan decomposition.
- mmm-05610/component-reuse: 0 stars, MIT, pushed 2026-10-01. "Source-backed open-source component research and reuse, with user-guided selection and authorized validation." Page not read (fetch service limit); description only.

### Possible foundations (>= 1,000 stars, free) [V stats]
- github/spec-kit 155k MIT; Fission-AI/OpenSpec 77k MIT: plan/spec formats to decompose from.
- upstash/context7 66k MIT: up-to-date library docs for agents.
- github/github-mcp-server 35k MIT; or plain gh CLI search API: GitHub repo/code search.
- idosal/git-mcp 8.6k Apache-2.0: read any public repo's docs/code.
- sourcebot-dev/sourcebot 4.1k MIT; sourcegraph/zoekt 2.1k Apache-2.0: self-hosted code search later.
- vercel-labs/opensrc 3.1k Apache-2.0: fetch npm package source for agents.
- aboutcode-org/scancode-toolkit 2.7k (Apache-2.0 code; GitHub shows NOASSERTION): license/copyright detection on the assembled result.
- bgauryy/octocode 984 MIT: code research MCP across GitHub; just under his 1k bar.
- SCANOSS (snippet-level open source match detection; scanoss.py 43 stars, MIT) and SemClone/mcp-semclone (2 stars) as compliance-check ideas.

## 3. Licensing notes [I unless noted; not legal advice]
- No license => all rights reserved; GitHub ToS lets people view/fork on GitHub only. Treat as inspire-only.
- Copyright protects expression, not ideas/algorithms/architecture (US 17 USC 102(b)). Reading code to learn the approach and writing your own is generally fine; close line-by-line paraphrase can still be a derivative work.
- MIT/BSD/ISC: copy + modify OK; keep copyright + license notice.
- Apache-2.0: same + keep NOTICE file + mark modified files; includes patent grant. Compatible with GPLv3, not GPLv2.
- MPL-2.0: file-level copyleft; copied MPL files stay MPL (keep as separate files), rest of project can be any license.
- LGPL: OK as a library dependency; copying its code into yours pulls in LGPL terms.
- GPL-2.0/3.0: copying or adapting makes the combined work GPL when distributed. Fine privately; publishing counts as distribution.
- AGPL-3.0: like GPL plus users of a network service get source rights.
- Stack Overflow snippets: CC BY-SA (attribution + share-alike).
- Obligations mostly trigger on distribution; a public GitHub repo or shipped app is distribution.
- Per-file headers can differ from root LICENSE (vendored dirs, subprojects): check per file.
- Ledger fields per piece: component, source repo URL, commit SHA, file paths + line ranges, SPDX license (root and file), copyright line, mode (depend/copy/adapt/inspire), modified y/n, date. Emit THIRD_PARTY_NOTICES from it.

## 4. Search log
- WebSearch: agent skill decompose plan + reuse per component -> found reuse-first, component-reuse, borrow-skill.
- WebSearch: LLM agent software reuse papers 2026 -> LEGO (2610.09079), Last Mile (2611.07461), SeeRepo (not relevant: repo visualization for SWE-bench).
- WebSearch: license compliance MCP / snippet detection -> mcp-semclone, SCANOSS, JFrog snippet detection, FOSSA AI coding guardrails (commercial).
- Could not read: mmm-05610/component-reuse page (fetch limit).

## 5. Report 2 check (AI Code Assembly Prior Art, ~6,400 words), Dec 13 2026

Stats from GitHub search API today [V]:
| Repo | Stars | License | Last push | vs report 2 |
|---|---|---|---|---|
| Ai-Eastern/reuse-before-build | 100 | MIT | 2026-10-11 | Correct (its table's "1001" is the footnote 1 glued on). Take / Borrow / Build / Blocked / Needs approval. Local-first; GitHub only for a remaining gap; pins version and reads manifest, license, implementation, one test before recommending. No inspiration lane, no formal decomposition, no assembly [V README]. Most-starred skill in this niche; report 1 missed it. |
| Emanuelel/dont-reinvent | 40 | MIT | 2026-08-28 | correct; Free/Build/Buy |
| bgorzelic/repohunter | 1 | MIT | 2026-12-08 | correct; GO/MAYBE/SKIP + integration plan, license/resale screen; integration builder unshipped [R] |
| ShanedevPro/dont-reinvent-the-wheel-skill | 2 | MIT | 2026-05-28 | correct |
| 1-dcjiang/reuse-before-build | 2 | MIT | 2026-11-25 | license now known (MIT) |
| weeee4/search-before-code | 1 | MIT | 2026-08-31 | repo exists, MIT |
| QuantaAlpha/RepoMaster | 560 | none detected | 2025-11-05 | no license detected on the code repo => not reusable as code; no push in ~13 months |
| gotalab/cc-sdd | 3,803 | MIT | 2026-10-22 | report said stars unverified; it clears his 1k bar |
| jfc43/MARS | 47 | MIT | 2026-05-19 | |
| ai-tools-all/grep_app_mcp | 80 | none | 2025-07-07 | stale |
| najva-ai/sourcegraph-mcp | 42 | MIT | 2025-11-25 | |
| kumarganduri/legwork | 5 | MIT | 2026-11-15 | |
| rotinoM0/ai-opensource-finder | 0 | MIT | 2026-08-26 | |
| regenrek/deepwiki-mcp | 1,395 | MIT | 2026-11-22 | report called it discontinued; still pushed in Nov (status not checked further) |
| teambit/bit | 18.5k | NOASSERTION (Apache-2.0 per report) | 2026-12-03 | ok |
| Muvon/octocode | 531 | Apache-2.0 | 2026-12-05 | separate local indexer, as report says |

Papers [V at arXiv]:
- RepoMaster (arXiv 2505.21577, NeurIPS 2025): GitTaskBench pass rate 62.96% vs OpenHands 24.07%, 154k vs 3,094k tokens (~95% fewer) with Claude 3.5. Note: the 95% is versus another agent on repo-using tasks, not "reuse vs no reuse".
- RepoReuse, "Do Coding Agents Reuse Existing Code or Reinvent the Wheel?" (arXiv 2609.35357, Sep 28 2026): 3,000-turn audit; by turn 5, 50.8% of task chains have duplicated logic; pass rates barely move so they hide it. Report's 83.9%->69.1% figure not seen in abstract [R].
- Automated Software Transplantation SLR (arXiv 2611.21630, UCL: Songpetchmongkol, Barr, Harman, Sarro, Petke): 46 publications / 27 approaches (report said "246 candidate papers", probably the screening count [I]). 93% automate adaptation; 88% need an engineer to locate the "organ" manually; 48% rely on external validation. Open problem = finding the right piece = Puzzle's search step [I].
- Thaler v. Perlmutter: cert denied early March 2026 [V via SCOTUS docket 25-449 + law-firm notes]. Pure AI output not copyrightable in US.
- Not re-checked [R]: ToolRosetta (2603.09290), AllianceCoder (2503.20589), A3-CodGen, RACG survey, FeatLens, LLM library versions/CVE study (2605.06279), VEX-Bench.

Report 2 problems:
- Crowdbotics claim cites a defence article about "AI killer robots" (its ref 9): wrong citation. Crowdbotics as curated-module assembler is plausible via G2 refs but unverified by me.
- Its table glues footnote numbers onto stars (1001, 9848, 8043 etc.).

Agreement between reports: no integrated tool; retrieval layer is mature; least-covered = plan -> per-piece GitHub match -> copy/adapt/inspire decision -> license-checked assembly. Both say licensing should be a design constraint.
Differences: closest open-source match (R1 search-first 4 stars; R2 reuse-before-build 100 stars — R2 is right on adoption). R1 says no commercial analogue; R2 names Crowdbotics + Bit/Hope AI (curated catalogs, not public GitHub). R2 adds clean-room split for "inspiration" and deterministic license tools instead of LLM license claims.
Neither found: LEGO/CodeFace (UIUC, arXiv 2610.09079), Borrow skill, reuse-first.
