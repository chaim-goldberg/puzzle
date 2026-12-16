# Puzzle search run 1: free search routes against the test set

Dec 14, 2026 · research plan step 2 (area 1), scored against test-set.md (30 pieces).

## Bottom line

- **Best free method so far: two short GitHub searches per piece.** One plain search with 1 to 3 keywords, plus the same words with a 5,000-star floor sorted by stars. Together they put a known-good repo in the top 5 for **21 of 30 pieces**, for 2 API calls and about 800 tokens per piece.
- **Wording matters more than any filter.** Long, specific queries found the answer for only 12 of 30, because GitHub requires every word to appear in a repo's name, description or topics. Short queries found 20.
- **Web search found 17 of 30** but costs far more (about 6,000 tokens per piece) and is crowded with forks and copies: the original repo was often pushed below its own forks (beets, bullmq, KeyboardShortcuts, rich, next-auth).
- **Chaim's own pick, Archify, was found by GitHub search (#1) and missed by web search,** the same way the first demo search missed it on Dec 12.
- **The 5,000-star floor removes every right answer for 6 small pieces** and never hurts big ones. The short search with the floor found 0 of 10 small, focused pieces.
- **Decision (Chaim, Dec 14):** scale the floor by piece size. 5,000+ stars for big pieces, about 500 for small one-job pieces, plus activity and license checks.
- **Seven pieces were missed by every method.** In four of them the search returned a reasonable alternative (Remotion for video, pdfminer.six for PDFs, Milvus for vectors, ScreenToGif or Kap for recording), so the answer key is too narrow as much as the search is weak.

## Methods tried

| Method | What it is | Top-5 hits (of 30) | Calls per piece | Notes |
|---|---|---|---|---|
| A | GitHub repo search, long query (4 to 6 words), best match | 12 | 1 | Too strict: every word must match |
| B | A plus `stars:>=5000` | 10 | 1 | Returned **nothing at all** for 18 of 30 |
| C | A sorted by stars | 12 | 1 | Same hits as A |
| D | GitHub repo search, short query (1 to 3 words), best match | **20** | 1 | Best single method |
| E | D plus `stars:>=5000`, sorted by stars | 14 | 1 | Strong for big pieces, 0 of 10 small ones |
| D + E | Both, keep either | **21** | 2 | Recommended starting point |
| Web | One web search per piece ("best open source github library for …"), top 5 repos named in results | 17 | 1 search | Run by a helper agent; counts exact repos only, not forks |

All methods together: 23 of 30.

**By piece size (D + E vs web):** big standard 9 of 15 vs 7; big unusual 2 of 2 vs 1; small focused 7 of 10 vs 6; commodity 3 of 3 vs 3.

## Cost and limits observed

- **Calls:** 156 search calls over about 10 minutes, paced at one every 2.2 seconds to stay under GitHub's 30 searches a minute. No rate-limit errors.
- **Speed:** 0.4 to 0.7 seconds per call. The rate limit, not the API, sets the pace: a 30-piece plan with D + E takes about 2 minutes.
- **Tokens:** a raw search response is about 55 KB (roughly 14,000 tokens) if an agent reads it whole. Trimmed to name, stars, license and a short description for 10 results it's about 400 tokens. Puzzle should always trim.
- **Web search:** 30 searches took the helper about 80 seconds and about 185,000 tokens in total.
- **1,000-result cap:** 23 of 30 short queries matched more than 1,000 repos. It didn't matter here because only the top 10 were read, but it means you can't page through everything and filter locally; filters have to go in the query.
- **Renames:** prisma/prisma is now prisma/orm. Matching answers by name breaks on renames; use the repo's numeric ID.
- **This sandbox only:** reading a repo's details directly (README, files) was blocked here unless the repo is attached to the session; search worked. That's this environment, not a GitHub limit, but it's worth knowing if Puzzle runs in a cloud session.
- **Not tested:** GitMCP (it reads a repo you already know, it doesn't search for one), grep.app, Sourcegraph and ecosyste.ms (this session's network blocks them). No accounts were created.

## Per-piece results

Rank of the first known-good repo; "–" means not in the top 10, "(7)" means found at rank 7, outside the top 5. ★ marks Chaim's own pick.

| # | Size | A long | B long+floor | C long, by stars | D short | E short+floor | Web | What happened |
|---|---|---|---|---|---|---|---|---|
| 1a ★ | Big unusual | #1 | #1 | #1 | #3 | #1 | – | Archify #1 on precise wording; short query still top 3 |
| 1b | Big std | – | – | – | (9) | #3 | #1 | First query copied the repo's own wording, so it was rerun with plain wording (missed). Short query + floor: #3 behind trycua/cua |
| 1c | Big std | – | – | – | – | – | – | Never found: Recordly's description says 'polished demo videos', not 'screen recorder'. Search returned ScreenToGif, Kap, Screenity instead (recorders without auto-zoom) |
| 1d | Big std | – | – | – | – | – | – | Never found. Returned Remotion (79k), a strong alternative for this piece |
| 2a | Small | – | – | – | #2 | – | #2 | Only the short query found it (#2); the floor removes it (296 stars) |
| 2b | Small | – | – | – | #1 | – | #1 | Short query #1; floor removes it (2.0k). tinytag (843) also came up |
| 2c | Big std | – | – | – | – | – | #3 | GitHub missed it ('bpm' also matches business-process repos); web search found essentia |
| 2d | Big unusual | #1 | #1 | #1 | #1 | #1 | #2 | dejavu #1 every time |
| 2e | Small | #3 | – | #2 | #3 | – | #4 | rapidfuzz #3 behind fuzzywuzzy (GPL, superseded) and thefuzz; floor keeps only fuzzywuzzy |
| 2f | Big std | #1 | #1 | #1 | #1 | #1 | – | beets #1 every time on GitHub; web search only showed forks |
| 3a | Small | – | – | – | – | – | – | Missed everywhere. Ports like color-thief-py (1.1k) came up; floor search returned nothing |
| 3b | Big std | – | – | – | – | (7) | – | Short + floor found cytoscape.js at #7; also sigma.js, G6. Web search returned hobby music-graph apps |
| 3c | Big std | – | – | – | #1 | #2 | #2 | Short query found Sparkle #1 |
| 3d | Small | #1 | – | #1 | #1 | – | – | Found #1 without floor; floor removes it (2.7k) |
| 3e | Small | – | – | – | #1 | – | #2 | Short query found media-control #1; floor removes both answers |
| 4a | Big std | #2 | #1 | #1 | #1 | #2 | #5 | next-auth top 2; Better Auth never surfaced |
| 4b | Big std | #1 | #1 | #1 | #1 | #1 | – | prisma/orm #1 (repo renamed from prisma/prisma, so name matching must follow renames) |
| 4c | Big std | #1 | #1 | #1 | #2 | #1 | #4 | tiptap #1-2, with Slate and CKEditor |
| 4d | Big std | – | – | – | – | – | – | Missed. Returned rq (Python), Kue (abandoned), bee-queue (Node, 4k) |
| 4e | Big std | – | – | – | #1 | #1 | – | Short query found shadcn/ui #1; long query returned Headless UI |
| 5a | Small | #1 | #1 | #1 | – | – | #1 | Long query #1; 'cli framework' missed it |
| 5b | Commodity | #2 | #1 | #1 | #2 | #1 | #3 | tqdm top 2 |
| 5c | Commodity | – | – | – | #3 | #2 | #5 | Short query: tenacity #3 behind backoff |
| 5d | Commodity | – | – | – | #1 | #1 | #5 | Short query: rich #1 |
| 5e | Small | – | – | – | #1 | – | – | Short query #1; floor removes it (2.9k) |
| 6a | Small | – | – | – | – | – | – | Missed. Returned pdfminer.six and MinerU, both reasonable |
| 6b | Small | – | – | – | #1 | – | #1 | Short query found text-splitter #1 (646 stars); floor removes it, and LangChain's splitter module never shows as its own repo |
| 6c | Big std | – | – | – | (8) | (6) | – | qdrant at #6 behind Redis, Milvus, TiDB; Chroma never |
| 6d | Big std | #1 | #1 | #1 | #1 | #1 | #4 | #1 every time |
| 6e | Big std | #1 | #1 | #1 | #1 | #1 | #2 | markitdown #1 every time |

## What surprised me

1. **Fewer, plainer words win.** "bpm" in Python returned business-process tools; "audio tempo bpm detection" returned tiny repos; neither found librosa. An agent needs to try a couple of short phrasings per piece, not one precise sentence.
2. **Marketing descriptions hide repos.** Recordly never showed up for "screen recorder" because its description says "polished demo videos". Searching topics and README text (`in:readme`) is the next thing to test.
3. **Forks flood web search.** For several pieces the original repo was beaten by its own forks or copies. GitHub search ranks the original higher. Puzzle should drop forks and mirrors before ranking.
4. **The floor and small pieces don't mix.** Six small pieces have right answers only between 138 and 4,246 stars. A single 5,000 floor would push Puzzle toward big frameworks for jobs a 300-line library does better.
5. **Big frameworks hide their modules.** LangChain's text splitter never appears as its own result; search sees repos, not modules inside them. Finding a part inside a big repo needs code search or reading the repo, which is plan area 3.

## Fairness notes

- I wrote the queries knowing the answers. I kept them to words in the piece's description, and one query that copied a repo's own wording (1b) was thrown out and rerun. A fairer next run has a separate agent write queries from the piece text alone.
- 26 of 30 answers are my picks, so "hit" rates measure agreement with me as much as quality.

## Next steps this suggests

- Add a third short search per piece using topics and README text, and drop forks, then rerun.
- Score "acceptable alternatives" (Remotion, pdfminer.six, Milvus) separately from exact answers.
- Test a floor that scales with piece size, for example 5,000 for big pieces and about 500 for small ones, checked against activity and license.

## Files

- test-set.md: the 30 pieces and their answers.
- search-run-1/: raw results (run1.json, web.tsv, answers.tsv) and the scripts that produced them (testset.py, run_gh*.py, summarize.py).

## Appendix: queries used

| # | Long query (A, B, C) | Short query (D, E) |
|---|---|---|
| 1a | `codebase diagram walkthrough video` | `codebase diagram` |
| 1b | `agent control desktop app clicks` | `computer use` |
| 1c | `screen recorder auto zoom demo video` | `screen recorder` |
| 1d | `combine video clips code` | `programmatic video` |
| 2a | `musicbrainz api client language:python` | `musicbrainz language:python` |
| 2b | `audio metadata tags id3 flac language:python` | `audio metadata language:python` |
| 2c | `audio tempo bpm detection language:python` | `bpm language:python` |
| 2d | `audio fingerprinting recognition` | `audio fingerprinting` |
| 2e | `fuzzy string matching language:python` | `fuzzy matching language:python` |
| 2f | `music library manager musicbrainz tagger` | `music tagger` |
| 3a | `dominant color palette from image` | `color extraction` |
| 3b | `force directed graph visualization` | `graph visualization` |
| 3c | `macos app software update framework` | `macos updater` |
| 3d | `global keyboard shortcuts macos language:swift` | `keyboard shortcuts language:swift` |
| 3e | `macos now playing media info` | `now playing macos` |
| 4a | `authentication nextjs oauth language:typescript` | `authentication language:typescript` |
| 4b | `typescript orm database language:typescript` | `orm language:typescript` |
| 4c | `rich text editor framework` | `rich text editor` |
| 4d | `nodejs redis job queue` | `job queue redis` |
| 4e | `react ui components accessible tailwind` | `ui components react` |
| 5a | `cli python type hints language:python` | `cli framework language:python` |
| 5b | `progress bar language:python` | `progress bar language:python` |
| 5c | `retry backoff library language:python` | `retry language:python` |
| 5d | `terminal formatting tables color language:python` | `terminal formatting language:python` |
| 5e | `parse natural language dates language:python` | `date parser language:python` |
| 6a | `pdf text extraction language:python` | `pdf parser language:python` |
| 6b | `text splitter chunking embeddings` | `text splitter` |
| 6c | `vector database embeddings` | `vector database` |
| 6d | `sentence embeddings language:python` | `sentence embeddings language:python` |
| 6e | `convert documents to markdown` | `document markdown` |