# Puzzle report: music-mapper

Run `20261215-224507-music-mapper` · 2026-12-16 · plan `examples/plans/music-mapper.md` · search strategy set `puzzle` · policy: MIT, public

**15 pieces: 9 depend · 1 copy · 5 reference**

| # | Piece | Size | Decision | Pick | License | Runner-up |
|---|---|---|---|---|---|---|
| `audio-tags` | Read and write MP3, M4A and FLAC tags including MusicBrainz ID and artwork | small, focused | **reference** | `quodlibet/mutagen` ★ 2.0k | GPL-2.0-or-later | `beetbox/mediafile` |
| `musicbrainz-client` | MusicBrainz API client with rate limiting and user agent | small, focused | **depend** | `alastair/python-musicbrainzngs` ★ 296 | BSD-2-Clause | `beetbox/beets` |
| `tempo-detection` | Estimate BPM of each track from audio | big, standard | **depend** | `librosa/librosa` ★ 10k | ISC | `CPJKU/beat_this` |
| `sample-detection` | Detect whether one track contains a piece of another, with timestamps _(central)_ | big, unusual | **reference** | `worldveil/dejavu` ★ 6.8k | MIT | `sony/sampleid` |
| `fuzzy-matching` | Fast fuzzy matching of artist and track names | small, focused | **depend** | `rapidfuzz/RapidFuzz` ★ 4.2k | MIT | `seatgeek/thefuzz` |
| `library-manager-reference` | Mature music library manager that tags from MusicBrainz, for reference design | big, standard | **reference** | `beetbox/beets` ★ 16k | MIT | `metabrainz/picard` |
| `graph-view` | Interactive draggable, zoomable graph of thousands of nodes | big, standard | **depend** | `antvis/G6` ★ 12k | MIT | `cytoscape/cytoscape.js` |
| `artwork-colors` | Extract accent colors from album artwork | small, focused | **copy** | `2dubu/PaletteKit` ★ 32 | MIT | `indragiek/DominantColor` |
| `now-playing` | Detect currently playing song in Apple Music | small, focused | **reference** | `ddddxxx/LyricsX` ★ 5.3k | MPL-2.0 | `siliconile/Nook` |
| `global-shortcuts` | User-configurable global keyboard shortcut with recorder in preferences | small, focused | **depend** | `sindresorhus/KeyboardShortcuts` ★ 2.7k | MIT | `soffes/HotKey` |
| `app-updater` | Check for and install updates for a signed non-App-Store Mac app | big, standard | **depend** | `sparkle-project/Sparkle` ★ 10k | BSD-2-Clause | `electron-userland/electron-builder` |
| `architecture-animation` | Animated architecture walk-through generated from code, with captions | big, unusual | **depend** | `tt-a1i/archify` ★ 111k | Apache-2.0 | `ahmedkhaleel2004/gitdiagram` |
| `app-automation` | Let a coding agent click through the Mac app | small, focused | **depend** | `vercel-labs/agent-desktop` ★ 29k | Apache-2.0 | `iFurySt/open-computer-use` |
| `screen-recorder` | Screen recording with automatic smooth zoom, exporting MP4 | big, standard | **reference** | `NickeManarin/ScreenToGif` ★ 28k | MS-PL | `wulkano/Kap` |
| `programmatic-video` | Assemble clips and title card into one video from a script | big, standard | **depend** | `remotion-dev/remotion` ★ 80k | MIT-0 | `heygen-com/hyperframes` |

## Pieces

### `audio-tags` · Read and write MP3, M4A and FLAC tags including MusicBrainz ID and artwork

_small, focused · python_

Why it matters: Without it the engine cannot read existing tags or write corrected ones across the three formats.

**Decision: REFERENCE** · `quodlibet/mutagen` (★ 2.0k, GPL-2.0-or-later) · confidence 0.80 · decided by rules+llm:claude-cli

quodlibet/mutagen is the best fit (0.90): it reads and writes MP3 (ID3), M4A and FLAC tags including artwork, and it is healthy (pushed 43d ago, 1,254 dependents). It is GPL-2.0-or-later and the project is MIT and public with GPL dependencies disallowed, so only reference is allowed. beetbox/mediafile is MIT, but its README says it wraps mutagen. Copying or adapting it would still pull in the GPL library at runtime, so it doesn't solve the license problem. The practical route is to learn mutagen's ID3 (APIC), MP4 (covr) and Vorbis/FLAC picture handling and write our own small tag layer. The MusicBrainz ID goes in a TXXX frame for MP3, a freeform atom for M4A and a Vorbis comment for FLAC.

**License consequence:** GPL-2.0-or-later (strong_copyleft; project license MIT, public). GPL and the project will be published: copying or adapting makes it GPL, and even linking is risky. Reference only unless the project can be GPL. If we reference: Write our own code; do not paste or closely paraphrase the source.

**Obligations:** Clean-room: study quodlibet/mutagen for the approach only; write our own code and do not paste or closely paraphrase it.

**Risks:**
- Copyleft license (strong copyleft): copying or adapting would make a published project carry the same license.
- License findings disagree (GPL-2.0, GPL-2.0-or-later): check per-file headers.
- Writing our own tag code across three formats risks edge-case bugs such as ID3 versions, M4A freeform atoms and FLAC picture blocks.
- mediafile imports mutagen, so copying or adapting it would bring in the GPL dependency, and the rules do not allow that.
- If the project policy later allows GPL dependencies, depending on mutagen directly would be cheaper.
- Mutagen's own approach must be studied without copying its code.

**Why the pick scored 0.646:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.90 | 0.35 | lexical 0.51 (matched audio, tag, music, flac); search rank #1 -&gt; 1.00; LLM 3/3: Core Python library reading and writing MP3, M4A, FLAC tags, including artwork. |
| health | 0.88 | 0.2 | last push 43d ago; 54 contributors; issues closed in ~175d (median of 11); latest release 174d ago |
| popularity | 0.80 | 0.15 | 2,001 stars, above the 500 floor for this size |
| adoption | 0.93 | 0.1 | 1,254 dependents of pypi:mutagen@1.48.1; OpenSSF scorecard 7.6/10; published as pypi:mutagen |
| license | 0.25 | 0.1 | GPL-2.0 (strong_copyleft): GPL and the project will be published: copying or adapting makes it GPL, and even linking is risky. Reference only unless the project can be GPL. |
| authenticity | 0.80 | 0.1 | stargazer dates unavailable; 0.121 forks per star looks normal (weak check) |

Caveats on the pick: flag `gpl`.

**Runner-up:** `beetbox/mediafile` (★ 121, MIT), score 0.460; 121 stars vs 500 floor for small_focused; under 0.25x the floor, so not as a dependency

**Also considered:**
- `metabrainz/picard`: ★ 5.4k, GPL-2.0-or-later, score 0.381, `gpl`. Picard is a cross-platform music tagger powered by the MusicBrainz database
- `puddletag/puddletag`: ★ 667, NOASSERTION, score 0.261, `license-unclear`. Powerful, simple, audio tag editor for GNU/Linux
- `xhongc/music-tag-web`: ★ 6.3k, GPL-3.0, score 0.261, `gpl`. 音乐标签编辑器，可编辑本地音乐文件的元数据, 音乐刮削。（Editable local music file metadata.）
- `supermihi/pytaglib`: ★ 205, GPL-3.0, score 0.210, `gpl`, `below-floor`. Python audio tagging library
- `tinytag/tinytag`: ★ 843, MIT, score 0.190. Python library for reading audio file metadata
- `bbye98/minim`: ★ 112, GPL-3.0, score 0.090, `gpl`, `below-floor`. A collection of music service (Deezer, Discogs, iTunes, Musixmatch, Qobuz, Spotify, TIDAL…
- `robbeofficial/spotifyripper`: ★ 662, no license, score 0.087, `no-license`, `dead`. small ripper script for spotify (rips playlists to mp3 and includes ID3 tags and album co…
- `qiuqiangkong/audioset_tagging_cnn`: ★ 1.8k, MIT, score 0.044, `stale`
- `librosa/librosa`: ★ 10k, ISC, score 0.035. Python library for audio and music analysis
- `prakharsr/audiobook-creator`: ★ 554, NOASSERTION, score 0.024, `license-unclear`. Audiobook Creator converts books (EPUB, PDF, TXT, etc.) into fully voiced audiobooks with…
- `sainathadapa/kaggle-freesound-audio-tagging`: ★ 113, MIT, score 0.107, ineligible, `below-floor`. 8th place solution (on Kaggle) to the Freesound General-Purpose Audio Tagging Challenge (…

### `musicbrainz-client` · MusicBrainz API client with rate limiting and user agent

_small, focused · python_

Why it matters: Without it the engine must hand-roll rate-limited lookups of recordings, artists and relationships.

**Decision: DEPEND** · `alastair/python-musicbrainzngs` (★ 296, BSD-2-Clause) · confidence 0.85 · decided by rules+llm:claude-cli

python-musicbrainzngs fits the piece directly: its README shows set_useragent, which the MusicBrainz access rules require, and the library has built-in request rate limiting and lookups for recordings, releases and artist credits with relationship includes. The repo scan found a BSD-2-Clause license (confidence 0.99) and a PyPI package, `musicbrainzngs`. The NOASSERTION license flag is therefore resolved, and the license is compatible with an MIT project. At about 85 KB of source it is too big to copy, so depending on it is cheapest. Beets only bundles a MusicBrainz client inside a large app (1.7 MB), so it is a poor fit and has open XSS advisories. Picard is GPL and allows reference only.

Install: `uv add musicbrainzngs`

**License consequence:** BSD-2-Clause (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we depend: Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Obligations:** Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Risks:**
- Below the star floor for its size class: niche, verify quality by reading it.
- No recent pushes: may be unmaintained; check open issues before relying on it.
- License findings disagree (BSD-2-Clause, NOASSERTION): check per-file headers.
- Last push was 927 days ago, so upstream maintenance is slow and new MusicBrainz API changes may not be handled
- Rate limiting is basic (it throttles to about 1 request per second), so heavy batch use may need our own throttling or caching
- The repo is below the popularity floor at 296 stars, and the PyPI package is not tied to this repo by the registry data
- The license scanner returned NOASSERTION, although the repo scan identified BSD-2-Clause

**Why the pick scored 0.349:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.75 | 0.35 | lexical 0.31 (matched musicbrainz, music, brainz); search rank #3 -&gt; 0.27; LLM 3/3: Python bindings for MusicBrainz NGS webservice, covering lookups and rate limiting. |
| health | 0.65 | 0.2 | last push 927d ago; 26 contributors; issues closed in ~94d (median of 8); no GitHub releases; n/a (neutral): release; small piece: a finished library may rarely change, penalty softened |
| popularity | 0.39 | 0.15 | 296 stars, below the 500 floor for this size |
| adoption | 0.30 | 0.1 | no registry package built from this repo |
| license | 0.50 | 0.1 | NOASSERTION (unknown): License not identified by tools (NOASSERTION): check by hand before copying; depend or reference meanwhile. |
| authenticity | 0.80 | 0.1 | stargazers not checked (under 300 stars); presumed fine |

Caveats on the pick: gate `star_floor` failed (296 stars vs 500 floor for small_focused); flag `license-unclear`; flag `below-floor`; flag `stale`.

**Runner-up:** `beetbox/beets` (★ 16k, MIT), score 0.267

**Also considered:**
- `metabrainz/picard`: ★ 5.4k, GPL-2.0-or-later, score 0.182, `gpl`. Picard is a cross-platform music tagger powered by the MusicBrainz database
- `TheWicklowWolf/Lidify`: ★ 616, MIT, score 0.121. Music discovery tool that provides recommendations based on selected Lidarr artists, usin…
- `pydantic/httpx2`: ★ 1.7k, BSD-3-Clause, score 0.113. A next generation HTTP client for Python. 🦋
- `DevMatei/make-a-wrapped`: ★ 254, AGPL-3.0, score 0.104, `gpl`, `agpl`, `below-floor`. A Spotify Wrapped clone using ListenBrainz, Last.fm and Navidrome instead as a source!
- `dual-shock/lidbrainz`: ★ 55, MIT, score 0.102, `below-floor`. Musicbrainz search interface for Lidarr
- `metabrainz/mbdata`: ★ 115, MIT, score 0.101, `below-floor`. MusicBrainz SQLAlchemy Models
- `metabrainz/picard-plugins`: ★ 180, no license, score 0.076, `no-license`, `below-floor`. Picard plugins: use 1.0 branch for Picard &lt; 2.0 (python 2/Qt4) and 2.0 branch for Picard…
- `lalinsky/musicbrainz-bot`: ★ 45, no license, score 0.063, `no-license`, `below-floor`, `dead`
- `AmineSoukara/amazon-music`: ★ 503, MIT, score 0.026. Amazon Music API, offering metadata, playback, search, and lookups for tracks, albums, ar…
- `httpie/cli`: ★ 39k, BSD-3-Clause, score 0.025, `stale`. 🥧 HTTPie CLI — modern, user-friendly command-line HTTP client for the API era. JSON suppo…
- `metabrainz/picard-docs`: ★ 17, CC0-1.0, score 0.018, `below-floor`. Documentation for MusicBrainz Picard

### `tempo-detection` · Estimate BPM of each track from audio

_big, standard · python_

Why it matters: Tags lack reliable tempo, so the same-tempo edges would be missing or wrong.

**Decision: DEPEND** · `librosa/librosa` (★ 10k, ISC) · confidence 0.85 · decided by rules+llm:claude-cli

librosa provides librosa.beat.beat_track, which returns a tempo estimate directly. It is an ISC-licensed, permissive package on PyPI, so it can be installed under the MIT project policy. Its health is strong: last push 0d ago, 155 contributors, release 2d ago, 10k stars and 427 dependents. It has no flags. CPJKU/beat_this is a more accurate neural beat tracker, but it is below the popularity floor and has only 4 dependents. It also needs PyTorch and model weights, and the rules do not allow depending on it. Tempo within a couple of BPM is a modest requirement that librosa should meet for most tracks.

Install: `uv add librosa`

**License consequence:** ISC (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we depend: Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Obligations:** Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Risks:**
- librosa's beat_track can produce octave errors (half or double tempo) on some tracks, so accuracy within a couple of BPM should be validated on sample data
- OpenSSF scorecard is low (3.9/10)
- If accuracy is insufficient, beat_this would have to be adapted or referenced, since depend is not allowed for it, and it adds a heavy PyTorch dependency

**Why the pick scored 0.657:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.86 | 0.35 | lexical 0.50 (matched music, analysis, audio); search rank #5 -&gt; 0.77; LLM 3/3: Established audio library with built-in tempo and beat estimation functions. |
| health | 0.89 | 0.2 | last push 0d ago; 155 contributors; issues closed in ~148d (median of 5); latest release 2d ago |
| popularity | 0.65 | 0.15 | 10,127 stars, above the 5,000 floor for this size |
| adoption | 0.76 | 0.1 | 427 dependents of pypi:librosa@0.11.0; OpenSSF scorecard 3.9/10; published as pypi:librosa |
| license | 1.00 | 0.1 | ISC (permissive): Permissive: depend, copy or adapt, keeping the copyright and license notice. |
| authenticity | 0.80 | 0.1 | stargazer dates unavailable; 0.129 forks per star looks normal (weak check) |

**Runner-up:** `CPJKU/beat_this` (★ 526, MIT), score 0.500; 526 stars vs 5,000 floor for big_standard; under 0.25x the floor, so not as a dependency

**Also considered:**
- `mjhydri/BeatNet`: ★ 546, CC-BY-4.0, score 0.443, `below-floor`. BeatNet is state-of-the-art (Real-Time) and Offline joint music beat, downbeat, tempo, an…
- `Music-and-Culture-Technology-Lab/omnizart`: ★ 2.0k, MIT, score 0.289, `below-floor`. Omniscient Mozart, being able to transcribe everything in the music, including vocal, dru…
- `beetbox/beets`: ★ 16k, MIT, score 0.185. music library manager and MusicBrainz tagger
- `ultralytics/ultralytics`: ★ 64k, AGPL-3.0, score 0.067, `gpl`, `agpl`. Ultralytics YOLO27, YOLO26, YOLO11, YOLOv8 — object detection, instance segmentation, sem…
- `google-deepmind/Temporal-3D-Pose-Kinetics`: ★ 223, Apache-2.0, score 0.047, `below-floor`, `stale`. Exploiting temporal context for 3D human pose estimation in the wild: 3D poses for the Ki…
- `RVC-Project/Retrieval-based-Voice-Conversion-WebUI`: ★ 40k, MIT, score 0.043. Easily train a good VC model with voice data &lt;= 10 mins!
- `olivesgatech/Estimation-of-acoustic-impedance-from-seismic-data-using-temporal-convolutional-network`: ★ 52, MIT, score 0.040, `below-floor`, `dead`. The repository has the PyTorch codes to reproduce the results for our recently accepted p…
- `rccchoudhury/tempo`: ★ 30, no license, score 0.027, `no-license`, `below-floor`, `stale`. Implementation for TEMPO: Efficient Multi-View Pose Estimation, Tracking, and Forecasting…
- `vanoracai/Exploiting-Spatial-temporal-Relationships-for-3D-Pose-Estimation-via-Graph-Convolutional-Networks`: ★ 117, no license, score 0.024, `no-license`, `below-floor`, `dead`. code for ICCV 2019 Paper Exploiting Spatial-temporal Relationships for 3D Pose Estimation…
- `facebookresearch/TemporallyConsistentDepth`: ★ 96, NOASSERTION, score 0.125, ineligible, `license-unclear`, `below-floor`, `dead`. Code for our CVPR 2023 paper on online, temporally consistent depth estimation.

### `sample-detection` · Detect whether one track contains a piece of another, with timestamps

_big, unusual · python · central piece_

Why it matters: This is the novel core; without it the graph has only the few sample links MusicBrainz lists.

**Decision: REFERENCE** · `worldveil/dejavu` (★ 6.8k, MIT) · confidence 0.80 · decided by rules+llm:claude-cli

Sample detection is the central, novel piece (big_unusual), so we should own the core and learn from existing work rather than copy it. worldveil/dejavu is the closest fit (fit 0.74, LLM 3/3). It uses spectrogram peak hashing with offset matching against a library, which is the approach to study. It is MIT and has 6,795 stars, but it is stale (last push 967d ago), and it matches whole songs, not sub-segments with timestamps. Both facts argue against adopting its code directly. sony/sampleid is a contrastive-learning research repo that handles sampling directly. It is small (35 stars) and below the floor, so it is a second reference, not a base to adapt.

**License consequence:** MIT (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we reference: Write our own code; do not paste or closely paraphrase the source.

**Obligations:** Clean-room: study worldveil/dejavu for the approach only; write our own code and do not paste or closely paraphrase it.

**Risks:**
- No recent pushes: may be unmaintained; check open issues before relying on it.
- dejavu is stale (967d since last push) and its OpenSSF scorecard is weak (2.9/10)
- dejavu fingerprints are built for exact signals and may not survive the pitch shifts, time stretches and mixing common in samples
- sampleid is research code with low adoption (35 stars); its learned embeddings need model weights and training data
- Matching across a whole library needs a scalable index, which is our own engineering work

**Why the pick scored 0.390:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.74 | 0.35 | lexical 0.28 (matched audio, fingerprint); search rank #11 -&gt; 0.23; LLM 3/3: Audio fingerprinting with offset matching against a library; directly fits. |
| health | 0.52 | 0.2 | last push 967d ago; 23 contributors; issues closed in ~26d (median of 22); no GitHub releases; n/a (neutral): release |
| popularity | 0.57 | 0.15 | 6,795 stars, above the 5,000 floor for this size |
| adoption | 0.29 | 0.1 | OpenSSF scorecard 2.9/10; packages naming this repo as source do not match its name (likely republished copies) |
| license | 1.00 | 0.1 | MIT (permissive): Permissive: depend, copy or adapt, keeping the copyright and license notice. |
| authenticity | 0.80 | 0.1 | stargazer dates unavailable; 0.215 forks per star looks normal (weak check) |

Caveats on the pick: flag `stale`.

**Runner-up:** `sony/sampleid` (★ 35, MIT), score 0.244; 35 stars vs 5,000 floor for big_unusual; under 0.25x the floor, so not as a dependency

**Also considered:**
- `librosa/librosa`: ★ 10k, ISC, score 0.212. Python library for audio and music analysis
- `alesgenova/pitch-detection`: ★ 260, MIT, score 0.113, `below-floor`, `dead`. A collection of algorithms to determine the pitch of a sound sample.
- `sergree/matchering`: ★ 2.8k, GPL-3.0, score 0.103, `gpl`, `below-floor`. 🎚️ Open Source Audio Matching and Mastering
- `modelscope/FunASR`: ★ 21k, MIT, score 0.048. Open-source speech recognition toolkit for training, inference, streaming ASR, VAD, punct…
- `ultralytics/ultralytics`: ★ 64k, AGPL-3.0, score 0.039, `gpl`, `agpl`. Ultralytics YOLO27, YOLO26, YOLO11, YOLOv8 — object detection, instance segmentation, sem…
- `fingerprintjs/fingerprintjs`: ★ 29k, MIT, score 0.037. The most advanced free and open-source browser fingerprinting library
- `trailofbits/skills`: ★ 8.9k, CC-BY-SA-4.0, score 0.037. Trail of Bits skills for security research, vulnerability detection, and audit workflows
- `rf-peixoto/phishing_pot`: ★ 509, NOASSERTION, score 0.034, `license-unclear`, `below-floor`. A collection of phishing samples for researchers and detection developers.
- `sbousseaden/PCAP-ATTACK`: ★ 379, no license, score 0.029, `no-license`, `below-floor`, `dead`. PCAP Samples for Different Post Exploitation Techniques
- `akshika47/OpenCV-Android-Object-Detection`: ★ 89, MIT, score 0.025, `below-floor`, `dead`. This is sample code for object detection using OpenCV on android
- `AastaNV/TRT_object_detection`: ★ 140, no license, score 0.017, `no-license`, `below-floor`, `dead`. Python sample for referencing object detection model with TensorRT
- `Azure-Samples/AnomalyDetector`: ★ 112, MIT, score 0.213, ineligible, `below-floor`. Samples for the Anomaly Detection API documentation:

### `fuzzy-matching` · Fast fuzzy matching of artist and track names

_small, focused · python_

Why it matters: Without it tag names with accents, feat. variants and remaster suffixes will fail to match MusicBrainz.

**Decision: DEPEND** · `rapidfuzz/RapidFuzz` (★ 4.2k, MIT) · confidence 0.90 · decided by rules+llm:claude-cli

RapidFuzz is a MIT-licensed, actively maintained package (last push 0d ago, release 15d ago, 58 contributors, 5,374 dependents on PyPI). It is the top search hit and fits the fast-matching core of this piece (fit 0.69). It has no flags or known vulnerabilities, and the license allows depending. It doesn't do accent folding or feat./remaster stripping itself. A small normalization step in our own code, such as unicode NFKD folding and regex stripping of suffixes, can feed its processor argument. thefuzz is stale and just wraps RapidFuzz, so it adds nothing.

Install: `uv add RapidFuzz`

**License consequence:** MIT (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we depend: Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Obligations:** Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Risks:**
- RapidFuzz does not normalize accents, feat./ft. or remaster suffixes, so we must write that preprocessing ourselves.
- Native C++ extension; wheels may be missing on unusual platforms, and Python 3.11+ is required.
- Issue response time is slow (~1201d median close), so bugs may wait a long time for a fix.
- OpenSSF scorecard is modest (5.6/10).

**Why the pick scored 0.515:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.69 | 0.35 | lexical 0.57 (matched fuzzy, match, string, distanc); search rank #1 -&gt; 1.00; LLM 2/3: Fast string similarity core for the matching step; accent, feat., and remaster handling still needed. |
| health | 0.84 | 0.2 | last push 0d ago; 58 contributors; issues closed in ~1201d (median of 14); latest release 15d ago |
| popularity | 0.96 | 0.15 | 4,246 stars, above the 500 floor for this size |
| adoption | 0.87 | 0.1 | 5,374 dependents of pypi:rapidfuzz@3.14.7; OpenSSF scorecard 5.6/10; published as pypi:rapidfuzz |
| license | 1.00 | 0.1 | MIT (permissive): Permissive: depend, copy or adapt, keeping the copyright and license notice. |
| authenticity | 0.80 | 0.1 | stargazer dates unavailable; 0.050 forks per star looks normal (weak check) |

**Runner-up:** `seatgeek/thefuzz` (★ 3.7k, MIT), score 0.209

**Also considered:**
- `MaartenGr/PolyFuzz`: ★ 805, MIT, score 0.202. Fuzzy string matching, grouping, and evaluation.
- `dedupeio/dedupe`: ★ 4.5k, MIT, score 0.165. :id: A python library for accurate and scalable fuzzy matching, record deduplication and…
- `moj-analytical-services/splink`: ★ 2.6k, MIT, score 0.131. Fast, accurate and scalable probabilistic data linkage with support for multiple SQL back…
- `Christopher-Thornton/hmni`: ★ 270, MIT, score 0.118, `below-floor`, `stale`. 📛 Fuzzy Name Matching with Machine Learning
- `gandersen101/spaczz`: ★ 259, MIT, score 0.110, `below-floor`, `stale`. Fuzzy matching and more functionality for spaCy.
- `axiak/fuzzyset`: ★ 233, no license, score 0.088, `no-license`, `below-floor`, `stale`. A simple fuzzy matching set for python strings
- `anhaidgroup/py_stringsimjoin`: ★ 37, BSD-3-Clause, score 0.088, `below-floor`, `stale`. Scalable String Similarity Joins in Python
- `databricks-industry-solutions/fuzzy-item-matching`: ★ 12, NOASSERTION, score 0.013, `license-unclear`, `below-floor`, `dead`. Use machine learning and the Databricks Lakehouse Platform for product matching that can…
- `seatgeek/fuzzywuzzy`: ★ 9.2k, GPL-2.0, score 0.274, ineligible, `gpl`, `dead`. Fuzzy String Matching in Python
- `google/unisim`: ★ 149, MIT, score 0.088, ineligible, `below-floor`, `stale`. UniSim is a package for efficient similarity computation, fuzzy matching, and clustering…

### `library-manager-reference` · Mature music library manager that tags from MusicBrainz, for reference design

_big, standard · python_

Why it matters: Without it the matching confidence and import design is invented from scratch.

**Decision: REFERENCE** · `beetbox/beets` (★ 16k, MIT) · confidence 0.72 · decided by rules+llm:claude-cli

The piece is a design study of import flow, match confidence and plugins, not a component to install. beets fits it best (fit 0.92). It is a mature MusicBrainz tagger with a visible similarity score, a plugin base class and import stages (beets/plugins.py, beets/ui/commands/import_/, beetsplug/musicbrainz.py). It is MIT, healthy (pushed 2d ago, 821 contributors, 16k stars), so it is safe to read and learn from. The rules' `depend` answer would bring in the whole library without giving us the design knowledge the piece asks for, so I chose `reference` and we write our own code. Picard is GPL-2.0 and reference-only, so it is the runner-up for a second view of matching.

**License consequence:** MIT (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we reference: Write our own code; do not paste or closely paraphrase the source.

**Obligations:** Clean-room: study beetbox/beets for the approach only; write our own code and do not paste or closely paraphrase it.

**Risks:**
- Known vulnerabilities (OSV): pypi:beets PYSEC-2026-2397 / CVE-2026-42052: beets has a Cross-site Scripting vulnerabilit, pypi:beets GHSA-3gxm-wfjx-m847 / CVE-2026-42052: beets has a Cross-site Scripting vulnerab
- The rules engine suggested depend; if the project really wants beets as a runtime dependency, this choice would need revisiting.
- beets has open advisories (CVE-2026-42052, XSS), which matter only if it is installed, not if it is only studied.
- Reading GPL code (Picard) closely and then reimplementing it could raise derivative-work concerns, so take ideas only.
- beets is a large codebase (1.7 MB), so the matching logic may take effort to find.

**Why the pick scored 0.732:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.92 | 0.35 | lexical 0.62 (matched music, manag, tag, musicbrainz, brainz); search rank #1 -&gt; 1.00; LLM 3/3: Mature Python library manager with MusicBrainz tagging, match confidence, and plugins. |
| health | 0.88 | 0.2 | last push 2d ago; 821 contributors; issues closed in ~177d (median of 11); latest release 9d ago |
| popularity | 0.75 | 0.15 | 16,087 stars, above the 5,000 floor for this size |
| adoption | 0.69 | 0.1 | 83 dependents of pypi:beets@2.15.0; OpenSSF scorecard 5.8/10; published as pypi:beets |
| license | 1.00 | 0.1 | MIT (permissive): Permissive: depend, copy or adapt, keeping the copyright and license notice. |
| authenticity | 0.80 | 0.1 | stargazer dates unavailable; 0.139 forks per star looks normal (weak check) |

**Runner-up:** `metabrainz/picard` (★ 5.4k, GPL-2.0-or-later), score 0.264

**Also considered:**
- `quodlibet/quodlibet`: ★ 1.8k, GPL-2.0-or-later, score 0.225, `gpl`, `below-floor`. Music player and music library manager for Linux, Windows, and macOS
- `music-assistant/server`: ★ 3.5k, Apache-2.0, score 0.119, `below-floor`. Music Assistant is a free, opensource Media library manager that connects to your streami…
- `chrisle/rbxport`: ★ 470, NOASSERTION, score 0.094, `license-unclear`, `below-floor`. A focused music library manager inspired by rekordbox, with USB export and PRO DJ LINK. B…
- `plamere/OrganizeYourMusic`: ★ 272, no license, score 0.081, `no-license`, `below-floor`. Organize your saved music on Spotify
- `librosa/librosa`: ★ 10k, ISC, score 0.020. Python library for audio and music analysis
- `tmux-python/tmuxp`: ★ 4.6k, MIT, score 0.018, `below-floor`. 🖥️ Session manager for tmux, built on libtmux.
- `openbroadcaster/observer`: ★ 188, AGPL-3.0, score 0.017, `gpl`, `agpl`, `below-floor`. :radio: OBServer Automation, Scheduler, Media Library and Player Manager
- `SheetAble/SheetAble`: ★ 469, AGPL-3.0, score 0.013, `gpl`, `agpl`, `below-floor`, `stale`. Self-hosted music sheet organizing software
- `kitao/pyxel`: ★ 19k, NOASSERTION, score 0.003, `license-unclear`. A retro game engine for Python

### `graph-view` · Interactive draggable, zoomable graph of thousands of nodes

_big, standard · javascript_

Why it matters: The main screen is the graph; building a performant one from scratch is large.

**Decision: DEPEND** · `antvis/G6` (★ 12k, MIT) · confidence 0.78 · decided by rules+llm:claude-cli

antvis/G6 is the best fit (0.87). It is a graph engine with built-in drag, zoom, typed edges and large-graph support. It is MIT licensed, so depending on it is allowed under the project's policy. Health is strong: pushed 2 days ago, 231 contributors, and 12,430 stars. The piece is big and standard, so installing the whole package beats copying parts out. Cytoscape.js is a close second with wider adoption (6,219 dependents), but G6's fit and total score are higher.

Install: `npm i g6`

**License consequence:** MIT (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we depend: Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Obligations:** Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Risks:**
- Latest G6 release is 243d old, though the repo is actively pushed
- Issue close time is slow (~72d median)
- OpenSSF scorecard is low (4.5/10)
- Canvas/G-based rendering may be slower than WebGL (sigma.js) at many thousands of nodes
- Only 151 dependents, so less community Q&A than Cytoscape.js

**Why the pick scored 0.672:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.87 | 0.35 | lexical 0.39 (matched graph, visualizat); search rank #1 -&gt; 1.00; LLM 3/3: JavaScript graph framework with built-in drag, zoom, and typed edges for large graphs. |
| health | 0.91 | 0.2 | last push 2d ago; 231 contributors; issues closed in ~72d (median of 8); latest release 243d ago |
| popularity | 0.70 | 0.15 | 12,430 stars, above the 5,000 floor for this size |
| adoption | 0.70 | 0.1 | 151 dependents of npm:@antv/g6@5.1.1; OpenSSF scorecard 4.5/10; published as npm:@antv/g6 |
| license | 1.00 | 0.1 | MIT (permissive): Permissive: depend, copy or adapt, keeping the copyright and license notice. |
| authenticity | 0.80 | 0.1 | stargazer dates unavailable; 0.133 forks per star looks normal (weak check) |

**Runner-up:** `cytoscape/cytoscape.js` (★ 11k, MIT), score 0.623

**Also considered:**
- `jacomyal/sigma.js`: ★ 12k, MIT, score 0.597. A JavaScript library aimed at visualizing graphs of hundreds of thousands of nodes and ed…
- `vasturiano/force-graph`: ★ 2.2k, MIT, score 0.413, `below-floor`. Force-directed graph rendered on HTML5 canvas
- `eisman/neo4jd3`: ★ 1.5k, MIT, score 0.207, `below-floor`, `dead`. Neo4j graph visualization using D3.js
- `AykutSarac/jsoncrack.com`: ★ 45k, Apache-2.0, score 0.172. ✨ Innovative and open-source visualization application that transforms various data forma…
- `swimlane/ngx-graph`: ★ 996, MIT, score 0.143, `below-floor`. Graph visualization library for angular
- `samizdatco/arbor`: ★ 2.7k, no license, score 0.084, `no-license`, `below-floor`, `dead`. a graph visualization library using web workers and jQuery
- `plotly/plotly.py`: ★ 19k, MIT, score 0.037. The interactive graphing library for Python :sparkles:
- `brendangregg/FlameGraph`: ★ 20k, no license, score 0.036, `no-license`, `stale`. Stack trace visualizer
- `DeusData/codebase-memory-mcp`: ★ 50k, MIT, score 0.023. Local code intelligence for developers and AI agents. Connect code, docs and infrastructu…
- `pyg-team/pytorch_geometric`: ★ 24k, MIT, score 0.020. Graph Neural Network Library for PyTorch

### `artwork-colors` · Extract accent colors from album artwork

_small, focused · swift_

Why it matters: Nodes and detail panel would lack artwork-derived styling.

**Decision: COPY** · `2dubu/PaletteKit` (★ 32, MIT) · confidence 0.72 · decided by rules+llm:claude-cli

PaletteKit fits best. Its fit score is 0.86, and its README says it extracts palettes, dominant colors and swatches from images, which is the accent-color job for artist nodes and the detail panel. It is healthy (last push 9 days ago, a release 9 days ago) and MIT-licensed, so copying it with the notice kept is fine for an MIT public project. Depending on it isn't allowed by the rules, because it has only 32 stars and falls below the popularity floor. DominantColor allows depend but is dead (last push 1324 days ago), fits less well (0.61, dominant colors only), and has no swatch roles for accents.

**License consequence:** MIT (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we copy: Keep the original copyright line and license text with the copied files.

**Obligations:** Keep the original copyright line and license text with the copied files.

**Risks:**
- Below the star floor for its size class: niche, verify quality by reading it.
- PaletteKit is young, with only 32 stars and 2 contributors, so upstream fixes may be sparse or the API may change.
- The full source is 188 KB across 52 files. Copy only the extraction and model files you need, and keep the MIT notice.
- It needs iOS 17+/macOS 14+ and Xcode 16+, and the UIImage helpers need UIKit, so macOS artwork needs a CGImage or ImageSource path.
- DominantColor's k-means output is dominant colors, not accent swatches, so it would need extra selection logic.

**Why the pick scored 0.472:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.86 | 0.35 | lexical 0.64 (matched color, detect, imag, swiftui); search rank #3 -&gt; 0.56; LLM 3/3: Extracts color palettes from images in Swift, matching the core job directly. |
| health | 0.75 | 0.2 | last push 9d ago; 2 contributors; latest release 9d ago; n/a (neutral): issues |
| popularity | 0.02 | 0.15 | 32 stars, below the 500 floor for this size |
| adoption | 0.50 | 0.1 | no deps.dev record for this repo (neutral, not a penalty) |
| license | 1.00 | 0.1 | MIT (permissive): Permissive: depend, copy or adapt, keeping the copyright and license notice. |
| authenticity | 0.80 | 0.1 | stargazers not checked (under 300 stars); presumed fine |

Caveats on the pick: gate `star_floor` failed (32 stars vs 500 floor for small_focused; under 0.25x the floor, so not as a dependency); flag `below-floor`.

**Runner-up:** `indragiek/DominantColor` (★ 986, MIT), score 0.315

**Also considered:**
- `shnhrrsn/ImagePalette`: ★ 59, Apache-2.0, score 0.298, `below-floor`, `dead`. Swift/iOS port of Android's Palette https://developer.android.com/reference/android/suppo…
- `DenDmitriev/DominantColors`: ★ 144, MIT, score 0.293, `below-floor`. Extractor dominant colors from image
- `gkye/ComplimentaryGradientView`: ★ 733, MIT, score 0.280, `dead`. Create complementary gradients generated from dominant and prominent colors in supplied i…
- `csharpseattle/DominantColors`: ★ 5, no license, score 0.141, `no-license`, `below-floor`, `dead`. This demonstrates how to find the dominant colors in an image. Included are Swift and com…
- `Boris-Em/ColorKit`: ★ 786, MIT, score 0.099, `stale`. Advanced color manipulation for iOS.
- `branch10480/ColorExtraction`: ★ 0, no license, score 0.066, `no-license`, `below-floor`, `dead`
- `dqhieu/UIGradient`: ★ 271, MIT, score 0.028, `below-floor`, `dead`. A simple and powerful library for using gradient layer, image, color
- `geragarazagh/pixlift`: ★ 9, MIT, score 0.017, `below-floor`. Screen capture for Mac: screenshots, recordings, text and color, saved, copied or both.
- `joncardasis/ChromaColorPicker`: ★ 569, MIT, score 0.016. :art: An intuitive iOS color picker built in Swift.
- `KeplSiv/FolderForge`: ★ 121, MIT, score 0.011, `below-floor`. Open-source macOS folder customization with presets, rules, and recursive workspace styli…
- `jathu/UIImageColors`: ★ 3.3k, MIT, score 0.359, ineligible, `dead`. Fetches the most dominant and prominent colors from an image.
- `iran-react-community/rn-dominant-color`: ★ 52, MIT, score 0.131, ineligible, `below-floor`, `dead`. Library to extract the dominant colors from an image in React Native both android and ios!

### `now-playing` · Detect currently playing song in Apple Music

_small, focused · swift_

Why it matters: Highlighting the playing song and jumping to it would not be possible.

**Decision: REFERENCE** · `ddddxxx/LyricsX` (★ 5.3k, MPL-2.0) · confidence 0.80 · decided by rules+llm:claude-cli

LyricsX has the best fit (0.76): it tracks the currently playing Apple Music song and lets users double-click a line to jump to a position. It also has 5,266 stars and was pushed 147 days ago. It is MPL-2.0 (weak copyleft), so the rules allow only reference. The code is also about 145 KB, too large to copy. Nook and Stanza are MIT but have 10 stars each, fall below the popularity floor, and their source is larger and broader than this small piece needs. Reading how LyricsX handles current-track detection and writing our own small code is the cheapest trustworthy route.

**License consequence:** MPL-2.0 (weak_copyleft; project license MIT, public). Weak copyleft (LGPL/MPL): fine as a dependency; copying its code in pulls those files under its terms, so copy/adapt is off by default. If we reference: Write our own code; do not paste or closely paraphrase the source.

**Obligations:** Clean-room: study ddddxxx/LyricsX for the approach only; write our own code and do not paste or closely paraphrase it.

**Risks:**
- The rules allow only reference for LyricsX, so we must write the now-playing code ourselves.
- Apple Music track reading needs ScriptingBridge/AppleScript or MediaRemote, which can break across macOS versions and may need automation permissions.
- Nook, the MIT runner-up, could be adapted for a small part, but it has only 10 stars and one contributor.
- LyricsX's latest release is 1692 days old and its OpenSSF score is low (2.5/10).

**Why the pick scored 0.477:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.76 | 0.35 | lexical 0.46 (matched appl, music, maco); search rank #13 -&gt; 0.08; LLM 3/3: Tracks the currently playing Apple Music song to sync lyrics; directly fits. |
| health | 0.73 | 0.2 | last push 147d ago; 7 contributors; issues closed in ~78d (median of 29); latest release 1692d ago |
| popularity | 1.00 | 0.15 | 5,266 stars, above the 500 floor for this size |
| adoption | 0.27 | 0.1 | OpenSSF scorecard 2.5/10; no registry package built from this repo |
| license | 0.65 | 0.1 | MPL-2.0 (weak_copyleft): Weak copyleft (LGPL/MPL): fine as a dependency; copying its code in pulls those files under its terms, so copy/adapt is off by default. |
| authenticity | 0.80 | 0.1 | stargazer dates unavailable; 0.090 forks per star looks normal (weak check) |

**Runner-up:** `siliconile/Nook` (★ 10, MIT), score 0.254; 10 stars vs 500 floor for small_focused; under 0.25x the floor, so not as a dependency

**Also considered:**
- `Rayhanson-Git/stanza`: ★ 10, MIT, score 0.239, `below-floor`. Time-synced lyrics, word by word, on your Mac's desktop and lock screen, in 23 styles. A…
- `pock/now-playing-widget`: ★ 5, MIT, score 0.234, `below-floor`. Media information at a glance with gestures for media controls included
- `akalikbergenov/cyclop`: ★ 400, MIT, score 0.134, `below-floor`. The MacBook notch as a working tool — media controls, file shelf, clipboard history, snip…
- `egemertbalcik/Ledge`: ★ 31, GPL-3.0, score 0.100, `gpl`, `below-floor`. Free, open-source notch app for MacBook: turns the Mac notch into a Dynamic Island-style…
- `ivanvorobei/SPStorkController`: ★ 2.7k, MIT, score 0.087, `dead`. Now playing controller from Apple Music, Mail & Podcasts Apple's apps.
- `HarshilShah/DeckTransition`: ★ 2.2k, MIT, score 0.081, `dead`. A library to recreate the iOS Apple Music now playing transition
- `chockenberry/NowPlayingPlus`: ★ 34, no license, score 0.079, `no-license`, `below-floor`. A watchOS app with circular and corner complications for Now Playing controls
- `f728743/AppleMusicStylePlayer`: ★ 149, MIT, score 0.034, `below-floor`. Apple Music Now Playing View Animation/Transition
- `kushalpandya/Petrichor`: ★ 1.8k, MIT, score 0.029. An offline macOS music player
- `sebjvidal/Apple-Music-UI-Demo`: ★ 280, no license, score 0.024, `no-license`, `below-floor`, `stale`. An Xcode project demonstrating how to recreate Apple Music's Now Playing view controller…
- `playportdev/playport`: ★ 924, GPL-3.0, score 0.020, `gpl`. Playport runs Windows games, 64-bit and now 32-bit, on a stock, non-jailbroken iPhone. In…

### `global-shortcuts` · User-configurable global keyboard shortcut with recorder in preferences

_small, focused · swift_

Why it matters: Users could not set a shortcut to summon the app and search.

**Decision: DEPEND** · `sindresorhus/KeyboardShortcuts` (★ 2.7k, MIT) · confidence 0.92 · decided by rules+llm:claude-cli

sindresorhus/KeyboardShortcuts does the whole job: the LLM fit check scored it 3/3 for user-customizable global shortcuts with a built-in recorder, and it has a SwiftUI Recorder and a Cocoa recorder. It is healthy (last push and release 95 days ago, 36 contributors, 2,749 stars), MIT-licensed, has no flags or known vulnerabilities, and installs through Swift Package Manager. soffes/HotKey only registers global hotkeys with no recorder UI, and it has been stale for about 717 days. Using it would mean writing the recorder ourselves.

Install: `.package(url: "https://github.com/sindresorhus/KeyboardShortcuts", from: "<latest release tag>")`

**License consequence:** MIT (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we depend: Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Obligations:** Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Risks:**
- OpenSSF scorecard is low (3.5/10)
- Issues close slowly (median ~494 days)
- Requires macOS 10.15+, so confirm this fits the app's deployment target
- Sandbox and Mac App Store behavior should be checked for the chosen shortcut
- Maintainer says it only covers what he needed for his own apps, so extra features may need PRs or workarounds

**Why the pick scored 0.704:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.93 | 0.35 | lexical 0.66 (matched shortcut, global, maco, user, swiftui); search rank #1 -&gt; 1.00; LLM 3/3: User-customizable global shortcuts with a built-in recorder for macOS apps. |
| health | 0.84 | 0.2 | last push 95d ago; 36 contributors; issues closed in ~494d (median of 24); latest release 95d ago |
| popularity | 0.87 | 0.15 | 2,749 stars, above the 500 floor for this size |
| adoption | 0.33 | 0.1 | OpenSSF scorecard 3.5/10; no registry package built from this repo |
| license | 1.00 | 0.1 | MIT (permissive): Permissive: depend, copy or adapt, keeping the copyright and license notice. |
| authenticity | 0.80 | 0.1 | stargazer dates unavailable; 0.092 forks per star looks normal (weak check) |

**Runner-up:** `soffes/HotKey` (★ 1.1k, MIT), score 0.324

**Also considered:**
- `MonitorControl/MonitorControl`: ★ 35k, MIT, score 0.201. 🖥 Control your display's brightness & volume on your Mac as if it was a native Apple Disp…
- `zenangst/KeyboardCowboy`: ★ 2.3k, NOASSERTION, score 0.170, `license-unclear`. :keyboard: The missing keyboard shortcut utility for macOS
- `rxhanson/Rectangle`: ★ 31k, NOASSERTION, score 0.164, `license-unclear`. Move and resize windows on macOS with keyboard shortcuts and snap areas
- `DragonKingIO/Cadenza-voice`: ★ 27, MIT, score 0.113, `below-floor`. Local-first voice input for macOS (随言). Hold a shortcut, speak, and the text is typed at…
- `Wunderlandmedia/HotkeyClash`: ★ 265, GPL-2.0, score 0.109, `gpl`, `below-floor`. Find where your keyboard shortcuts clash. A free, open-source macOS menu bar app that det…
- `fnesveda/ExternalDisplayBrightness`: ★ 377, MIT, score 0.108, `below-floor`, `dead`. A Mac app to control the brightness of external displays using keyboard shortcuts
- `jbrayton/KeyboardShortcutRecorderForUIKit`: ★ 3, MIT, score 0.103, `below-floor`. Record hardware keyboard shortcuts in an iPad app, for use with UIKeyCommands.
- `Disconnecter/MicStatusAI`: ★ 7, MIT, score 0.020, `below-floor`. Native macOS menu bar microphone status and volume utility
- `Vatsal057/Glide`: ★ 52, MIT, score 0.015, `below-floor`. Advanced trackpad gestures for macOS

### `app-updater` · Check for and install updates for a signed non-App-Store Mac app

_big, standard · swift_

Why it matters: Direct distribution needs a trusted update path.

**Decision: DEPEND** · `sparkle-project/Sparkle` (★ 10k, BSD-2-Clause) · confidence 0.93 · decided by rules+llm:claude-cli

Sparkle is the standard macOS update framework for non-App-Store apps. Its fit is 0.90 (LLM 3/3). It is actively maintained: last push 0d ago, a release 2d ago, 236 contributors and 10k stars. It ships as a Swift Package, so depending on it whole suits a big standard piece, and copying parts of a 1.5 MB mixed ObjC/C/Swift codebase would drag in tied-together code. The other candidates fit poorly: electron-builder targets Electron and AutoUpdater.NET targets Windows .NET.

Install: `.package(url: "https://github.com/sparkle-project/Sparkle", from: "<latest release tag>")`

**License consequence:** BSD-2-Clause (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we depend: Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Obligations:** Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Risks:**
- License findings disagree (BSD-2-Clause, NOASSERTION, Zlib): check per-file headers.
- License detected as NOASSERTION by tools, though the license-file match suggests BSD-2-Clause at only 0.6 confidence; Sparkle also bundles vendored code with other licenses, so check the license files by hand.
- OpenSSF scorecard is low (3.8/10).
- Sparkle needs EdDSA signing keys and an appcast feed hosted by the project.
- Sandboxed apps need extra XPC service setup.

**Why the pick scored 0.606:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.90 | 0.35 | lexical 0.51 (matched updat, maco, softwar); search rank #1 -&gt; 1.00; LLM 3/3: Standard macOS framework for checking and installing updates in non-App-Store apps. |
| health | 1.00 | 0.2 | last push 0d ago; 236 contributors; issues closed in ~0d (median of 5); latest release 2d ago |
| popularity | 0.65 | 0.15 | 10,065 stars, above the 5,000 floor for this size |
| adoption | 0.35 | 0.1 | OpenSSF scorecard 3.8/10; no registry package built from this repo |
| license | 0.50 | 0.1 | NOASSERTION (unknown): License not identified by tools (NOASSERTION): check by hand before copying; depend or reference meanwhile. |
| authenticity | 0.80 | 0.1 | stargazer dates unavailable; 0.116 forks per star looks normal (weak check) |

Caveats on the pick: flag `license-unclear`.

**Runner-up:** `electron-userland/electron-builder` (★ 15k, MIT), score 0.208

**Also considered:**
- `ravibpatel/AutoUpdater.NET`: ★ 3.5k, MIT, score 0.162, `below-floor`. AutoUpdater.NET is a class library that allows .NET developers to easily add auto update…
- `mangerlahn/Latest`: ★ 4.9k, GPL-3.0, score 0.147, `gpl`, `below-floor`. A small utility app for macOS that makes sure you know about all the latest updates to th…
- `vslavik/winsparkle`: ★ 1.5k, MIT, score 0.139, `below-floor`. App update framework for Windows, inspired by Sparkle for macOS
- `Romanitho/Winget-AutoUpdate`: ★ 2.1k, MIT, score 0.135, `below-floor`. WAU daily updates apps as system and notify connected users. (Allowlist and Blocklist sup…
- `chengffei/uptick`: ★ 6, GPL-3.0, score 0.117, `gpl`, `below-floor`. Free, open-source Mac app updater and MacUpdater alternative. Finds updates from the App…
- `ImranR98/Obtainium`: ★ 23k, GPL-3.0, score 0.040, `gpl`. Get Android app updates straight from the source.
- `kizitonwose/PodsUpdater`: ★ 523, MIT, score 0.037, `below-floor`, `dead`. A macOS app that helps you manage dependency releases in your Podfile.
- `fwupd/fwupd`: ★ 4.3k, LGPL-2.1, score 0.033, `below-floor`. A system daemon to allow session software to update firmware
- `Guovin/iptv-api`: ★ 27k, NOASSERTION, score 0.029, `license-unclear`. ⚡️ IPTV直播源自动更新工具：自动采集、校验、测速并生成可播放结果，支持 M3U/TXT/API 输出、自定义频道、IPv4/IPv6、Docker、GitHub Actio…
- `sbabic/swupdate`: ★ 1.9k, GPL-2.0, score 0.026, `gpl`, `below-floor`. Software Update for Embedded Systems
- `MonitorControl/MonitorControl`: ★ 35k, MIT, score 0.026. 🖥 Control your display's brightness & volume on your Mac as if it was a native Apple Disp…
- `byJoey/wk-Auto-update`: ★ 739, no license, score 0.025, `no-license`, `below-floor`. 视频教程
- `javiersantos/AppUpdater`: ★ 2.0k, Apache-2.0, score 0.024, `below-floor`, `stale`. A library that checks for your apps' updates on Google Play, GitHub, Amazon, F-Droid or y…
- `Blankj/AndroidUtilCode`: ★ 34k, Apache-2.0, score 0.022, `stale`. :fire: Android developers should collect the following utils(updating).
- `flutter/flutter`: ★ 182k, BSD-3-Clause, score 0.022. Flutter makes it easy and fast to build beautiful apps for mobile and beyond
- `MZCretin/AutoUpdateProject`: ★ 1.1k, no license, score 0.020, `no-license`, `below-floor`. App 内部更新 提供12种更新的样式 支持Android全系统版本 支持自定义UI 断点续传
- `WVector/AppUpdate`: ★ 3.6k, no license, score 0.018, `no-license`, `below-floor`, `dead`. 🚀 Android 版本更新 🚀 a library for android version update 🚀
- `morluto/rea`: ★ 501k, MIT, score 0.007. Reverse engineer anything, Reimagine everything. RE anything from app behavior down to na…
- `update4j/update4j`: ★ 807, Apache-2.0, score 0.134, ineligible, `below-floor`, `stale`. Create your own auto-update framework
- `iffy/electron-updater-example`: ★ 630, Unlicense, score 0.124, ineligible, `below-floor`, `dead`. A complete example showing how to use `electron-updater`
- `grimdoomer/Xbox360BadUpdate`: ★ 2.3k, no license, score 0.110, ineligible, `no-license`, `below-floor`. Software only hypervisor exploit for Xbox 360

### `architecture-animation` · Animated architecture walk-through generated from code, with captions

_big, unusual_

Why it matters: Otherwise the diagrams must be hand-drawn.

**Decision: DEPEND** · `tt-a1i/archify` (★ 111k, Apache-2.0) · confidence 0.72 · decided by rules+llm:claude-cli

archify is the closest match (fit 0.85). Its README lists architecture diagrams, story walkthroughs with 1080p video, and PR walkthroughs, which cover the animated, captioned module and data-flow piece. It is permissive (Apache-2.0, compatible with our MIT project) and healthy: last push today, 114 contributors, a release 10 days ago, and a published npm package. gitdiagram (fit 0.72) is a hosted web app with fewer contributors and no package, so it is a weaker fallback. Depending beats copying or adapting a 8.8 MB codebase.

Install: `npm i archify-repository`

**License consequence:** Apache-2.0 (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we depend: Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing. Apache-2.0: carry the upstream NOTICE file if it has one; state changes.

**Obligations:** Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing. Apache-2.0: carry the upstream NOTICE file if it has one; state changes.

**Risks:**
- License verdict is uncertain (confidence 0.55; conflict: github-api, github-repo-field, license-file-match, manifest, readme say Apache-2.0; license-file-match says MIT; NOTICE file(s): N): confirm it by hand before copying or adapting.
- License findings disagree (Apache-2.0, MIT): check per-file headers.
- Reading the repo was incomplete (1 error(s)); evidence is partial.
- License confidence is only 0.55 and the sources disagree slightly, so check the LICENSE file before shipping.
- Adoption is thin: 0 dependents on the npm package, and star authenticity could only be weakly checked.
- It is agent-driven (an AI agent produces the visuals), so output quality depends on the agent, and the package may not expose a clean library API.
- Whether it renders animated data-flow diagrams from code or only from agent prompts needs a quick spike.
- The repo is large and moves fast, so the API may change between releases.

**Why the pick scored 0.672:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.85 | 0.35 | lexical 0.59 (matched visualizat, architectur, diagram, codebas); search rank #5 -&gt; 0.54; LLM 3/3: Generates codebase architecture diagrams plus story videos and PR walkthroughs. |
| health | 1.00 | 0.2 | last push 0d ago; 114 contributors; issues closed in ~4d (median of 8); latest release 10d ago |
| popularity | 1.00 | 0.15 | 111,034 stars, above the 5,000 floor for this size |
| adoption | 0.29 | 0.1 | 0 dependents of npm:@tt-a1i/archify-dsh@1.2.0; published as npm:@tt-a1i/archify-dsh |
| license | 1.00 | 0.1 | Apache-2.0 (permissive): Permissive: depend, copy or adapt, keeping the copyright and license notice. |
| authenticity | 0.80 | 0.1 | stargazer dates unavailable; 0.069 forks per star looks normal (weak check) |

**Runner-up:** `ahmedkhaleel2004/gitdiagram` (★ 20k, MIT), score 0.437

**Also considered:**
- `fangyuan-ksgk/repo-viewer`: ★ 24, Apache-2.0, score 0.355, `below-floor`, `stale`. Visualize any repo or codebase into diagram or animation
- `motion-canvas/motion-canvas`: ★ 21k, MIT, score 0.308. Visualize Your Ideas With Code
- `mingrammer/diagrams`: ★ 43k, MIT, score 0.206. :art: Diagram as Code for prototyping cloud system architectures
- `CodeBoarding/CodeBoarding`: ★ 2.7k, MIT, score 0.184, `below-floor`. Interactive architecture diagrams for codebases
- `DayuanJiang/next-ai-draw-io`: ★ 38k, Apache-2.0, score 0.179. Draw and edit draw.io diagrams by chatting with an AI. Web app, desktop app, and an MCP s…
- `algorithm-visualizer/algorithm-visualizer`: ★ 50k, MIT, score 0.171, `stale`. :fireworks:Interactive Online Platform that Visualizes Algorithms from Code
- `cathrynlavery/diagram-design`: ★ 82k, MIT, score 0.170. Editorial diagram design for Claude Code, Codex, GitHub Copilot, Cursor, Factory Droid, Q…
- `Cocoon-AI/architecture-diagram-generator`: ★ 7.8k, MIT, score 0.155. Generate beautiful dark-themed system architecture diagrams as standalone HTML/SVG files.…
- `awslabs/diagram-as-code`: ★ 1.6k, Apache-2.0, score 0.128, `below-floor`. Diagram-as-code for AWS architecture.
- `kennethleungty/Neural-Network-Architecture-Diagrams`: ★ 1.2k, MIT, score 0.031, `below-floor`, `stale`. Diagrams for visualizing neural network architecture
- `HarisIqbal88/PlotNeuralNet`: ★ 25k, MIT, score 0.027, `dead`. Latex code for making neural networks diagrams
- `apache/echarts`: ★ 68k, Apache-2.0, score 0.025. Apache ECharts is a powerful, interactive charting and data visualization library for bro…
- `Goluck-Konuko/animation-based-codecs`: ★ 13, CC0-1.0, score 0.019, `below-floor`, `stale`. A unified codebase for all our work in animation-based codecs for talking-head videos
- `TimoBolkart/voca`: ★ 1.3k, no license, score 0.019, `no-license`, `below-floor`, `stale`. This codebase demonstrates how to synthesize realistic 3D character animations given an a…
- `Monadical-SAS/oddslingers.poker`: ★ 70, LGPL-2.1, score 0.018, `below-floor`, `dead`. The Django + React codebase powering the free, open-source poker platform: OddSlingers.com
- `d3plus/d3plus`: ★ 1.6k, MIT, score 0.016, `below-floor`. A javascript library that extends D3.js to enable fast and beautiful visualizations.
- `square/cubism`: ★ 4.9k, NOASSERTION, score 0.015, `license-unclear`, `below-floor`, `stale`. Cubism.js: A JavaScript library for time series visualization.
- `microsoft/chart-parts`: ★ 605, MIT, score 0.101, ineligible, `below-floor`. A flexible, React-friendly, Grammar of Graphics for data visualization
- `terkelg/awesome-creative-coding`: ★ 16k, no license, score 0.098, ineligible, `no-license`. Creative Coding: Generative Art, Data visualization, Interaction Design, Resources.

### `app-automation` · Let a coding agent click through the Mac app

_small, focused_

Why it matters: Without it the demo recording is manual and not repeatable.

**Decision: DEPEND** · `vercel-labs/agent-desktop` (★ 29k, Apache-2.0) · confidence 0.90 · decided by rules+llm:claude-cli

vercel-labs/agent-desktop does the whole job. It is a CLI that lets an agent read the macOS accessibility tree and click or type on element refs, which fits driving the Mac app repeatably. It is healthy (last push today, 10 contributors, release 6d ago), has 29k stars, and is Apache-2.0, which is compatible with the MIT public project and allows depend. open-computer-use is a close alternative, but it is an MCP service with a lower fit rank, and huashu-mac-use is a skill that itself delegates to agent-desktop.

Install: `npm i agent-desktop`

**License consequence:** Apache-2.0 (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we depend: Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing. Apache-2.0: carry the upstream NOTICE file if it has one; state changes.

**Obligations:** Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing. Apache-2.0: carry the upstream NOTICE file if it has one; state changes.

**Risks:**
- Needs macOS Accessibility permission grant on the recording machine
- Snapshots and screenshots may contain private desktop content; keep them out of public logs
- Large codebase and fast release cadence may bring API churn; pin a version
- Accessibility tree coverage may vary for some Mac app UI elements

**Why the pick scored 0.721:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.88 | 0.35 | lexical 0.64 (matched maco, automat, comput, accessibility, agent); search rank #3 -&gt; 0.69; LLM 3/3: Computer use CLI for AI agents using accessibility APIs, fits driving Mac apps. |
| health | 0.93 | 0.2 | last push 0d ago; 10 contributors; issues closed in ~21d (median of 5); latest release 6d ago |
| popularity | 1.00 | 0.15 | 29,089 stars, above the 500 floor for this size |
| adoption | 0.50 | 0.1 | no deps.dev record for this repo (neutral, not a penalty) |
| license | 1.00 | 0.1 | Apache-2.0 (permissive): Permissive: depend, copy or adapt, keeping the copyright and license notice. |
| authenticity | 0.80 | 0.1 | stargazer dates unavailable; 0.075 forks per star looks normal (weak check) |

**Runner-up:** `iFurySt/open-computer-use` (★ 3.3k, MIT), score 0.674

**Also considered:**
- `alchaincyf/huashu-mac-use`: ★ 353, MIT, score 0.477, `below-floor`. 让任何 agent 操控 Mac 上没有 API 的原生 app，读后台、写不打扰、每步留取证 · Agent Skill for macOS computer use
- `Hammerspoon/hammerspoon`: ★ 17k, MIT, score 0.423. Staggeringly powerful macOS desktop automation with Lua
- `appium/appium`: ★ 22k, Apache-2.0, score 0.366. Cross-platform automation framework for all kinds of apps, built on top of the W3C WebDri…
- `openai/tart`: ★ 8.3k, NOASSERTION, score 0.191, `license-unclear`. macOS and Linux VMs on Apple Silicon to use in CI and other automations
- `pywinauto/pywinauto`: ★ 6.5k, BSD-3-Clause, score 0.156. Windows GUI Automation with Python (based on text properties)
- `google-gemini/computer-use-preview`: ★ 3.3k, Apache-2.0, score 0.127
- `ersinkoc/phonebox`: ★ 17k, MIT, score 0.052. Turn an old Android phone into a customizable desk panel and touch control deck for Windo…
- `geerlingguy/ansible-collection-mac`: ★ 394, MIT, score 0.033, `below-floor`. Collection of macOS automation tools for Ansible.
- `lab421/forel`: ★ 1.1k, GPL-3.0, score 0.031, `gpl`. File automation for macOS. The open source Hazel alternative for macOS.
- `geekofweek/homeassistant`: ★ 1.5k, no license, score 0.024, `no-license`. Example Home Assistant Configs
- `custom-components/places`: ★ 225, GPL-3.0, score 0.011, `gpl`, `below-floor`. Component to integrate with OpenStreetMap Reverse Geocode (places)
- `valentinfrlch/ha-llmvision`: ★ 1.5k, Apache-2.0, score 0.010. Visual intelligence for your home.

### `screen-recorder` · Screen recording with automatic smooth zoom, exporting MP4

_big, standard · needs `app-automation`_

Why it matters: Clean zoomed recordings would need manual editing.

**Decision: REFERENCE** · `NickeManarin/ScreenToGif` (★ 28k, MS-PL) · confidence 0.70 · decided by rules+llm:claude-cli

ScreenToGif has the best fit (0.67) and strong health (pushed 3d ago, 121 contributors, 28k stars). Its MS-PL license is weak copyleft, so the rules allow only reference. It is a C#/.NET WPF app, so its code wouldn't fit our project directly, and its README doesn't mention click-triggered auto zoom. Kap is MIT and would allow depend or adapt, but it is an end-user Electron app with no published package. It is also stale (last push 764d ago, last release 1510d ago) and doesn't state auto zoom either. Neither candidate does the whole job, so we should learn the capture and export approach from ScreenToGif and write our own zoom logic.

**License consequence:** MS-PL (weak_copyleft; project license MIT, public). Weak copyleft (LGPL/MPL): fine as a dependency; copying its code in pulls those files under its terms, so copy/adapt is off by default. If we reference: Write our own code; do not paste or closely paraphrase the source.

**Obligations:** Clean-room: study NickeManarin/ScreenToGif for the approach only; write our own code and do not paste or closely paraphrase it.

**Risks:**
- Neither candidate documents automatic click-follow zoom, so the zoom logic must be written from scratch.
- ScreenToGif is C#/WPF, so its approach may not carry over to our stack.
- Kap is stale (764d since last push), so it is a weak base to adapt if we switch to it.
- The fit scores rest on README text and an LLM guess, not on reading the code.

**Why the pick scored 0.452:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.67 | 0.35 | lexical 0.45 (matched screen, record); search rank #1 -&gt; 1.00; LLM 2/3: Records screen areas and exports video, but click-triggered auto zoom isn't stated. |
| health | 0.97 | 0.2 | last push 3d ago; 121 contributors; issues closed in ~12d (median of 15); latest release 140d ago |
| popularity | 0.87 | 0.15 | 28,090 stars, above the 5,000 floor for this size |
| adoption | 0.32 | 0.1 | OpenSSF scorecard 3.3/10; no registry package built from this repo |
| license | 1.00 | 0.1 | MS-PL (permissive): Permissive: depend, copy or adapt, keeping the copyright and license notice. |
| authenticity | 0.80 | 0.1 | stargazer dates unavailable; 0.085 forks per star looks normal (weak check) |

**Runner-up:** `wulkano/Kap` (★ 19k, MIT), score 0.340

**Also considered:**
- `alyssaxuu/screenity`: ★ 19k, GPL-3.0, score 0.320, `gpl`. The free and privacy-friendly screen recorder with no limits 🎥
- `CapSoftware/Cap`: ★ 27k, NOASSERTION, score 0.312, `license-unclear`. Open source Loom alternative. Beautiful, shareable screen recordings.
- `obsproject/obs-studio`: ★ 81k, GPL-2.0, score 0.294, `gpl`. OBS Studio - Free and open source software for live streaming and screen recording
- `screenpipe/screenpipe`: ★ 23k, NOASSERTION, score 0.129, `license-unclear`. YC (S26) \| Screenpipe finds the work worth automating \| Continuously record computer work…
- `ShareX/ShareX`: ★ 42k, GPL-3.0, score 0.127, `gpl`. ShareX is a free and open-source application that enables users to capture or record any…
- `xushengfeng/eSearch`: ★ 7.6k, GPL-3.0, score 0.126, `gpl`. 截屏 离线OCR 搜索翻译 以图搜图 贴图 录屏 万向滚动截屏 屏幕翻译 Screenshot Offline OCR Search Translate Search for p…
- `lihaoyun6/QuickRecorder`: ★ 8.9k, AGPL-3.0, score 0.124, `gpl`, `agpl`, `stale`. A lightweight screen recorder based on ScreenCapture Kit for macOS / 基于 ScreenCapture Kit…
- `yrom/ScreenRecorder`: ★ 1.9k, no license, score 0.088, `no-license`, `below-floor`, `dead`. Implement screen capture without root on Android 5.0+ by using MediaProjectionManager, Vi…
- `microsoft/skill-recorder`: ★ 6.0k, MIT, score 0.037. Desktop app that records your on-screen work session and uses the GitHub Copilot SDK to r…
- `phw/peek`: ★ 11k, GPL-3.0, score 0.136, ineligible, `gpl`. Simple animated GIF screen recorder with an easy to use interface

### `programmatic-video` · Assemble clips and title card into one video from a script

_big, standard · needs `architecture-animation`, `screen-recorder`_

Why it matters: The video could not be regenerated when the app changes.

**Decision: DEPEND** · `remotion-dev/remotion` (★ 80k, MIT-0) · confidence 0.80 · decided by rules+llm:claude-cli

Remotion has the best fit (0.85, LLM 3/3): it is React-based programmatic video that sequences clips and a title card into one MP4. That lets the video be re-rendered from a script whenever the app changes. Health is excellent (last push 0d ago, 544 contributors, release 2d ago, 79,705 stars). The license is detected as MIT-0, which is permissive. The "license-unclear" flag comes from a NOASSERTION tool result, and that only matters for copying. Depending on it whole is the right route for a big standard piece. HyperFrames is a close alternative with a clean Apache-2.0 license, but its fit is lower.

Install: `npm i remotion-monorepo`

**License consequence:** MIT-0 (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we depend: Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Obligations:** Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Risks:**
- License findings disagree (MIT-0, NOASSERTION): check per-file headers.
- Reading the repo was incomplete (1 error(s)); evidence is partial.
- License flagged unclear (NOASSERTION from tools); file matched as MIT-0, so check LICENSE.md by hand. Remotion's real license has company-use terms that may not be plain MIT.
- Adoption signal is weak: the npm package matched is a republished port (@ohos-ports/remotion-cli), not the official remotion packages.
- Rendering needs a headless Chromium and ffmpeg-style tooling, which adds weight to the build environment.
- React/Node dependency may not match the project's stack.

**Why the pick scored 0.617:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.85 | 0.35 | lexical 0.30 (matched video, programmatically); search rank #1 -&gt; 1.00; LLM 3/3: React-based programmatic video that sequences clips and title cards into one MP4. |
| health | 1.00 | 0.2 | last push 0d ago; 544 contributors; issues closed in ~0d (median of 12); latest release 2d ago |
| popularity | 1.00 | 0.15 | 79,705 stars, above the 5,000 floor for this size |
| adoption | 0.29 | 0.1 | 0 dependents of npm:@ohos-ports/remotion-cli@4.0.507-beta.5; published as npm:@ohos-ports/remotion-cli |
| license | 0.50 | 0.1 | NOASSERTION (unknown): License not identified by tools (NOASSERTION): check by hand before copying; depend or reference meanwhile. |
| authenticity | 0.80 | 0.1 | stargazer dates unavailable; 0.088 forks per star looks normal (weak check) |

Caveats on the pick: flag `license-unclear`.

**Runner-up:** `heygen-com/hyperframes` (★ 107k, Apache-2.0), score 0.590

**Also considered:**
- `dmtrKovalenko/fframes`: ★ 7.2k, MIT, score 0.390. programmatic video rendering framework that is actually fast
- `nexu-io/html-video`: ★ 5.0k, Apache-2.0, score 0.366. Programmatic video for coding agents — HTML to video on your laptop. Turn HTML, CSS & dat…
- `ybouane/VideoFlow`: ★ 174, Apache-2.0, score 0.272, `below-floor`. Programmatic video for the web. Define videos with a fluent TypeScript API, compile them…
- `0xS4N4TG/kinetograph`: ★ 581, Apache-2.0, score 0.258, `below-floor`. A blazingly fast programmatic video engine, made for agents.
- `wshuyi/remotion-video-skill`: ★ 496, no license, score 0.171, `no-license`, `below-floor`. A Claude Code Skill for creating programmatic videos with Remotion framework
- `MeiGen-AI/InfiniteTalk`: ★ 8.6k, Apache-2.0, score 0.030. ​​Unlimited-length talking video generation​​ that supports image-to-video and video-to-v…
- `Tencent-Hunyuan/HunyuanVideo`: ★ 13k, NOASSERTION, score 0.028, `license-unclear`. HunyuanVideo: A Systematic Framework For Large Video Generation Model
- `RiotGames/leaguedirector`: ★ 1.0k, Apache-2.0, score 0.024, `below-floor`. League Director is a tool for staging and recording videos from League of Legends replays
- `jhartquist/claude-remotion-kickstart`: ★ 125, MIT, score 0.157, ineligible, `below-floor`. Create videos programmatically with Claude Code and Remotion

## Build ourselves

- **`audio-tags` Read and write MP3, M4A and FLAC tags including MusicBrainz ID and artwork**: write our own, after studying `quodlibet/mutagen` (reference only, clean-room).
- **`sample-detection` Detect whether one track contains a piece of another, with timestamps**: write our own, after studying `worldveil/dejavu` (reference only, clean-room).
- **`library-manager-reference` Mature music library manager that tags from MusicBrainz, for reference design**: write our own, after studying `beetbox/beets` (reference only, clean-room).
- **`now-playing` Detect currently playing song in Apple Music**: write our own, after studying `ddddxxx/LyricsX` (reference only, clean-room).
- **`screen-recorder` Screen recording with automatic smooth zoom, exporting MP4**: write our own, after studying `NickeManarin/ScreenToGif` (reference only, clean-room).

## Risks

- **`audio-tags`** (reference)
  - pick `quodlibet/mutagen` is GPL-2.0-or-later: reference only, do not copy
  - Copyleft license (strong copyleft): copying or adapting would make a published project carry the same license
  - License findings disagree (GPL-2.0, GPL-2.0-or-later): check per-file headers
  - Writing our own tag code across three formats risks edge-case bugs such as ID3 versions, M4A freeform atoms and FLAC picture blocks
  - mediafile imports mutagen, so copying or adapting it would bring in the GPL dependency, and the rules do not allow that
  - If the project policy later allows GPL dependencies, depending on mutagen directly would be cheaper
  - Mutagen's own approach must be studied without copying its code
- **`musicbrainz-client`** (depend)
  - pick `alastair/python-musicbrainzngs` flagged `stale`
  - Below the star floor for its size class: niche, verify quality by reading it
  - No recent pushes: may be unmaintained; check open issues before relying on it
  - License findings disagree (BSD-2-Clause, NOASSERTION): check per-file headers
  - Last push was 927 days ago, so upstream maintenance is slow and new MusicBrainz API changes may not be handled
  - Rate limiting is basic (it throttles to about 1 request per second), so heavy batch use may need our own throttling or caching
  - The repo is below the popularity floor at 296 stars, and the PyPI package is not tied to this repo by the registry data
  - The license scanner returned NOASSERTION, although the repo scan identified BSD-2-Clause
- **`tempo-detection`** (depend)
  - librosa's beat_track can produce octave errors (half or double tempo) on some tracks, so accuracy within a couple of BPM should be validated on sample data
  - OpenSSF scorecard is low (3.9/10)
  - If accuracy is insufficient, beat_this would have to be adapted or referenced, since depend is not allowed for it, and it adds a heavy PyTorch dependency
- **`sample-detection`** (reference)
  - pick `worldveil/dejavu` flagged `stale`
  - No recent pushes: may be unmaintained; check open issues before relying on it
  - dejavu is stale (967d since last push) and its OpenSSF scorecard is weak (2.9/10)
  - dejavu fingerprints are built for exact signals and may not survive the pitch shifts, time stretches and mixing common in samples
  - sampleid is research code with low adoption (35 stars); its learned embeddings need model weights and training data
  - Matching across a whole library needs a scalable index, which is our own engineering work
- **`fuzzy-matching`** (depend)
  - runner-up `seatgeek/thefuzz` flagged `stale`
  - RapidFuzz does not normalize accents, feat./ft. or remaster suffixes, so we must write that preprocessing ourselves
  - Native C++ extension; wheels may be missing on unusual platforms, and Python 3.11+ is required
  - Issue response time is slow (~1201d median close), so bugs may wait a long time for a fix
  - OpenSSF scorecard is modest (5.6/10)
- **`library-manager-reference`** (reference)
  - runner-up `metabrainz/picard` is GPL-2.0-or-later: reference only, do not copy
  - Known vulnerabilities (OSV): pypi:beets PYSEC-2026-2397 / CVE-2026-42052: beets has a Cross-site Scripting vulnerabilit, pypi:beets GHSA-3gxm-wfjx-m847 / CVE-2026-42052: beets has a Cross-site Scripting vulnerab
  - The rules engine suggested depend; if the project really wants beets as a runtime dependency, this choice would need revisiting
  - beets has open advisories (CVE-2026-42052, XSS), which matter only if it is installed, not if it is only studied
  - Reading GPL code (Picard) closely and then reimplementing it could raise derivative-work concerns, so take ideas only
  - beets is a large codebase (1.7 MB), so the matching logic may take effort to find
- **`graph-view`** (depend)
  - Latest G6 release is 243d old, though the repo is actively pushed
  - Issue close time is slow (~72d median)
  - OpenSSF scorecard is low (4.5/10)
  - Canvas/G-based rendering may be slower than WebGL (sigma.js) at many thousands of nodes
  - Only 151 dependents, so less community Q&A than Cytoscape.js
- **`artwork-colors`** (copy)
  - runner-up `indragiek/DominantColor` flagged `dead`
  - Below the star floor for its size class: niche, verify quality by reading it
  - PaletteKit is young, with only 32 stars and 2 contributors, so upstream fixes may be sparse or the API may change
  - The full source is 188 KB across 52 files. Copy only the extraction and model files you need, and keep the MIT notice
  - It needs iOS 17+/macOS 14+ and Xcode 16+, and the UIImage helpers need UIKit, so macOS artwork needs a CGImage or ImageSource path
  - DominantColor's k-means output is dominant colors, not accent swatches, so it would need extra selection logic
- **`now-playing`** (reference)
  - The rules allow only reference for LyricsX, so we must write the now-playing code ourselves
  - Apple Music track reading needs ScriptingBridge/AppleScript or MediaRemote, which can break across macOS versions and may need automation permissions
  - Nook, the MIT runner-up, could be adapted for a small part, but it has only 10 stars and one contributor
  - LyricsX's latest release is 1692 days old and its OpenSSF score is low (2.5/10)
- **`global-shortcuts`** (depend)
  - runner-up `soffes/HotKey` flagged `stale`
  - OpenSSF scorecard is low (3.5/10)
  - Issues close slowly (median ~494 days)
  - Requires macOS 10.15+, so confirm this fits the app's deployment target
  - Sandbox and Mac App Store behavior should be checked for the chosen shortcut
  - Maintainer says it only covers what he needed for his own apps, so extra features may need PRs or workarounds
- **`app-updater`** (depend)
  - License findings disagree (BSD-2-Clause, NOASSERTION, Zlib): check per-file headers
  - License detected as NOASSERTION by tools, though the license-file match suggests BSD-2-Clause at only 0.6 confidence; Sparkle also bundles vendored code with other licenses, so check the license files by hand
  - OpenSSF scorecard is low (3.8/10)
  - Sparkle needs EdDSA signing keys and an appcast feed hosted by the project
  - Sandboxed apps need extra XPC service setup
- **`architecture-animation`** (depend)
  - License verdict is uncertain (confidence 0.55; conflict: github-api, github-repo-field, license-file-match, manifest, readme say Apache-2.0; license-file-match says MIT; NOTICE file(s): N): confirm it by hand before copying or adapting
  - License findings disagree (Apache-2.0, MIT): check per-file headers
  - Reading the repo was incomplete (1 error(s)); evidence is partial
  - License confidence is only 0.55 and the sources disagree slightly, so check the LICENSE file before shipping
  - Adoption is thin: 0 dependents on the npm package, and star authenticity could only be weakly checked
  - It is agent-driven (an AI agent produces the visuals), so output quality depends on the agent, and the package may not expose a clean library API
  - Whether it renders animated data-flow diagrams from code or only from agent prompts needs a quick spike
  - The repo is large and moves fast, so the API may change between releases
- **`app-automation`** (depend)
  - Needs macOS Accessibility permission grant on the recording machine
  - Snapshots and screenshots may contain private desktop content; keep them out of public logs
  - Large codebase and fast release cadence may bring API churn; pin a version
  - Accessibility tree coverage may vary for some Mac app UI elements
- **`screen-recorder`** (reference)
  - runner-up `wulkano/Kap` flagged `stale`
  - Neither candidate documents automatic click-follow zoom, so the zoom logic must be written from scratch
  - ScreenToGif is C#/WPF, so its approach may not carry over to our stack
  - Kap is stale (764d since last push), so it is a weak base to adapt if we switch to it
  - The fit scores rest on README text and an LLM guess, not on reading the code
- **`programmatic-video`** (depend)
  - License findings disagree (MIT-0, NOASSERTION): check per-file headers
  - Reading the repo was incomplete (1 error(s)); evidence is partial
  - License flagged unclear (NOASSERTION from tools); file matched as MIT-0, so check LICENSE.md by hand. Remotion's real license has company-use terms that may not be plain MIT
  - Adoption signal is weak: the npm package matched is a republished port (@ohos-ports/remotion-cli), not the official remotion packages
  - Rendering needs a headless Chromium and ffmpeg-style tooling, which adds weight to the build environment
  - React/Node dependency may not match the project's stack

## Cost

| Stage | Searches | Core calls | Other calls | Cached | LLM calls | LLM tokens (in/out) | Seconds |
|---|---|---|---|---|---|---|---|
| pieces | 0 | 0 | 0 | 0 | 1 | 6,403 / 3,380 | 23.5 |
| search | 0 | 0 | 0 | 215 | 0 | 0 / 0 | 0.4 |
| score | 0 | 0 | 0 | 64 | 0 | 0 / 0 | 0.2 |
| read | 0 | 0 | 0 | 241 | 0 | 0 / 0 | 6.9 |
| decide | 0 | 0 | 0 | 0 | 1 | 7,704 / 867 | 8.6 |
| report | 0 | 0 | 0 | 0 | 0 | 0 / 0 | 0.0 |
| **total** | **0** | **0** | **0** | **520** | **2** | **14,107 / 4,247** | **39.7** |

Repo reading pulled about 76,615 tokens of README/LICENSE/manifest/code into context.

## How to read this

- **depend**: install the package; **copy**: vendor the code unchanged and keep its notices; **adapt**: copy then change it, marking the changes; **reference**: study the approach, write our own (clean-room); **build**: nothing fit, write it.
- Scores are weighted sums of parts, each 0–1: fit, health, popularity, adoption, license, authenticity. Gates either remove a candidate (hard) or restrict its modes (soft). Weights live in `config/puzzle.yaml`.
- Licenses come from tools (GitHub's license field, LICENSE text fingerprints, SPDX headers), never from a model's guess. The license consequence assumes the project policy above. Not legal advice.
- Next: `ASSEMBLY.md` is the step-by-step plan for the implementing agent; `THIRD_PARTY_NOTICES.md` and `puzzle-ledger.json` record provenance; `board.html` shows this run as a puzzle board.
