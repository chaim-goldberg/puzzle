# Test-set check: `20261215-225021-music-mapper-no-llm`

Run pieces matched to docs/test-set.md: 15 of 15 (plans 1, 2, 3).

**8 pick · 1 acceptable · 0 decided-away · 5 outranked · 0 gated · 1 not-found**

Outcomes: *pick* = decision chose a known-good repo; *acceptable* = chose one of search-run-1's reasonable alternatives; otherwise the stage that lost it: *decided-away* (score ranked it first, decide chose otherwise), *outranked* (scored below another candidate), *gated* (a hard gate removed it), *not-found* (search never surfaced it). 26 of 30 test-set answers are Claude's picks, not ground truth: a miss can mean the key is narrow.

| Run piece | Test piece | Known-good | Decision | Outcome | Search rank | Score rank | Why |
|---|---|---|---|---|---|---|---|
| `1a` | 1a ★ | tt-a1i/archify | depend `tt-a1i/archify` | **pick** | 2 | 1 |  |
| `1b` | 1b | vercel-labs/agent-desktop | depend `vercel-labs/agent-desktop` | **pick** | 1 | 1 |  |
| `1c` | 1c | webadderallorg/recordly | reference `NickeManarin/ScreenToGif` | **acceptable** | – | – |  |
| `1d` | 1d | heygen-com/hyperframes | depend `nexu-io/html-video` | **outranked** | 11 | 7 | nexu-io/html-video 0.37 vs 0.16 (fit 0.35, health 0.70, popularity 1.00) |
| `2a` | 2a | alastair/python-musicbrainzngs | depend `beetbox/beets` | **outranked** | 4 | 5 | beetbox/beets 0.60 vs 0.14 (fit 0.41, health 0.52, popularity 0.39) |
| `2b` | 2b | quodlibet/mutagen | depend `tinytag/tinytag` | **outranked** | 1 | 2 | tinytag/tinytag 0.75 vs 0.62 (fit 0.87, health 0.88, popularity 0.80) |
| `2c` | 2c | librosa/librosa, aubio/aubio, MTG/essentia | depend `librosa/librosa` | **pick** | 2 | 1 |  |
| `2d` | 2d | worldveil/dejavu, acoustid/chromaprint | reference `worldveil/dejavu` | **pick** | 1 | 1 |  |
| `2e` | 2e | rapidfuzz/RapidFuzz | depend `rapidfuzz/RapidFuzz` | **pick** | 1 | 1 |  |
| `2f` | 2f | beetbox/beets | depend `beetbox/beets` | **pick** | 1 | 1 |  |
| `3a` | 3a | lokesh/color-thief, jathu/UIImageColors, indragiek/DominantColor | depend `Achno/gowall` | **outranked** | 4 | 6 | Achno/gowall 0.45 vs 0.18 (fit 0.37, health 0.69, popularity 1.00) |
| `3b` | 3b | d3/d3, cytoscape/cytoscape.js, vasturiano/force-graph | depend `antvis/G6` | **not-found** | – | – |  |
| `3c` | 3c | sparkle-project/Sparkle | depend `sparkle-project/Sparkle` | **pick** | 1 | 1 |  |
| `3d` | 3d | sindresorhus/KeyboardShortcuts | depend `sindresorhus/KeyboardShortcuts` | **pick** | 1 | 1 |  |
| `3e` | 3e | ungive/media-control, kirtan-shah/nowplaying-cli | depend `elysia395/dsh-wallpaper-engine` | **outranked** | 1 | 7 | elysia395/dsh-wallpaper-engine 0.53 vs 0.31 (fit 0.70, health 0.66, popularity 0.39) |
