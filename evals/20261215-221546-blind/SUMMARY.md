# Eval: blind

2026-12-16T03:25:00+00:00 · fixture `testset.yaml` · 30 pieces · **blind queries (LLM wrote them from the title)**

Fused = rank in the single fused list the pipeline uses. Union = search-run-1's metric (good repo in the top 5 of any one strategy query). Calls are what a cold run makes (cached responses included); tokens = trimmed bytes / 4. Seconds = this run's wall time (near 0 when cached); est. cold s/piece = searches at the 27/min limit + ~0.4 s per other call.

| Set | Strategies | Top-1 | Top-5 fused | Top-10 | Union top-5 | vs run-1 (union) | Acceptable top-5 | Good or acc. top-5 | Calls/piece (search) | Tokens/piece | Seconds | Est. cold s/piece |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **A** | A | 1 | 1 | 1 | 1 | 12 → 1 | 0/5 | 1 | 1.0 (1.0) | 277 | 66.3 | 2.2 |
| **B** | B | 1 | 1 | 1 | 1 | 10 → 1 | 0/5 | 1 | 1.0 (1.0) | 1 | 65.3 | 2.2 |
| **C** | C | 1 | 1 | 1 | 1 | 12 → 1 | 0/5 | 1 | 1.0 (1.0) | 288 | 66.8 | 2.2 |
| **D** | D | 8 | 11 | 14 | 11 | 20 → 11 | 2/5 | 13 | 1.0 (1.0) | 434 | 37.8 | 2.2 |
| **E** | E | 9 | 11 | 12 | 11 | 14 → 11 | 2/5 | 13 | 1.0 (1.0) | 169 | 50.7 | 2.2 |
| **DE** | D + E | 12 | 16 | 16 | 15 | 21 → 15 | 2/5 | 17 | 2.0 (2.0) | 603 | 0.2 | 4.4 |
| **DE-scaled** | D + E-scaled | 12 | 16 | 16 | 15 | – | 2/5 | 17 | 2.0 (2.0) | 657 | 21.8 | 4.4 |
| **lean** | D + E-scaled + alt + awesome | 13 | 19 | 22 | 24 | – | 2/5 | 20 | 11.87 (3.37) | 1501 | 80.5 | 10.9 |
| **puzzle** | D + E-scaled + alt + topic + awesome + npm | 15 | 19 | 23 | 26 | – | 2/5 | 20 | 15.03 (5.37) | 2464 | 61.3 | 15.8 |

## By size class (top-5 fused / union top-5 / n)

| Set | big_standard | big_unusual | small_focused | commodity |
|---|---|---|---|---|
| **A** | 1 / 1 / 15 | 0 / 0 / 2 | 0 / 0 / 10 | 0 / 0 / 3 |
| **B** | 1 / 1 / 15 | 0 / 0 / 2 | 0 / 0 / 10 | 0 / 0 / 3 |
| **C** | 1 / 1 / 15 | 0 / 0 / 2 | 0 / 0 / 10 | 0 / 0 / 3 |
| **D** | 4 / 4 / 15 | 1 / 1 / 2 | 4 / 4 / 10 | 2 / 2 / 3 |
| **E** | 7 / 7 / 15 | 2 / 2 / 2 | 0 / 0 / 10 | 2 / 2 / 3 |
| **DE** | 8 / 7 / 15 | 2 / 2 / 2 | 4 / 4 / 10 | 2 / 2 / 3 |
| **DE-scaled** | 8 / 7 / 15 | 2 / 2 / 2 | 4 / 4 / 10 | 2 / 2 / 3 |
| **lean** | 10 / 12 / 15 | 2 / 2 / 2 | 5 / 8 / 10 | 2 / 2 / 3 |
| **puzzle** | 10 / 13 / 15 | 2 / 2 / 2 | 5 / 8 / 10 | 2 / 3 / 3 |

## Per piece (fused rank; `(7)` = rank 6-10; `u3` = union-only hit at 3; `+alt` = acceptable alternative in top 5)

| Piece | Size | A | B | C | D | E | DE | DE-scaled | lean | puzzle | Top 3 of last set |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1a | big_unusual | – | – | – | – | #1 | #4 | #4 | #4 | #4 | algorithm-visualizer/algorithm-visualizer, motion-canvas/motion-canvas, terkelg/awesome-creative-coding |
| 1b | big_standard | – | – | – | (9) | #3 | #1 | #1 | #1 | #1 | vercel-labs/agent-desktop, trycua/cua, iFurySt/open-computer-use |
| 1c | big_standard | – | – | – | – +alt | – +alt | – +alt | – +alt | – +alt | – u3 +alt | NickeManarin/ScreenToGif, wulkano/Kap, alyssaxuu/screenity |
| 1d | big_standard | – | – | – | – | – | – | – | #2 | #1 | heygen-com/hyperframes, iraj-jelo/srtmerger, jordicenzano/hls-trimming-frame-accuracy |
| 2a | small_focused | – | – | – | – | – | – | – | – u2 | – u2 | beetbox/beets, DevMatei/make-a-wrapped, Julian/txmusicbrainz |
| 2b | small_focused | – | – | – | – | – | – | – | #5 | #5 | tinytag/tinytag, metabrainz/picard, puddletag/puddletag |
| 2c | big_standard | – | – | – | – | – | – | – | – | – | scaperot/the-BPM-detector-python, libraz/bpm-detector, ultralytics/ultralytics |
| 2d | big_unusual | – | – | – | #1 | #1 | #1 | #1 | #1 | #1 | worldveil/dejavu, dpwe/audfprint, mimbres/neural-audio-fp |
| 2e | small_focused | – | – | – | #3 | – | #3 | #3 | #1 | #1 | rapidfuzz/RapidFuzz, seatgeek/fuzzywuzzy, seatgeek/thefuzz |
| 2f | big_standard | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | beetbox/beets, metabrainz/picard, Marekkon5/onetagger |
| 3a | small_focused | – | – | – | #1 | – | #1 | #1 | #1 | #1 | jathu/UIImageColors, indragiek/DominantColor, gkye/ComplimentaryGradientView |
| 3b | big_standard | – | – | – | – | – | – | – | – | – | philackm/ScrollableGraphView, AAChartModel/AAChartKit-Swift, thejacedev/Noteriv |
| 3c | big_standard | – | – | – | – | – | – | – | (8) u1 | (9) u1 | electron-userland/electron-builder, ravibpatel/AutoUpdater.NET, chengffei/uptick |
| 3d | small_focused | – | – | – | #1 | – | #1 | #1 | #1 | #1 | sindresorhus/KeyboardShortcuts, soffes/HotKey, Clipy/Magnet |
| 3e | small_focused | – | – | – | – | – | – | – | – | – | kushagrasinghx/BitChord, Musish/Musish, ivanvorobei/SPStorkController |
| 4a | big_standard | – | – | – | (7) | #3 | #1 | #1 | #1 | #1 | nextauthjs/next-auth, supabase/supabase, appwrite/appwrite |
| 4b | big_standard | – | – | – | #1 | #1 | #1 | #1 | #1 | #1 | prisma/orm, typeorm/typeorm, mikro-orm/mikro-orm |
| 4c | big_standard | – | – | – | #2 | #1 | #1 | #1 | #2 | #1 | ueberdosis/tiptap, wangeditor-team/wangEditor, slab/quill |
| 4d | big_standard | – | – | – | – | – | – | – | (8) u2 | (8) u2 | actionhero/node-resque, felixmosh/bull-board, graphile/worker |
| 4e | big_standard | – | – | – | – | #1 | #3 | #3 | #2 | #2 | styled-components/styled-components, shadcn-ui/ui, mantinedev/mantine |
| 5a | small_focused | – | – | – | – | – | – | – | (7) u2 | (8) u2 | httpie/cli, yt-dlp/yt-dlp, pallets/click |
| 5b | commodity | – | – | – | #2 | #1 | #1 | #1 | #1 | #1 | tqdm/tqdm, rsalmei/alive-progress, verigak/progress |
| 5c | commodity | – | – | – | – | – | – | – | – | – u1 | litl/backoff, h2non/riprova, inyutin/aiohttp_retry |
| 5d | commodity | – | – | – | #1 | #1 | #1 | #1 | #1 | #1 | Textualize/rich, leviathan0992/Pylsy, urwid/urwid |
| 5e | small_focused | – | – | – | #1 | – | #1 | #1 | #1 | #1 | scrapinghub/dateparser, bear/parsedatetime, akoumjian/datefinder |
| 6a | small_focused | – | – | – | – | – | – | – | – u5 | (10) u4 | CatchTheTornado/text-extract-api, davidadamojr/TextRank, ahmedkhemiri95/PDFs-TextExtract |
| 6b | small_focused | – | – | – | – | – | – | – | – | – | campusx-official/langchain-text-splitters, huggingface/transformers, mediacloud/sentence-splitter |
| 6c | big_standard | – | – | – | (8) +alt | (6) +alt | #4 | #4 | #4 | #3 | alibaba/zvec, milvus-io/milvus, qdrant/qdrant |
| 6d | big_standard | – | – | – | – | – | – | – | #1 | #1 | huggingface/sentence-transformers, shibing624/text2vec, jtibshirani/text-embeddings |
| 6e | big_standard | – | – | – | #1 | #1 | #1 | #1 | #1 | #1 | microsoft/markitdown, pymupdf/PyMuPDF, datalab-to/marker |

## Answer resolution

- renamed (matched by id): prisma/prisma → prisma/orm

## Blind queries

| Piece | short | long | alternates | topics | strict |
|---|---|---|---|---|---|
| 1a | code visualization | codebase to diagram explainer video generator | code to video, codebase diagram, architecture diagram | code-visualization, video-generation | False |
| 1b | computer use | AI agent desktop app GUI automation | desktop automation, gui agent, mcp desktop | computer-use, gui-automation | False |
| 1c | screen recorder | screen recorder with automatic zoom effects | auto zoom, screen studio, demo video | screen-recorder, screen-recording | False |
| 1d | video concatenate | concatenate video clips with title card | video editor, merge videos, video stitching | video-editing, ffmpeg | False |
| 2a | musicbrainz api | Python MusicBrainz API client library | musicbrainz client, musicbrainz python, music metadata api | musicbrainz, music-metadata | True |
| 2b | audio tags | read write audio metadata tags | id3 tagger, music metadata, audio metadata | id3, audio-metadata | True |
| 2c | bpm detection | audio tempo beat detection library | tempo estimation, beat tracking, bpm detector | bpm-detection, beat-tracking | True |
| 2d | audio fingerprint | audio fingerprinting to detect song samples | audio fingerprinting, sample detection, music recognition | audio-fingerprinting, music-information-retrieval | True |
| 2e | fuzzy matching | fuzzy string matching for music metadata | string similarity, fuzzy match, name matching, record linkage | fuzzy-matching, string-matching | True |
| 2f | music tagger | music library manager MusicBrainz tagging | musicbrainz tagger, music organizer, audio tagger | musicbrainz, music-library | False |
| 3a | dominant color | extract dominant colors from album artwork image | color palette, image colors, color extraction | color-palette, dominant-colors | True |
| 3b | graph view | interactive node graph visualization for macOS | graph visualization, node graph, force directed graph | graph-visualization, force-directed-graph | True |
| 3c | auto updater | macOS app automatic update framework | software update, app updater, update framework | sparkle, auto-update | False |
| 3d | global shortcut | macOS global keyboard shortcut recorder library | keyboard shortcuts, hotkey, shortcut recorder | keyboard-shortcuts, macos | True |
| 3e | apple music | macOS Apple Music now playing track | now playing, music scripting bridge, itunes macos | apple-music, macos | False |
| 4a | nextjs auth | Next.js authentication with email and Google | nextjs login, google oauth, next auth, email login | nextjs, authentication | True |
| 4b | typescript orm | type-safe SQL database ORM for TypeScript | query builder, orm, database client, sql toolkit | orm, query-builder | True |
| 4c | rich text editor | react rich text editor component | wysiwyg editor, text editor, markdown editor | rich-text-editor, wysiwyg | True |
| 4d | job queue | redis background job queue node | redis queue, task queue, background jobs | job-queue, redis | True |
| 4e | react components | accessible copy-paste React UI components | react ui, ui components, component library | react-components, accessibility | True |
| 5a | python cli | generate command line interface from type hints | cli generator, argparse type hints, command line parser | cli, type-hints | True |
| 5b | progress bar | python progress bar for loops | progressbar, loop progress, progress meter | progress-bar, progressbar | True |
| 5c | retry backoff | python retry decorator with exponential backoff | retry, exponential backoff, retrying | retry, backoff | True |
| 5d | terminal tables | pretty tables and colored terminal output | rich text terminal, ascii table, terminal colors | terminal, cli | True |
| 5e | date parser | natural language date parsing library | natural language date, human date, date parsing | date-parser, natural-language-processing | True |
| 6a | pdf text extraction | extract text from PDF files python | pdf parser, pdf to text, pdf reader | pdf-parser, pdf-extraction | True |
| 6b | text splitter | split long text into chunks | text chunking, document chunker, chunk text | text-splitter, chunking | True |
| 6c | vector database | local embedded vector database for embeddings | vector store, embedding database, vector search | vector-database, embeddings | False |
| 6d | text embeddings | sentence embedding model python library | sentence embeddings, sentence transformers, embedding model | sentence-embeddings, embeddings | True |
| 6e | document to markdown | convert PDF Word PowerPoint files to markdown | pdf to markdown, docx to markdown, document converter | markdown, document-conversion | True |
