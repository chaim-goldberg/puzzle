# Test-set check: `20261216-004548-music-mapper`

Run pieces matched to docs/test-set.md: 17 of 17 (plans 1, 2, 3, 5).

**13 pick · 0 acceptable · 0 decided-away · 2 outranked · 0 gated · 2 not-found**

Outcomes: *pick* = decision chose a known-good repo; *acceptable* = chose one of search-run-1's reasonable alternatives; otherwise the stage that lost it: *decided-away* (score ranked it first, decide chose otherwise), *outranked* (scored below another candidate), *gated* (a hard gate removed it), *not-found* (search never surfaced it). 26 of 30 test-set answers are Claude's picks, not ground truth: a miss can mean the key is narrow.

| Run piece | Test piece | Known-good | Decision | Outcome | Search rank | Score rank | Why |
|---|---|---|---|---|---|---|---|
| `audio-tags` | 2b | quodlibet/mutagen | reference `quodlibet/mutagen` | **pick** | 1 | 1 |  |
| `musicbrainz-client` | 2a | alastair/python-musicbrainzngs | depend `alastair/python-musicbrainzngs` | **pick** | 4 | 1 |  |
| `tempo-detection` | 2c | librosa/librosa, aubio/aubio, MTG/essentia | depend `librosa/librosa` | **pick** | 5 | 2 |  |
| `sample-detection` | 2d | worldveil/dejavu, acoustid/chromaprint | reference `worldveil/dejavu` | **pick** | 11 | 1 |  |
| `fuzzy-matching` | 2e | rapidfuzz/RapidFuzz | depend `rapidfuzz/RapidFuzz` | **pick** | 1 | 1 |  |
| `library-manager` | 2f | beetbox/beets | reference `beetbox/beets` | **pick** | 1 | 1 |  |
| `retry-backoff` | 5c | jd/tenacity | depend `jd/tenacity` | **pick** | 11 | 1 |  |
| `progress-bar` | 5b | tqdm/tqdm | depend `tqdm/tqdm` | **pick** | 1 | 1 |  |
| `graph-view` | 3b | d3/d3, cytoscape/cytoscape.js, vasturiano/force-graph | depend `antvis/G6` | **outranked** | 3 | 2 | antvis/G6 0.68 vs 0.63 (fit 0.79, health 0.96, popularity 0.68) |
| `artwork-colors` | 3a | lokesh/color-thief, jathu/UIImageColors, indragiek/DominantColor | depend `DenDmitriev/DominantColors` | **outranked** | 1 | 2 | DenDmitriev/DominantColors 0.51 vs 0.49 (fit 0.82, health 0.51, popularity 0.65) |
| `now-playing` | 3e | ungive/media-control, kirtan-shah/nowplaying-cli | reference `kmikiy/SpotMenu` | **not-found** | – | – |  |
| `global-shortcuts` | 3d | sindresorhus/KeyboardShortcuts | depend `sindresorhus/KeyboardShortcuts` | **pick** | 1 | 1 |  |
| `app-updater` | 3c | sparkle-project/Sparkle | depend `sparkle-project/Sparkle` | **pick** | 1 | 1 |  |
| `architecture-animation` | 1a ★ | tt-a1i/archify | reference `tt-a1i/archify` | **pick** | 2 | 1 |  |
| `mac-ui-automation` | 1b | vercel-labs/agent-desktop | depend `vercel-labs/agent-desktop` | **pick** | 3 | 1 |  |
| `screen-recorder` | 1c | webadderallorg/recordly | depend `getopenscreen/openscreen` | **not-found** | – | – |  |
| `programmatic-video` | 1d | heygen-com/hyperframes | depend `heygen-com/hyperframes` | **pick** | 11 | 1 |  |
