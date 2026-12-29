# Test-set check: `20261216-004548-music-mapper-handwritten`

Run pieces matched to docs/test-set.md: 15 of 15 (plans 1, 2, 3).

**8 pick · 0 acceptable · 0 decided-away · 5 outranked · 0 gated · 2 not-found**

Outcomes: *pick* = decision chose a known-good repo; *acceptable* = chose one of search-run-1's reasonable alternatives; otherwise the stage that lost it: *decided-away* (score ranked it first, decide chose otherwise), *outranked* (scored below another candidate), *gated* (a hard gate removed it), *not-found* (search never surfaced it). 26 of 30 test-set answers are Claude's picks, not ground truth: a miss can mean the key is narrow.

| Run piece | Test piece | Known-good | Decision | Outcome | Search rank | Score rank | Why |
|---|---|---|---|---|---|---|---|
| `1a` | 1a ★ | tt-a1i/archify | reference `tt-a1i/archify` | **pick** | 2 | 1 |  |
| `1b` | 1b | vercel-labs/agent-desktop | adapt `trycua/cua` | **outranked** | 1 | 2 | trycua/cua 0.80 vs 0.75 (fit 0.91, health 0.86, popularity 0.88) |
| `1c` | 1c | webadderallorg/recordly | reference `CapSoftware/Cap` | **not-found** | – | – |  |
| `1d` | 1d | heygen-com/hyperframes | depend `Zulko/moviepy` | **outranked** | 11 | 3 | remotion-dev/remotion 0.56 vs 0.45 (fit 0.65, health 0.90, popularity 1.00) |
| `2a` | 2a | alastair/python-musicbrainzngs | depend `alastair/python-musicbrainzngs` | **pick** | 4 | 1 |  |
| `2b` | 2b | quodlibet/mutagen | reference `quodlibet/mutagen` | **pick** | 1 | 1 |  |
| `2c` | 2c | librosa/librosa, aubio/aubio, MTG/essentia | depend `librosa/librosa` | **pick** | 2 | 1 |  |
| `2d` | 2d | worldveil/dejavu, acoustid/chromaprint | reference `dpwe/audfprint` | **outranked** | 1 | 2 | AddictedCS/soundfingerprinting 0.33 vs 0.33 (fit 0.66, health 0.52, popularity 0.57) |
| `2e` | 2e | rapidfuzz/RapidFuzz | depend `rapidfuzz/RapidFuzz` | **pick** | 1 | 1 |  |
| `2f` | 2f | beetbox/beets | reference `beetbox/beets` | **pick** | 1 | 1 |  |
| `3a` | 3a | lokesh/color-thief, jathu/UIImageColors, indragiek/DominantColor | copy `2dubu/PaletteKit` | **outranked** | 4 | 3 | 2dubu/PaletteKit 0.47 vs 0.32 (fit 0.62, health 0.51, popularity 0.65) |
| `3b` | 3b | d3/d3, cytoscape/cytoscape.js, vasturiano/force-graph | depend `antvis/G6` | **not-found** | – | – |  |
| `3c` | 3c | sparkle-project/Sparkle | depend `sparkle-project/Sparkle` | **pick** | 1 | 1 |  |
| `3d` | 3d | sindresorhus/KeyboardShortcuts | depend `sindresorhus/KeyboardShortcuts` | **pick** | 1 | 1 |  |
| `3e` | 3e | ungive/media-control, kirtan-shah/nowplaying-cli | reference `Yvsleyen00941/Needle` | **outranked** | 1 | 2 | Yvsleyen00941/Needle 0.49 vs 0.38 (fit 0.74, health 0.87, popularity 0.39) |
