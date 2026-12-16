# Eval: nominate

2026-12-16T03:55:18+00:00 · fixture `testset.yaml` · 30 pieces

Fused = rank in the single fused list the pipeline uses. Union = search-run-1's metric (good repo in the top 5 of any one strategy query). Calls are what a cold run makes (cached responses included); tokens = trimmed bytes / 4. Seconds = this run's wall time (near 0 when cached); est. cold s/piece = searches at the 27/min limit + ~0.4 s per other call.

| Set | Strategies | Top-1 | Top-5 fused | Top-10 | Union top-5 | vs run-1 (union) | Acceptable top-5 | Good or acc. top-5 | Calls/piece (search) | Tokens/piece | Seconds | Est. cold s/piece |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **D** | D | 14 | 20 | 22 | 20 | 20 → 20 | 5/5 | 25 | 1.0 (1.0) | 422 | 0.1 | 2.2 |
| **DE** | D + E | 18 | 22 | 22 | 21 | 21 → 21 | 4/5 | 25 | 2.0 (2.0) | 637 | 0.1 | 4.4 |
| **lean** | D + E-scaled + alt + awesome | 19 | 25 | 26 | 26 | – | 5/5 | 29 | 10.87 (3.37) | 1544 | 0.7 | 10.5 |
| **puzzle** | D + E-scaled + alt + topic + awesome + npm | 19 | 25 | 26 | 28 | – | 5/5 | 29 | 14.03 (5.37) | 2529 | 0.8 | 15.4 |

## By size class (top-5 fused / union top-5 / n)

| Set | big_standard | big_unusual | small_focused | commodity |
|---|---|---|---|---|
| **D** | 8 / 8 / 15 | 2 / 2 / 2 | 7 / 7 / 10 | 3 / 3 / 3 |
| **DE** | 10 / 9 / 15 | 2 / 2 / 2 | 7 / 7 / 10 | 3 / 3 / 3 |
| **lean** | 12 / 11 / 15 | 2 / 2 / 2 | 8 / 10 / 10 | 3 / 3 / 3 |
| **puzzle** | 12 / 13 / 15 | 2 / 2 / 2 | 8 / 10 / 10 | 3 / 3 / 3 |

## Per piece (fused rank; `(7)` = rank 6-10; `u3` = union-only hit at 3; `+alt` = acceptable alternative in top 5)

| Piece | Size | D | DE | lean | puzzle | Top 3 of last set |
|---|---|---|---|---|---|---|
| 1a | big_unusual | #3 | #1 | #2 | #2 | ahmedkhaleel2004/gitdiagram, tt-a1i/archify, CodeBoarding/CodeBoarding |
| 1b | big_standard | (9) | #1 | #1 | #1 | vercel-labs/agent-desktop, trycua/cua, google-gemini/computer-use-preview |
| 1c | big_standard | – +alt | – +alt | – +alt | – u3 +alt | NickeManarin/ScreenToGif, wulkano/Kap, alyssaxuu/screenity |
| 1d | big_standard | – +alt | – +alt | – +alt | – u1 +alt | remotion-dev/remotion, dmtrKovalenko/fframes, nexu-io/html-video |
| 2a | small_focused | #2 | #3 | #3 | #3 | beetbox/beets, metabrainz/picard, alastair/python-musicbrainzngs |
| 2b | small_focused | #1 | #1 | #1 | #1 | quodlibet/mutagen, tinytag/tinytag, NeptuneHub/AudioMuse-AI |
| 2c | big_standard | – | – | #4 | #4 | scaperot/the-BPM-detector-python, ultralytics/ultralytics, jtlicardo/bpmn-assistant |
| 2d | big_unusual | #1 | #1 | #1 | #1 | worldveil/dejavu, dpwe/audfprint, modelscope/FunASR |
| 2e | small_focused | #3 | #3 | #1 | #1 | rapidfuzz/RapidFuzz, seatgeek/fuzzywuzzy, seatgeek/thefuzz |
| 2f | big_standard | #1 | #1 | #1 | #1 | beetbox/beets, metabrainz/picard, librosa/librosa |
| 3a | small_focused | – | – | #4 | #4 | pixelogik/ColorCube, Achno/gowall, 2dubu/PaletteKit |
| 3b | big_standard | – | – | #5 | #5 | brendangregg/FlameGraph, antvis/G6, AykutSarac/jsoncrack.com |
| 3c | big_standard | #1 | #1 | #1 | #1 | sparkle-project/Sparkle, electron-userland/electron-builder, kizitonwose/PodsUpdater |
| 3d | small_focused | #1 | #3 | #1 | #1 | sindresorhus/KeyboardShortcuts, zenangst/KeyboardCowboy, rxhanson/Rectangle |
| 3e | small_focused | #1 | #1 | #1 | #1 | kirtan-shah/nowplaying-cli, elysia395/dsh-wallpaper-engine, nickustinov/itsytv-macos |
| 4a | big_standard | #1 | #1 | #1 | #1 | nextauthjs/next-auth, better-auth/better-auth, AzureAD/microsoft-authentication-library-for-js |
| 4b | big_standard | #1 | #1 | #1 | #1 | prisma/orm, drizzle-team/drizzle-orm, typeorm/typeorm |
| 4c | big_standard | #2 | #1 | #1 | #1 | ueberdosis/tiptap, basecamp/trix, wangeditor-team/wangEditor |
| 4d | big_standard | – +alt | – | – +alt | – +alt | bee-queue/bee-queue, rq/rq, actionhero/node-resque |
| 4e | big_standard | #1 | #1 | #1 | #1 | shadcn-ui/ui, mui/material-ui, heroui-inc/heroui |
| 5a | small_focused | – | – | (7) u1 | (7) u1 | Textualize/textual, terraform-compliance/cli, aws/aws-cli |
| 5b | commodity | #2 | #1 | #1 | #1 | tqdm/tqdm, rsalmei/alive-progress, verigak/progress |
| 5c | commodity | #3 | #1 | #1 | #1 | jd/tenacity, litl/backoff, invl/retry |
| 5d | commodity | #1 | #1 | #1 | #1 | Textualize/rich, bchao1/bullet, kaifcodec/ytconverter |
| 5e | small_focused | #1 | #1 | #1 | #1 | scrapinghub/dateparser, bear/parsedatetime, closeio/ciso8601 |
| 6a | small_focused | – +alt | – +alt | – u5 +alt | – u4 +alt | pdfminer/pdfminer.six, opendatalab/MinerU, euske/pdfminer |
| 6b | small_focused | #1 | #1 | #1 | #1 | benbrandt/text-splitter, shshaw/Splitting, Vanessa219/vditor |
| 6c | big_standard | (8) +alt | #4 | #5 | #3 | milvus-io/milvus, alibaba/zvec, qdrant/qdrant |
| 6d | big_standard | #1 | #1 | #1 | #1 | huggingface/sentence-transformers, jina-ai/clip-as-service, oborchers/Fast_Sentence_Embeddings |
| 6e | big_standard | #1 | #1 | #1 | #1 | microsoft/markitdown, pymupdf/PyMuPDF, opendatalab/MinerU |

## Answer resolution

- renamed (matched by id): prisma/prisma → prisma/orm
