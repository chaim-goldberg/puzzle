# Eval: baseline

2026-12-16T03:13:32+00:00 · fixture `testset.yaml` · 30 pieces

Fused = rank in the single fused list the pipeline uses. Union = search-run-1's metric (good repo in the top 5 of any one strategy query). Calls are what a cold run makes (cached responses included); tokens = trimmed bytes / 4. Seconds = this run's wall time (near 0 when cached); est. cold s/piece = searches at the 27/min limit + ~0.4 s per other call.

| Set | Strategies | Top-1 | Top-5 fused | Top-10 | Union top-5 | vs run-1 (union) | Acceptable top-5 | Good or acc. top-5 | Calls/piece (search) | Tokens/piece | Seconds | Est. cold s/piece |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **A** | A | 9 | 12 | 12 | 12 | 12 → 12 | 0/5 | 12 | 1.0 (1.0) | 434 | 65.2 | 2.2 |
| **B** | B | 10 | 10 | 10 | 10 | 10 → 10 | 0/5 | 10 | 1.0 (1.0) | 33 | 97.7 | 2.2 |
| **C** | C | 11 | 12 | 12 | 12 | 12 → 12 | 0/5 | 12 | 1.0 (1.0) | 476 | 94.0 | 2.2 |
| **D** | D | 14 | 20 | 22 | 20 | 20 → 20 | 5/5 | 25 | 1.0 (1.0) | 422 | 57.8 | 2.2 |
| **E** | E | 10 | 14 | 16 | 14 | 14 → 14 | 4/5 | 18 | 1.0 (1.0) | 215 | 62.3 | 2.2 |
| **E-scaled** | E-scaled | 11 | 19 | 21 | 19 | – | 4/5 | 23 | 1.0 (1.0) | 289 | 28.8 | 2.2 |
| **DE** | D + E | 18 | 22 | 22 | 21 | 21 → 21 | 4/5 | 25 | 2.0 (2.0) | 637 | 0.1 | 4.4 |
| **DE-scaled** | D + E-scaled | 19 | 22 | 22 | 21 | – | 4/5 | 25 | 2.0 (2.0) | 711 | 0 | 4.4 |
| **DE+alt** | D + E-scaled + alt | 17 | 23 | 24 | 23 | – | 4/5 | 26 | 3.37 (3.37) | 1340 | 79.2 | 7.5 |
| **DE+topic** | D + E-scaled + topic | 14 | 23 | 23 | 24 | – | 5/5 | 26 | 4.0 (4.0) | 1684 | 180.3 | 8.9 |
| **DE+readme** | D + E-scaled + readme | 17 | 22 | 23 | 23 | – | 5/5 | 26 | 3.0 (3.0) | 1165 | 66.7 | 6.7 |
| **DE+awesome** | D + E-scaled + awesome | 20 | 23 | 24 | 26 | – | 5/5 | 27 | 9.5 (2.0) | 916 | 35.9 | 7.4 |
| **DE+npm** | D + E-scaled + npm | 19 | 22 | 22 | 21 | – | 5/5 | 26 | 3.17 (2.0) | 723 | 12.1 | 4.9 |
| **ABCDE** | A + B + C + D + E | 13 | 18 | 23 | 22 | – | 4/5 | 22 | 5.0 (5.0) | 1581 | 0.2 | 11.1 |
| **puzzle** | D + E-scaled + alt + topic + awesome + npm | 14 | 24 | 28 | 28 | – | 5/5 | 27 | 14.03 (5.37) | 2529 | 1.5 | 15.4 |
| **wide** | D + E-scaled + alt + topic + awesome + npm + readme | 15 | 25 | 28 | 29 | – | 5/5 | 28 | 15.03 (6.37) | 2982 | 1.1 | 17.6 |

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
| **DE+topic** | 11 / 11 / 15 | 2 / 2 / 2 | 7 / 8 / 10 | 3 / 3 / 3 |
| **DE+readme** | 10 / 10 / 15 | 2 / 2 / 2 | 7 / 8 / 10 | 3 / 3 / 3 |
| **DE+awesome** | 11 / 11 / 15 | 2 / 2 / 2 | 7 / 10 / 10 | 3 / 3 / 3 |
| **DE+npm** | 10 / 9 / 15 | 2 / 2 / 2 | 7 / 7 / 10 | 3 / 3 / 3 |
| **ABCDE** | 9 / 9 / 15 | 2 / 2 / 2 | 4 / 8 / 10 | 3 / 3 / 3 |
| **puzzle** | 11 / 13 / 15 | 2 / 2 / 2 | 8 / 10 / 10 | 3 / 3 / 3 |
| **wide** | 11 / 14 / 15 | 2 / 2 / 2 | 9 / 10 / 10 | 3 / 3 / 3 |

## Per piece (fused rank; `(7)` = rank 6-10; `u3` = union-only hit at 3; `+alt` = acceptable alternative in top 5)

| Piece | Size | A | B | C | D | E | E-scaled | DE | DE-scaled | DE+alt | DE+topic | DE+readme | DE+awesome | DE+npm | ABCDE | puzzle | wide | Top 3 of last set |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1a | big_unusual | #1 | #1 | #1 | #3 | #1 | #1 | #1 | #1 | #2 | #2 | #2 | #1 | #1 | #1 | #2 | #2 | ahmedkhaleel2004/gitdiagram, tt-a1i/archify, CodeBoarding/CodeBoarding |
| 1b | big_standard | – | – | – | (9) | #3 | #3 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #3 | #1 | #1 | vercel-labs/agent-desktop, trycua/cua, bytebot-ai/bytebot |
| 1c | big_standard | – | – | – | – +alt | – +alt | – +alt | – +alt | – +alt | – +alt | – u3 +alt | – +alt | – +alt | – +alt | – +alt | – u3 +alt | – u3 +alt | wulkano/Kap, alyssaxuu/screenity, NickeManarin/ScreenToGif |
| 1d | big_standard | – | – | – | – +alt | – +alt | – +alt | – +alt | – +alt | – +alt | #4 | – +alt | – +alt | – +alt | – +alt | #4 | #4 | remotion-dev/remotion, dmtrKovalenko/fframes, nexu-io/html-video |
| 2a | small_focused | – | – | – | #2 | – | – | #3 | #3 | #3 | #5 | #3 | #3 | #3 | (7) u2 | (6) u2 | #4 | beetbox/beets, metabrainz/picard, metabrainz/picard-plugins |
| 2b | small_focused | – | – | – | #1 | – | #3 | #1 | #1 | #2 | #1 | #1 | #1 | #1 | (8) u1 | #2 | #2 | tinytag/tinytag, quodlibet/mutagen, metabrainz/picard |
| 2c | big_standard | – | – | – | – | – | – | – | – | – | – | – | #5 | – | – | (7) u2 | (7) u2 | scaperot/the-BPM-detector-python, libraz/bpm-detector, d00mfish/BPM-to-OSC |
| 2d | big_unusual | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | worldveil/dejavu, acoustid/chromaprint, AddictedCS/soundfingerprinting |
| 2e | small_focused | #3 | – | #2 | #3 | – | #3 | #3 | #3 | #3 | #1 | #2 | #1 | #3 | #3 | #1 | #1 | rapidfuzz/RapidFuzz, seatgeek/thefuzz, seatgeek/fuzzywuzzy |
| 2f | big_standard | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | beetbox/beets, metabrainz/picard, Marekkon5/onetagger |
| 3a | small_focused | – | – | – | – | – | – | – | – | (9) u1 | – | (10) u1 | (10) u4 | – | – | #5 | #5 | Achno/gowall, pixelogik/ColorCube, 2dubu/PaletteKit |
| 3b | big_standard | – | – | – | – | (7) | (7) | – | – | #3 | – | – | – | – | – | (7) | (8) | antvis/G6, brendangregg/FlameGraph, AykutSarac/jsoncrack.com |
| 3c | big_standard | – | – | – | #1 | #2 | #2 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | sparkle-project/Sparkle, electron-userland/electron-builder, kizitonwose/PodsUpdater |
| 3d | small_focused | #1 | – | #1 | #1 | – | #3 | #3 | #1 | #1 | #1 | #2 | #1 | #1 | #1 | #1 | #1 | sindresorhus/KeyboardShortcuts, rxhanson/Rectangle, MonitorControl/MonitorControl |
| 3e | small_focused | – | – | – | #1 | – | – | #1 | #1 | #1 | #2 | #1 | #1 | #1 | #3 | #2 | #2 | wsmd/github-now-playing, kirtan-shah/nowplaying-cli, elysia395/dsh-wallpaper-engine |
| 4a | big_standard | #2 | #1 | #1 | #1 | #2 | #2 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | nextauthjs/next-auth, better-auth/better-auth, lucia-auth/lucia |
| 4b | big_standard | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | prisma/orm, typeorm/typeorm, drizzle-team/drizzle-orm |
| 4c | big_standard | #1 | #1 | #1 | #2 | #1 | #1 | #1 | #1 | #1 | #2 | #1 | #1 | #1 | #1 | #2 | #3 | basecamp/trix, slab/quill, ueberdosis/tiptap |
| 4d | big_standard | – | – | – | – +alt | – | – | – | – | – | – +alt | – u5 +alt | – +alt | – +alt | – | – +alt | – u5 +alt | bee-queue/bee-queue, rq/rq, Automattic/kue |
| 4e | big_standard | – | – | – | #1 | #1 | #1 | #1 | #1 | #1 | #2 | #1 | #1 | #1 | #2 | #2 | #3 | mui/material-ui, chakra-ui/chakra-ui, shadcn-ui/ui |
| 5a | small_focused | #1 | #1 | #1 | – | – | – | – | – | – u1 | – | – | – u3 | – | #1 | #5 | #5 | Textualize/textual, terraform-compliance/cli, aws/aws-cli |
| 5b | commodity | #2 | #1 | #1 | #2 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | tqdm/tqdm, rsalmei/alive-progress, wolph/python-progressbar |
| 5c | commodity | – | – | – | #3 | #2 | #2 | #1 | #1 | #1 | #2 | #1 | #1 | #1 | #2 | #2 | #1 | jd/tenacity, litl/backoff, hynek/stamina |
| 5d | commodity | – | – | – | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | Textualize/rich, bchao1/bullet, kaifcodec/ytconverter |
| 5e | small_focused | – | – | – | #1 | – | #1 | #1 | #1 | #1 | #2 | #1 | #1 | #1 | (8) u1 | #1 | #1 | scrapinghub/dateparser, closeio/ciso8601, bear/parsedatetime |
| 6a | small_focused | – | – | – | – +alt | – +alt | – +alt | – +alt | – +alt | – +alt | – u4 +alt | – +alt | – u5 +alt | – +alt | – +alt | (8) u4 +alt | (8) u4 +alt | opendatalab/MinerU, pdfminer/pdfminer.six, bytedance/Dolphin |
| 6b | small_focused | – | – | – | #1 | – | #5 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | (7) u1 | #1 | #1 | benbrandt/text-splitter, mirth/chonky, shshaw/Splitting |
| 6c | big_standard | – | – | – | (8) +alt | (6) +alt | (6) +alt | #4 | #4 | #4 | #2 | #4 | #4 | #4 | (6) +alt | #2 | #2 | milvus-io/milvus, qdrant/qdrant, alibaba/zvec |
| 6d | big_standard | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | huggingface/sentence-transformers, jina-ai/clip-as-service, Separius/awesome-sentence-embedding |
| 6e | big_standard | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | #1 | microsoft/markitdown, datalab-to/marker, pymupdf/PyMuPDF |

## Answer resolution

- renamed (matched by id): prisma/prisma → prisma/orm
