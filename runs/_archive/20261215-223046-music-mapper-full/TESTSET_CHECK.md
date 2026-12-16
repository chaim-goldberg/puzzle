# Test-set check: `20261215-223046-music-mapper-full`

Run pieces matched to docs/test-set.md: 15 of 15 (plans 1, 2, 3).

**10 pick · 2 acceptable · 0 decided-away · 2 outranked · 0 gated · 1 not-found**

Outcomes: *pick* = decision chose a known-good repo; *acceptable* = chose one of search-run-1's reasonable alternatives; otherwise the stage that lost it: *decided-away* (score ranked it first, decide chose otherwise), *outranked* (scored below another candidate), *gated* (a hard gate removed it), *not-found* (search never surfaced it). 26 of 30 test-set answers are Claude's picks, not ground truth: a miss can mean the key is narrow.

| Run piece | Test piece | Known-good | Decision | Outcome | Search rank | Score rank | Why |
|---|---|---|---|---|---|---|---|
| `audio-tags` | 2b | quodlibet/mutagen | reference `quodlibet/mutagen` | **pick** | 5 | 1 |  |
| `musicbrainz-client` | 2a | alastair/python-musicbrainzngs | depend `alastair/python-musicbrainzngs` | **pick** | 3 | 1 |  |
| `tempo-detection` | 2c | librosa/librosa, aubio/aubio, MTG/essentia | depend `librosa/librosa` | **pick** | 4 | 1 |  |
| `sample-detection` | 2d | worldveil/dejavu, acoustid/chromaprint | reference `worldveil/dejavu` | **pick** | 1 | 1 |  |
| `fuzzy-matching` | 2e | rapidfuzz/RapidFuzz | depend `rapidfuzz/RapidFuzz` | **pick** | 1 | 1 |  |
| `library-manager-reference` | 2f | beetbox/beets | reference `beetbox/beets` | **pick** | 1 | 1 |  |
| `graph-view` | 3b | d3/d3, cytoscape/cytoscape.js, vasturiano/force-graph | depend `antvis/G6` | **outranked** | 3 | 2 | antvis/G6 0.67 vs 0.62 (fit 0.80, health 0.96, popularity 0.68) |
| `artwork-colors` | 3a | lokesh/color-thief, jathu/UIImageColors, indragiek/DominantColor | depend `DenDmitriev/DominantColors` | **outranked** | 1 | 2 | DenDmitriev/DominantColors 0.54 vs 0.51 (fit 0.84, health 0.51, popularity 0.65) |
| `now-playing` | 3e | ungive/media-control, kirtan-shah/nowplaying-cli | reference `Yvsleyen00941/Needle` | **not-found** | – | – |  |
| `global-shortcuts` | 3d | sindresorhus/KeyboardShortcuts | depend `sindresorhus/KeyboardShortcuts` | **pick** | 1 | 1 |  |
| `app-updater` | 3c | sparkle-project/Sparkle | depend `sparkle-project/Sparkle` | **pick** | 1 | 1 |  |
| `code-architecture-video` | 1a ★ | tt-a1i/archify | depend `tt-a1i/archify` | **pick** | 4 | 1 |  |
| `gui-agent` | 1b | vercel-labs/agent-desktop | depend `vercel-labs/agent-desktop` | **pick** | 3 | 1 |  |
| `screen-recorder` | 1c | webadderallorg/recordly | reference `NickeManarin/ScreenToGif` | **acceptable** | – | – |  |
| `programmatic-video` | 1d | heygen-com/hyperframes | depend `remotion-dev/remotion` | **acceptable** | – | – |  |
