# What changed in the repos we track, 2026-12-16 to 2026-12-29

40 repos over 13 days: **3 need a look**, 9 had small changes, 28 barely changed.

## New major release

- [`rapidfuzz/RapidFuzz`](https://github.com/rapidfuzz/RapidFuzz) released `v4.0.1` on 2026-12-17 (was `v3.14.7-1`). Read its notes before upgrading: expect breaking changes.
  - Picked as a dependency for “Fast fuzzy matching of artist and track names” in the music-mapper plan.
  - Picked as a dependency for “Fuzzy-match artist names in Python” in the traps plan.

## Unusual star change

- [`librosa/librosa`](https://github.com/librosa/librosa): +480 stars (4.7%) in 13 days, 19× its average pace since it was created. The typical tracked repo grew 0.03% in that time. Its latest release is `1.1.0`, from 2026-12-14. Could be a launch or campaign: worth a look before trusting the count.
  - Picked as a dependency for “Estimate BPM of each track from audio” in the music-mapper plan.
  - Runner-up for “Detect whether one track contains a piece of another, with timestamps” in the music-mapper plan.
- [`remotion-dev/remotion`](https://github.com/remotion-dev/remotion): +2,422 stars (3%) in 13 days, 5.6× its average pace since it was created. The typical tracked repo grew 0.03% in that time. Its latest release is `v4.0.552`, from 2026-12-28. Could be a launch or campaign: worth a look before trusting the count.
  - Runner-up for “Assemble clips and title card into one video from a script” in the music-mapper plan.

## Everything else

| Repo | Stars | Change | New since then | Used for |
|---|--:|--:|---|---|
| [`heygen-com/hyperframes`](https://github.com/heygen-com/hyperframes) | 115,672 | +8,721 | `v0.10.80` on 2026-12-28 | Assemble clips and title card into one video from a script (pick) |
| [`getopenscreen/openscreen`](https://github.com/getopenscreen/openscreen) | 10,157 | +603 |  | Screen recording with smooth auto-zoom and MP4 export (pick) |
| [`tt-a1i/archify`](https://github.com/tt-a1i/archify) | 115,010 | +3,976 | `v3.5.0` on 2026-12-27 | Animated architecture walk-through generated from code with… (pick) |
| [`vercel-labs/agent-desktop`](https://github.com/vercel-labs/agent-desktop) | 29,686 | +597 |  | Let a coding agent click through a Mac app (pick) |
| [`sparkle-project/Sparkle`](https://github.com/sparkle-project/Sparkle) | 10,123 | +58 | `2.11.1` on 2026-12-23 | Check for and install updates for a signed non-App-Store… (pick) |
| [`kmikiy/SpotMenu`](https://github.com/kmikiy/SpotMenu) | 3,141 | -3 | `v2.5.0` on 2026-12-26 | Detect currently playing song in Apple Music (pick) |
| [`chengffei/uptick`](https://github.com/chengffei/uptick) | 10 | +4 | `v0.10.1` on 2026-12-27 | Check for and install updates for a signed non-App-Store… (runner-up) |
| [`ahmedkhaleel2004/gitdiagram`](https://github.com/ahmedkhaleel2004/gitdiagram) | 20,800 | +665 |  | Animated architecture walk-through generated from code with… (runner-up) |
| [`alchaincyf/huashu-mac-use`](https://github.com/alchaincyf/huashu-mac-use) | 357 | +4 |  | Let a coding agent click through a Mac app (runner-up) |

**No change worth a row** (28): `quodlibet/mutagen`, `metabrainz/picard`, `alastair/python-musicbrainzngs`, `beetbox/beets`, `libraz/bpm-detector`, `worldveil/dejavu`, `seatgeek/thefuzz`, `jd/tenacity`, `Llucs/backon`, `tqdm/tqdm`, `rsalmei/alive-progress`, `antvis/G6`, `cytoscape/cytoscape.js`, `DenDmitriev/DominantColors`, `indragiek/DominantColor`, `ddddxxx/LyricsX`, `sindresorhus/KeyboardShortcuts`, `soffes/HotKey`, `wulkano/Kap`, `mikeal/r2`, `request/request`, `iamkun/dayjs`, `react-dates/react-dates`, `lukeed/kleur`, `nolenroyalty/every-uuid`, `lukeed/uuid`, `jonschlinkert/pad-left`, `Calvin-LL/is-even-ai`.

**Still true from before**: no push in over 12 months: `alastair/python-musicbrainzngs`, `worldveil/dejavu`, `mikeal/r2`, `nolenroyalty/every-uuid` (picks), `seatgeek/thefuzz`, `indragiek/DominantColor`, `soffes/HotKey`, `wulkano/Kap`, `request/request`, `react-dates/react-dates`, `lukeed/kleur`, `lukeed/uuid`, `jonschlinkert/pad-left`, `Calvin-LL/is-even-ai` (the rest).

---

A pick is the repo a saved Puzzle run chose for one piece of a plan; the runner-up was its second choice. Dates are UTC. The earlier numbers come from 2 saved runs (`20261216-002730-traps`, `20261216-004548-music-mapper`), which may have used search results up to a week older than the run.
