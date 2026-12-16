# Puzzle report: music-mapper-full

Run `20261215-223046-music-mapper-full` · 2026-12-16 · plan `examples/plans/music-mapper.md` · search strategy set `puzzle` · policy: MIT, public

**15 pieces: 10 depend · 5 reference**

| # | Piece | Size | Decision | Pick | License | Runner-up |
|---|---|---|---|---|---|---|
| `audio-tags` | Read and write MP3, M4A and FLAC tags including artwork | small, focused | **reference** | `quodlibet/mutagen` ★ 2.0k | GPL-2.0-or-later | `beetbox/mediafile` |
| `musicbrainz-client` | MusicBrainz API client with rate limiting and user agent | small, focused | **depend** | `alastair/python-musicbrainzngs` ★ 296 | BSD-2-Clause | `beetbox/beets` |
| `tempo-detection` | Estimate BPM of a track from audio | small, focused | **depend** | `librosa/librosa` ★ 10k | ISC | `mjhydri/BeatNet` |
| `sample-detection` | Detect whether one track contains a piece of another, with timestamps _(central)_ | big, unusual | **reference** | `worldveil/dejavu` ★ 6.8k | MIT | `dpwe/audfprint` |
| `fuzzy-matching` | Fast fuzzy matching of artist and track names | small, focused | **depend** | `rapidfuzz/RapidFuzz` ★ 4.2k | MIT | `seatgeek/thefuzz` |
| `library-manager-reference` | Mature music library manager that tags from MusicBrainz, as a design reference | big, standard | **reference** | `beetbox/beets` ★ 16k | MIT | `metabrainz/picard` |
| `graph-view` | Interactive draggable, zoomable graph of thousands of nodes | big, standard | **depend** | `antvis/G6` ★ 12k | MIT | `cytoscape/cytoscape.js` |
| `artwork-colors` | Extract dominant accent colors from album artwork | small, focused | **depend** | `DenDmitriev/DominantColors` ★ 144 | MIT | `indragiek/DominantColor` |
| `now-playing` | Detect current song playing in Apple Music | small, focused | **reference** | `Yvsleyen00941/Needle` ★ 5 | MIT | `Rayhanson-Git/stanza` |
| `global-shortcuts` | User-configurable global keyboard shortcut with recorder in preferences | small, focused | **depend** | `sindresorhus/KeyboardShortcuts` ★ 2.7k | MIT | `soffes/HotKey` |
| `app-updater` | Update check and install for a signed non-App-Store Mac app | big, standard | **depend** | `sparkle-project/Sparkle` ★ 10k | BSD-2-Clause | `mangerlahn/Latest` |
| `code-architecture-video` | Animated architecture walk-through generated from code with captions | big, unusual | **depend** | `tt-a1i/archify` ★ 111k | Apache-2.0 OR MIT | `ahmedkhaleel2004/gitdiagram` |
| `gui-agent` | Let a coding agent click through a Mac app | big, unusual | **depend** | `vercel-labs/agent-desktop` ★ 29k | Apache-2.0 | `Hammerspoon/hammerspoon` |
| `screen-recorder` | Record screen with smooth auto-zoom and export MP4 | big, standard | **reference** | `NickeManarin/ScreenToGif` ★ 28k | MS-PL | `wulkano/Kap` |
| `programmatic-video` | Assemble clips and title card into one video from a script | big, standard | **depend** | `remotion-dev/remotion` ★ 80k | MIT-0 | `nexu-io/html-video` |

## Pieces

### `audio-tags` · Read and write MP3, M4A and FLAC tags including artwork

_small, focused · python_

Why it matters: Without it the engine cannot read existing tags or write corrected tags and MusicBrainz IDs.

**Decision: REFERENCE** · `quodlibet/mutagen` (★ 2.0k, GPL-2.0-or-later) · confidence 0.78 · decided by rules+llm:claude-cli

Mutagen fits best (fit 0.82). It reads and writes MP3/ID3, MP4/M4A and FLAC tags and artwork, and it is healthy (pushed 43d ago, 1,254 dependents). It is GPL-2.0-or-later, and the project is MIT and public with GPL dependencies disallowed, so only reference is allowed. mediafile is MIT, but it wraps mutagen and imports it at runtime. Copying or adapting it would still pull in the GPL dependency, and it is below the popularity floor (121 stars). The safest route is to learn from mutagen's ID3, MP4 and FLAC frame handling and from mediafile's unified field mapping, then write our own small tag layer.

**License consequence:** GPL-2.0-or-later (strong_copyleft; project license MIT, public). GPL and the project will be published: copying or adapting makes it GPL, and even linking is risky. Reference only unless the project can be GPL. If we reference: Write our own code; do not paste or closely paraphrase the source.

**Obligations:** Clean-room: study quodlibet/mutagen for the approach only; write our own code and do not paste or closely paraphrase it.

**Risks:**
- Copyleft license (strong copyleft): copying or adapting would make a published project carry the same license.
- License findings disagree (GPL-2.0, GPL-2.0-or-later): check per-file headers.
- Writing our own tag I/O for ID3, MP4 atoms and FLAC picture blocks is real work, and the edge cases (ID3 versions, unsynchronisation, padding) are easy to get wrong.
- mediafile's MIT licence does not remove the GPL problem, because it needs mutagen at runtime. Don't treat it as a clean depend or adapt option.
- Reading mutagen's GPL source closely and then reproducing its structure could create derivative-work concerns. Take the approach from it, not the code.
- If the project's policy later allows GPL dependencies, depending on mutagen (or mediafile) would be much cheaper.

**Why the pick scored 0.561:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.82 | 0.35 | lexical 0.50 (matched audio, tag, music, flac); search rank #5 -&gt; 0.44; LLM 3/3: Core Python library reading and writing MP3, MP4/M4A, FLAC tags and artwork. |
| health | 0.88 | 0.2 | last push 43d ago; 54 contributors; issues closed in ~175d (median of 11); latest release 174d ago |
| popularity | 0.80 | 0.15 | 2,001 stars, above the 500 floor for this size |
| adoption | 0.93 | 0.1 | 1,254 dependents of pypi:mutagen@1.48.1; OpenSSF scorecard 7.6/10; published as pypi:mutagen |
| license | 0.25 | 0.1 | GPL-2.0 (strong_copyleft): GPL and the project will be published: copying or adapting makes it GPL, and even linking is risky. Reference only unless the project can be GPL. |
| authenticity | 0.80 | 0.1 | stargazer dates unavailable; 0.121 forks per star looks normal (weak check) |

Caveats on the pick: flag `gpl`.

**Runner-up:** `beetbox/mediafile` (★ 121, MIT), score 0.465; 121 stars vs 500 floor for small_focused; under 0.25x the floor, so not as a dependency

**Also considered:**
- `metabrainz/picard`: ★ 5.4k, GPL-2.0-or-later, score 0.387, `gpl`. Picard is a cross-platform music tagger powered by the MusicBrainz database
- `puddletag/puddletag`: ★ 667, NOASSERTION, score 0.296, `license-unclear`. Powerful, simple, audio tag editor for GNU/Linux
- `tinytag/tinytag`: ★ 843, MIT, score 0.239. Python library for reading audio file metadata
- `supermihi/pytaglib`: ★ 205, GPL-3.0, score 0.091, `gpl`, `below-floor`. Python audio tagging library
- `Blue9/AudioJack-GUI`: ★ 128, no license, score 0.077, `no-license`, `below-floor`, `dead`. :headphones: A YouTube-to-MP3 converter that automatically finds and adds ID3 tags to dow…
- `librosa/librosa`: ★ 10k, ISC, score 0.034. Python library for audio and music analysis
- `prakharsr/audiobook-creator`: ★ 554, NOASSERTION, score 0.026, `license-unclear`. Audiobook Creator converts books (EPUB, PDF, TXT, etc.) into fully voiced audiobooks with…
- `kitao/pyxel`: ★ 19k, NOASSERTION, score 0.014, `license-unclear`. A retro game engine for Python

### `musicbrainz-client` · MusicBrainz API client with rate limiting and user agent

_small, focused · python_

Why it matters: Lookups of recordings, artist credits and relationships would need hand-written rate limit handling.

**Decision: DEPEND** · `alastair/python-musicbrainzngs` (★ 296, BSD-2-Clause) · confidence 0.85 · decided by rules+llm:claude-cli

python-musicbrainzngs is the official Python MusicBrainz client (fit 0.77, LLM 3/3). Its README shows set_useragent, which covers the required user agent, and it parses recordings, artist credits and relationships. The read step found BSD-2-Clause (confidence 0.99) and a PyPI package, musicbrainzngs, so the NOASSERTION flag is resolved and it is MIT-compatible. At about 85 KB it is too big to copy, so depending is cheapest. Beets only embeds MusicBrainz access inside a 1.7 MB app, and Picard is GPL.

Install: `uv add musicbrainzngs`

**License consequence:** BSD-2-Clause (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we depend: Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Obligations:** Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Risks:**
- Below the star floor for its size class: niche, verify quality by reading it.
- No recent pushes: may be unmaintained; check open issues before relying on it.
- License findings disagree (BSD-2-Clause, NOASSERTION): check per-file headers.
- Last push 927 days ago, so it is stale and may get few fixes
- Its built-in rate limiting is basic (set_rate_limit), so check that it meets the 1 request/second policy
- Only 296 stars, below the popularity floor
- The GitHub license flag says NOASSERTION, although the read step found BSD-2-Clause

**Why the pick scored 0.361:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.77 | 0.35 | lexical 0.31 (matched musicbrainz, music, brainz); search rank #3 -&gt; 0.39; LLM 3/3: Official Python MusicBrainz webservice client; covers queries, relationships, and rate limiting. |
| health | 0.65 | 0.2 | last push 927d ago; 26 contributors; issues closed in ~94d (median of 8); no GitHub releases; n/a (neutral): release; small piece: a finished library may rarely change, penalty softened |
| popularity | 0.39 | 0.15 | 296 stars, below the 500 floor for this size |
| adoption | 0.30 | 0.1 | no registry package built from this repo |
| license | 0.50 | 0.1 | NOASSERTION (unknown): License not identified by tools (NOASSERTION): check by hand before copying; depend or reference meanwhile. |
| authenticity | 0.80 | 0.1 | stargazers not checked (under 300 stars); presumed fine |

Caveats on the pick: gate `star_floor` failed (296 stars vs 500 floor for small_focused); flag `license-unclear`; flag `below-floor`; flag `stale`.

**Runner-up:** `beetbox/beets` (★ 16k, MIT), score 0.267

**Also considered:**
- `metabrainz/picard`: ★ 5.4k, GPL-2.0-or-later, score 0.193, `gpl`. Picard is a cross-platform music tagger powered by the MusicBrainz database
- `TheWicklowWolf/Lidify`: ★ 616, MIT, score 0.119. Music discovery tool that provides recommendations based on selected Lidarr artists, usin…
- `modelcontextprotocol/python-sdk`: ★ 25k, MIT, score 0.069. The official Python SDK for Model Context Protocol servers and clients
- `pydantic/httpx2`: ★ 1.7k, BSD-3-Clause, score 0.068. A next generation HTTP client for Python. 🦋
- `lalinsky/musicbrainz-bot`: ★ 45, no license, score 0.062, `no-license`, `below-floor`, `dead`
- `httpie/cli`: ★ 39k, BSD-3-Clause, score 0.026, `stale`. 🥧 HTTPie CLI — modern, user-friendly command-line HTTP client for the API era. JSON suppo…
- `metabrainz/mbdata`: ★ 115, MIT, score 0.017, `below-floor`. MusicBrainz SQLAlchemy Models
- `metabrainz/picard-plugins`: ★ 180, no license, score 0.011, `no-license`, `below-floor`. Picard plugins: use 1.0 branch for Picard &lt; 2.0 (python 2/Qt4) and 2.0 branch for Picard…

### `tempo-detection` · Estimate BPM of a track from audio

_small, focused · python_

Why it matters: Same-tempo edges cannot be built when tags have missing or wrong BPM.

**Decision: DEPEND** · `librosa/librosa` (★ 10k, ISC) · confidence 0.88 · decided by rules+llm:claude-cli

librosa fits the piece well (fit 0.86). It ships beat.beat_track, which returns a tempo estimate, and that covers BPM within a couple of BPM. It is also very healthy: last push 0d ago, a release 2d ago, 155 contributors, 10k stars and 427 dependents on PyPI. Its ISC license is permissive, so it is compatible with the MIT public project, and it has no flags or known vulnerabilities. BeatNet fits too, but it is a neural model with heavier dependencies, weaker adoption (2 dependents) and a stale last push (246d ago), so it is the fallback if librosa's accuracy proves insufficient.

Install: `uv add librosa`

**License consequence:** ISC (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we depend: Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Obligations:** Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Risks:**
- librosa's beat_track tempo can show octave errors (half or double tempo), so accuracy within a couple of BPM should be checked on real tracks
- librosa is a large dependency, with numba, scipy and soundfile/audioread, for one small function
- OpenSSF scorecard is low (3.9/10)
- BeatNet is licensed CC-BY-4.0, which is unusual for code, if used as a fallback

**Why the pick scored 0.718:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.86 | 0.35 | lexical 0.49 (matched music, analysis, audio); search rank #4 -&gt; 0.77; LLM 3/3: Audio analysis library with beat_track and tempo estimation built in. |
| health | 0.89 | 0.2 | last push 0d ago; 155 contributors; issues closed in ~148d (median of 5); latest release 2d ago |
| popularity | 1.00 | 0.15 | 10,127 stars, above the 500 floor for this size |
| adoption | 0.76 | 0.1 | 427 dependents of pypi:librosa@0.11.0; OpenSSF scorecard 3.9/10; published as pypi:librosa |
| license | 1.00 | 0.1 | ISC (permissive): Permissive: depend, copy or adapt, keeping the copyright and license notice. |
| authenticity | 0.80 | 0.1 | stargazer dates unavailable; 0.129 forks per star looks normal (weak check) |

**Runner-up:** `mjhydri/BeatNet` (★ 546, CC-BY-4.0), score 0.518

**Also considered:**
- `beetbox/beets`: ★ 16k, MIT, score 0.257. music library manager and MusicBrainz tagger
- `ultralytics/ultralytics`: ★ 64k, AGPL-3.0, score 0.073, `gpl`, `agpl`. Ultralytics YOLO27, YOLO26, YOLO11, YOLOv8 — object detection, instance segmentation, sem…
- `google-deepmind/Temporal-3D-Pose-Kinetics`: ★ 223, Apache-2.0, score 0.059, `below-floor`, `stale`. Exploiting temporal context for 3D human pose estimation in the wild: 3D poses for the Ki…
- `olivesgatech/Estimation-of-acoustic-impedance-from-seismic-data-using-temporal-convolutional-network`: ★ 52, MIT, score 0.043, `below-floor`, `dead`. The repository has the PyTorch codes to reproduce the results for our recently accepted p…
- `DY2434/WiFlow-WiFi-Pose-Estimation-with-Spatio-Temporal-Decoupling`: ★ 24, Apache-2.0, score 0.037, `below-floor`
- `rccchoudhury/tempo`: ★ 30, no license, score 0.031, `no-license`, `below-floor`, `stale`. Implementation for TEMPO: Efficient Multi-View Pose Estimation, Tracking, and Forecasting…
- `vanoracai/Exploiting-Spatial-temporal-Relationships-for-3D-Pose-Estimation-via-Graph-Convolutional-Networks`: ★ 117, no license, score 0.030, `no-license`, `below-floor`, `dead`. code for ICCV 2019 Paper Exploiting Spatial-temporal Relationships for 3D Pose Estimation…
- `facebookresearch/TemporallyConsistentDepth`: ★ 96, NOASSERTION, score 0.150, ineligible, `license-unclear`, `below-floor`, `dead`. Code for our CVPR 2023 paper on online, temporally consistent depth estimation.

### `sample-detection` · Detect whether one track contains a piece of another, with timestamps

_big, unusual · python · central piece_

Why it matters: This is the novel core: finding undocumented sample relationships across the library.

**Decision: REFERENCE** · `worldveil/dejavu` (★ 6.8k, MIT) · confidence 0.78 · decided by rules+llm:claude-cli

This is the central, novel piece (big_unusual), so we should own the core and learn from existing work. Dejavu (MIT, 6.8k stars, 67 KB of Python) has the spectrogram-peak and hash fingerprinting in dejavu/logic/fingerprint.py. It is stale (last push 967 days ago, OpenSSF 2.9) and is built to identify songs from a database, not to find pairwise reused segments. Audfprint (MIT) fits better because it is landmark-based and made for locating excerpts with time offsets. It is dead (last push 2640 days ago, 627 stars), so we shouldn't depend on it. The plan is to study both and write our own pairwise matcher that uses offset-histogram voting for timestamps, and to use librosa only if we need feature extraction.

**License consequence:** MIT (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we reference: Write our own code; do not paste or closely paraphrase the source.

**Obligations:** Clean-room: study worldveil/dejavu for the approach only; write our own code and do not paste or closely paraphrase it.

**Risks:**
- No recent pushes: may be unmaintained; check open issues before relying on it.
- Both reference repos are stale or unmaintained, so we get no upstream fixes
- Dejavu is built around a database and microphone recognition, so it doesn't directly give pairwise segment timestamps
- Fingerprint matching handles exact or lightly altered samples well but may miss pitch-shifted or time-stretched samples
- Writing our own matcher costs more than adapting existing code

**Why the pick scored 0.305:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.63 | 0.35 | lexical 0.26 (matched audio, fingerprint); search rank #1 -&gt; 1.00; LLM 2/3: Python audio fingerprinting and recognition; a strong base for matching segments with offsets. |
| health | 0.52 | 0.2 | last push 967d ago; 23 contributors; issues closed in ~26d (median of 22); no GitHub releases; n/a (neutral): release |
| popularity | 0.57 | 0.15 | 6,795 stars, above the 5,000 floor for this size |
| adoption | 0.29 | 0.1 | OpenSSF scorecard 2.9/10; packages naming this repo as source do not match its name (likely republished copies) |
| license | 1.00 | 0.1 | MIT (permissive): Permissive: depend, copy or adapt, keeping the copyright and license notice. |
| authenticity | 0.80 | 0.1 | stargazer dates unavailable; 0.215 forks per star looks normal (weak check) |

Caveats on the pick: flag `stale`.

**Runner-up:** `dpwe/audfprint` (★ 627, MIT), score 0.285; 627 stars vs 5,000 floor for big_unusual; under 0.25x the floor, so not as a dependency

**Also considered:**
- `librosa/librosa`: ★ 10k, ISC, score 0.163. Python library for audio and music analysis
- `AddictedCS/soundfingerprinting`: ★ 1.0k, MIT, score 0.115, `below-floor`. Open source audio fingerprinting in .NET. An efficient algorithm for acoustic fingerprint…
- `acoustid/chromaprint`: ★ 1.5k, NOASSERTION, score 0.100, `license-unclear`, `below-floor`. C library for generating audio fingerprints used by AcoustID
- `huggingface/diffusers`: ★ 35k, Apache-2.0, score 0.083. 🤗 Diffusers: State-of-the-art diffusion models for image, video, and audio generation in…
- `AhmadHassan-BTed/NaSuno-SongHumanizer`: ★ 5.9k, MIT, score 0.035. AI audio watermark removal & forensic anti-attribution toolkit. Neutralizes Suno, Udio, a…
- `beetbox/beets`: ★ 16k, MIT, score 0.024. music library manager and MusicBrainz tagger
- `huggingface/transformers`: ★ 170k, Apache-2.0, score 0.021. 🤗 Transformers: the model-definition framework for state-of-the-art machine learning mode…
- `adblockradio/stream-audio-fingerprint`: ★ 780, MPL-2.0, score 0.072, ineligible, `below-floor`, `dead`. Audio landmark fingerprinting as a Node Stream module

### `fuzzy-matching` · Fast fuzzy matching of artist and track names

_small, focused · python_

Why it matters: Tags and MusicBrainz names differ and matches would be wrong or missed.

**Decision: DEPEND** · `rapidfuzz/RapidFuzz` (★ 4.2k, MIT) · confidence 0.90 · decided by rules+llm:claude-cli

RapidFuzz is the top candidate (fit 0.69, total 0.51). It is MIT-licensed, pushed today, released 15 days ago, has 58 contributors and 5,374 dependents, and ships a C++-speed core that covers the "fast" requirement. It has no built-in accent, feat./ft. or remaster-suffix handling. That is a small normalization step we would write ourselves and pass in through its `processor` hook, so the package still does the matching work. thefuzz is stale (last push 652d ago) and now wraps RapidFuzz. PolyFuzz is heavier and fits less well.

Install: `uv add RapidFuzz`

**License consequence:** MIT (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we depend: Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Obligations:** Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Risks:**
- Accent folding and feat./ft./remaster normalization are not included and must be written and tested by us.
- OpenSSF scorecard is only 5.6/10.
- Issue closure is slow (median ~1201d), so bug fixes upstream may take a long time.
- Native C++ extension means wheels or a compiler are needed on unusual platforms.

**Why the pick scored 0.512:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.69 | 0.35 | lexical 0.56 (matched fuzzy, match, string); search rank #1 -&gt; 1.00; LLM 2/3: Fast string similarity engine; strong base, but normalization must be added. |
| health | 0.84 | 0.2 | last push 0d ago; 58 contributors; issues closed in ~1201d (median of 14); latest release 15d ago |
| popularity | 0.96 | 0.15 | 4,246 stars, above the 500 floor for this size |
| adoption | 0.87 | 0.1 | 5,374 dependents of pypi:rapidfuzz@3.14.7; OpenSSF scorecard 5.6/10; published as pypi:rapidfuzz |
| license | 1.00 | 0.1 | MIT (permissive): Permissive: depend, copy or adapt, keeping the copyright and license notice. |
| authenticity | 0.80 | 0.1 | stargazer dates unavailable; 0.050 forks per star looks normal (weak check) |

**Runner-up:** `seatgeek/thefuzz` (★ 3.7k, MIT), score 0.221

**Also considered:**
- `MaartenGr/PolyFuzz`: ★ 805, MIT, score 0.199. Fuzzy string matching, grouping, and evaluation.
- `dedupeio/dedupe`: ★ 4.5k, MIT, score 0.173. :id: A python library for accurate and scalable fuzzy matching, record deduplication and…
- `Christopher-Thornton/hmni`: ★ 270, MIT, score 0.126, `below-floor`, `stale`. 📛 Fuzzy Name Matching with Machine Learning
- `gandersen101/spaczz`: ★ 259, MIT, score 0.116, `below-floor`, `stale`. Fuzzy matching and more functionality for spaCy.
- `axiak/fuzzyset`: ★ 233, no license, score 0.094, `no-license`, `below-floor`, `stale`. A simple fuzzy matching set for python strings
- `databricks-industry-solutions/fuzzy-item-matching`: ★ 12, NOASSERTION, score 0.016, `license-unclear`, `below-floor`, `dead`. Use machine learning and the Databricks Lakehouse Platform for product matching that can…
- `seatgeek/fuzzywuzzy`: ★ 9.2k, GPL-2.0, score 0.304, ineligible, `gpl`, `dead`. Fuzzy String Matching in Python
- `google/unisim`: ★ 149, MIT, score 0.105, ineligible, `below-floor`, `stale`. UniSim is a package for efficient similarity computation, fuzzy matching, and clustering…

### `library-manager-reference` · Mature music library manager that tags from MusicBrainz, as a design reference

_big, standard · python_

Why it matters: Without it the matching, confidence and plugin design is invented from scratch.

**Decision: REFERENCE** · `beetbox/beets` (★ 16k, MIT) · confidence 0.80 · decided by rules+llm:claude-cli

The piece asks for a design reference to study import flow, match confidence and plugin system. It does not ask for a library manager to run inside the project. beets is the best match: fit 0.91, MIT license, last push 2d ago, 821 contributors, and a repo map showing the import flow (beets/ui/commands/import_) and a metadata-source plugin system. The rules' "depend" answer would pull in a whole 1.7 MB application when the goal is to learn the approach. Reference mode is allowed for beets and fits the stated need. Picard is GPL, so reference is its only option, and it is not a library manager.

**License consequence:** MIT (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we reference: Write our own code; do not paste or closely paraphrase the source.

**Obligations:** Clean-room: study beetbox/beets for the approach only; write our own code and do not paste or closely paraphrase it.

**Risks:**
- Known vulnerabilities (OSV): pypi:beets PYSEC-2026-2397 / CVE-2026-42052: beets has a Cross-site Scripting vulnerabilit, pypi:beets GHSA-3gxm-wfjx-m847 / CVE-2026-42052: beets has a Cross-site Scripting vulnerab
- The rules engine suggested depend; if the project later wants to embed beets as a library, revisit and check the open XSS CVE-2026-42052 first.
- beets is a large codebase (164 source files), so the study needs focus on the import, autotag and plugin modules.
- Two advisories (PYSEC-2026-2397 / GHSA-3gxm-wfjx-m847) are listed for beets; they matter only if it is installed.
- Reference mode means writing our own matching code, which costs more than depending on a package.

**Why the pick scored 0.725:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.91 | 0.35 | lexical 0.59 (matched music, tag, manag, musicbrainz, brainz); search rank #1 -&gt; 1.00; LLM 3/3: Python library manager with MusicBrainz tagging, import flow, and plugins. |
| health | 0.88 | 0.2 | last push 2d ago; 821 contributors; issues closed in ~177d (median of 11); latest release 9d ago |
| popularity | 0.75 | 0.15 | 16,087 stars, above the 5,000 floor for this size |
| adoption | 0.69 | 0.1 | 83 dependents of pypi:beets@2.15.0; OpenSSF scorecard 5.8/10; published as pypi:beets |
| license | 1.00 | 0.1 | MIT (permissive): Permissive: depend, copy or adapt, keeping the copyright and license notice. |
| authenticity | 0.80 | 0.1 | stargazer dates unavailable; 0.139 forks per star looks normal (weak check) |

**Runner-up:** `metabrainz/picard` (★ 5.4k, GPL-2.0-or-later), score 0.299

**Also considered:**
- `guillevc/yubal`: ★ 1.8k, MIT, score 0.151, `below-floor`. Self-hosted YouTube Music downloader. Tags, organizes, and keeps playlists in sync.
- `librosa/librosa`: ★ 10k, ISC, score 0.144. Python library for audio and music analysis
- `metasauce/beets-flask`: ★ 475, MIT, score 0.116, `below-floor`. An opinionated docker container for a web-interface around the music organizer beets
- `Marekkon5/onetagger`: ★ 1.1k, GPL-3.0, score 0.100, `gpl`, `below-floor`. Music tagger for Windows, MacOS and Linux with Beatport, Discogs, Musicbrainz, Spotify, T…
- `kitao/pyxel`: ★ 19k, NOASSERTION, score 0.038, `license-unclear`. A retro game engine for Python
- `plamere/OrganizeYourMusic`: ★ 272, no license, score 0.025, `no-license`, `below-floor`. Organize your saved music on Spotify
- `SheetAble/SheetAble`: ★ 469, AGPL-3.0, score 0.022, `gpl`, `agpl`, `below-floor`, `stale`. Self-hosted music sheet organizing software
- `digimezzo/dopamine-windows`: ★ 2.1k, GPL-3.0, score 0.021, `gpl`, `below-floor`. Audio player which tries to make organizing and listening to music as simple and pretty a…

### `graph-view` · Interactive draggable, zoomable graph of thousands of nodes

_big, standard · javascript_

Why it matters: The main screen of the app is the graph; building one from scratch is large.

**Decision: DEPEND** · `antvis/G6` (★ 12k, MIT) · confidence 0.72 · decided by rules+llm:claude-cli

antvis/G6 is the best fit (0.87). It is a full graph framework with built-in drag, zoom, many edge types and parallel-edge handling, so it covers the whole job. It is MIT and fits the public MIT project. It is also healthy: the last push was 2 days ago, it has 231 contributors, and it has 12k stars. The piece is big and standard, so depending on the whole package beats copying parts out. Cytoscape.js is a close second, with much wider adoption (6,219 dependents against 151) and a fresher release. It scored lower on fit and overall, so I keep the rules' pick.

Install: `npm i g6`

**License consequence:** MIT (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we depend: Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Obligations:** Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Risks:**
- Latest G6 release is 243 days old, which is stale compared with its recent commits.
- Adoption is low (151 dependents), so there is less community help than Cytoscape.js has.
- Performance with several thousand nodes in a SwiftUI WKWebView is untested and needs a quick spike. Use the canvas or WebGL renderer.
- Docs and community are mostly Chinese-language.
- If the G6 spike fails on performance, fall back to Cytoscape.js. Sigma.js is a WebGL option for very large graphs, but it has 0 dependents and is on an alpha release.

**Why the pick scored 0.667:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.87 | 0.35 | lexical 0.37 (matched graph, visualizat); search rank #1 -&gt; 1.00; LLM 3/3: Full graph framework with built-in drag, zoom, and typed edges; fits the job. |
| health | 0.91 | 0.2 | last push 2d ago; 231 contributors; issues closed in ~72d (median of 8); latest release 243d ago |
| popularity | 0.70 | 0.15 | 12,430 stars, above the 5,000 floor for this size |
| adoption | 0.70 | 0.1 | 151 dependents of npm:@antv/g6@5.1.1; OpenSSF scorecard 4.5/10; published as npm:@antv/g6 |
| license | 1.00 | 0.1 | MIT (permissive): Permissive: depend, copy or adapt, keeping the copyright and license notice. |
| authenticity | 0.80 | 0.1 | stargazer dates unavailable; 0.133 forks per star looks normal (weak check) |

**Runner-up:** `cytoscape/cytoscape.js` (★ 11k, MIT), score 0.618

**Also considered:**
- `jacomyal/sigma.js`: ★ 12k, MIT, score 0.585. A JavaScript library aimed at visualizing graphs of hundreds of thousands of nodes and ed…
- `AykutSarac/jsoncrack.com`: ★ 45k, Apache-2.0, score 0.168. ✨ Innovative and open-source visualization application that transforms various data forma…
- `swimlane/ngx-graph`: ★ 996, MIT, score 0.140, `below-floor`. Graph visualization library for angular
- `eisman/neo4jd3`: ★ 1.5k, MIT, score 0.093, `below-floor`, `dead`. Neo4j graph visualization using D3.js
- `pyg-team/pytorch_geometric`: ★ 24k, MIT, score 0.091. Graph Neural Network Library for PyTorch
- `samizdatco/arbor`: ★ 2.7k, no license, score 0.083, `no-license`, `below-floor`, `dead`. a graph visualization library using web workers and jQuery
- `brendangregg/FlameGraph`: ★ 20k, no license, score 0.035, `no-license`, `stale`. Stack trace visualizer
- `plotly/plotly.py`: ★ 19k, MIT, score 0.035. The interactive graphing library for Python :sparkles:

### `artwork-colors` · Extract dominant accent colors from album artwork

_small, focused · swift_

Why it matters: Artist nodes and detail panel would lose artwork-based theming.

**Decision: DEPEND** · `DenDmitriev/DominantColors` (★ 144, MIT) · confidence 0.85 · decided by rules+llm:claude-cli

DenDmitriev/DominantColors is a direct fit (fit 0.84). Its README shows `image.dominantColors(max: 6)` for CGImage, UIImage and NSImage, and it supports iOS and macOS. It is actively maintained: last push 51 days ago, 7 contributors, issues closed in about 5 days, and a recent release. It is MIT, so it is compatible with the MIT project and allows depend. The runner-up, indragiek/DominantColor, has more stars but is flagged dead (last push 1324 days ago, issues closed in about 386 days). That makes it a worse thing to depend on, even though it is a similar fit.

Install: `.package(url: "https://github.com/DenDmitriev/DominantColors", from: "<latest release tag>")`

**License consequence:** MIT (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we depend: Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Obligations:** Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Risks:**
- Below the star floor for its size class: niche, verify quality by reading it.
- Only 144 stars, below the 500 floor for this size, so community adoption is thin.
- The library is about 132 KB across 35 files. If we only need a simple k-means palette, it brings more code than necessary.
- Needs a check that the library's minimum OS and Swift versions match the app's targets.
- No deps.dev record, so downstream adoption is unverified.

**Why the pick scored 0.538:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.84 | 0.35 | lexical 0.60 (matched color, imag, detect); search rank #4 -&gt; 0.48; LLM 3/3: Swift library extracting dominant colors from an image, a direct fit. |
| health | 0.93 | 0.2 | last push 51d ago; 7 contributors; issues closed in ~5d (median of 8); latest release 51d ago |
| popularity | 0.23 | 0.15 | 144 stars, below the 500 floor for this size |
| adoption | 0.50 | 0.1 | no deps.dev record for this repo (neutral, not a penalty) |
| license | 1.00 | 0.1 | MIT (permissive): Permissive: depend, copy or adapt, keeping the copyright and license notice. |
| authenticity | 0.80 | 0.1 | stargazers not checked (under 300 stars); presumed fine |

Caveats on the pick: gate `star_floor` failed (144 stars vs 500 floor for small_focused); flag `below-floor`.

**Runner-up:** `indragiek/DominantColor` (★ 986, MIT), score 0.513

**Also considered:**
- `2dubu/PaletteKit`: ★ 32, MIT, score 0.462, `below-floor`. Extract color palettes from images and make compact image placeholders, in Swift.
- `gkye/ComplimentaryGradientView`: ★ 733, MIT, score 0.291, `dead`. Create complementary gradients generated from dominant and prominent colors in supplied i…
- `csharpseattle/DominantColors`: ★ 5, no license, score 0.146, `no-license`, `below-floor`, `dead`. This demonstrates how to find the dominant colors in an image. Included are Swift and com…
- `dqhieu/UIGradient`: ★ 271, MIT, score 0.126, `below-floor`, `dead`. A simple and powerful library for using gradient layer, image, color
- `geragarazagh/pixlift`: ★ 9, MIT, score 0.015, `below-floor`. Screen capture for Mac: screenshots, recordings, text and color, saved, copied or both.
- `KeplSiv/FolderForge`: ★ 121, MIT, score 0.004, `below-floor`. Open-source macOS folder customization with presets, rules, and recursive workspace styli…
- `jathu/UIImageColors`: ★ 3.3k, MIT, score 0.398, ineligible, `dead`. Fetches the most dominant and prominent colors from an image.
- `iran-react-community/rn-dominant-color`: ★ 52, MIT, score 0.153, ineligible, `below-floor`, `dead`. Library to extract the dominant colors from an image in React Native both android and ios!

### `now-playing` · Detect current song playing in Apple Music

_small, focused · swift_

Why it matters: Highlighting and jumping to the playing song would not work.

**Decision: REFERENCE** · `Yvsleyen00941/Needle` (★ 5, MIT) · confidence 0.72 · decided by rules+llm:claude-cli

Needle fits best (fit 0.81, LLM 3/3): it is a Mac widget showing the current Apple Music track, MIT licensed, and pushed 4 days ago. However, it is about 194 KB of source with an Objective-C bridge to the private MediaRemote API, and the piece only needs track observation. That is too big to copy, and it has no installable package, only 5 stars. Reading how NowPlaying.swift and NeedleBridge.m work, then writing a small observer of our own, is the cheapest trustworthy route, so I agree with the rules.

**License consequence:** MIT (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we reference: Write our own code; do not paste or closely paraphrase the source.

**Obligations:** Clean-room: study Yvsleyen00941/Needle for the approach only; write our own code and do not paste or closely paraphrase it.

**Risks:**
- Below the star floor for its size class: niche, verify quality by reading it.
- Needle relies on a private MediaRemote bridge, which may break on newer macOS and is not suitable for App Store distribution
- Needle needs macOS 26 or later and has only 5 stars, so it is a low-adoption project
- Apple Music can also be observed through the public distributed notification com.apple.Music.playerInfo or ScriptingBridge, which may be simpler than copying the bridge
- Automation permission prompts may be needed for AppleScript or ScriptingBridge

**Why the pick scored 0.439:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.81 | 0.35 | lexical 0.67 (matched now, play, appl, music, maco); search rank #10 -&gt; 0.17; LLM 3/3: Mac widget showing the current Apple Music track's title, artist, and cover. |
| health | 0.78 | 0.2 | last push 4d ago; 3 contributors; latest release 37d ago; n/a (neutral): issues |
| popularity | 0.02 | 0.15 | 5 stars, below the 500 floor for this size |
| adoption | 0.50 | 0.1 | no deps.dev record for this repo (neutral, not a penalty) |
| license | 1.00 | 0.1 | MIT (permissive): Permissive: depend, copy or adapt, keeping the copyright and license notice. |
| authenticity | 0.80 | 0.1 | stargazers not checked (under 300 stars); presumed fine |

Caveats on the pick: gate `star_floor` failed (5 stars vs 500 floor for small_focused; under 0.25x the floor, so not as a dependency); flag `below-floor`.

**Runner-up:** `Rayhanson-Git/stanza` (★ 10, MIT), score 0.411; 10 stars vs 500 floor for small_focused; under 0.25x the floor, so not as a dependency

**Also considered:**
- `siliconile/Nook`: ★ 10, MIT, score 0.248, `below-floor`. Free, open-source notch app for macOS: Now Playing (any player, incl. browsers), volume/b…
- `egemertbalcik/Ledge`: ★ 31, GPL-3.0, score 0.207, `gpl`, `below-floor`. Free, open-source notch app for MacBook: turns the Mac notch into a Dynamic Island-style…
- `pock/now-playing-widget`: ★ 5, MIT, score 0.130, `below-floor`. Media information at a glance with gestures for media controls included
- `playportdev/playport`: ★ 924, GPL-3.0, score 0.097, `gpl`. Playport runs Windows games, 64-bit and now 32-bit, on a stock, non-jailbroken iPhone. In…
- `ivanvorobei/SPStorkController`: ★ 2.7k, MIT, score 0.091, `dead`. Now playing controller from Apple Music, Mail & Podcasts Apple's apps.
- `HarshilShah/DeckTransition`: ★ 2.2k, MIT, score 0.082, `dead`. A library to recreate the iOS Apple Music now playing transition
- `f728743/AppleMusicStylePlayer`: ★ 149, MIT, score 0.039, `below-floor`. Apple Music Now Playing View Animation/Transition
- `sebjvidal/Apple-Music-UI-Demo`: ★ 280, no license, score 0.027, `no-license`, `below-floor`, `stale`. An Xcode project demonstrating how to recreate Apple Music's Now Playing view controller…

### `global-shortcuts` · User-configurable global keyboard shortcut with recorder in preferences

_small, focused · swift_

Why it matters: Users could not set their own hotkey to summon the app.

**Decision: DEPEND** · `sindresorhus/KeyboardShortcuts` (★ 2.7k, MIT) · confidence 0.93 · decided by rules+llm:claude-cli

KeyboardShortcuts does the whole job: user-customizable global shortcuts with a ready-made recorder (SwiftUI Recorder and RecorderCocoa) and registration through HotKey.swift. Fit is 0.92. It is MIT licensed, so it is compatible with the project's MIT policy. It is also healthy, with a push and release 95 days ago, 36 contributors and 2,749 stars, and it has no flags or known vulnerabilities. HotKey has no recorder UI and is stale at 717 days, so it would leave the recorder piece to build. Depending on KeyboardShortcuts through Swift Package Manager is the cheapest trustworthy option.

Install: `.package(url: "https://github.com/sindresorhus/KeyboardShortcuts", from: "<latest release tag>")`

**License consequence:** MIT (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we depend: Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Obligations:** Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Risks:**
- OpenSSF scorecard is only 3.5/10
- Issues take a long time to close (median ~494 days), so fixes may be slow
- Requires macOS 10.15+
- Single-maintainer dependency, so upstream could stall

**Why the pick scored 0.699:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.92 | 0.35 | lexical 0.64 (matched shortcut, global, maco, user, swiftui); search rank #1 -&gt; 1.00; LLM 3/3: Provides user-customizable global shortcuts with a recorder UI for macOS apps. |
| health | 0.84 | 0.2 | last push 95d ago; 36 contributors; issues closed in ~494d (median of 24); latest release 95d ago |
| popularity | 0.87 | 0.15 | 2,749 stars, above the 500 floor for this size |
| adoption | 0.33 | 0.1 | OpenSSF scorecard 3.5/10; no registry package built from this repo |
| license | 1.00 | 0.1 | MIT (permissive): Permissive: depend, copy or adapt, keeping the copyright and license notice. |
| authenticity | 0.80 | 0.1 | stargazer dates unavailable; 0.092 forks per star looks normal (weak check) |

**Runner-up:** `soffes/HotKey` (★ 1.1k, MIT), score 0.326

**Also considered:**
- `MonitorControl/MonitorControl`: ★ 35k, MIT, score 0.203. 🖥 Control your display's brightness & volume on your Mac as if it was a native Apple Disp…
- `zenangst/KeyboardCowboy`: ★ 2.3k, NOASSERTION, score 0.173, `license-unclear`. :keyboard: The missing keyboard shortcut utility for macOS
- `rxhanson/Rectangle`: ★ 31k, NOASSERTION, score 0.166, `license-unclear`. Move and resize windows on macOS with keyboard shortcuts and snap areas
- `DragonKingIO/Cadenza-voice`: ★ 27, MIT, score 0.113, `below-floor`. Local-first voice input for macOS (随言). Hold a shortcut, speak, and the text is typed at…
- `Wunderlandmedia/HotkeyClash`: ★ 265, GPL-2.0, score 0.108, `gpl`, `below-floor`. Find where your keyboard shortcuts clash. A free, open-source macOS menu bar app that det…
- `fnesveda/ExternalDisplayBrightness`: ★ 377, MIT, score 0.098, `below-floor`, `dead`. A Mac app to control the brightness of external displays using keyboard shortcuts
- `Vatsal057/Glide`: ★ 52, MIT, score 0.070, `below-floor`. Advanced trackpad gestures for macOS
- `Disconnecter/MicStatusAI`: ★ 7, MIT, score 0.020, `below-floor`. Native macOS menu bar microphone status and volume utility

### `app-updater` · Update check and install for a signed non-App-Store Mac app

_big, standard · swift_

Why it matters: Distribution outside the App Store needs a safe update mechanism.

**Decision: DEPEND** · `sparkle-project/Sparkle` (★ 10k, BSD-2-Clause) · confidence 0.93 · decided by rules+llm:claude-cli

Sparkle is the standard macOS update framework (fit 0.90, LLM 3/3). It checks for updates and installs signed downloads, which is what this piece needs. It is very healthy: last push today, 236 contributors, a release 2 days ago and 10k stars. It is also published as a Swift Package. The license is flagged unclear because the tools returned NOASSERTION, but the license file match reads BSD-2-Clause (permissive, confidence 0.6), so depending on it is safe for an MIT project. Latest is GPL-3.0 and only notifies about updates, and WinSparkle targets Windows, so neither fits.

Install: `.package(url: "https://github.com/sparkle-project/Sparkle", from: "<latest release tag>")`

**License consequence:** BSD-2-Clause (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we depend: Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Obligations:** Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Risks:**
- License findings disagree (BSD-2-Clause, NOASSERTION, Zlib): check per-file headers.
- License was not identified by tools (NOASSERTION); the file match to BSD-2-Clause has only 0.6 confidence, so check the LICENSE file by hand. Sparkle bundles external components that carry their own licenses (the Vendor/ directory).
- OpenSSF scorecard is low (3.8/10).
- Sparkle is mostly Objective-C, with some Swift, so it is a binary or SwiftPM dependency, not Swift source you can read as easily.
- Signing keys and the appcast feed must be set up and kept safe.

**Why the pick scored 0.612:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.90 | 0.35 | lexical 0.54 (matched updat, maco, softwar); search rank #1 -&gt; 1.00; LLM 3/3: Standard macOS update framework; checks for updates and installs signed downloads. |
| health | 1.00 | 0.2 | last push 0d ago; 236 contributors; issues closed in ~0d (median of 5); latest release 2d ago |
| popularity | 0.65 | 0.15 | 10,065 stars, above the 5,000 floor for this size |
| adoption | 0.35 | 0.1 | OpenSSF scorecard 3.8/10; no registry package built from this repo |
| license | 0.50 | 0.1 | NOASSERTION (unknown): License not identified by tools (NOASSERTION): check by hand before copying; depend or reference meanwhile. |
| authenticity | 0.80 | 0.1 | stargazer dates unavailable; 0.116 forks per star looks normal (weak check) |

Caveats on the pick: flag `license-unclear`.

**Runner-up:** `mangerlahn/Latest` (★ 4.9k, GPL-3.0), score 0.164; 4,887 stars vs 5,000 floor for big_standard

**Also considered:**
- `vslavik/winsparkle`: ★ 1.5k, MIT, score 0.157, `below-floor`. App update framework for Windows, inspired by Sparkle for macOS
- `chengffei/uptick`: ★ 6, GPL-3.0, score 0.123, `gpl`, `below-floor`. Free, open-source Mac app updater and MacUpdater alternative. Finds updates from the App…
- `electron-userland/electron-builder`: ★ 15k, MIT, score 0.052. A complete solution to package and build a ready for distribution Electron app with “auto…
- `ravibpatel/AutoUpdater.NET`: ★ 3.5k, MIT, score 0.043, `below-floor`. AutoUpdater.NET is a class library that allows .NET developers to easily add auto update…
- `ImranR98/Obtainium`: ★ 23k, GPL-3.0, score 0.041, `gpl`. Get Android app updates straight from the source.
- `kizitonwose/PodsUpdater`: ★ 523, MIT, score 0.038, `below-floor`, `dead`. A macOS app that helps you manage dependency releases in your Podfile.
- `fwupd/fwupd`: ★ 4.3k, LGPL-2.1, score 0.035, `below-floor`. A system daemon to allow session software to update firmware
- `Romanitho/Winget-AutoUpdate`: ★ 2.1k, MIT, score 0.034, `below-floor`. WAU daily updates apps as system and notify connected users. (Allowlist and Blocklist sup…
- `sbabic/swupdate`: ★ 1.9k, GPL-2.0, score 0.028, `gpl`, `below-floor`. Software Update for Embedded Systems
- `MonitorControl/MonitorControl`: ★ 35k, MIT, score 0.027. 🖥 Control your display's brightness & volume on your Mac as if it was a native Apple Disp…
- `byJoey/wk-Auto-update`: ★ 739, no license, score 0.026, `no-license`, `below-floor`. 视频教程
- `javiersantos/AppUpdater`: ★ 2.0k, Apache-2.0, score 0.025, `below-floor`, `stale`. A library that checks for your apps' updates on Google Play, GitHub, Amazon, F-Droid or y…
- `Blankj/AndroidUtilCode`: ★ 34k, Apache-2.0, score 0.024, `stale`. :fire: Android developers should collect the following utils(updating).
- `MZCretin/AutoUpdateProject`: ★ 1.1k, no license, score 0.021, `no-license`, `below-floor`. App 内部更新 提供12种更新的样式 支持Android全系统版本 支持自定义UI 断点续传
- `WVector/AppUpdate`: ★ 3.6k, no license, score 0.019, `no-license`, `below-floor`, `dead`. 🚀 Android 版本更新 🚀 a library for android version update 🚀
- `update4j/update4j`: ★ 807, Apache-2.0, score 0.155, ineligible, `below-floor`, `stale`. Create your own auto-update framework
- `iffy/electron-updater-example`: ★ 630, Unlicense, score 0.131, ineligible, `below-floor`, `dead`. A complete example showing how to use `electron-updater`
- `grimdoomer/Xbox360BadUpdate`: ★ 2.3k, no license, score 0.116, ineligible, `no-license`, `below-floor`. Software only hypervisor exploit for Xbox 360

### `code-architecture-video` · Animated architecture walk-through generated from code with captions

_big, unusual_

Why it matters: Hand-drawing diagrams would be needed and would go stale.

**Decision: DEPEND** · `tt-a1i/archify` (★ 111k, Apache-2.0 OR MIT) · confidence 0.72 · decided by rules+llm:claude-cli

archify is the closest match (fit 0.87): it generates architecture diagrams from a codebase and story walkthroughs rendered as 1080p video. It is permissive (Apache-2.0 OR MIT, which suits our MIT project), it was pushed to today, it has 114 contributors, issues close in about 4 days, and it had a release 10 days ago. gitdiagram also makes captioned videos, but it is a hosted web app with weaker health (5 contributors, no releases) and fit (0.67), so it is better as the fallback.

Install: `npm i archify-repository`

**License consequence:** Apache-2.0 OR MIT (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we depend: Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing. Apache-2.0: carry the upstream NOTICE file if it has one; state changes.

**Obligations:** Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing. Apache-2.0: carry the upstream NOTICE file if it has one; state changes.

**Risks:**
- License findings disagree (Apache-2.0, Apache-2.0 OR MIT, MIT): check per-file headers.
- Reading the repo was incomplete (1 error(s)); evidence is partial.
- Adoption is thin: the npm package has 0 dependents, and the repo is large (about 8.8 MB, 309 source files) and AI-agent oriented, so the video pipeline may be hard to run headless in CI.
- The 111k star count is unusually high for its adoption signals, and stargazer dates were unavailable, so popularity may be inflated.
- The README says it turns ideas into interactive HTML. Code-to-architecture video is one feature among many, so verify it can produce captioned module and data-flow clips from our codebase.
- The package name (@tt-a1i/archify-dsh) may not match the full tool, so confirm which package ships the video feature.

**Why the pick scored 0.698:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.87 | 0.35 | lexical 0.60 (matched visualizat, architectur, diagram, codebas, video); search rank #4 -&gt; 0.67; LLM 3/3: Creates architecture diagrams from codebases plus story videos and walkthroughs. |
| health | 1.00 | 0.2 | last push 0d ago; 114 contributors; issues closed in ~4d (median of 8); latest release 10d ago |
| popularity | 1.00 | 0.15 | 111,034 stars, above the 5,000 floor for this size |
| adoption | 0.29 | 0.1 | 0 dependents of npm:@tt-a1i/archify-dsh@1.2.0; published as npm:@tt-a1i/archify-dsh |
| license | 1.00 | 0.1 | Apache-2.0 (permissive): Permissive: depend, copy or adapt, keeping the copyright and license notice. |
| authenticity | 0.80 | 0.1 | stargazer dates unavailable; 0.069 forks per star looks normal (weak check) |

**Runner-up:** `ahmedkhaleel2004/gitdiagram` (★ 20k, MIT), score 0.392

**Also considered:**
- `algorithm-visualizer/algorithm-visualizer`: ★ 50k, MIT, score 0.218, `stale`. :fireworks:Interactive Online Platform that Visualizes Algorithms from Code
- `motion-canvas/motion-canvas`: ★ 21k, MIT, score 0.192. Visualize Your Ideas With Code
- `NaiboWang/EasySpider`: ★ 45k, AGPL-3.0, score 0.029, `gpl`, `agpl`. A visual no-code/code-free web crawler/spider易采集：一个可视化浏览器自动化测试/数据采集/网页爬虫软件，可以无代码图形化的设计和执行…
- `d3plus/d3plus`: ★ 1.6k, MIT, score 0.020, `below-floor`. A javascript library that extends D3.js to enable fast and beautiful visualizations.
- `square/cubism`: ★ 4.9k, NOASSERTION, score 0.019, `license-unclear`, `below-floor`, `stale`. Cubism.js: A JavaScript library for time series visualization.
- `terkelg/awesome-creative-coding`: ★ 16k, no license, score 0.204, ineligible, `no-license`. Creative Coding: Generative Art, Data visualization, Interaction Design, Resources.
- `microsoft/chart-parts`: ★ 605, MIT, score 0.125, ineligible, `below-floor`. A flexible, React-friendly, Grammar of Graphics for data visualization
- `scotthmurray/d3-book`: ★ 2.4k, NOASSERTION, score 0.101, ineligible, `license-unclear`, `below-floor`. Code examples for “Interactive Data Visualization for the Web”

### `gui-agent` · Let a coding agent click through a Mac app

_big, unusual_

Why it matters: Demo recording would not be repeatable.

**Decision: DEPEND** · `vercel-labs/agent-desktop` (★ 29k, Apache-2.0) · confidence 0.90 · decided by rules+llm:claude-cli

vercel-labs/agent-desktop is a direct match (fit 0.88, LLM 3/3). It is a computer-use CLI that drives macOS apps through the accessibility tree, and it has an MCP module in src/mcp. It is healthy: last push today, a release 6d ago, 10 contributors, and about 29k stars. Its Apache-2.0 license is permissive and compatible with the MIT public project, and no flags or vulnerabilities are listed. Depending on it as an installed npm package does the whole job, so copying or adapting its large Rust codebase would add cost for no gain. Hammerspoon is general Lua automation, not agent-oriented, and its README says v1 is unmaintained.

Install: `npm i agent-desktop`

**License consequence:** Apache-2.0 (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we depend: Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing. Apache-2.0: carry the upstream NOTICE file if it has one; state changes.

**Obligations:** Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing. Apache-2.0: carry the upstream NOTICE file if it has one; state changes.

**Risks:**
- Requires the macOS Accessibility permission grant for the host process
- Snapshots and screenshots may contain private desktop content and must stay out of public logs
- No deps.dev adoption record, so real-world usage is unverified beyond stars
- Fast-moving project, so pin a version

**Why the pick scored 0.683:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.88 | 0.35 | lexical 0.68 (matched maco, automat, comput, accessibility, agent, mcp); search rank #3 -&gt; 0.66; LLM 3/3: Computer-use CLI for AI agents with accessibility APIs; fits opening, clicking, and typing. |
| health | 0.86 | 0.2 | last push 0d ago; 10 contributors; issues closed in ~21d (median of 5); latest release 6d ago |
| popularity | 0.88 | 0.15 | 29,089 stars, above the 5,000 floor for this size |
| adoption | 0.50 | 0.1 | no deps.dev record for this repo (neutral, not a penalty) |
| license | 1.00 | 0.1 | Apache-2.0 (permissive): Permissive: depend, copy or adapt, keeping the copyright and license notice. |
| authenticity | 0.80 | 0.1 | stargazer dates unavailable; 0.075 forks per star looks normal (weak check) |

**Runner-up:** `Hammerspoon/hammerspoon` (★ 17k, MIT), score 0.414

**Also considered:**
- `appium/appium`: ★ 22k, Apache-2.0 OR ISC, score 0.369. Cross-platform automation framework for all kinds of apps, built on top of the W3C WebDri…
- `openai/tart`: ★ 8.3k, NOASSERTION, score 0.167, `license-unclear`. macOS and Linux VMs on Apple Silicon to use in CI and other automations
- `frenck/spook`: ★ 2.3k, MIT, score 0.114, `below-floor`. A scary 👻 powerful toolbox 🧰 for Home Assistant 🏡
- `ersinkoc/phonebox`: ★ 17k, MIT, score 0.049. Turn an old Android phone into a customizable desk panel and touch control deck for Windo…
- `custom-components/places`: ★ 225, GPL-3.0, score 0.036, `gpl`, `below-floor`. Component to integrate with OpenStreetMap Reverse Geocode (places)
- `geerlingguy/ansible-collection-mac`: ★ 394, MIT, score 0.028, `below-floor`. Collection of macOS automation tools for Ansible.
- `lab421/forel`: ★ 1.1k, GPL-3.0, score 0.025, `gpl`, `below-floor`. File automation for macOS. The open source Hazel alternative for macOS.
- `nielsfaber/scheduler-component`: ★ 938, Apache-2.0, score 0.023, `below-floor`. Custom component for HA that enables the creation of scheduler entities

### `screen-recorder` · Record screen with smooth auto-zoom and export MP4

_big, standard · needs `gui-agent`_

Why it matters: Clean zoomed recordings would need manual editing.

**Decision: REFERENCE** · `NickeManarin/ScreenToGif` (★ 28k, MS-PL) · confidence 0.60 · decided by rules+llm:claude-cli

ScreenToGif is the strongest candidate: it is healthy (pushed 3d ago, 121 contributors, 28k stars) and permissively licensed (MS-PL). However, it is a standalone WPF desktop app with no registry package, so there is nothing to install as a dependency. Its fit notes also say auto-zoom is not mentioned, so the piece's core feature is missing. Kap has the same gap and is stale (last push 764d ago), and Screenity is GPL-3.0 and limited to reference. Learning the capture and export approach from ScreenToGif and Kap, then writing our own zoom logic, is the cheapest trustworthy option.

**License consequence:** MS-PL (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we reference: Write our own code; do not paste or closely paraphrase the source.

**Obligations:** Clean-room: study NickeManarin/ScreenToGif for the approach only; write our own code and do not paste or closely paraphrase it.

**Risks:**
- No candidate shows auto-zoom, so the zoom feature must be built from scratch.
- ScreenToGif is a Windows-only C#/WPF app and may not match our target stack.
- Writing our own recorder and MP4 export costs more than installing a package, if one fits.
- The rules engine suggested depend; this picks reference because no package exists to depend on.

**Why the pick scored 0.447:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.66 | 0.35 | lexical 0.43 (matched screen, record); search rank #1 -&gt; 1.00; LLM 2/3: Records screen areas and exports video; no auto-zoom mentioned. |
| health | 0.97 | 0.2 | last push 3d ago; 121 contributors; issues closed in ~12d (median of 15); latest release 140d ago |
| popularity | 0.87 | 0.15 | 28,090 stars, above the 5,000 floor for this size |
| adoption | 0.32 | 0.1 | OpenSSF scorecard 3.3/10; no registry package built from this repo |
| license | 1.00 | 0.1 | MS-PL (permissive): Permissive: depend, copy or adapt, keeping the copyright and license notice. |
| authenticity | 0.80 | 0.1 | stargazer dates unavailable; 0.085 forks per star looks normal (weak check) |

**Runner-up:** `wulkano/Kap` (★ 19k, MIT), score 0.356

**Also considered:**
- `alyssaxuu/screenity`: ★ 19k, GPL-3.0, score 0.316, `gpl`. The free and privacy-friendly screen recorder with no limits 🎥
- `lihaoyun6/QuickRecorder`: ★ 8.9k, AGPL-3.0, score 0.255, `gpl`, `agpl`, `stale`. A lightweight screen recorder based on ScreenCapture Kit for macOS / 基于 ScreenCapture Kit…
- `MathewSachin/Captura`: ★ 11k, MIT, score 0.170. Capture Screen, Audio, Cursor, Mouse Clicks and Keystrokes
- `xland/ScreenCapture`: ★ 1.6k, MIT, score 0.133, `below-floor`. A feature-rich screen capture software with just a single executable file
- `rdp/screen-capture-recorder-to-video-windows-free`: ★ 2.3k, NOASSERTION, score 0.115, `license-unclear`, `below-floor`. a free open source windows "screen capture" device and recorder (also allows VLC/ffmpeg a…
- `yrom/ScreenRecorder`: ★ 1.9k, no license, score 0.093, `no-license`, `below-floor`, `dead`. Implement screen capture without root on Android 5.0+ by using MediaProjectionManager, Vi…
- `microsoft/skill-recorder`: ★ 6.0k, MIT, score 0.035. Desktop app that records your on-screen work session and uses the GitHub Copilot SDK to r…
- `phw/peek`: ★ 11k, GPL-3.0, score 0.129, ineligible, `gpl`. Simple animated GIF screen recorder with an easy to use interface

### `programmatic-video` · Assemble clips and title card into one video from a script

_big, standard · needs `code-architecture-video`, `screen-recorder`_

Why it matters: The video could not be regenerated when the app changes.

**Decision: DEPEND** · `remotion-dev/remotion` (★ 80k, MIT-0) · confidence 0.72 · decided by rules+llm:claude-cli

Remotion is the best fit (fit 0.84, LLM 3/3). It is a React-based, script-driven composition framework that can sequence an architecture clip, an app recording and a title card as code, so the video can be regenerated when the app changes. It is very healthy (pushed today, 544 contributors, 79.7k stars, issues closed in about a day). It is big and tied together, so depending on it whole is better than copying parts. html-video has a clearer Apache-2.0 license but fits less well (0.66) and is much smaller.

Install: `npm i remotion-monorepo`

**License consequence:** MIT-0 (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we depend: Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Obligations:** Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Risks:**
- License findings disagree (MIT-0, NOASSERTION): check per-file headers.
- Reading the repo was incomplete (1 error(s)); evidence is partial.
- License flagged unclear (NOASSERTION); the README-read says MIT-0 but the Remotion license is actually a custom one that may require a company license for larger organizations. Verify before shipping.
- Adoption signal is weak (0 dependents on the odd @ohos-ports package name); the official remotion npm packages should be used instead.
- Requires a Node/React and headless Chromium render pipeline, which is heavy for a single video.

**Why the pick scored 0.606:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.84 | 0.35 | lexical 0.25 (matched video); search rank #1 -&gt; 1.00; LLM 3/3: React-based video composition with sequences and video clips joins title cards and recordings. |
| health | 1.00 | 0.2 | last push 0d ago; 544 contributors; issues closed in ~0d (median of 12); latest release 2d ago |
| popularity | 1.00 | 0.15 | 79,705 stars, above the 5,000 floor for this size |
| adoption | 0.29 | 0.1 | 0 dependents of npm:@ohos-ports/remotion-cli@4.0.507-beta.5; published as npm:@ohos-ports/remotion-cli |
| license | 0.50 | 0.1 | NOASSERTION (unknown): License not identified by tools (NOASSERTION): check by hand before copying; depend or reference meanwhile. |
| authenticity | 0.80 | 0.1 | stargazer dates unavailable; 0.088 forks per star looks normal (weak check) |

Caveats on the pick: flag `license-unclear`.

**Runner-up:** `nexu-io/html-video` (★ 5.0k, Apache-2.0), score 0.386

**Also considered:**
- `dmtrKovalenko/fframes`: ★ 7.2k, MIT, score 0.372. programmatic video rendering framework that is actually fast
- `ybouane/VideoFlow`: ★ 174, Apache-2.0, score 0.260, `below-floor`. Programmatic video for the web. Define videos with a fluent TypeScript API, compile them…
- `0xS4N4TG/kinetograph`: ★ 581, Apache-2.0, score 0.244, `below-floor`. A blazingly fast programmatic video engine, made for agents.
- `wshuyi/remotion-video-skill`: ★ 496, no license, score 0.171, `no-license`, `below-floor`. A Claude Code Skill for creating programmatic videos with Remotion framework
- `RiotGames/leaguedirector`: ★ 1.0k, Apache-2.0, score 0.118, `below-floor`. League Director is a tool for staging and recording videos from League of Legends replays
- `MeiGen-AI/InfiniteTalk`: ★ 8.6k, Apache-2.0, score 0.030. ​​Unlimited-length talking video generation​​ that supports image-to-video and video-to-v…
- `Tencent-Hunyuan/HunyuanVideo`: ★ 13k, NOASSERTION, score 0.028, `license-unclear`. HunyuanVideo: A Systematic Framework For Large Video Generation Model
- `jhartquist/claude-remotion-kickstart`: ★ 125, MIT, score 0.147, ineligible, `below-floor`. Create videos programmatically with Claude Code and Remotion

## Build ourselves

- **`audio-tags` Read and write MP3, M4A and FLAC tags including artwork**: write our own, after studying `quodlibet/mutagen` (reference only, clean-room).
- **`sample-detection` Detect whether one track contains a piece of another, with timestamps**: write our own, after studying `worldveil/dejavu` (reference only, clean-room).
- **`library-manager-reference` Mature music library manager that tags from MusicBrainz, as a design reference**: write our own, after studying `beetbox/beets` (reference only, clean-room).
- **`now-playing` Detect current song playing in Apple Music**: write our own, after studying `Yvsleyen00941/Needle` (reference only, clean-room).
- **`screen-recorder` Record screen with smooth auto-zoom and export MP4**: write our own, after studying `NickeManarin/ScreenToGif` (reference only, clean-room).

## Risks

- **`audio-tags`** (reference)
  - pick `quodlibet/mutagen` is GPL-2.0-or-later: reference only, do not copy
  - Copyleft license (strong copyleft): copying or adapting would make a published project carry the same license
  - License findings disagree (GPL-2.0, GPL-2.0-or-later): check per-file headers
  - Writing our own tag I/O for ID3, MP4 atoms and FLAC picture blocks is real work, and the edge cases (ID3 versions, unsynchronisation, padding) are easy to get wrong
  - mediafile's MIT licence does not remove the GPL problem, because it needs mutagen at runtime. Don't treat it as a clean depend or adapt option
  - Reading mutagen's GPL source closely and then reproducing its structure could create derivative-work concerns. Take the approach from it, not the code
  - If the project's policy later allows GPL dependencies, depending on mutagen (or mediafile) would be much cheaper
- **`musicbrainz-client`** (depend)
  - pick `alastair/python-musicbrainzngs` flagged `stale`
  - Below the star floor for its size class: niche, verify quality by reading it
  - No recent pushes: may be unmaintained; check open issues before relying on it
  - License findings disagree (BSD-2-Clause, NOASSERTION): check per-file headers
  - Last push 927 days ago, so it is stale and may get few fixes
  - Its built-in rate limiting is basic (set_rate_limit), so check that it meets the 1 request/second policy
  - Only 296 stars, below the popularity floor
  - The GitHub license flag says NOASSERTION, although the read step found BSD-2-Clause
- **`tempo-detection`** (depend)
  - librosa's beat_track tempo can show octave errors (half or double tempo), so accuracy within a couple of BPM should be checked on real tracks
  - librosa is a large dependency, with numba, scipy and soundfile/audioread, for one small function
  - OpenSSF scorecard is low (3.9/10)
  - BeatNet is licensed CC-BY-4.0, which is unusual for code, if used as a fallback
- **`sample-detection`** (reference)
  - pick `worldveil/dejavu` flagged `stale`
  - runner-up `dpwe/audfprint` flagged `dead`
  - No recent pushes: may be unmaintained; check open issues before relying on it
  - Both reference repos are stale or unmaintained, so we get no upstream fixes
  - Dejavu is built around a database and microphone recognition, so it doesn't directly give pairwise segment timestamps
  - Fingerprint matching handles exact or lightly altered samples well but may miss pitch-shifted or time-stretched samples
  - Writing our own matcher costs more than adapting existing code
- **`fuzzy-matching`** (depend)
  - runner-up `seatgeek/thefuzz` flagged `stale`
  - Accent folding and feat./ft./remaster normalization are not included and must be written and tested by us
  - OpenSSF scorecard is only 5.6/10
  - Issue closure is slow (median ~1201d), so bug fixes upstream may take a long time
  - Native C++ extension means wheels or a compiler are needed on unusual platforms
- **`library-manager-reference`** (reference)
  - runner-up `metabrainz/picard` is GPL-2.0-or-later: reference only, do not copy
  - Known vulnerabilities (OSV): pypi:beets PYSEC-2026-2397 / CVE-2026-42052: beets has a Cross-site Scripting vulnerabilit, pypi:beets GHSA-3gxm-wfjx-m847 / CVE-2026-42052: beets has a Cross-site Scripting vulnerab
  - The rules engine suggested depend; if the project later wants to embed beets as a library, revisit and check the open XSS CVE-2026-42052 first
  - beets is a large codebase (164 source files), so the study needs focus on the import, autotag and plugin modules
  - Two advisories (PYSEC-2026-2397 / GHSA-3gxm-wfjx-m847) are listed for beets; they matter only if it is installed
  - Reference mode means writing our own matching code, which costs more than depending on a package
- **`graph-view`** (depend)
  - Latest G6 release is 243 days old, which is stale compared with its recent commits
  - Adoption is low (151 dependents), so there is less community help than Cytoscape.js has
  - Performance with several thousand nodes in a SwiftUI WKWebView is untested and needs a quick spike. Use the canvas or WebGL renderer
  - Docs and community are mostly Chinese-language
  - If the G6 spike fails on performance, fall back to Cytoscape.js. Sigma.js is a WebGL option for very large graphs, but it has 0 dependents and is on an alpha release
- **`artwork-colors`** (depend)
  - runner-up `indragiek/DominantColor` flagged `dead`
  - Below the star floor for its size class: niche, verify quality by reading it
  - Only 144 stars, below the 500 floor for this size, so community adoption is thin
  - The library is about 132 KB across 35 files. If we only need a simple k-means palette, it brings more code than necessary
  - Needs a check that the library's minimum OS and Swift versions match the app's targets
  - No deps.dev record, so downstream adoption is unverified
- **`now-playing`** (reference)
  - Below the star floor for its size class: niche, verify quality by reading it
  - Needle relies on a private MediaRemote bridge, which may break on newer macOS and is not suitable for App Store distribution
  - Needle needs macOS 26 or later and has only 5 stars, so it is a low-adoption project
  - Apple Music can also be observed through the public distributed notification com.apple.Music.playerInfo or ScriptingBridge, which may be simpler than copying the bridge
  - Automation permission prompts may be needed for AppleScript or ScriptingBridge
- **`global-shortcuts`** (depend)
  - runner-up `soffes/HotKey` flagged `stale`
  - OpenSSF scorecard is only 3.5/10
  - Issues take a long time to close (median ~494 days), so fixes may be slow
  - Requires macOS 10.15+
  - Single-maintainer dependency, so upstream could stall
- **`app-updater`** (depend)
  - runner-up `mangerlahn/Latest` is GPL-3.0: reference only, do not copy
  - License findings disagree (BSD-2-Clause, NOASSERTION, Zlib): check per-file headers
  - License was not identified by tools (NOASSERTION); the file match to BSD-2-Clause has only 0.6 confidence, so check the LICENSE file by hand. Sparkle bundles external components that carry their own licenses (the Vendor/ directory)
  - OpenSSF scorecard is low (3.8/10)
  - Sparkle is mostly Objective-C, with some Swift, so it is a binary or SwiftPM dependency, not Swift source you can read as easily
  - Signing keys and the appcast feed must be set up and kept safe
- **`code-architecture-video`** (depend)
  - License findings disagree (Apache-2.0, Apache-2.0 OR MIT, MIT): check per-file headers
  - Reading the repo was incomplete (1 error(s)); evidence is partial
  - Adoption is thin: the npm package has 0 dependents, and the repo is large (about 8.8 MB, 309 source files) and AI-agent oriented, so the video pipeline may be hard to run headless in CI
  - The 111k star count is unusually high for its adoption signals, and stargazer dates were unavailable, so popularity may be inflated
  - The README says it turns ideas into interactive HTML. Code-to-architecture video is one feature among many, so verify it can produce captioned module and data-flow clips from our codebase
  - The package name (@tt-a1i/archify-dsh) may not match the full tool, so confirm which package ships the video feature
- **`gui-agent`** (depend)
  - Requires the macOS Accessibility permission grant for the host process
  - Snapshots and screenshots may contain private desktop content and must stay out of public logs
  - No deps.dev adoption record, so real-world usage is unverified beyond stars
  - Fast-moving project, so pin a version
- **`screen-recorder`** (reference)
  - runner-up `wulkano/Kap` flagged `stale`
  - No candidate shows auto-zoom, so the zoom feature must be built from scratch
  - ScreenToGif is a Windows-only C#/WPF app and may not match our target stack
  - Writing our own recorder and MP4 export costs more than installing a package, if one fits
  - The rules engine suggested depend; this picks reference because no package exists to depend on
- **`programmatic-video`** (depend)
  - License findings disagree (MIT-0, NOASSERTION): check per-file headers
  - Reading the repo was incomplete (1 error(s)); evidence is partial
  - License flagged unclear (NOASSERTION); the README-read says MIT-0 but the Remotion license is actually a custom one that may require a company license for larger organizations. Verify before shipping
  - Adoption signal is weak (0 dependents on the odd @ohos-ports package name); the official remotion npm packages should be used instead
  - Requires a Node/React and headless Chromium render pipeline, which is heavy for a single video

## Cost

| Stage | Searches | Core calls | Other calls | Cached | LLM calls | LLM tokens (in/out) | Seconds |
|---|---|---|---|---|---|---|---|
| pieces | 0 | 0 | 0 | 0 | 1 | 6,405 / 3,296 | 20.2 |
| search | 31 | 29 | 1 | 157 | 0 | 0 / 0 | 75.3 |
| score | 0 | 4 | 2 | 22 | 16 | 59,034 / 19,029 | 44.1 |
| read | 0 | 0 | 0 | 234 | 0 | 0 / 0 | 10.6 |
| decide | 0 | 0 | 0 | 0 | 15 | 128,943 / 9,239 | 29.5 |
| report | 0 | 0 | 0 | 0 | 0 | 0 / 0 | 0.0 |
| **total** | **31** | **33** | **3** | **413** | **32** | **194,382 / 31,564** | **179.7** |

GitHub responses: 1.9 MB raw, trimmed to 175 KB before anything reached a model.

Repo reading pulled about 75,098 tokens of README/LICENSE/manifest/code into context.

## How to read this

- **depend**: install the package; **copy**: vendor the code unchanged and keep its notices; **adapt**: copy then change it, marking the changes; **reference**: study the approach, write our own (clean-room); **build**: nothing fit, write it.
- Scores are weighted sums of parts, each 0–1: fit, health, popularity, adoption, license, authenticity. Gates either remove a candidate (hard) or restrict its modes (soft). Weights live in `config/puzzle.yaml`.
- Licenses come from tools (GitHub's license field, LICENSE text fingerprints, SPDX headers), never from a model's guess. The license consequence assumes the project policy above. Not legal advice.
- Next: `ASSEMBLY.md` is the step-by-step plan for the implementing agent; `THIRD_PARTY_NOTICES.md` and `puzzle-ledger.json` record provenance; `board.html` shows this run as a puzzle board.
