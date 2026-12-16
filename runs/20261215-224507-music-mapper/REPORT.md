# Puzzle report: music-mapper

Run `20261215-224507-music-mapper` · 2026-12-16 · plan `examples/plans/music-mapper.md` · search strategy set `puzzle` · policy: MIT, public

**15 pieces: 10 depend · 1 copy · 4 reference**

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
| `architecture-animation` | Animated architecture walk-through generated from code, with captions | big, unusual | **depend** | `tt-a1i/archify` ★ 111k | Apache-2.0 OR MIT | `ahmedkhaleel2004/gitdiagram` |
| `app-automation` | Let a coding agent click through the Mac app | small, focused | **depend** | `vercel-labs/agent-desktop` ★ 29k | Apache-2.0 | `iFurySt/open-computer-use` |
| `screen-recorder` | Screen recording with automatic smooth zoom, exporting MP4 | big, standard | **depend** | `NickeManarin/ScreenToGif` ★ 28k | MS-PL | `MathewSachin/Captura` |
| `programmatic-video` | Assemble clips and title card into one video from a script | big, standard | **depend** | `remotion-dev/remotion` ★ 80k | MIT-0 | `heygen-com/hyperframes` |

## Pieces

### `audio-tags` · Read and write MP3, M4A and FLAC tags including MusicBrainz ID and artwork

_small, focused · python_

Why it matters: Without it the engine cannot read existing tags or write corrected ones across the three formats.

**Decision: REFERENCE** · `quodlibet/mutagen` (★ 2.0k, GPL-2.0-or-later) · confidence 0.72 · decided by rules+llm:claude-cli

quodlibet/mutagen is the best fit (0.90). It reads and writes MP3, M4A and FLAC tags with artwork, and it is healthy (pushed 43d ago, 1,254 dependents). It is GPL-2.0-or-later, and the project is MIT and public with GPL dependencies disallowed, so only reference is allowed. beetbox/mediafile is MIT and would allow copy or adapt. But its README says it wraps Mutagen, so adapting it would still need the GPL library at runtime. It is also below the popularity floor (121 stars), so I agree with the rules and recommend studying mutagen's approach and writing our own code.

**License consequence:** GPL-2.0-or-later (strong_copyleft; project license MIT, public). GPL and the project will be published: copying or adapting makes it GPL, and even linking is risky. Reference only unless the project can be GPL. If we reference: Write our own code; do not paste or closely paraphrase the source.

**Obligations:** Clean-room: study quodlibet/mutagen for the approach only; write our own code and do not paste or closely paraphrase it.

**Risks:**
- Copyleft license (strong copyleft): copying or adapting would make a published project carry the same license.
- License findings disagree (GPL-2.0, GPL-2.0-or-later): check per-file headers.
- Writing our own ID3, MP4 atom and FLAC Vorbis comment and picture handling is nontrivial and easy to get subtly wrong (frame versions, unsynchronisation, padding, atom resizing).
- Copying mutagen code, or adapting mediafile on top of it, would make the project GPL-encumbered.
- mediafile is MIT but depends on mutagen at runtime, so it is not a clean way around the GPL.
- If the project later accepts GPL dependencies or relaxes its policy, depending on mutagen directly would be much cheaper.
- MusicBrainz ID frames are format-specific (ID3 TXXX or UFID, MP4 freeform atoms, Vorbis comment) and need careful testing.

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

**Decision: DEPEND** · `alastair/python-musicbrainzngs` (★ 296, BSD-2-Clause) · confidence 0.80 · decided by rules+llm:claude-cli

python-musicbrainzngs is a dedicated MusicBrainz /ws/2 client (fit 0.75). Its README shows the required set_useragent call, and it is published on PyPI as musicbrainzngs. The README's license reading is BSD-2-Clause with 0.99 confidence, which is permissive and compatible with an MIT project. That reading outweighs the GitHub NOASSERTION flag. At about 85 KB the source is too big to copy, so depending on the package is cheapest. Beets has a rate-limited MusicBrainz client, but it sits inside a 1.7 MB application, so it is a poor fit. Picard is GPL and allows reference only.

Install: `uv add musicbrainzngs`

**License consequence:** BSD-2-Clause (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we depend: Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Obligations:** Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Risks:**
- Below the star floor for its size class: niche, verify quality by reading it.
- No recent pushes: may be unmaintained; check open issues before relying on it.
- License findings disagree (BSD-2-Clause, NOASSERTION): check per-file headers.
- Last push was 927 days ago, so the library is stale and may lag behind MusicBrainz API changes.
- GitHub reports the license as NOASSERTION. The BSD-2-Clause reading comes from the license file and README, so check COPYING by hand.
- Rate limiting is not clearly built in. The README only covers setting the user agent, so the engine may need to add its own throttling of about 1 request per second.
- Only 296 stars and no registry-linked adoption signal.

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

librosa has built-in tempo and beat estimation (librosa/beat.py: beat_track, plp), which covers the BPM piece. It is healthy (last push 0d ago, release 2d ago, 155 contributors), widely adopted (10,127 stars, 427 dependents) and ISC-licensed, so it can be a dependency in an MIT project. beat_this fits well but is below the popularity floor, has only 4 dependents, and its allowed modes exclude depend. It is the fallback if librosa's accuracy is too low.

Install: `uv add librosa`

**License consequence:** ISC (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we depend: Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Obligations:** Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Risks:**
- librosa's classical beat_track can make octave errors (half or double tempo), so accuracy within a couple of BPM should be checked on real tracks
- OpenSSF scorecard is low (3.9/10)
- beat_this needs PyTorch and model weights if it becomes the fallback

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

**Decision: REFERENCE** · `worldveil/dejavu` (★ 6.8k, MIT) · confidence 0.82 · decided by rules+llm:claude-cli

This is the central, novel piece (big_unusual), so we should own the core and learn from others. Dejavu is the closest fit (fit 0.74, MIT, 6.8k stars). It does spectrogram peak-pair hashing with offset-aligned matching against a library, which is the fingerprint approach the piece describes. It is stale (last push 967d ago), has a weak OpenSSF score (2.9/10) and no releases, and it targets exact-signal recognition of whole songs rather than pitched or stretched samples with timestamps, so depending on it or copying it would not do the whole job. Sony's sampleid (fit 0.59, 35 stars, below the floor) is useful as a second reference for learned, contrastive sample identification that handles mixes. Librosa could be a dependency for feature extraction, but it does no matching.

**License consequence:** MIT (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we reference: Write our own code; do not paste or closely paraphrase the source.

**Obligations:** Clean-room: study worldveil/dejavu for the approach only; write our own code and do not paste or closely paraphrase it.

**Risks:**
- No recent pushes: may be unmaintained; check open issues before relying on it.
- Dejavu is stale (967d since last push) and has no releases, so its code and dependencies may be outdated.
- Dejavu's exact-match hashing may fail on pitch-shifted, time-stretched or heavily mixed samples, so we need our own extensions.
- Sampleid is research code with few stars and 2 contributors, and its learned approach may need training data and models we lack.
- Scaling fingerprint matching across a whole library needs our own indexing and storage design.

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

RapidFuzz is a small, focused, MIT-licensed package that does the fuzzy scoring. It was pushed today, had a release 15 days ago, has 4,246 stars and 5,374 dependents, and shows no vulnerabilities or flags. It doesn't normalize accents, feat./ft. or remaster suffixes (fit 0.69). That is a short preprocessing step: unicodedata NFKD, a regex to strip suffixes, then pass it as the `processor` argument. Copying or adapting a 1 MB C++-backed codebase would be worse. thefuzz is stale (last push 652 days ago) and wraps rapidfuzz, so it adds nothing.

Install: `uv add RapidFuzz`

**License consequence:** MIT (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we depend: Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Obligations:** Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Risks:**
- Accent, feat./ft. and remaster normalization must be written by us as a processor function
- OpenSSF scorecard is only 5.6/10
- Requires Python 3.11 or later; this is fine if the project targets it
- Fuzzy thresholds need tuning to avoid false matches between similar track titles

**Why the pick scored 0.515:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.69 | 0.35 | lexical 0.57 (matched fuzzy, match, string, distanc); search rank #1 -&gt; 1.00; LLM 2/3: Fast fuzzy scoring base; lacks accent, feat., and remaster normalization. |
| health | 0.84 | 0.2 | last push 0d ago; 58 contributors; issues closed in ~1201d (median of 14); latest release 15d ago |
| popularity | 0.96 | 0.15 | 4,246 stars, above the 500 floor for this size |
| adoption | 0.87 | 0.1 | 5,374 dependents of pypi:rapidfuzz@3.14.7; OpenSSF scorecard 5.6/10; published as pypi:rapidfuzz |
| license | 1.00 | 0.1 | MIT (permissive): Permissive: depend, copy or adapt, keeping the copyright and license notice. |
| authenticity | 0.80 | 0.1 | stargazer dates unavailable; 0.050 forks per star looks normal (weak check) |

**Runner-up:** `seatgeek/thefuzz` (★ 3.7k, MIT), score 0.382

**Also considered:**
- `MaartenGr/PolyFuzz`: ★ 805, MIT, score 0.189. Fuzzy string matching, grouping, and evaluation.
- `mammothb/symspellpy`: ★ 877, MIT, score 0.154. Python port of SymSpell: 1 million times faster spelling correction & fuzzy search throug…
- `dedupeio/dedupe`: ★ 4.5k, MIT, score 0.139. :id: A python library for accurate and scalable fuzzy matching, record deduplication and…
- `life4/textdistance`: ★ 3.5k, MIT, score 0.137, `stale`. 📐 Compute distance between sequences. 30+ algorithms, pure python implementation, common…
- `moj-analytical-services/splink`: ★ 2.6k, MIT, score 0.134. Fast, accurate and scalable probabilistic data linkage with support for multiple SQL back…
- `Bergvca/string_grouper`: ★ 372, MIT, score 0.132, `below-floor`. Super Fast String Matching in Python
- `lanl/pyxDamerauLevenshtein`: ★ 259, BSD-3-Clause, score 0.122, `below-floor`. pyxDamerauLevenshtein implements the Damerau-Levenshtein (DL) edit distance algorithm for…
- `anhaidgroup/py_stringmatching`: ★ 144, BSD-3-Clause, score 0.115, `below-floor`. A comprehensive and scalable set of string tokenizers and similarity measures in Python
- `iesl/stance`: ★ 35, Apache-2.0, score 0.112, `below-floor`, `dead`. Learned string similarity for entity names using optimal transport.
- `rapidfuzz/JaroWinkler`: ★ 79, MIT, score 0.108, `below-floor`, `stale`. Python library for fast approximate string matching using Jaro and Jaro-Winkler similarity
- `vcbin/SparseDamerauLevenshteinAutomaton`: ★ 13, MIT, score 0.098, `below-floor`, `dead`. Python implementaion of optimal string alignment algorithm of SparseDamerauLevenshteinAut…
- `infoscout/weighted-levenshtein`: ★ 114, MIT, score 0.095, `below-floor`. Weighted Levenshtein library
- `anhaidgroup/py_stringsimjoin`: ★ 37, BSD-3-Clause, score 0.094, `below-floor`, `stale`. Scalable String Similarity Joins in Python
- `Neurotech-HQ/pysimilar`: ★ 22, MIT, score 0.089, `below-floor`, `dead`. A python library for computing the similarity between two string(text) based on cosine si…
- `julesjacobs/levenshtein`: ★ 110, MIT, score 0.083, `below-floor`, `dead`. A simple proof of concept levenshtein automaton in Python
- `czarina/Fuzzy-String-Matching`: ★ 9, no license, score 0.072, `no-license`, `below-floor`, `dead`. performs fuzzy string matching on company names
- `Yggdroot/LeaderF`: ★ 2.2k, Apache-2.0, score 0.025. An efficient fuzzy finder that helps to locate files, buffers, mrus, gtags, etc. on the f…
- `seatgeek/fuzzywuzzy`: ★ 9.2k, GPL-2.0, score 0.180, ineligible, `gpl`, `dead`. Fuzzy String Matching in Python
- `google/diff-match-patch`: ★ 8.1k, Apache-2.0, score 0.068, ineligible, `stale`. Diff Match Patch is a high-performance library in multiple languages that manipulates pla…

### `library-manager-reference` · Mature music library manager that tags from MusicBrainz, for reference design

_big, standard · python_

Why it matters: Without it the matching confidence and import design is invented from scratch.

**Decision: REFERENCE** · `beetbox/beets` (★ 16k, MIT) · confidence 0.72 · decided by rules+llm:claude-cli

The piece asks to study how a mature library manager handles imports, match confidence and plugins, not to ship its code, so reference fits better than the rules' depend. beets is the best match: fit 0.92, a similarity-scored import flow in its README, and a plugin and metadata-source design (beets/plugins.py, beets/metadata_plugins.py, beetsplug/musicbrainz.py). It is also healthy (pushed 2d ago, 821 contributors, release 9d ago) and MIT, so reading it carries no license risk. Picard is GPL-2.0, so it can only be used as a reference, and it is a weaker fit at 0.56.

**License consequence:** MIT (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we reference: Write our own code; do not paste or closely paraphrase the source.

**Obligations:** Clean-room: study beetbox/beets for the approach only; write our own code and do not paste or closely paraphrase it.

**Risks:**
- Known vulnerabilities (OSV): pypi:beets PYSEC-2026-2397 / CVE-2026-42052: beets has a Cross-site Scripting vulnerabilit, pypi:beets GHSA-3gxm-wfjx-m847 / CVE-2026-42052: beets has a Cross-site Scripting vulnerab
- The rules' answer was depend. If the project later wants beets' matching at runtime, that would mean taking a large dependency on a full application.
- beets has open XSS advisories (CVE-2026-42052), which matter only if it is later installed or its web plugin is used.
- Reference means writing our own matching and import code, which costs more effort than installing a package.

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

**Decision: DEPEND** · `antvis/G6` (★ 12k, MIT) · confidence 0.72 · decided by rules+llm:claude-cli

antvis/G6 has the best fit (0.87). It is a TypeScript graph engine with built-in drag, zoom and typed edge elements, and it targets large graphs. It is MIT-licensed, so it can be a dependency in a public MIT project. Health is strong: it was pushed 2 days ago and has 231 contributors. At about 1.1 MB of source across many packages, copying parts out would drag in tied-together code, so depending on the whole package is cheapest. Cytoscape.js is a close runner-up with more dependents (6,219 vs 151) and faster issue turnaround.

Install: `npm i g6`

**License consequence:** MIT (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we depend: Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Obligations:** Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Risks:**
- G6's latest release is 243 days old, and its OpenSSF scorecard is 4.5/10.
- G6 has far fewer dependents (151) than Cytoscape.js (6,219), so the community is smaller.
- G6's default renderer may struggle with several thousand nodes unless WebGL or a performance mode is used. Benchmark early.
- If G6 performs poorly at scale, Cytoscape.js or sigma.js (WebGL) are fallbacks.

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

PaletteKit matches the job best (fit 0.86). It extracts palettes, dominant colors and swatches from images, which fits artist nodes and the detail panel. It is also actively maintained (last push and release 9 days ago) and MIT-licensed, with no dependencies. The rules block `depend` because it has only 32 stars (below the 500 floor), so copying it with the MIT notice kept is the cheapest trustworthy route. DominantColor is more popular, but it is dead (last push 1324 days ago) and only finds dominant colors, not accents.

**License consequence:** MIT (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we copy: Keep the original copyright line and license text with the copied files.

**Obligations:** Keep the original copyright line and license text with the copied files.

**Risks:**
- Below the star floor for its size class: niche, verify quality by reading it.
- Only 32 stars and 2 contributors, so the project is young and could be abandoned or have its API change.
- The full source is 188 KB across 52 files, so copying only the extraction, model and color-space parts keeps the footprint small.
- It requires iOS 17+ or macOS 14+ and Xcode 16+, which may not match the app's deployment target.
- The MIT copyright and license notice must be kept with the copied code.
- Copied code will not receive upstream fixes.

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

LyricsX fits best (fit 0.76, LLM 3/3). It tracks the current Apple Music song, and it has 5,266 stars and moderate health (last push 147d ago, 7 contributors). It is MPL-2.0, so only depend or reference is allowed. It publishes no package, and its ~145 KB of source is too large to copy. Reference is therefore the sensible choice: learn how it reads the player state and write a small own implementation. Nook is MIT but has 10 stars, one contributor and 271 KB of source, so it is a weaker runner-up.

**License consequence:** MPL-2.0 (weak_copyleft; project license MIT, public). Weak copyleft (LGPL/MPL): fine as a dependency; copying its code in pulls those files under its terms, so copy/adapt is off by default. If we reference: Write our own code; do not paste or closely paraphrase the source.

**Obligations:** Clean-room: study ddddxxx/LyricsX for the approach only; write our own code and do not paste or closely paraphrase it.

**Risks:**
- LyricsX is MPL-2.0, so don't copy its files. Write our own code from the approach.
- Its last release was 1692 days ago and its OpenSSF scorecard is low (2.5/10).
- It uses a MusicPlayers abstraction library, so the approach may be more general than we need. Apple Music alone can be read through ScriptingBridge or AppleScript.
- Reading Apple Music needs macOS automation permission.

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

**Decision: DEPEND** · `sindresorhus/KeyboardShortcuts` (★ 2.7k, MIT) · confidence 0.93 · decided by rules+llm:claude-cli

KeyboardShortcuts does the whole job: its README describes user-customizable global shortcuts with a built-in recorder (SwiftUI Recorder and RecorderCocoa), and the LLM fit score was 3/3 (fit 0.93). It is MIT, so it is allowed under the project's policy. It is maintained (last push and release 95 days ago, 36 contributors) and has 2,749 stars. HotKey registers global hotkeys but has no recorder UI, and it is stale (717 days since its last push). Using it would mean building the recorder ourselves.

Install: `.package(url: "https://github.com/sindresorhus/KeyboardShortcuts", from: "<latest release tag>")`

**License consequence:** MIT (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we depend: Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Obligations:** Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Risks:**
- OpenSSF scorecard is low at 3.5/10
- Issues take a median of about 494 days to close, so upstream fixes may be slow
- Requires macOS 10.15+
- The package is larger than a bare hotkey wrapper (124 KB of source)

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

**Decision: DEPEND** · `sparkle-project/Sparkle` (★ 10k, BSD-2-Clause) · confidence 0.92 · decided by rules+llm:claude-cli

Sparkle is the standard macOS update framework for signed, non-App-Store apps, and the LLM fit check scored it 3/3 (fit 0.90). It is very healthy: pushed today, 236 contributors, a release 2 days ago, and 10,065 stars. It is a big, tightly coupled codebase (about 1.5 MB of mostly Objective-C, with separate installer and autoupdate helper tools), so depending on it whole through SwiftPM is far cheaper than copying parts out. The rules' answer of depend holds. The runner-up, electron-builder, targets Electron and is the wrong stack.

Install: `.package(url: "https://github.com/sparkle-project/Sparkle", from: "<latest release tag>")`

**License consequence:** BSD-2-Clause (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we depend: Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Obligations:** Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Risks:**
- License findings disagree (BSD-2-Clause, NOASSERTION, Zlib): check per-file headers.
- License detected as NOASSERTION by tools, though the file match says BSD-2-Clause at 0.6 confidence. Sparkle also bundles third-party components, so check the LICENSE file by hand before shipping.
- OpenSSF scorecard is low (3.8/10).
- Sparkle is Objective-C with helper XPC services, so sandboxed apps need extra setup, and the appcast feed must be signed and hosted.
- No registry package is built from the repo, so it is consumed through SwiftPM or a binary release.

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

**Decision: DEPEND** · `tt-a1i/archify` (★ 111k, Apache-2.0 OR MIT) · confidence 0.78 · decided by rules+llm:claude-cli

tt-a1i/archify has the best fit (0.87). Its README describes codebase architecture diagrams and story walkthroughs with 1080p video, and the rules' LLM check scored it 3/3. Health is strong: it was pushed today, has 114 contributors, closes issues in about 4 days, and had a release 10 days ago. It is permissive (Apache-2.0 OR MIT), so it is compatible with our MIT public project, and it is published on npm as @tt-a1i/archify-dsh, so installing it is the cheapest route. gitdiagram is a weaker fit (0.67) and ships as a hosted web app with no registry package, so it is a better reference than a dependency.

Install: `npm i archify-repository`

**License consequence:** Apache-2.0 OR MIT (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we depend: Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing. Apache-2.0: carry the upstream NOTICE file if it has one; state changes.

**Obligations:** Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing. Apache-2.0: carry the upstream NOTICE file if it has one; state changes.

**Risks:**
- License findings disagree (Apache-2.0, Apache-2.0 OR MIT, MIT): check per-file headers.
- Reading the repo was incomplete (1 error(s)); evidence is partial.
- The npm package shows 0 dependents, so little real-world use as a library
- It is built mainly as an AI-agent tool that produces interactive HTML, so the animated captioned output may need wrapping or configuration to fit our pipeline
- The repo is large (309 source files, 8.8 MB) and changes fast, so API or version churn is possible
- The star count and fork ratio could not be verified with stargazer dates (weak authenticity check)

**Why the pick scored 0.703:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.87 | 0.35 | lexical 0.59 (matched visualizat, architectur, diagram, codebas); search rank #4 -&gt; 0.72; LLM 3/3: Generates codebase architecture diagrams plus story videos and walkthroughs, matching the piece closely. |
| health | 1.00 | 0.2 | last push 0d ago; 114 contributors; issues closed in ~4d (median of 8); latest release 10d ago |
| popularity | 1.00 | 0.15 | 111,034 stars, above the 5,000 floor for this size |
| adoption | 0.29 | 0.1 | 0 dependents of npm:@tt-a1i/archify-dsh@1.2.0; published as npm:@tt-a1i/archify-dsh |
| license | 1.00 | 0.1 | Apache-2.0 (permissive): Permissive: depend, copy or adapt, keeping the copyright and license notice. |
| authenticity | 0.80 | 0.1 | stargazer dates unavailable; 0.069 forks per star looks normal (weak check) |

**Runner-up:** `ahmedkhaleel2004/gitdiagram` (★ 20k, MIT), score 0.398

**Also considered:**
- `algorithm-visualizer/algorithm-visualizer`: ★ 50k, MIT, score 0.220, `stale`. :fireworks:Interactive Online Platform that Visualizes Algorithms from Code
- `motion-canvas/motion-canvas`: ★ 21k, MIT, score 0.194. Visualize Your Ideas With Code
- `mingrammer/diagrams`: ★ 43k, MIT, score 0.154. :art: Diagram as Code for prototyping cloud system architectures
- `NaiboWang/EasySpider`: ★ 45k, AGPL-3.0, score 0.030, `gpl`, `agpl`. A visual no-code/code-free web crawler/spider易采集：一个可视化浏览器自动化测试/数据采集/网页爬虫软件，可以无代码图形化的设计和执行…
- `d3plus/d3plus`: ★ 1.6k, MIT, score 0.020, `below-floor`. A javascript library that extends D3.js to enable fast and beautiful visualizations.
- `square/cubism`: ★ 4.9k, NOASSERTION, score 0.019, `license-unclear`, `below-floor`, `stale`. Cubism.js: A JavaScript library for time series visualization.
- `TimoBolkart/voca`: ★ 1.3k, no license, score 0.012, `no-license`, `below-floor`, `stale`. This codebase demonstrates how to synthesize realistic 3D character animations given an a…
- `terkelg/awesome-creative-coding`: ★ 16k, no license, score 0.207, ineligible, `no-license`. Creative Coding: Generative Art, Data visualization, Interaction Design, Resources.
- `microsoft/chart-parts`: ★ 605, MIT, score 0.128, ineligible, `below-floor`. A flexible, React-friendly, Grammar of Graphics for data visualization
- `scotthmurray/d3-book`: ★ 2.4k, NOASSERTION, score 0.103, ineligible, `license-unclear`, `below-floor`. Code examples for “Interactive Data Visualization for the Web”

### `app-automation` · Let a coding agent click through the Mac app

_small, focused_

Why it matters: Without it the demo recording is manual and not repeatable.

**Decision: DEPEND** · `vercel-labs/agent-desktop` (★ 29k, Apache-2.0) · confidence 0.88 · decided by rules+llm:claude-cli

vercel-labs/agent-desktop is a CLI that reads the macOS accessibility tree and lets an agent click and type on element refs. That is what this piece needs to drive the Mac app repeatably. It scores fit 0.88 and health 0.93: pushed today, 10 contributors, and a release 6 days ago. It has 29k stars and an Apache-2.0 license, which is compatible with the MIT project. It installs with `npm install -g agent-desktop`, so depending on it is cheaper than copying or adapting a 15 MB Rust codebase. The runner-up, open-computer-use, fits about as well but is packaged as an MCP service, and the third candidate is only a skill that delegates to agent-desktop.

Install: `npm i agent-desktop`

**License consequence:** Apache-2.0 (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we depend: Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing. Apache-2.0: carry the upstream NOTICE file if it has one; state changes.

**Obligations:** Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing. Apache-2.0: carry the upstream NOTICE file if it has one; state changes.

**Risks:**
- Needs the macOS Accessibility permission to be granted before it can drive the app
- Snapshots and screenshots can capture private desktop content, so keep them out of public demo logs
- Large and fast-moving codebase, so pin the version for repeatable recordings
- Accessibility-tree control may not reach custom-drawn UI elements in the target app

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

**Decision: DEPEND** · `NickeManarin/ScreenToGif` (★ 28k, MS-PL) · confidence 0.55 · decided by rules+llm:claude-cli

ScreenToGif is the healthiest and most active candidate: last push 3 days ago, 121 contributors, 28k stars and a permissive MS-PL license. It records a screen area and exports video, which covers the capture and export parts of the piece. It doesn't do automatic smooth zoom, so that part will need our own code. Captura fits slightly better, since it records mouse clicks and exports MP4, but its README says it is no longer maintained and its last release was about 6.7 years ago. Kap is stale, with its last push 764 days ago. The size rule says to depend on the leader whole for a big standard piece.

Install: `no published package found; install or vendor from https://github.com/NickeManarin/ScreenToGif`

**License consequence:** MS-PL (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we depend: Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Obligations:** Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Risks:**
- No candidate provides automatic smooth zoom, so a zoom layer must be built separately.
- ScreenToGif is a WPF desktop app, not a library. It has no registry package, so using it as a dependency means integrating or shelling out to an app.
- It needs the .NET 9 Desktop Runtime and runs only on Windows.
- Its OpenSSF scorecard is low, at 3.3/10.
- Fit is only 0.60, so the dependency may not cover the whole job.

**Why the pick scored 0.385:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.60 | 0.35 | lexical 0.45 (matched screen, record); search rank #5 -&gt; 0.52; LLM 2/3: Records screen area and exports video; no automatic zoom mentioned. |
| health | 0.97 | 0.2 | last push 3d ago; 121 contributors; issues closed in ~12d (median of 15); latest release 140d ago |
| popularity | 0.87 | 0.15 | 28,090 stars, above the 5,000 floor for this size |
| adoption | 0.32 | 0.1 | OpenSSF scorecard 3.3/10; no registry package built from this repo |
| license | 1.00 | 0.1 | MS-PL (permissive): Permissive: depend, copy or adapt, keeping the copyright and license notice. |
| authenticity | 0.80 | 0.1 | stargazer dates unavailable; 0.085 forks per star looks normal (weak check) |

**Runner-up:** `MathewSachin/Captura` (★ 11k, MIT), score 0.373

**Also considered:**
- `wulkano/Kap`: ★ 19k, MIT, score 0.347, `stale`. An open-source screen recorder built with web technology
- `CapSoftware/Cap`: ★ 27k, NOASSERTION, score 0.341, `license-unclear`. Open source Loom alternative. Beautiful, shareable screen recordings.
- `alyssaxuu/screenity`: ★ 19k, GPL-3.0, score 0.339, `gpl`. The free and privacy-friendly screen recorder with no limits 🎥
- `getopenscreen/openscreen`: ★ 9.6k, MIT, score 0.333. Record your screen, ship a demo. Free and open-source, GPU-accelerated, no watermarks, no…
- `obsproject/obs-studio`: ★ 81k, GPL-2.0, score 0.310, `gpl`. OBS Studio - Free and open source software for live streaming and screen recording
- `ShareX/ShareX`: ★ 42k, GPL-3.0, score 0.286, `gpl`. ShareX is a free and open-source application that enables users to capture or record any…
- `Genymobile/scrcpy`: ★ 158k, Apache-2.0, score 0.177. Display and control your Android device
- `microsoft/skill-recorder`: ★ 6.0k, MIT, score 0.160. Desktop app that records your on-screen work session and uses the GitHub Copilot SDK to r…
- `screenpipe/screenpipe`: ★ 23k, NOASSERTION, score 0.140, `license-unclear`. YC (S26) \| Screenpipe finds the work worth automating \| Continuously record computer work…
- `muaz-khan/RecordRTC`: ★ 6.9k, MIT, score 0.128, `stale`. RecordRTC is WebRTC JavaScript library for audio/video as well as screen activity recordi…
- `Isvisoft/flutter_screen_recording`: ★ 172, MIT, score 0.124, `below-floor`. A new Flutter plugin for record the screen.
- `v8hid/infinite-zoom-automatic1111-webui`: ★ 671, MIT, score 0.038, `below-floor`. infinite zoom effect extension for AUTOMATIC1111's webui - stable diffusion
- `curran/screencasts`: ★ 2.6k, MIT, score 0.033, `below-floor`, `dead`. Code that goes along with my screencasts.
- `Anish-Malla/Zoom-Automation-Python`: ★ 66, MIT, score 0.030, `below-floor`, `stale`. This project sign into your zoom meetings / classes on time automatically for you.
- `nutti/Screencast-Keys`: ★ 1.4k, GPL-3.0, score 0.026, `gpl`, `below-floor`. Blender Add-on: Screencast Keys
- `prashanth-up/Zoom-Automation`: ★ 82, GPL-3.0, score 0.019, `gpl`, `below-floor`, `dead`. An Automation script to automatically join a scheduled zoom meeting at a specific time wi…
- `Mizan-Ali/Zoom_Automation`: ★ 93, no license, score 0.018, `no-license`, `below-floor`, `dead`. A python script that automatically joins a zoom meeting based on your timetable.
- `phw/peek`: ★ 11k, GPL-3.0, score 0.143, ineligible, `gpl`. Simple animated GIF screen recorder with an easy to use interface
- `JanVanRyswyck/awesome-talks`: ★ 6.2k, no license, score 0.110, ineligible, `no-license`. Awesome online talks and screencasts
- `lorenbrichter/SimFinger`: ★ 1.2k, no license, score 0.059, ineligible, `no-license`, `below-floor`, `dead`. Screencasting for iPhone

### `programmatic-video` · Assemble clips and title card into one video from a script

_big, standard · needs `architecture-animation`, `screen-recorder`_

Why it matters: The video could not be regenerated when the app changes.

**Decision: DEPEND** · `remotion-dev/remotion` (★ 80k, MIT-0) · confidence 0.75 · decided by rules+llm:claude-cli

Remotion has the best fit (0.85, LLM 3/3): it builds one video from code, joining clips and title cards, so the video can be re-rendered when the app changes. It is very healthy (last push 0d ago, 544 contributors, issues closed in about 0d, 79,705 stars). The license is flagged unclear (NOASSERTION), but the license read found MIT-0, which is permissive. Depending on it whole fits a big standard piece. Hyperframes (Apache-2.0, fit 0.8) is a close alternative if the Remotion license turns out to be a problem.

Install: `npm i remotion-monorepo`

**License consequence:** MIT-0 (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we depend: Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Obligations:** Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Risks:**
- License findings disagree (MIT-0, NOASSERTION): check per-file headers.
- Reading the repo was incomplete (1 error(s)); evidence is partial.
- Remotion license flagged NOASSERTION; the read says MIT-0 but the LICENSE.md may carry company-use terms, so verify by hand before relying on it
- Adoption signal is weak (0 dependents, and the package name found is a republished port)
- Rendering needs a headless Chromium and ffmpeg-style tooling, which adds setup weight in CI
- React-based, so it adds a React toolchain to the project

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

## Risks

- **`audio-tags`** (reference)
  - pick `quodlibet/mutagen` is GPL-2.0-or-later: reference only, do not copy
  - Copyleft license (strong copyleft): copying or adapting would make a published project carry the same license
  - License findings disagree (GPL-2.0, GPL-2.0-or-later): check per-file headers
  - Writing our own ID3, MP4 atom and FLAC Vorbis comment and picture handling is nontrivial and easy to get subtly wrong (frame versions, unsynchronisation, padding, atom resizing)
  - Copying mutagen code, or adapting mediafile on top of it, would make the project GPL-encumbered
  - mediafile is MIT but depends on mutagen at runtime, so it is not a clean way around the GPL
  - If the project later accepts GPL dependencies or relaxes its policy, depending on mutagen directly would be much cheaper
  - MusicBrainz ID frames are format-specific (ID3 TXXX or UFID, MP4 freeform atoms, Vorbis comment) and need careful testing
- **`musicbrainz-client`** (depend)
  - pick `alastair/python-musicbrainzngs` flagged `stale`
  - Below the star floor for its size class: niche, verify quality by reading it
  - No recent pushes: may be unmaintained; check open issues before relying on it
  - License findings disagree (BSD-2-Clause, NOASSERTION): check per-file headers
  - Last push was 927 days ago, so the library is stale and may lag behind MusicBrainz API changes
  - GitHub reports the license as NOASSERTION. The BSD-2-Clause reading comes from the license file and README, so check COPYING by hand
  - Rate limiting is not clearly built in. The README only covers setting the user agent, so the engine may need to add its own throttling of about 1 request per second
  - Only 296 stars and no registry-linked adoption signal
- **`tempo-detection`** (depend)
  - librosa's classical beat_track can make octave errors (half or double tempo), so accuracy within a couple of BPM should be checked on real tracks
  - OpenSSF scorecard is low (3.9/10)
  - beat_this needs PyTorch and model weights if it becomes the fallback
- **`sample-detection`** (reference)
  - pick `worldveil/dejavu` flagged `stale`
  - No recent pushes: may be unmaintained; check open issues before relying on it
  - Dejavu is stale (967d since last push) and has no releases, so its code and dependencies may be outdated
  - Dejavu's exact-match hashing may fail on pitch-shifted, time-stretched or heavily mixed samples, so we need our own extensions
  - Sampleid is research code with few stars and 2 contributors, and its learned approach may need training data and models we lack
  - Scaling fingerprint matching across a whole library needs our own indexing and storage design
- **`fuzzy-matching`** (depend)
  - runner-up `seatgeek/thefuzz` flagged `stale`
  - Accent, feat./ft. and remaster normalization must be written by us as a processor function
  - OpenSSF scorecard is only 5.6/10
  - Requires Python 3.11 or later; this is fine if the project targets it
  - Fuzzy thresholds need tuning to avoid false matches between similar track titles
- **`library-manager-reference`** (reference)
  - runner-up `metabrainz/picard` is GPL-2.0-or-later: reference only, do not copy
  - Known vulnerabilities (OSV): pypi:beets PYSEC-2026-2397 / CVE-2026-42052: beets has a Cross-site Scripting vulnerabilit, pypi:beets GHSA-3gxm-wfjx-m847 / CVE-2026-42052: beets has a Cross-site Scripting vulnerab
  - The rules' answer was depend. If the project later wants beets' matching at runtime, that would mean taking a large dependency on a full application
  - beets has open XSS advisories (CVE-2026-42052), which matter only if it is later installed or its web plugin is used
  - Reference means writing our own matching and import code, which costs more effort than installing a package
- **`graph-view`** (depend)
  - G6's latest release is 243 days old, and its OpenSSF scorecard is 4.5/10
  - G6 has far fewer dependents (151) than Cytoscape.js (6,219), so the community is smaller
  - G6's default renderer may struggle with several thousand nodes unless WebGL or a performance mode is used. Benchmark early
  - If G6 performs poorly at scale, Cytoscape.js or sigma.js (WebGL) are fallbacks
- **`artwork-colors`** (copy)
  - runner-up `indragiek/DominantColor` flagged `dead`
  - Below the star floor for its size class: niche, verify quality by reading it
  - Only 32 stars and 2 contributors, so the project is young and could be abandoned or have its API change
  - The full source is 188 KB across 52 files, so copying only the extraction, model and color-space parts keeps the footprint small
  - It requires iOS 17+ or macOS 14+ and Xcode 16+, which may not match the app's deployment target
  - The MIT copyright and license notice must be kept with the copied code
  - Copied code will not receive upstream fixes
- **`now-playing`** (reference)
  - LyricsX is MPL-2.0, so don't copy its files. Write our own code from the approach
  - Its last release was 1692 days ago and its OpenSSF scorecard is low (2.5/10)
  - It uses a MusicPlayers abstraction library, so the approach may be more general than we need. Apple Music alone can be read through ScriptingBridge or AppleScript
  - Reading Apple Music needs macOS automation permission
- **`global-shortcuts`** (depend)
  - runner-up `soffes/HotKey` flagged `stale`
  - OpenSSF scorecard is low at 3.5/10
  - Issues take a median of about 494 days to close, so upstream fixes may be slow
  - Requires macOS 10.15+
  - The package is larger than a bare hotkey wrapper (124 KB of source)
- **`app-updater`** (depend)
  - License findings disagree (BSD-2-Clause, NOASSERTION, Zlib): check per-file headers
  - License detected as NOASSERTION by tools, though the file match says BSD-2-Clause at 0.6 confidence. Sparkle also bundles third-party components, so check the LICENSE file by hand before shipping
  - OpenSSF scorecard is low (3.8/10)
  - Sparkle is Objective-C with helper XPC services, so sandboxed apps need extra setup, and the appcast feed must be signed and hosted
  - No registry package is built from the repo, so it is consumed through SwiftPM or a binary release
- **`architecture-animation`** (depend)
  - License findings disagree (Apache-2.0, Apache-2.0 OR MIT, MIT): check per-file headers
  - Reading the repo was incomplete (1 error(s)); evidence is partial
  - The npm package shows 0 dependents, so little real-world use as a library
  - It is built mainly as an AI-agent tool that produces interactive HTML, so the animated captioned output may need wrapping or configuration to fit our pipeline
  - The repo is large (309 source files, 8.8 MB) and changes fast, so API or version churn is possible
  - The star count and fork ratio could not be verified with stargazer dates (weak authenticity check)
- **`app-automation`** (depend)
  - Needs the macOS Accessibility permission to be granted before it can drive the app
  - Snapshots and screenshots can capture private desktop content, so keep them out of public demo logs
  - Large and fast-moving codebase, so pin the version for repeatable recordings
  - Accessibility-tree control may not reach custom-drawn UI elements in the target app
- **`screen-recorder`** (depend)
  - No candidate provides automatic smooth zoom, so a zoom layer must be built separately
  - ScreenToGif is a WPF desktop app, not a library. It has no registry package, so using it as a dependency means integrating or shelling out to an app
  - It needs the .NET 9 Desktop Runtime and runs only on Windows
  - Its OpenSSF scorecard is low, at 3.3/10
  - Fit is only 0.60, so the dependency may not cover the whole job
- **`programmatic-video`** (depend)
  - License findings disagree (MIT-0, NOASSERTION): check per-file headers
  - Reading the repo was incomplete (1 error(s)); evidence is partial
  - Remotion license flagged NOASSERTION; the read says MIT-0 but the LICENSE.md may carry company-use terms, so verify by hand before relying on it
  - Adoption signal is weak (0 dependents, and the package name found is a republished port)
  - Rendering needs a headless Chromium and ffmpeg-style tooling, which adds setup weight in CI
  - React-based, so it adds a React toolchain to the project

## Cost

| Stage | Searches | Core calls | Other calls | Cached | LLM calls | LLM tokens (in/out) | Seconds |
|---|---|---|---|---|---|---|---|
| pieces | 0 | 0 | 0 | 0 | 1 | 6,403 / 3,380 | 23.5 |
| search | 0 | 0 | 0 | 215 | 0 | 0 / 0 | 0.6 |
| score | 2 | 0 | 0 | 42 | 4 | 17,862 / 7,962 | 21.4 |
| read | 0 | 0 | 0 | 240 | 0 | 0 / 0 | 6.6 |
| decide | 0 | 0 | 0 | 0 | 4 | 32,568 / 2,586 | 7.2 |
| report | 0 | 0 | 0 | 0 | 0 | 0 / 0 | 0.0 |
| **total** | **2** | **0** | **0** | **497** | **9** | **56,833 / 13,928** | **59.3** |

GitHub responses: 0.1 MB raw, trimmed to 202 KB before anything reached a model.

Repo reading pulled about 74,287 tokens of README/LICENSE/manifest/code into context.

## How to read this

- **depend**: install the package; **copy**: vendor the code unchanged and keep its notices; **adapt**: copy then change it, marking the changes; **reference**: study the approach, write our own (clean-room); **build**: nothing fit, write it.
- Scores are weighted sums of parts, each 0–1: fit, health, popularity, adoption, license, authenticity. Gates either remove a candidate (hard) or restrict its modes (soft). Weights live in `config/puzzle.yaml`.
- Licenses come from tools (GitHub's license field, LICENSE text fingerprints, SPDX headers), never from a model's guess. The license consequence assumes the project policy above. Not legal advice.
- Next: `ASSEMBLY.md` is the step-by-step plan for the implementing agent; `THIRD_PARTY_NOTICES.md` and `puzzle-ledger.json` record provenance; `board.html` shows this run as a puzzle board.
