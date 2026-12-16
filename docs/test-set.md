# Puzzle test set v1

Dec 14, 2026 · built for the research plan's step 1 (areas 5 and 6). Results of the first search run are in search-run-1.md.

## What this is

Six plans, 30 pieces, each with the repo (or repos) that a good search should surface. Every later choice about search, filters and the star floor gets scored against this list instead of guessed.

**Ground truth is thin.** Only one answer is Chaim's own pick: Archify for the demo (he found it by hand on Dec 12, and the first demo search missed it). Three are research picks he saw on Dec 13 but didn't confirm. The other 26 are Claude's picks of well-known, widely used repos: plausible, not proven. Treat a "miss" on those as "search didn't return the repo I expected", not "search failed".

**Sizes** follow plan area 6: Big, standard (an obvious leader exists) · Big, unusual (few direct matches) · Small, focused (one job, readable in full) · Commodity helper (a standard package does it).

Counts: 15 big standard, 2 big unusual, 10 small focused, 3 commodity.

Stars and licenses from GitHub's search API on Dec 14, 2026. "NOASSERTION" means GitHub couldn't read the license from the repo, which is common and is why the plan calls for a license tool rather than trusting this field.

### Plan 1: Music Mapper demo video

| # | Piece (what the agent is told) | Size | Known-good answer(s) | Stars, license | Clears 5,000 | Who picked it |
|---|---|---|---|---|---|---|
| 1a | Turn a codebase into a captioned diagram walkthrough video | Big, unusual | tt-a1i/archify | 109.8k, Apache-2.0 | Yes | **Chaim** |
| 1b | Let a coding agent click through and control a desktop app | Big, standard | vercel-labs/agent-desktop | 29.0k, Apache-2.0 | Yes | Research pick, shown to Chaim |
| 1c | Record the screen with auto-zoom and export a polished demo video | Big, standard | webadderallorg/recordly | 38.4k, AGPL-3.0 | Yes | Research pick, shown to Chaim |
| 1d | Join video clips and a title card into one video from code | Big, standard | heygen-com/hyperframes | 102.2k, Apache-2.0 | Yes | Research pick, shown to Chaim |

### Plan 2: Music Mapper engine (Python)

| # | Piece (what the agent is told) | Size | Known-good answer(s) | Stars, license | Clears 5,000 | Who picked it |
|---|---|---|---|---|---|---|
| 2a | Query the MusicBrainz API from Python | Small, focused | alastair/python-musicbrainzngs | 0.3k, NOASSERTION | **No** | Claude's pick |
| 2b | Read and write audio file tags (ID3, MP4, FLAC) | Small, focused | quodlibet/mutagen | 2.0k, GPL-2.0 | **No** | Claude's pick |
| 2c | Detect a song's tempo (BPM) from audio | Big, standard | librosa/librosa; aubio/aubio; MTG/essentia | 10.1k, ISC; 3.8k, GPL-3.0; 3.8k, AGPL-3.0 | Yes | Claude's pick |
| 2d | Fingerprint audio to find where one song samples another | Big, unusual | worldveil/dejavu; acoustid/chromaprint | 6.8k, MIT; 1.4k, NOASSERTION | Yes | Claude's pick |
| 2e | Fuzzy-match artist and track names across sources | Small, focused | rapidfuzz/RapidFuzz | 4.2k, MIT | **No** | Claude's pick |
| 2f | Reference design: a music library manager that tags from MusicBrainz | Big, standard | beetbox/beets | 16.1k, MIT | Yes | Claude's pick |

### Plan 3: Music Mapper Mac app (Swift)

| # | Piece (what the agent is told) | Size | Known-good answer(s) | Stars, license | Clears 5,000 | Who picked it |
|---|---|---|---|---|---|---|
| 3a | Pull accent colors from album artwork | Small, focused | lokesh/color-thief; jathu/UIImageColors; indragiek/DominantColor | 13.7k, MIT; 3.3k, MIT (archived); 1.0k, MIT | Yes | Claude's pick |
| 3b | Interactive graph view of artist and sample relationships | Big, standard | d3/d3; cytoscape/cytoscape.js; vasturiano/force-graph | 114.1k, ISC; 11.3k, MIT; 2.2k, MIT | Yes | Claude's pick |
| 3c | Auto-update a Mac app shipped outside the App Store | Big, standard | sparkle-project/Sparkle | 10.1k, NOASSERTION | Yes | Claude's pick |
| 3d | User-set global keyboard shortcuts in a Mac app | Small, focused | sindresorhus/KeyboardShortcuts | 2.7k, MIT | **No** | Claude's pick |
| 3e | Read what's playing in Apple Music on macOS | Small, focused | ungive/media-control; kirtan-shah/nowplaying-cli | 0.1k, no license; 0.3k, GPL-3.0 | **No** | Claude's pick |

### Plan 4: SaaS web app (TypeScript)

| # | Piece (what the agent is told) | Size | Known-good answer(s) | Stars, license | Clears 5,000 | Who picked it |
|---|---|---|---|---|---|---|
| 4a | Sign-in with email and Google for a Next.js app | Big, standard | better-auth/better-auth; nextauthjs/next-auth | 31.1k, MIT; 28.4k, ISC | Yes | Claude's pick |
| 4b | Type-safe database layer for TypeScript | Big, standard | prisma/orm; drizzle-team/drizzle-orm | 47.8k, Apache-2.0; 36.6k, Apache-2.0 | Yes | Claude's pick |
| 4c | Rich text editor component | Big, standard | ueberdosis/tiptap | 39.3k, MIT | Yes | Claude's pick |
| 4d | Background job queue on Redis for Node | Big, standard | taskforcesh/bullmq | 9.7k, MIT | Yes | Claude's pick |
| 4e | Accessible copy-paste UI components for React | Big, standard | shadcn-ui/ui | 130.6k, MIT | Yes | Claude's pick |

### Plan 5: Python command-line data tool

| # | Piece (what the agent is told) | Size | Known-good answer(s) | Stars, license | Clears 5,000 | Who picked it |
|---|---|---|---|---|---|---|
| 5a | Build a CLI from Python type hints | Small, focused | fastapi/typer | 20.7k, MIT | Yes | Claude's pick |
| 5b | Progress bars for loops | Commodity helper | tqdm/tqdm | 31.4k, NOASSERTION | Yes | Claude's pick |
| 5c | Retry failed calls with backoff | Commodity helper | jd/tenacity | 8.8k, Apache-2.0 | Yes | Claude's pick |
| 5d | Pretty tables and colored output in the terminal | Commodity helper | Textualize/rich | 58.1k, MIT | Yes | Claude's pick |
| 5e | Parse human dates like 'next Tuesday' | Small, focused | scrapinghub/dateparser | 2.9k, BSD-3-Clause | **No** | Claude's pick |

### Plan 6: Document Q&A app (RAG)

| # | Piece (what the agent is told) | Size | Known-good answer(s) | Stars, license | Clears 5,000 | Who picked it |
|---|---|---|---|---|---|---|
| 6a | Extract text from PDF files | Small, focused | py-pdf/pypdf; pymupdf/PyMuPDF | 10.3k, NOASSERTION; 11.3k, AGPL-3.0 | Yes | Claude's pick |
| 6b | Split long text into chunks for embeddings | Small, focused | benbrandt/text-splitter; langchain-ai/langchain | 0.6k, MIT; 150.8k, MIT | Yes | Claude's pick |
| 6c | Local vector database for embeddings | Big, standard | chroma-core/chroma; qdrant/qdrant | 29.9k, Apache-2.0; 36.0k, Apache-2.0 | Yes | Claude's pick |
| 6d | Turn sentences into embeddings | Big, standard | huggingface/sentence-transformers | 19.4k, Apache-2.0 | Yes | Claude's pick |
| 6e | Convert PDF, Word and slides to Markdown | Big, standard | microsoft/markitdown; docling-project/docling | 201.6k, MIT; 71.9k, MIT | Yes | Claude's pick |

## What the table already shows about the 5,000-star floor

Six pieces have no known-good answer above 5,000 stars: 2a, 2b, 2e, 3d, 3e and 5e. All six are small, focused pieces (a MusicBrainz client, audio tags, fuzzy matching, Mac shortcuts, now-playing info, date parsing). The big pieces all clear it easily. That is a first data point for scaling the floor by piece size.

**Decision (Chaim, Dec 14):** the floor now scales with piece size. Big pieces keep 5,000+ stars; small one-job pieces (small focused and commodity helpers) need about 500 stars plus recent activity and a usable license. Under that rule, 4 of the 6 small pieces above keep an answer. Two still fall below 500: 2a (musicbrainzngs, 296 stars) and 3e (both now-playing tools, about 100 and 300 stars), so niche pieces like these may need an exception or a hand-picked answer.

Licenses matter too: several right answers are GPL or AGPL (mutagen, aubio, essentia, PyMuPDF, Recordly, nowplaying-cli), so they'd be "depend on it" or "reference only", not "copy".

## Gaps to fill

- More of Chaim's own picks. Any repo he has already chosen for Music Mapper or another build makes the set more trustworthy.
- Pieces from Music Mapper's actual code (the engine is mostly Python standard library, so its real "answers" may be "build it" more often than "reuse").
- A few pieces where the right answer is "build it, nothing fits", to test that Puzzle doesn't force a bad match.

## Source data

The test set as code is search-run-1/testset.py.
