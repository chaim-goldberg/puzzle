# Eval: tuned

2026-12-16T03:15:38+00:00 · fixture `testset.yaml` · 30 pieces

Fused = rank in the single fused list the pipeline uses. Union = search-run-1's metric (good repo in the top 5 of any one strategy query). Calls are what a cold run makes (cached responses included); tokens = trimmed bytes / 4. Seconds = this run's wall time (near 0 when cached); est. cold s/piece = searches at the 27/min limit + ~0.4 s per other call.

| Set | Strategies | Top-1 | Top-5 fused | Top-10 | Union top-5 | vs run-1 (union) | Acceptable top-5 | Good or acc. top-5 | Calls/piece (search) | Tokens/piece | Seconds | Est. cold s/piece |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **A** | A | 9 | 12 | 12 | 12 | 12 → 12 | 0/5 | 12 | 1.0 (1.0) | 434 | 0.0 | 2.2 |
| **B** | B | 10 | 10 | 10 | 10 | 10 → 10 | 0/5 | 10 | 1.0 (1.0) | 33 | 0 | 2.2 |
| **C** | C | 11 | 12 | 12 | 12 | 12 → 12 | 0/5 | 12 | 1.0 (1.0) | 476 | 0 | 2.2 |
| **D** | D | 14 | 20 | 22 | 20 | 20 → 20 | 5/5 | 25 | 1.0 (1.0) | 422 | 0.0 | 2.2 |
| **E** | E | 10 | 14 | 16 | 14 | 14 → 14 | 4/5 | 18 | 1.0 (1.0) | 215 | 0 | 2.2 |
| **E-scaled** | E-scaled | 11 | 19 | 21 | 19 | – | 4/5 | 23 | 1.0 (1.0) | 289 | 0 | 2.2 |
| **DE** | D + E | 18 | 22 | 22 | 21 | 21 → 21 | 4/5 | 25 | 2.0 (2.0) | 637 | 0.0 | 4.4 |
| **DE-scaled** | D + E-scaled | 19 | 22 | 22 | 21 | – | 4/5 | 25 | 2.0 (2.0) | 711 | 0 | 4.4 |
| **DE+alt** | D + E-scaled + alt | 18 | 23 | 23 | 23 | – | 4/5 | 26 | 3.37 (3.37) | 1340 | 0.2 | 7.5 |
| **DE+topic** | D + E-scaled + topic | 18 | 22 | 23 | 24 | – | 5/5 | 26 | 4.0 (4.0) | 1684 | 0.3 | 8.9 |
| **DE+readme** | D + E-scaled + readme | 16 | 22 | 23 | 23 | – | 5/5 | 26 | 3.0 (3.0) | 1165 | 0.3 | 6.7 |
| **DE+awesome** | D + E-scaled + awesome | 20 | 23 | 25 | 26 | – | 5/5 | 27 | 9.5 (2.0) | 916 | 1.4 | 7.4 |
| **DE+npm** | D + E-scaled + npm | 19 | 22 | 22 | 21 | – | 5/5 | 26 | 3.17 (2.0) | 723 | 0.1 | 4.9 |
| **ABCDE** | A + B + C + D + E | 13 | 21 | 23 | 22 | – | 4/5 | 25 | 5.0 (5.0) | 1581 | 0.1 | 11.1 |
| **lean** | D + E-scaled + alt + awesome | 19 | 25 | 26 | 26 | – | 5/5 | 29 | 10.87 (3.37) | 1544 | 1.0 | 10.5 |
| **puzzle** | D + E-scaled + alt + topic + awesome + npm | 19 | 25 | 26 | 28 | – | 5/5 | 29 | 14.03 (5.37) | 2529 | 0.9 | 15.4 |
| **wide** | D + E-scaled + alt + topic + awesome + npm + readme | 19 | 25 | 26 | 29 | – | 5/5 | 29 | 15.03 (6.37) | 2982 | 0.9 | 17.6 |

## By size class (top-5 fused / union top-5 / n)

| Set | big_standard | big_unusual | small_focused | commodity |
|---|---|---|---|---|
| **A** | 6 / 6 / 15 | 2 / 2 / 2 | 3 / 3 / 10 | 1 / 1 / 3 |
| **B** | 6 / 6 / 15 | 2 / 2 / 2 | 1 / 1 / 10 | 1 / 1 / 3 |
| **C** | 6 / 6 / 15 | 2 / 2 / 2 | 3 / 3 / 10 | 1 / 1 / 3 |
| **D** | 8 / 8 / 15 | 2 / 2 / 2 | 7 / 7 / 10 | 3 / 3 / 3 |
| **E** | 9 / 9 / 15 | 2 / 2 / 2 | 0 / 0 / 10 | 3 / 3 / 3 |
| **E-scaled** | 9 / 9 / 15 | 2 / 2 / 2 | 5 / 5 / 10 | 3 / 3 / 3 |
| **DE** | 10 / 9 / 15 | 2 / 2 / 2 | 7 / 7 / 10 | 3 / 3 / 3 |
| **DE-scaled** | 10 / 9 / 15 | 2 / 2 / 2 | 7 / 7 / 10 | 3 / 3 / 3 |
| **DE+alt** | 11 / 9 / 15 | 2 / 2 / 2 | 7 / 9 / 10 | 3 / 3 / 3 |
| **DE+topic** | 10 / 11 / 15 | 2 / 2 / 2 | 7 / 8 / 10 | 3 / 3 / 3 |
| **DE+readme** | 10 / 10 / 15 | 2 / 2 / 2 | 7 / 8 / 10 | 3 / 3 / 3 |
| **DE+awesome** | 11 / 11 / 15 | 2 / 2 / 2 | 7 / 10 / 10 | 3 / 3 / 3 |
| **DE+npm** | 10 / 9 / 15 | 2 / 2 / 2 | 7 / 7 / 10 | 3 / 3 / 3 |
| **ABCDE** | 9 / 9 / 15 | 2 / 2 / 2 | 7 / 8 / 10 | 3 / 3 / 3 |
| **lean** | 12 / 11 / 15 | 2 / 2 / 2 | 8 / 10 / 10 | 3 / 3 / 3 |
| **puzzle** | 12 / 13 / 15 | 2 / 2 / 2 | 8 / 10 / 10 | 3 / 3 / 3 |
| **wide** | 12 / 14 / 15 | 2 / 2 / 2 | 8 / 10 / 10 | 3 / 3 / 3 |

## Per piece (fused rank; `(7)` = rank 6-10; `u3` = union-only hit at 3; `+alt` = acceptable alternative in top 5)

| Piece | Size | A | B | C | D | E | E-scaled | DE | DE-scaled | DE+alt | DE+topic | DE+readme | DE+awesome | DE+npm | ABCDE | lean | puzzle | wide | Top 3 of last set |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1a | big_unusual | #1 | #1 | #1 | #3 | #1 | #1 | #1 | #1 | #2 | #2 | #2 | #1 | #1 | #1 | #2 | #2 | #2 | ahmedkhaleel2004/gitdiagram, tt-a1i/archify, CodeBoarding/CodeBoarding |
| 1b | big_standard | – | – | – | (9) | #3 | #3 | #1 | #1 | #1 | #1 | #2 | #1 | #1 | #3 | #1 | #1 | #1 | vercel-labs/agent-desktop, trycua/cua, ossu/computer-science |
| 1c | big_standard | – | – | – | – +alt | – +alt | – +alt | – +alt | – +alt | – +alt | – u3 +alt | – +alt | – +alt | – +alt | – +alt | – +alt | – u3 +alt | – u3 +alt | wulkano/Kap, alyssaxuu/screenity, NickeManarin/ScreenToGif |
| 1d | big_standard | – | – | – | – +alt | – +alt | – +alt | – +alt | – +alt | – +alt | (7) u1 +alt | – +alt | – +alt | – +alt | – +alt | – +alt | – u1 +alt | – u1 +alt | remotion-dev/remotion, dmtrKovalenko/fframes, nexu-io/html-video |
| 2a | small_focused | – | – | – | #2 | – | – | #3 | #3 | #3 | #3 | #3 | #3 | #3 | (7) u2 | #3 | #3 | #3 | beetbox/beets, metabrainz/picard, alastair/python-musicbrainzngs |
| 2b | small_focused | – | – | – | #1 | – | #3 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #5 | #1 | #1 | #1 | quodlibet/mutagen, tinytag/tinytag, NeptuneHub/AudioMuse-AI |
| 2c | big_standard | – | – | – | – | – | – | – | – | – | – | – | #4 | – | – | #4 | #4 | #4 | scaperot/the-BPM-detector-python, ultralytics/ultralytics, jtlicardo/bpmn-assistant |
| 2d | big_unusual | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | worldveil/dejavu, AddictedCS/soundfingerprinting, dpwe/audfprint |
| 2e | small_focused | #3 | – | #2 | #3 | – | #3 | #3 | #3 | #3 | #2 | #3 | #1 | #3 | #3 | #1 | #1 | #1 | rapidfuzz/RapidFuzz, seatgeek/fuzzywuzzy, seatgeek/thefuzz |
| 2f | big_standard | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | beetbox/beets, metabrainz/picard, librosa/librosa |
| 3a | small_focused | – | – | – | – | – | – | – | – | – u1 | – | (6) u1 | (9) u4 | – | – | #4 | #4 | #4 | pixelogik/ColorCube, Achno/gowall, 2dubu/PaletteKit |
| 3b | big_standard | – | – | – | – | (7) | (7) | – | – | #4 | – | – | – | – | – | #5 | #5 | #5 | antvis/G6, brendangregg/FlameGraph, AykutSarac/jsoncrack.com |
| 3c | big_standard | – | – | – | #1 | #2 | #2 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | sparkle-project/Sparkle, electron-userland/electron-builder, kizitonwose/PodsUpdater |
| 3d | small_focused | #1 | – | #1 | #1 | – | #3 | #3 | #1 | #1 | #1 | #3 | #1 | #1 | #1 | #1 | #1 | #1 | sindresorhus/KeyboardShortcuts, rxhanson/Rectangle, MonitorControl/MonitorControl |
| 3e | small_focused | – | – | – | #1 | – | – | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #3 | #1 | #1 | #1 | kirtan-shah/nowplaying-cli, elysia395/dsh-wallpaper-engine, nickustinov/itsytv-macos |
| 4a | big_standard | #2 | #1 | #1 | #1 | #2 | #2 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | nextauthjs/next-auth, better-auth/better-auth, AzureAD/microsoft-authentication-library-for-js |
| 4b | big_standard | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | prisma/orm, drizzle-team/drizzle-orm, typeorm/typeorm |
| 4c | big_standard | #1 | #1 | #1 | #2 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | ueberdosis/tiptap, basecamp/trix, slab/quill |
| 4d | big_standard | – | – | – | – +alt | – | – | – | – | – | – +alt | – u5 +alt | – +alt | – +alt | – | – +alt | – +alt | – u5 +alt | rq/rq, bee-queue/bee-queue, Automattic/kue |
| 4e | big_standard | – | – | – | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #2 | #1 | #1 | #1 | shadcn-ui/ui, mui/material-ui, chakra-ui/chakra-ui |
| 5a | small_focused | #1 | #1 | #1 | – | – | – | – | – | – u1 | – | – | (10) u3 | – | #1 | (7) u1 | (7) u1 | (8) u1 | Textualize/textual, terraform-compliance/cli, mukul975/Anthropic-Cybersecurity-Skills |
| 5b | commodity | #2 | #1 | #1 | #2 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | tqdm/tqdm, rsalmei/alive-progress, verigak/progress |
| 5c | commodity | – | – | – | #3 | #2 | #2 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #2 | #1 | #1 | #1 | jd/tenacity, litl/backoff, invl/retry |
| 5d | commodity | – | – | – | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | Textualize/rich, bchao1/bullet, kaifcodec/ytconverter |
| 5e | small_focused | – | – | – | #1 | – | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #4 | #1 | #1 | #1 | scrapinghub/dateparser, bear/parsedatetime, closeio/ciso8601 |
| 6a | small_focused | – | – | – | – +alt | – +alt | – +alt | – +alt | – +alt | – +alt | – u4 +alt | – +alt | – u5 +alt | – +alt | – +alt | – u5 +alt | – u4 +alt | – u4 +alt | opendatalab/MinerU, pdfminer/pdfminer.six, The-Vibe-Company/megaparse |
| 6b | small_focused | – | – | – | #1 | – | #5 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #5 | #1 | #1 | #1 | benbrandt/text-splitter, shshaw/Splitting, Vanessa219/vditor |
| 6c | big_standard | – | – | – | (8) +alt | (6) +alt | (6) +alt | #4 | #4 | #4 | #2 | #4 | #4 | #4 | (7) +alt | #5 | #3 | #4 | milvus-io/milvus, alibaba/zvec, weaviate/weaviate |
| 6d | big_standard | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | huggingface/sentence-transformers, jina-ai/clip-as-service, Separius/awesome-sentence-embedding |
| 6e | big_standard | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | microsoft/markitdown, pymupdf/PyMuPDF, opendatalab/MinerU |

## Answer resolution

- renamed (matched by id): prisma/prisma → prisma/orm
