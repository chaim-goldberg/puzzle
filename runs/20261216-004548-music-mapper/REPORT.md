# Puzzle report: music mapper

Run `20261216-004548-music-mapper` · 2026-12-16 · plan `examples/plans/music-mapper.md` · search strategy set `puzzle` · policy: MIT, public

**17 pieces: 11 depend · 1 adapt · 5 reference**

Puzzle only checks the Install line. Other text comes from repo owners or an AI model, so don't install a package just because it's named there.

| # | Piece | Size | Decision | Pick | License | Runner-up |
|---|---|---|---|---|---|---|
| `audio-tags` | Read and write MP3, M4A and FLAC tags including artwork and MusicBrainz ID | small, focused | **reference** | `quodlibet/mutagen` ★ 2.0k | GPL-2.0-or-later | `metabrainz/picard` |
| `musicbrainz-client` | MusicBrainz API client with rate limiting and user agent | small, focused | **depend** | `alastair/python-musicbrainzngs` ★ 296 | NOASSERTION | `beetbox/beets` |
| `tempo-detection` | Estimate BPM of each track from audio | big, standard | **depend** | `librosa/librosa` ★ 10k | ISC | `libraz/bpm-detector` |
| `sample-detection` | Detect whether one track contains a piece of another, with timestamps _(central)_ | big, unusual | **reference** | `worldveil/dejavu` ★ 6.8k | MIT | `librosa/librosa` |
| `fuzzy-matching` | Fast fuzzy matching of artist and track names | small, focused | **depend** | `rapidfuzz/RapidFuzz` ★ 4.2k | MIT | `seatgeek/thefuzz` |
| `library-manager` | Mature music library manager that tags from MusicBrainz, as a reference design | big, standard | **reference** | `beetbox/beets` ★ 16k | MIT | `metabrainz/picard` |
| `retry-backoff` | Retry failed network calls with backoff | commodity | **depend** | `jd/tenacity` ★ 8.8k | Apache-2.0 | `Llucs/backon` |
| `progress-bar` | Progress output while scanning files | commodity | **depend** | `tqdm/tqdm` ★ 31k | MPL-2.0 AND MIT | `rsalmei/alive-progress` |
| `graph-view` | Interactive draggable, zoomable graph of thousands of nodes | big, standard | **depend** | `antvis/G6` ★ 12k | MIT | `cytoscape/cytoscape.js` |
| `artwork-colors` | Extract dominant accent colors from album artwork | small, focused | **depend** | `DenDmitriev/DominantColors` ★ 144 | MIT | `indragiek/DominantColor` |
| `now-playing` | Detect currently playing song in Apple Music | small, focused | **reference** | `kmikiy/SpotMenu` ★ 3.1k | MIT | `ddddxxx/LyricsX` |
| `global-shortcuts` | User-configurable global keyboard shortcut with recorder in preferences | small, focused | **depend** | `sindresorhus/KeyboardShortcuts` ★ 2.7k | MIT | `soffes/HotKey` |
| `app-updater` | Check for and install updates for a signed non-App-Store Mac app | big, standard | **depend** | `sparkle-project/Sparkle` ★ 10k | NOASSERTION | `chengffei/uptick` |
| `architecture-animation` | Animated architecture walk-through generated from code with captions | big, unusual | **reference** | `tt-a1i/archify` ★ 111k | Apache-2.0 | `ahmedkhaleel2004/gitdiagram` |
| `mac-ui-automation` | Let a coding agent click through a Mac app | small, focused | **depend** | `vercel-labs/agent-desktop` ★ 29k | Apache-2.0 | `alchaincyf/huashu-mac-use` |
| `screen-recorder` | Screen recording with smooth auto-zoom and MP4 export | big, standard | **adapt** | `getopenscreen/openscreen` ★ 9.6k | MIT | `wulkano/Kap` |
| `programmatic-video` | Assemble clips and title card into one video from a script | big, standard | **depend** | `heygen-com/hyperframes` ★ 107k | Apache-2.0 | `remotion-dev/remotion` |

## Pieces

### `audio-tags` · Read and write MP3, M4A and FLAC tags including artwork and MusicBrainz ID

_small, focused · python_

Why it matters: Without it the engine can't read existing tags or write corrected ones across three formats.

**Decision: REFERENCE** · `quodlibet/mutagen` (★ 2.0k, GPL-2.0-or-later) · confidence 0.72 · decided by rules+llm:claude-cli

mutagen is the best fit (fit 0.89): it reads and writes ID3/MP3, MP4/M4A and FLAC tags including embedded artwork, and it is healthy (pushed 43d ago, 54 contributors, 1,254 dependents). It is GPL-2.0-or-later and the project is MIT and public with GPL dependencies disallowed, so the rules allow only reference. Picard is also GPL and is a full tagging application, so it is a weaker runner-up. The job is small, so we write our own thin read/write layer for the three formats, using mutagen's frame and atom handling as the guide, and store the MusicBrainz ID in the standard fields (ID3 TXXX/UFID, MP4 freeform atom, Vorbis comment).

**License consequence:** GPL-2.0-or-later (strong_copyleft; project license MIT, public). GPL and the project will be published: copying or adapting makes it GPL, and even linking is risky. Reference only unless the project can be GPL. If we reference: Write our own code; do not paste or closely paraphrase the source.

**Obligations:** Clean-room: study quodlibet/mutagen for the approach only; write our own code and do not paste or closely paraphrase it.

**Risks:**
- Copyleft license (strong copyleft): copying or adapting would make a published project carry the same license.
- License findings disagree (GPL-2.0, GPL-2.0-or-later): check per-file headers.
- Reimplementing ID3, MP4 atom and FLAC picture block handling is more error-prone than using a library, and corrupted files are a real risk.
- Reading mutagen's GPL source closely while writing our own code could produce a derivative work, so keep the implementation independent.
- A permissive alternative may exist that this candidate list did not surface, so check before committing to build.

**Why the pick scored 0.665:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.89 | 0.35 | lexical 0.48 (matched audio, tag, music, mutagen, flac); search rank #1 -&gt; 1.00; LLM 3/3: Strong base: reads and writes MP3, MP4/M4A, FLAC tags including embedded pictures. |
| health | 0.88 | 0.2 | last push 43d ago; 54 contributors; issues closed in ~175d (median of 11); latest release 174d ago |
| popularity | 0.80 | 0.15 | 2,001 stars, above the 500 floor for this size |
| adoption | 0.93 | 0.1 | 1,254 dependents of the PyPI package deps.dev links to it; OpenSSF scorecard 7.6/10 |
| license | 0.25 | 0.1 | GPL-2.0 (strong_copyleft): GPL and the project will be published: copying or adapting makes it GPL, and even linking is risky. Reference only unless the project can be GPL. |
| authenticity | 1.00 | 0.1 | last 19 stars over 28.87 days (0.62/day, peak window 0.8x), 26 forks in the same feed; 0/8 sampled stargazers are new empty accounts |

Caveats on the pick: flag `gpl`.

**Runner-up:** `metabrainz/picard` (★ 5.4k, GPL-2.0-or-later), score 0.565

**Also considered:**
- `xhongc/music-tag-web`: ★ 6.3k, GPL-3.0, score 0.263, `gpl`. 音乐标签编辑器，可编辑本地音乐文件的元数据, 音乐刮削。（Editable local music file metadata.）
- `puddletag/puddletag`: ★ 667, NOASSERTION, score 0.254, `license-unclear`. Powerful, simple, audio tag editor for GNU/Linux
- `beetbox/mediafile`: ★ 121, MIT, score 0.227, `below-floor`. elegant audio file tagging
- `supermihi/pytaglib`: ★ 205, GPL-3.0, score 0.203, `gpl`, `below-floor`. Python audio tagging library
- `tinytag/tinytag`: ★ 843, MIT, score 0.164. Python library for reading audio file metadata
- `robbeofficial/spotifyripper`: ★ 662, no license, score 0.082, `no-license`, `dead`. small ripper script for spotify (rips playlists to mp3 and includes ID3 tags and album co…
- `qiuqiangkong/audioset_tagging_cnn`: ★ 1.8k, MIT, score 0.031, `stale`
- `librosa/librosa`: ★ 10k, ISC, score 0.023. Python library for audio and music analysis
- `prakharsr/audiobook-creator`: ★ 554, NOASSERTION, score 0.016, `license-unclear`. Audiobook Creator converts books (EPUB, PDF, TXT, etc.) into fully voiced audiobooks with…
- `YuanGongND/whisper-at`: ★ 430, BSD-2-Clause, score 0.012, `below-floor`, `stale`. Code and Pretrained Models for Interspeech 2023 Paper "Whisper-AT: Noise-Robust Automatic…
- `sainathadapa/kaggle-freesound-audio-tagging`: ★ 113, MIT, score 0.091, ineligible, `below-floor`. 8th place solution (on Kaggle) to the Freesound General-Purpose Audio Tagging Challenge (…

### `musicbrainz-client` · MusicBrainz API client with rate limiting and user agent

_small, focused · python_

Why it matters: Without it the engine must hand-write rate limiting and lookups for recordings, artists and relationships.

**Decision: DEPEND** · `alastair/python-musicbrainzngs` (★ 296, NOASSERTION) · confidence 0.85 · decided by rules+llm:claude-cli

python-musicbrainzngs is the dedicated MusicBrainz /ws/2 client. Its README shows set_useragent, which covers the required user agent, and it has built-in rate limiting. It also supports lookups with includes for recordings, releases, artist credits and relations. Its source is about 85 KB, too large to copy (part removed by Puzzle). \[Corrected 2026-12-29: the license file is not plain BSD-2-Clause, so the license is unconfirmed; check it by hand.\] The stale push (928 days) is acceptable for a finished library. Picard is GPL, so it is reference only. Beets is MIT but is a whole library manager, not a client.

Install: `uv add musicbrainzngs` (unconfirmed: the PyPI page names no source repo, only this repo's own manifest claims the name; open the page and check it before installing)

**License consequence:** NOASSERTION (unknown; project license MIT, public). License not identified by tools (NOASSERTION): check by hand before copying; depend or reference meanwhile. If we depend: Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing. Confirm the license by hand (or with scancode) before distributing.

**Obligations:** Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing. Confirm the license by hand (or with scancode) before distributing.

**Risks:**
- Below the star floor for its size class: niche, verify quality by reading it.
- No recent pushes: may be unmaintained; check open issues before relying on it.
- License not identified by tools (NOASSERTION): confirm it by hand before distributing.
- License findings disagree (BSD-2-Clause, NOASSERTION): check per-file headers.
- Package `musicbrainzngs` is unconfirmed: the PyPI page names no source repo, only this repo's own manifest claims the name; open the page and check it before installing (look-alike packages).
- Last push 928 days ago; the library is in maintenance mode and may lag behind MusicBrainz API changes
- GitHub license field reads NOASSERTION; the BSD-2-Clause finding comes from the license file and should be confirmed
- Rate limiting is basic (about 1 request per second), so heavy relationship traversal may need extra caching
- Only 296 stars and no registry package linked to the repo (part removed by Puzzle).

**Why the pick scored 0.351:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.75 | 0.35 | lexical 0.31 (matched musicbrainz, client, music, brainz); search rank #4 -&gt; 0.28; LLM 3/3: Python bindings for the MusicBrainz NGS webservice, the exact client needed. |
| health | 0.65 | 0.2 | last push 928d ago; 26 contributors; issues closed in ~94d (median of 8); no GitHub releases; n/a (neutral): release; small piece: a finished library may rarely change, penalty softened |
| popularity | 0.39 | 0.15 | 296 stars, below the 500 floor for this size |
| adoption | 0.30 | 0.1 | no registry package built from this repo |
| license | 0.50 | 0.1 | NOASSERTION (unknown): License not identified by tools (NOASSERTION): check by hand before copying; depend or reference meanwhile. |
| authenticity | 0.80 | 0.1 | stargazers not checked (under 300 stars); presumed fine |

Caveats on the pick: gate `star_floor` failed (296 stars vs 500 floor for small_focused); flag `license-unclear`; flag `below-floor`; flag `stale`.

**Runner-up:** `beetbox/beets` (★ 16k, MIT), score 0.261

**Also considered:**
- `metabrainz/picard`: ★ 5.4k, GPL-2.0-or-later, score 0.281, `gpl`. Picard is a cross-platform music tagger powered by the MusicBrainz database
- `Julian/txmusicbrainz`: ★ 0, MIT, score 0.194, `below-floor`, `dead`. Twisted client for the MusicBrainz JSON API
- `TheWicklowWolf/Lidify`: ★ 616, MIT, score 0.116. Music discovery tool that provides recommendations based on selected Lidarr artists, usin…
- `metabrainz/mbdata`: ★ 115, MIT, score 0.096, `below-floor`. MusicBrainz SQLAlchemy Models
- `pydantic/httpx2`: ★ 1.7k, BSD-3-Clause, score 0.077. A next generation HTTP client for Python. 🦋
- `metabrainz/picard-plugins`: ★ 180, no license, score 0.073, `no-license`, `below-floor`. Picard plugins: use 1.0 branch for Picard &lt; 2.0 (python 2/Qt4) and 2.0 branch for Picard…
- `DevMatei/make-a-wrapped`: ★ 254, AGPL-3.0, score 0.071, `gpl`, `agpl`, `below-floor`. A Spotify Wrapped clone using ListenBrainz, Last.fm and Navidrome instead as a source!
- `lalinsky/musicbrainz-bot`: ★ 45, no license, score 0.059, `no-license`, `below-floor`, `dead`
- `httpie/cli`: ★ 39k, BSD-3-Clause, score 0.024, `stale`. 🥧 HTTPie CLI — modern, user-friendly command-line HTTP client for the API era. JSON suppo…
- `modelcontextprotocol/python-sdk`: ★ 25k, MIT, score 0.013. The official Python SDK for Model Context Protocol servers and clients
- `mornyeapp/Mornye-Python`: ★ 154, MIT, score 0.011, `below-floor`. Python module to fetch Spotify track metadata and retrieve matching lossless audio throug…

### `tempo-detection` · Estimate BPM of each track from audio

_big, standard · python_

Why it matters: Tags for tempo are often missing or wrong, so same-tempo edges would be unreliable.

**Decision: DEPEND** · `librosa/librosa` (★ 10k, ISC) · confidence 0.80 · decided by rules+llm:claude-cli

librosa is a maintained, permissive (ISC) package with 10k stars, 155 contributors, 427 dependents and a release 2 days ago. It does the whole job: its beat/tempo estimation gives BPM from audio in a few lines, which is enough for a couple-BPM accuracy goal. libraz/bpm-detector fits well (0.95), but it has 51 stars, one contributor, and a below-floor flag. Its own README says new development has moved to libsonare, and its detector is built on librosa-style features. Adapting ~460 KB of code from it would add maintenance for little gain over depending on librosa directly.

Install: `uv add librosa`

**License consequence:** ISC (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we depend: Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Obligations:** Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Risks:**
- librosa's default tempo estimate can be off by a factor of 2 (octave errors), so accuracy within a couple of BPM needs validating on sample tracks
- librosa pulls in heavy dependencies (numba, scipy, soundfile) and needs audio decoding backends for some formats
- If the default estimator isn't accurate enough, we may need to borrow the harmonic-clustering idea from bpm-detector (reference) as a post-processing step

**Why the pick scored 0.508:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.71 | 0.35 | lexical 0.46 (matched music, analysis, audio); search rank #5 -&gt; 0.77; LLM 2.33/3: Standard audio library with tempo and beat tracking functions to estimate BPM. |
| health | 0.89 | 0.2 | last push 0d ago; 155 contributors; issues closed in ~148d (median of 5); latest release 2d ago |
| popularity | 0.65 | 0.15 | 10,127 stars, above the 5,000 floor for this size |
| adoption | 0.76 | 0.1 | 427 dependents of the PyPI package deps.dev links to it; OpenSSF scorecard 3.9/10 |
| license | 1.00 | 0.1 | ISC (permissive): Permissive: depend, copy or adapt, keeping the copyright and license notice. |
| authenticity | 1.00 | 0.1 | last 145 stars over 3.05 days (47.29/day, peak window 3.3x), 33 forks in the same feed; 0/8 sampled stargazers are new empty accounts |

**Runner-up:** `libraz/bpm-detector` (★ 51, MIT), score 0.527; 51 stars vs 5,000 floor for big_standard; under 0.25x the floor, so not as a dependency

**Also considered:**
- `Dixter999/rekordbox-spotify-downloader`: ★ 40, MIT, score 0.275, `below-floor`. 🎵 Transform Spotify playlists into a DJ-ready Rekordbox library. Automatic KEY detection…
- `scaperot/the-BPM-detector-python`: ★ 257, no license, score 0.209, `no-license`, `below-floor`, `dead`. BPM detection for audio files (currently just .wav). Takes in the whole file, and prints…
- `Music-and-Culture-Technology-Lab/omnizart`: ★ 2.0k, MIT, score 0.185, `below-floor`. Omniscient Mozart, being able to transcribe everything in the music, including vocal, dru…
- `shunfu/python-beat-detector`: ★ 127, no license, score 0.165, `no-license`, `below-floor`, `dead`. Real-time detection of beats for audio, calculates BPM and flashes LED strip in time with…
- `ultralytics/ultralytics`: ★ 64k, AGPL-3.0, score 0.054, `gpl`, `agpl`. Ultralytics YOLO27, YOLO26, YOLO11, YOLOv8 — object detection, instance segmentation, sem…
- `trailofbits/skills`: ★ 8.9k, CC-BY-SA-4.0, score 0.030. Trail of Bits skills for security research, vulnerability detection, and audit workflows
- `google-deepmind/Temporal-3D-Pose-Kinetics`: ★ 223, Apache-2.0, score 0.028, `below-floor`, `stale`. Exploiting temporal context for 3D human pose estimation in the wild: 3D poses for the Ki…
- `ebeauce/Seismic_BPMF`: ★ 75, GPL-3.0, score 0.027, `gpl`, `below-floor`. Complete framework for earthquake detection and location: Backprojection and matched-filt…
- `olivesgatech/Estimation-of-acoustic-impedance-from-seismic-data-using-temporal-convolutional-network`: ★ 52, MIT, score 0.023, `below-floor`, `dead`. The repository has the PyTorch codes to reproduce the results for our recently accepted p…

### `sample-detection` · Detect whether one track contains a piece of another, with timestamps

_big, unusual · python · central piece_

Why it matters: This is the novel core: most sample relationships are not in MusicBrainz.

**Decision: REFERENCE** · `worldveil/dejavu` (★ 6.8k, MIT) · confidence 0.80 · decided by rules+llm:claude-cli

Dejavu is the closest fit (fit 0.68, LLM 2.67/3): its README and repo map show a spectrogram-peak and hash-offset fingerprinting algorithm, with an MIT license that allows copy, adapt or reference. It is built for whole-track recognition against a MySQL or Postgres database, not pairwise segment matching with timestamps. It is also stale (last push 967 days ago), with an OpenSSF score of 2.9/10 and no releases. Sample detection is the central, novel piece, so the rules' answer of reference fits: study dejavu's peak-picking and hashing, then write our own pairwise matcher. librosa could supply spectrograms as a dependency, but it has no matching logic.

**License consequence:** MIT (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we reference: Write our own code; do not paste or closely paraphrase the source.

**Obligations:** Clean-room: study worldveil/dejavu for the approach only; write our own code and do not paste or closely paraphrase it.

**Risks:**
- No recent pushes: may be unmaintained; check open issues before relying on it.
- dejavu is stale and has no releases, so its code may not run cleanly on current numpy/scipy
- Exact-signal fingerprinting may not catch pitch-shifted, time-stretched or heavily processed samples
- Pairwise matching across a whole library needs a different indexing design from dejavu's database-backed recognition
- Dejavu's third_party vendored files may carry other licenses if code is copied

**Why the pick scored 0.342:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.68 | 0.35 | lexical 0.32 (matched audio, fingerprint, recognit); search rank #11 -&gt; 0.23; LLM 2.67/3: Audio fingerprinting with offset matching; built for whole-track recognition, not pairwise. |
| health | 0.52 | 0.2 | last push 967d ago; 23 contributors; issues closed in ~26d (median of 22); no GitHub releases; n/a (neutral): release |
| popularity | 0.57 | 0.15 | 6,795 stars, above the 5,000 floor for this size |
| adoption | 0.29 | 0.1 | OpenSSF scorecard 2.9/10; packages naming this repo as source do not match its name (likely republished copies) |
| license | 1.00 | 0.1 | MIT (permissive): Permissive: depend, copy or adapt, keeping the copyright and license notice. |
| authenticity | 0.80 | 0.1 | stargazer dates unavailable; 0.215 forks per star looks normal (weak check) (only 11 stars in the recent events feed) |

Caveats on the pick: flag `stale`.

**Runner-up:** `librosa/librosa` (★ 10k, ISC), score 0.269

**Also considered:**
- `beetbox/beets`: ★ 16k, MIT, score 0.185. music library manager and MusicBrainz tagger
- `sergree/matchering`: ★ 2.8k, GPL-3.0, score 0.102, `gpl`, `below-floor`. 🎚️ Open Source Audio Matching and Mastering
- `alesgenova/pitch-detection`: ★ 260, MIT, score 0.075, `below-floor`, `dead`. A collection of algorithms to determine the pitch of a sound sample.
- `modelscope/FunASR`: ★ 21k, MIT, score 0.038. Open-source speech recognition toolkit for training, inference, streaming ASR, VAD, punct…
- `fingerprintjs/fingerprintjs`: ★ 29k, MIT, score 0.029. The most advanced free and open-source browser fingerprinting library
- `rf-peixoto/phishing_pot`: ★ 509, NOASSERTION, score 0.028, `license-unclear`, `below-floor`. A collection of phishing samples for researchers and detection developers.
- `trailofbits/skills`: ★ 8.9k, CC-BY-SA-4.0, score 0.028. Trail of Bits skills for security research, vulnerability detection, and audit workflows
- `sbousseaden/PCAP-ATTACK`: ★ 379, no license, score 0.025, `no-license`, `below-floor`, `dead`. PCAP Samples for Different Post Exploitation Techniques
- `akshika47/OpenCV-Android-Object-Detection`: ★ 89, MIT, score 0.021, `below-floor`, `dead`. This is sample code for object detection using OpenCV on android
- `AastaNV/TRT_object_detection`: ★ 140, no license, score 0.013, `no-license`, `below-floor`, `dead`. Python sample for referencing object detection model with TensorRT
- `Azure-Samples/AnomalyDetector`: ★ 112, MIT, score 0.182, ineligible, `below-floor`. Samples for the Anomaly Detection API documentation:
- `jspruance/musician-app`: ★ 96, no license, score 0.033, ineligible, `no-license`, `below-floor`, `stale`. NodeJS / React sample app for AWS CI/CD pipeline tutorial

### `fuzzy-matching` · Fast fuzzy matching of artist and track names

_small, focused · python_

Why it matters: Without it tag names won't line up with MusicBrainz names, causing wrong matches.

**Decision: DEPEND** · `rapidfuzz/RapidFuzz` (★ 4.2k, MIT) · confidence 0.88 · decided by rules+llm:claude-cli

RapidFuzz is MIT, pushed today, has a release 15 days ago, 5,374 dependents and 4,246 stars. It supplies the fast fuzzy ratios and edit distances this piece needs, and it takes a `processor` argument for normalization. It doesn't handle accents, feat./ft. or remaster suffixes itself, so a small normalization step (unicodedata NFKD plus a regex) is still ours to write and feeds the processor. thefuzz is stale and only wraps RapidFuzz, and PolyFuzz is heavier than this needs.

Install: `uv add RapidFuzz`

**License consequence:** MIT (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we depend: Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Obligations:** Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Risks:**
- Accent folding and feat./remaster suffix stripping are not provided and must be written by us
- RapidFuzz requires Python 3.11+ and a compiled wheel; may be an issue on unusual platforms
- Fuzzy thresholds need tuning against MusicBrainz data to avoid false matches

**Why the pick scored 0.520:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.70 | 0.35 | lexical 0.59 (matched fuzzy, match, string, distanc); search rank #1 -&gt; 1.00; LLM 2/3: Fast fuzzy string metrics; strong base, but accent and suffix handling must be added. |
| health | 0.84 | 0.2 | last push 0d ago; 58 contributors; issues closed in ~1201d (median of 14); latest release 15d ago |
| popularity | 0.96 | 0.15 | 4,246 stars, above the 500 floor for this size |
| adoption | 0.87 | 0.1 | 5,374 dependents of the PyPI package deps.dev links to it; OpenSSF scorecard 5.6/10 |
| license | 1.00 | 0.1 | MIT (permissive): Permissive: depend, copy or adapt, keeping the copyright and license notice. |
| authenticity | 0.80 | 0.1 | stargazer dates unavailable; 0.050 forks per star looks normal (weak check) (only 6 stars in the recent events feed) |

**Runner-up:** `seatgeek/thefuzz` (★ 3.7k, MIT), score 0.262

**Also considered:**
- `MaartenGr/PolyFuzz`: ★ 805, MIT, score 0.193. Fuzzy string matching, grouping, and evaluation.
- `dedupeio/dedupe`: ★ 4.5k, MIT, score 0.163. :id: A python library for accurate and scalable fuzzy matching, record deduplication and…
- `Christopher-Thornton/hmni`: ★ 270, MIT, score 0.154, `below-floor`, `stale`. 📛 Fuzzy Name Matching with Machine Learning
- `moj-analytical-services/splink`: ★ 2.6k, MIT, score 0.127. Fast, accurate and scalable probabilistic data linkage with support for multiple SQL back…
- `axiak/fuzzyset`: ★ 233, no license, score 0.115, `no-license`, `below-floor`, `stale`. A simple fuzzy matching set for python strings
- `gandersen101/spaczz`: ★ 259, MIT, score 0.106, `below-floor`, `stale`. Fuzzy matching and more functionality for spaCy.
- `anhaidgroup/py_stringsimjoin`: ★ 37, BSD-3-Clause, score 0.089, `below-floor`, `stale`. Scalable String Similarity Joins in Python
- `databricks-industry-solutions/fuzzy-item-matching`: ★ 12, NOASSERTION, score 0.050, `license-unclear`, `below-floor`, `dead`. Use machine learning and the Databricks Lakehouse Platform for product matching that can…
- `seatgeek/fuzzywuzzy`: ★ 9.2k, GPL-2.0, score 0.259, ineligible, `gpl`, `dead`. Fuzzy String Matching in Python
- `google/unisim`: ★ 149, MIT, score 0.079, ineligible, `below-floor`, `stale`. UniSim is a package for efficient similarity computation, fuzzy matching, and clustering…

### `library-manager` · Mature music library manager that tags from MusicBrainz, as a reference design

_big, standard · python_

Why it matters: Lets the design of import, match confidence and plugins learn from a proven project.

**Decision: REFERENCE** · `beetbox/beets` (★ 16k, MIT) · confidence 0.72 · decided by rules+llm:claude-cli

The piece is explicitly "a reference design" for import flow, match confidence and plugins, so the job is to learn from a project (part removed by Puzzle). beetbox/beets fits best (fit 0.90). It is MIT-licensed, healthy (pushed 2d ago, 821 contributors, release 10d ago) and has clean authenticity. Its repo map shows the relevant design: the import pipeline, the plugin base class, metadata-source plugins and similarity-scored candidates. Reference mode is allowed and avoids taking on a dependency the plan doesn't need. Picard is GPL, so it only allows reference and fits less well.

**License consequence:** MIT (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we reference: Write our own code; do not paste or closely paraphrase the source.

**Obligations:** Clean-room: study beetbox/beets for the approach only; write our own code and do not paste or closely paraphrase it.

**Risks:**
- Known vulnerabilities (OSV): pypi:beets PYSEC-2026-2397 / CVE-2026-42052: beets has a Cross-site Scripting vulnerabilit, pypi:beets GHSA-3gxm-wfjx-m847 / CVE-2026-42052: beets has a Cross-site Scripting vulnerab
- The rules' answer was depend, and I overrode it because the piece is stated as a reference. If the plan actually needs a working tagger, depend on pypi:beets instead.
- Two open XSS advisories (part removed by Puzzle).
- Beets is a large codebase (164 source files), so the relevant design must be extracted selectively.
- Issue-closing time is slow (about 177 days median).

**Why the pick scored 0.736:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.90 | 0.35 | lexical 0.53 (matched music, manag, tag, musicbrainz, brainz); search rank #1 -&gt; 1.00; LLM 3/3: Mature Python library manager and MusicBrainz tagger with plugin system. |
| health | 0.88 | 0.2 | last push 2d ago; 821 contributors; issues closed in ~177d (median of 11); latest release 10d ago |
| popularity | 0.75 | 0.15 | 16,087 stars, above the 5,000 floor for this size |
| adoption | 0.69 | 0.1 | 83 dependents of the PyPI package deps.dev links to it; OpenSSF scorecard 5.8/10 |
| license | 1.00 | 0.1 | MIT (permissive): Permissive: depend, copy or adapt, keeping the copyright and license notice. |
| authenticity | 1.00 | 0.1 | last 41 stars over 7.96 days (5.03/day, peak window 1.8x), 11 forks in the same feed; 0/8 sampled stargazers are new empty accounts |

**Runner-up:** `metabrainz/picard` (★ 5.4k, GPL-2.0-or-later), score 0.316

**Also considered:**
- `quodlibet/quodlibet`: ★ 1.8k, GPL-2.0-or-later, score 0.215, `gpl`, `below-floor`. Music player and music library manager for Linux, Windows, and macOS
- `music-assistant/server`: ★ 3.5k, Apache-2.0, score 0.101, `below-floor`. Music Assistant is a free, opensource Media library manager that connects to your streami…
- `alexk218/tagify`: ★ 174, GPL-3.0, score 0.094, `gpl`, `below-floor`. Music tagging and playlist organizer for Spotify: custom tags, ratings, smart playlists a…
- `chrisle/rbxport`: ★ 470, NOASSERTION, score 0.059, `license-unclear`, `below-floor`. A focused music library manager inspired by rekordbox, with USB export and PRO DJ LINK. B…
- `isamert/empv.el`: ★ 166, GPL-3.0, score 0.024, `gpl`, `below-floor`. An Emacs media player, media library manager, radio player, YouTube frontend, Subsonic cl…
- `librosa/librosa`: ★ 10k, ISC, score 0.012. Python library for audio and music analysis
- `tmux-python/tmuxp`: ★ 4.6k, MIT, score 0.011, `below-floor`. 🖥️ Session manager for tmux, built on libtmux.
- `openbroadcaster/observer`: ★ 188, AGPL-3.0, score 0.009, `gpl`, `agpl`, `below-floor`. :radio: OBServer Automation, Scheduler, Media Library and Player Manager
- `kitao/pyxel`: ★ 19k, NOASSERTION, score 0.002, `license-unclear`. A retro game engine for Python

### `retry-backoff` · Retry failed network calls with backoff

_commodity · python_

Why it matters: Network calls to MusicBrainz will fail intermittently.

**Decision: DEPEND** · `jd/tenacity` (★ 8.8k, Apache-2.0) · confidence 0.90 · decided by rules+llm:claude-cli

tenacity is a mature, general-purpose retry decorator with exponential backoff and wait strategies (fit 0.72). It is actively maintained (pushed 14d ago, 118 contributors, release 70d ago) and widely adopted (8,849 stars, 21,514 dependents). Its Apache-2.0 license is permissive and compatible with the MIT project, with no flags or vulnerabilities. backon fits slightly better but is below the popularity floor, has 0 dependents and allows no depend mode, so depending on tenacity is the cheapest trustworthy option.

Install: `uv add tenacity`

**License consequence:** Apache-2.0 (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we depend: Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing. Apache-2.0: carry the upstream NOTICE file if it has one; state changes.

**Obligations:** Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing. Apache-2.0: carry the upstream NOTICE file if it has one; state changes.

**Risks:**
- Adds a runtime dependency for what could be a short hand-written decorator
- tenacity API is broad; keep usage limited to a simple retry/wait_exponential/stop_after_attempt config
- Retries must be limited to transient errors and respect MusicBrainz rate limits

**Why the pick scored 0.563:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.72 | 0.35 | lexical 0.26 (matched retry); search rank #11 -&gt; 0.10; LLM 3/3: Mature general-purpose retry decorator with exponential backoff and wait strategies. |
| health | 0.90 | 0.2 | last push 14d ago; 118 contributors; latest release 70d ago; n/a (neutral): issues |
| popularity | 1.00 | 0.15 | 8,849 stars, above the 500 floor for this size |
| adoption | 0.90 | 0.1 | 21,514 dependents of the PyPI package deps.dev links to it; OpenSSF scorecard 6.7/10 |
| license | 1.00 | 0.1 | Apache-2.0 (permissive): Permissive: depend, copy or adapt, keeping the copyright and license notice. |
| authenticity | 0.80 | 0.1 | stargazer dates unavailable; 0.049 forks per star looks normal (weak check) (only 14 stars in the recent events feed) |

**Runner-up:** `Llucs/backon` (★ 38, MIT), score 0.429; 38 stars vs 500 floor for commodity; under 0.25x the floor, so not as a dependency

**Also considered:**
- `h2non/riprova`: ★ 119, MIT, score 0.348, `below-floor`, `stale`. Versatile async-friendly retry package with multiple backoff strategies
- `insightindustry/backoff-utils`: ★ 11, MIT, score 0.315, `below-floor`, `dead`. Python functions and decorators for various backoff/retry strategies
- `inyutin/aiohttp_retry`: ★ 274, MIT, score 0.262, `below-floor`. Simple retry client for aiohttp.
- `AhsanSheraz/pyresilience`: ★ 109, MIT, score 0.249, `below-floor`. Python resilience library: retry with exponential backoff, circuit breaker, timeout, rate…
- `wpjunior/tornado-retry-client`: ★ 8, MIT, score 0.187, `below-floor`, `dead`. Simple retry tornado http client
- `linuxdynasty/awsretry`: ★ 46, no license, score 0.163, `no-license`, `below-floor`, `dead`. Decorate your AWS Boto3 Calls with AWSRetry.backoff(). This will allows your calls to get…
- `gleb-chipiga/backoff-stubs`: ★ 3, MIT, score 0.108, `below-floor`, `dead`. Type annotations for Python library providing function decorators for configurable backof…
- `coady/waiter`: ★ 31, NOASSERTION, score 0.082, `license-unclear`, `below-floor`. Delayed iteration for polling and retries.
- `litl/backoff`: ★ 2.7k, MIT, score 0.460, ineligible, `stale`. Python library providing function decorators for configurable backoff and retry

### `progress-bar` · Progress output while scanning files

_commodity · python_

Why it matters: Scanning large libraries needs feedback.

**Decision: DEPEND** · `tqdm/tqdm` (★ 31k, MPL-2.0 AND MIT) · confidence 0.88 · decided by rules+llm:claude-cli

tqdm is the standard Python progress meter: fit is 0.90 (wrap the file iterable in tqdm(...)), it has 31k stars, 146 contributors, and was pushed and released today. \[Corrected 2026-12-29: the license is MPL-2.0 AND MIT, not MIT alone; depending on it is allowed, copying its code is not.\] The listed CVEs are old or concern the CLI argument injection (fixed in later releases), and we would use the library API, not the CLI. alive-progress (MIT, no vulns) is a fine fallback, but it is less adopted and was last pushed 205 days ago.

Install: `uv add tqdm`

**License consequence:** MPL-2.0 AND MIT (weak_copyleft; project license MIT, public). Weak copyleft (LGPL/MPL): fine as a dependency; copying its code in pulls those files under its terms, so copy/adapt is off by default. If we depend: Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Obligations:** Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Risks:**
- License verdict is uncertain (confidence 0.53; single source: manifest): confirm it by hand before copying or adapting.
- License findings disagree (MPL-2.0 AND MIT, NOASSERTION): check per-file headers.
- Known vulnerabilities (OSV): pypi:tqdm PYSEC-2026-1976 / CVE-2024-34062: tqdm CLI arguments injection attack, pypi:tqdm GHSA-g7vv-2v7x-gj9p / CVE-2024-34062: tqdm CLI arguments injection attack, pypi:tqdm GHSA-r7q7-xcjw-qx8q / CVE-2016-10075: TDQM Arbitrary Code Execution, pypi:tqdm PYSEC-2017-74 / CVE-2016-10075: The tqdm._version module in tqdm versions 4.4.1
- License detected as NOASSERTION by tools; the license-file match says MIT with only 0.55 confidence, so verify the LICENCE file by hand
- Past CVEs (CVE-2024-34062 CLI injection, CVE-2016-10075); pin to a current release and avoid the tqdm CLI
- Adds a runtime dependency for a small feature

**Why the pick scored 0.713:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.90 | 0.35 | lexical 0.51 (matched progress, cli); search rank #1 -&gt; 1.00; LLM 3/3: Fast extensible CLI progress meter that wraps iterables, directly fitting file scanning. |
| health | 0.90 | 0.2 | last push 0d ago; 146 contributors; latest release 0d ago; n/a (neutral): issues |
| popularity | 1.00 | 0.15 | 31,407 stars, above the 500 floor for this size |
| adoption | 0.66 | 0.1 | 30 dependents of the PyPI package deps.dev links to it; OpenSSF scorecard 7.1/10 |
| license | 0.50 | 0.1 | NOASSERTION (unknown): License not identified by tools (NOASSERTION): check by hand before copying; depend or reference meanwhile. |
| authenticity | 1.00 | 0.1 | last 31 stars over 17 days (1.76/day, peak window 2x), 71 forks in the same feed; 0/8 sampled stargazers are new empty accounts |

Caveats on the pick: flag `license-unclear`.

**Runner-up:** `rsalmei/alive-progress` (★ 6.3k, MIT), score 0.626

**Also considered:**
- `verigak/progress`: ★ 1.4k, ISC, score 0.444. Easy to use progress bars for Python
- `Textualize/rich`: ★ 58k, MIT, score 0.393. Rich is a Python library for rich text and beautiful formatting in the terminal.
- `wolph/python-progressbar`: ★ 879, BSD-3-Clause, score 0.390. Progressbar 2 - A progress bar for Python 3 (3.10+) with ETA, speed and custom widgets (p…
- `NiltonVolpato/python-progressbar`: ★ 422, NOASSERTION, score 0.283, `license-unclear`, `below-floor`. Text progress bar library for Python
- `swansonk14/p_tqdm`: ★ 491, MIT, score 0.158, `below-floor`, `stale`. Parallel processing with progress bars
- `aws/aws-cli`: ★ 17k, NOASSERTION, score 0.121, `license-unclear`. Universal Command Line Interface for Amazon Web Services
- `yt-dlp/yt-dlp`: ★ 216k, Unlicense, score 0.121. A feature-rich command-line audio/video downloader
- `phuryn/claude-usage`: ★ 2.4k, MIT, score 0.061. A local dashboard for tracking your Claude Code token usage, costs, and session history.…
- `czue/celery-progress`: ★ 497, MIT, score 0.052, `below-floor`. Drop in, configurable, dependency-free progress bars for your Django/Celery applications.
- `fredericojordan/progress-bar`: ★ 480, MIT, score 0.027, `below-floor`, `dead`. 📊 Flask API for SVG progress badges

### `graph-view` · Interactive draggable, zoomable graph of thousands of nodes

_big, standard · javascript_

Why it matters: The main screen is the graph; building a performant one from scratch is heavy.

**Decision: DEPEND** · `antvis/G6` (★ 12k, MIT) · confidence 0.78 · decided by rules+llm:claude-cli

antvis/G6 is the best fit (0.86): a graph visualization framework with drag, zoom, typed edges and browser rendering, which covers the whole piece. It is MIT, so depend is allowed. It is actively maintained (last push 2d ago, 231 contributors) and has no flags or vulnerabilities. At about 1.1 MB of tied-together source, depending on it whole is cheaper than copying parts. Cytoscape.js is a close runner-up with stronger adoption (6,219 dependents), but G6 scores higher on fit.

Install: `npm i @antv/g6`

**License consequence:** MIT (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we depend: Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Obligations:** Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Risks:**
- G6's latest release is 243d old, though the repo is active
- Performance with thousands of nodes depends on renderer choice (canvas/WebGL) and needs checking
- OpenSSF scorecard is modest at 4.5/10
- Fewer dependents (151) than Cytoscape.js, so a smaller community knowledge base

**Why the pick scored 0.678:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.86 | 0.35 | lexical 0.32 (matched graph, visualizat); search rank #1 -&gt; 1.00; LLM 3/3: Graph framework with drag, zoom, typed edges, and browser rendering support. |
| health | 0.91 | 0.2 | last push 2d ago; 231 contributors; issues closed in ~72d (median of 8); latest release 243d ago |
| popularity | 0.70 | 0.15 | 12,430 stars, above the 5,000 floor for this size |
| adoption | 0.70 | 0.1 | 151 dependents of the npm package deps.dev links to it; OpenSSF scorecard 4.5/10 |
| license | 1.00 | 0.1 | MIT (permissive): Permissive: depend, copy or adapt, keeping the copyright and license notice. |
| authenticity | 1.00 | 0.1 | last 32 stars over 18.1 days (1.71/day, peak window 1.2x), 8 forks in the same feed; 0/8 sampled stargazers are new empty accounts |

**Runner-up:** `cytoscape/cytoscape.js` (★ 11k, MIT), score 0.627

**Also considered:**
- `jacomyal/sigma.js`: ★ 12k, MIT, score 0.505. A JavaScript library aimed at visualizing graphs of hundreds of thousands of nodes and ed…
- `vasturiano/force-graph`: ★ 2.2k, MIT, score 0.423, `below-floor`. Force-directed graph rendered on HTML5 canvas
- `swimlane/ngx-graph`: ★ 996, MIT, score 0.218, `below-floor`. Graph visualization library for angular
- `eisman/neo4jd3`: ★ 1.5k, MIT, score 0.160, `below-floor`, `dead`. Neo4j graph visualization using D3.js
- `AykutSarac/jsoncrack.com`: ★ 45k, Apache-2.0, score 0.146. ✨ Innovative and open-source visualization application that transforms various data forma…
- `samizdatco/arbor`: ★ 2.7k, no license, score 0.080, `no-license`, `below-floor`, `dead`. a graph visualization library using web workers and jQuery
- `brendangregg/FlameGraph`: ★ 20k, no license, score 0.025, `no-license`, `stale`. Stack trace visualizer
- `plotly/plotly.py`: ★ 19k, MIT, score 0.023. The interactive graphing library for Python :sparkles:
- `DeusData/codebase-memory-mcp`: ★ 50k, MIT, score 0.018. Local code intelligence for developers and AI agents. Connect code, docs and infrastructu…
- `pyg-team/pytorch_geometric`: ★ 24k, MIT, score 0.011. Graph Neural Network Library for PyTorch

### `artwork-colors` · Extract dominant accent colors from album artwork

_small, focused · swift_

Why it matters: Without it nodes and panels lack artwork-derived color.

**Decision: DEPEND** · `DenDmitriev/DominantColors` (★ 144, MIT) · confidence 0.82 · decided by rules+llm:claude-cli

DenDmitriev/DominantColors is a direct fit (fit 0.81): it extracts a palette of dominant colors from CGImage, UIImage or NSImage in Swift, which matches the artwork accent job. It is MIT, so depending on it is allowed under the project policy. Its health is strong (0.93: last push 51 days ago, 7 contributors, issues closed in about 5 days, recent release), whereas the runner-up indragiek/DominantColor has had no push in 1324 days and is flagged dead. The 144 stars are below the floor (part removed by Puzzle).

Install: `.package(url: "https://github.com/DenDmitriev/DominantColors", from: "<latest release tag>")`

**License consequence:** MIT (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we depend: Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Obligations:** Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Risks:**
- Below the star floor for its size class: niche, verify quality by reading it.
- Only 144 stars, below the popularity floor, so the community is small
- No deps.dev adoption data to confirm real-world use
- Supports iOS, macOS, tvOS and visionOS, so check that the deployment targets match
- The library does more than needed (35 files), so pin the version and watch for API changes

**Why the pick scored 0.506:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.81 | 0.35 | lexical 0.45 (matched color, detect, imag); search rank #5 -&gt; 0.47; LLM 3/3: Swift library extracting dominant colors from an image directly. |
| health | 0.93 | 0.2 | last push 51d ago; 7 contributors; issues closed in ~5d (median of 8); latest release 51d ago |
| popularity | 0.23 | 0.15 | 144 stars, below the 500 floor for this size |
| adoption | 0.50 | 0.1 | no deps.dev record for this repo (neutral, not a penalty) |
| license | 1.00 | 0.1 | MIT (permissive): Permissive: depend, copy or adapt, keeping the copyright and license notice. |
| authenticity | 0.80 | 0.1 | stargazers not checked (under 300 stars); presumed fine |

Caveats on the pick: gate `star_floor` failed (144 stars vs 500 floor for small_focused); flag `below-floor`.

**Runner-up:** `indragiek/DominantColor` (★ 986, MIT), score 0.491

**Also considered:**
- `2dubu/PaletteKit`: ★ 32, MIT, score 0.469, `below-floor`. Extract color palettes from images and make compact image placeholders, in Swift.
- `shnhrrsn/ImagePalette`: ★ 59, Apache-2.0, score 0.320, `below-floor`, `dead`. Swift/iOS port of Android's Palette https://developer.android.com/reference/android/suppo…
- `gkye/ComplimentaryGradientView`: ★ 733, MIT, score 0.257, `dead`. Create complementary gradients generated from dominant and prominent colors in supplied i…
- `csharpseattle/DominantColors`: ★ 5, no license, score 0.139, `no-license`, `below-floor`, `dead`. This demonstrates how to find the dominant colors in an image. Included are Swift and com…
- `Boris-Em/ColorKit`: ★ 786, MIT, score 0.101, `stale`. Advanced color manipulation for iOS.
- `dqhieu/UIGradient`: ★ 271, MIT, score 0.080, `below-floor`, `dead`. A simple and powerful library for using gradient layer, image, color
- `branch10480/ColorExtraction`: ★ 0, no license, score 0.065, `no-license`, `below-floor`, `dead`
- `joncardasis/ChromaColorPicker`: ★ 569, MIT, score 0.014. :art: An intuitive iOS color picker built in Swift.
- `geragarazagh/pixlift`: ★ 9, MIT, score 0.008, `below-floor`. Screen capture for Mac: screenshots, recordings, text and color, saved, copied or both.
- `KeplSiv/FolderForge`: ★ 121, MIT, score 0.004, `below-floor`. Open-source macOS folder customization with presets, rules, and recursive workspace styli…
- `jathu/UIImageColors`: ★ 3.3k, MIT, score 0.345, ineligible, `dead`. Fetches the most dominant and prominent colors from an image.
- `iran-react-community/rn-dominant-color`: ★ 52, MIT, score 0.115, ineligible, `below-floor`, `dead`. Library to extract the dominant colors from an image in React Native both android and ios!

### `now-playing` · Detect currently playing song in Apple Music

_small, focused · swift_

Why it matters: Highlighting the playing song in the graph needs this.

**Decision: REFERENCE** · `kmikiy/SpotMenu` (★ 3.1k, MIT) · confidence 0.72 · decided by rules+llm:claude-cli

kmikiy/SpotMenu is a close fit: its AppleMusicController.swift has fetchNowPlayingInfo() and live playback updates for Apple Music on macOS. It is MIT-licensed, healthy (pushed 215d ago, 19 contributors, 3,144 stars) and has no flags. The repo is about 137 KB and mixes in Spotify auth, UI and Sparkle, so copying it would pull in far more than this piece needs. No package exists to depend on. The job itself is small, so we should read how it observes the Music app and write our own observer.

**License consequence:** MIT (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we reference: Write our own code; do not paste or closely paraphrase the source.

**Obligations:** Clean-room: study kmikiy/SpotMenu for the approach only; write our own code and do not paste or closely paraphrase it.

**Risks:**
- The job is only a few dozen lines, so build is a close alternative.
- Apple Music automation or scripting permission prompts on macOS may need handling.
- Apple Music notification names and the scripting interface can change between macOS versions.
- SpotMenu's last release was 321d ago, so its approach may lag recent macOS changes.

**Why the pick scored 0.615:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.83 | 0.35 | lexical 0.47 (matched appl, music, itun, maco, os); search rank #3 -&gt; 0.60; LLM 3/3: Menu bar app showing Apple Music and Spotify on macOS; directly surfaces current track. |
| health | 0.91 | 0.2 | last push 215d ago; 19 contributors; issues closed in ~30d (median of 12); latest release 321d ago |
| popularity | 0.90 | 0.15 | 3,144 stars, above the 500 floor for this size |
| adoption | 0.30 | 0.1 | no registry package built from this repo |
| license | 1.00 | 0.1 | MIT (permissive): Permissive: depend, copy or adapt, keeping the copyright and license notice. |
| authenticity | 0.80 | 0.1 | stargazer dates unavailable; 0.061 forks per star looks normal (weak check) (only 5 stars in the recent events feed) |

**Runner-up:** `ddddxxx/LyricsX` (★ 5.3k, MPL-2.0), score 0.305

**Also considered:**
- `Rayhanson-Git/stanza`: ★ 10, MIT, score 0.242, `below-floor`. Time-synced lyrics, word by word, on your Mac's desktop and lock screen, in 23 styles. A…
- `vincentneo/LosslessSwitcher`: ★ 2.1k, GPL-3.0, score 0.220, `gpl`. Automated Apple Music Lossless Sample Rate Switching for Audio Devices on Macs.
- `akalikbergenov/cyclop`: ★ 400, MIT, score 0.217, `below-floor`. The MacBook notch as a working tool — media controls, file shelf, clipboard history, snip…
- `revblaze/AppleMusicUltra`: ★ 425, no license, score 0.112, `no-license`, `below-floor`, `stale`. Music Client for macOS. Use WebKit interoperability with JS-injection to add custom scri…
- `ivanvorobei/SPStorkController`: ★ 2.7k, MIT, score 0.088, `dead`. Now playing controller from Apple Music, Mail & Podcasts Apple's apps.
- `HarshilShah/DeckTransition`: ★ 2.2k, MIT, score 0.080, `dead`. A library to recreate the iOS Apple Music now playing transition
- `tombonez/noTunes`: ★ 6.3k, MIT, score 0.053, `stale`. A simple macOS application that will prevent iTunes or Apple Music from launching.
- `sparrowcode/AlertKit`: ★ 2.6k, MIT, score 0.036. Native alert from Apple Music & Feedback. Contains Done, Heart & Message and other preset…
- `efremidze/Magnetic`: ★ 1.6k, MIT, score 0.036. SpriteKit Floating Bubble Picker (inspired by Apple Music) 🧲
- `olddonkey/ShadowImageView`: ★ 788, MIT, score 0.021, `dead`. A apple music cover picture shadow style image library

### `global-shortcuts` · User-configurable global keyboard shortcut with recorder in preferences

_small, focused · swift_

Why it matters: Users can't summon the app and search without a global hotkey.

**Decision: DEPEND** · `sindresorhus/KeyboardShortcuts` (★ 2.7k, MIT) · confidence 0.92 · decided by rules+llm:claude-cli

KeyboardShortcuts does the whole job: user-customizable global shortcuts with a ready SwiftUI/Cocoa recorder, which is the exact piece (fit 0.93, LLM 3/3). It is MIT, maintained (last push and release 95d ago, 36 contributors), popular (2,749 stars), sandbox and App Store compatible, and has no flags or vulnerabilities. HotKey has no recorder UI and is stale (717d), so it would leave us writing the recorder ourselves.

Install: `.package(url: "https://github.com/sindresorhus/KeyboardShortcuts", from: "<latest release tag>")`

**License consequence:** MIT (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we depend: Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Obligations:** Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Risks:**
- OpenSSF scorecard is only 3.5/10
- Issues are closed slowly (median ~494d)
- Requires macOS 10.15+
- Mostly maintained by one author, so there is some bus-factor risk

**Why the pick scored 0.702:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.93 | 0.35 | lexical 0.65 (matched shortcut, global, maco, user, swiftui); search rank #1 -&gt; 1.00; LLM 3/3: Provides user-customizable global shortcuts with a ready SwiftUI recorder component. |
| health | 0.84 | 0.2 | last push 95d ago; 36 contributors; issues closed in ~494d (median of 24); latest release 95d ago |
| popularity | 0.87 | 0.15 | 2,749 stars, above the 500 floor for this size |
| adoption | 0.33 | 0.1 | OpenSSF scorecard 3.5/10; no registry package built from this repo |
| license | 1.00 | 0.1 | MIT (permissive): Permissive: depend, copy or adapt, keeping the copyright and license notice. |
| authenticity | 0.80 | 0.1 | stargazer dates unavailable; 0.092 forks per star looks normal (weak check) (only 13 stars in the recent events feed) |

**Runner-up:** `soffes/HotKey` (★ 1.1k, MIT), score 0.316

**Also considered:**
- `rxhanson/Rectangle`: ★ 31k, MIT, score 0.281, `license-unclear`. Move and resize windows on macOS with keyboard shortcuts and snap areas
- `MonitorControl/MonitorControl`: ★ 35k, MIT, score 0.205. 🖥 Control your display's brightness & volume on your Mac as if it was a native Apple Disp…
- `zenangst/KeyboardCowboy`: ★ 2.3k, NOASSERTION, score 0.204, `license-unclear`. :keyboard: The missing keyboard shortcut utility for macOS
- `jbrayton/KeyboardShortcutRecorderForUIKit`: ★ 3, MIT, score 0.110, `below-floor`. Record hardware keyboard shortcuts in an iPad app, for use with UIKeyCommands.
- `fnesveda/ExternalDisplayBrightness`: ★ 377, MIT, score 0.100, `below-floor`, `dead`. A Mac app to control the brightness of external displays using keyboard shortcuts
- `Wunderlandmedia/HotkeyClash`: ★ 265, GPL-2.0, score 0.097, `gpl`, `below-floor`. Find where your keyboard shortcuts clash. A free, open-source macOS menu bar app that det…
- `DragonKingIO/Cadenza-voice`: ★ 27, MIT, score 0.092, `below-floor`. Local-first voice input for macOS (随言). Hold a shortcut, speak, and the text is typed at…
- `Disconnecter/MicStatusAI`: ★ 7, MIT, score 0.012, `below-floor`. Native macOS menu bar microphone status and volume utility
- `Vatsal057/Glide`: ★ 52, MIT, score 0.008, `below-floor`. Advanced trackpad gestures for macOS

### `app-updater` · Check for and install updates for a signed non-App-Store Mac app

_big, standard · swift_

Why it matters: Direct distribution needs a trustworthy update flow.

**Decision: DEPEND** · `sparkle-project/Sparkle` (★ 10k, NOASSERTION) · confidence 0.93 · decided by rules+llm:claude-cli

Sparkle is the standard macOS framework for checking (part removed by Puzzle). It is very healthy: pushed today, 236 contributors, a release 2 days ago, 10k stars, and it ships a SwiftPM package. \[Corrected 2026-12-29: the license file is not plain BSD-2-Clause, so the license is unconfirmed; check it by hand.\] At about 1.5 MB of tied-together ObjC/Swift code, depending on it whole beats copying parts out. Uptick is GPL-3.0 and so reference-only, and it is a user-facing app, not a library.

Install: `.package(url: "https://github.com/sparkle-project/Sparkle", from: "<latest release tag>")`

**License consequence:** NOASSERTION (unknown; project license MIT, public). License not identified by tools (NOASSERTION): check by hand before copying; depend or reference meanwhile. If we depend: Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing. Confirm the license by hand (or with scancode) before distributing.

**Obligations:** Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing. Confirm the license by hand (or with scancode) before distributing.

**Risks:**
- License not identified by tools (NOASSERTION): confirm it by hand before distributing.
- License findings disagree (NOASSERTION, Zlib): check per-file headers.
- License metadata is NOASSERTION from the API; the BSD-2-Clause detection has only 0.6 confidence, so verify the LICENSE file by hand (Sparkle also bundles third-party components with their own notices).
- OpenSSF scorecard is low (3.8/10).
- Sparkle is mostly Objective-C, so the Swift project links a binary framework and must set up EdDSA keys and an appcast.

**Why the pick scored 0.624:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.89 | 0.35 | lexical 0.48 (matched updat, maco, softwar); search rank #1 -&gt; 1.00; LLM 3/3: Standard macOS framework for checking, verifying (part removed by Puzzle). |
| health | 1.00 | 0.2 | last push 0d ago; 236 contributors; issues closed in ~0d (median of 5); latest release 2d ago |
| popularity | 0.65 | 0.15 | 10,065 stars, above the 5,000 floor for this size |
| adoption | 0.35 | 0.1 | OpenSSF scorecard 3.8/10; no registry package built from this repo |
| license | 0.50 | 0.1 | NOASSERTION (unknown): License not identified by tools (NOASSERTION): check by hand before copying; depend or reference meanwhile. |
| authenticity | 1.00 | 0.1 | last 108 stars over 19.32 days (5.54/day, peak window 1.6x), 5 forks in the same feed; 1/8 sampled stargazers are new empty accounts |

Caveats on the pick: flag `license-unclear`.

**Runner-up:** `chengffei/uptick` (★ 6, GPL-3.0), score 0.290; 6 stars vs 5,000 floor for big_standard; under 0.25x the floor, so not as a dependency

**Also considered:**
- `mangerlahn/Latest`: ★ 4.9k, GPL-3.0, score 0.199, `gpl`, `below-floor`. A small utility app for macOS that makes sure you know about all the latest updates to th…
- `electron-userland/electron-builder`: ★ 15k, MIT, score 0.168. A complete solution to package and build a ready for distribution Electron app with “auto…
- `ravibpatel/AutoUpdater.NET`: ★ 3.5k, MIT, score 0.152, `below-floor`. AutoUpdater.NET is a class library that allows .NET developers to easily add auto update…
- `vslavik/winsparkle`: ★ 1.5k, MIT, score 0.135, `below-floor`. App update framework for Windows, inspired by Sparkle for macOS
- `Romanitho/Winget-AutoUpdate`: ★ 2.1k, MIT, score 0.097, `below-floor`. WAU daily updates apps as system and notify connected users. (Allowlist and Blocklist sup…
- `ImranR98/Obtainium`: ★ 23k, GPL-3.0, score 0.061, `gpl`. Get Android app updates straight from the source.
- `sbabic/swupdate`: ★ 1.9k, GPL-2.0, score 0.049, `gpl`, `below-floor`. Software Update for Embedded Systems
- `fwupd/fwupd`: ★ 4.3k, LGPL-2.1, score 0.033, `below-floor`. A system daemon to allow session software to update firmware
- `kizitonwose/PodsUpdater`: ★ 523, MIT, score 0.029, `below-floor`, `dead`. A macOS app that helps you manage dependency releases in your Podfile.
- `Guovin/iptv-api`: ★ 27k, NOASSERTION, score 0.028, `license-unclear`. ⚡️ IPTV直播源自动更新工具：自动采集、校验、测速并生成可播放结果，支持 M3U/TXT/API 输出、自定义频道、IPv4/IPv6、Docker、GitHub Actio…
- `byJoey/wk-Auto-update`: ★ 739, no license, score 0.025, `no-license`, `below-floor`. 视频教程
- `MonitorControl/MonitorControl`: ★ 35k, MIT, score 0.022. 🖥 Control your display's brightness & volume on your Mac as if it was a native Apple Disp…
- `MZCretin/AutoUpdateProject`: ★ 1.1k, no license, score 0.020, `no-license`, `below-floor`. App 内部更新 提供12种更新的样式 支持Android全系统版本 支持自定义UI 断点续传
- `javiersantos/AppUpdater`: ★ 2.0k, Apache-2.0, score 0.018, `below-floor`, `stale`. A library that checks for your apps' updates on Google Play, GitHub, Amazon, F-Droid or y…
- `flutter/flutter`: ★ 182k, BSD-3-Clause, score 0.018. Flutter makes it easy and fast to build beautiful apps for mobile and beyond
- `Blankj/AndroidUtilCode`: ★ 34k, Apache-2.0, score 0.016, `stale`. :fire: Android developers should collect the following utils(updating).
- `WVector/AppUpdate`: ★ 3.6k, no license, score 0.014, `no-license`, `below-floor`, `dead`. 🚀 Android 版本更新 🚀 a library for android version update 🚀
- `morluto/rea`: ★ 501k, MIT, score 0.007. Reverse engineer anything, Reimagine everything. RE anything from app behavior down to na…
- `update4j/update4j`: ★ 807, Apache-2.0, score 0.143, ineligible, `below-floor`, `stale`. Create your own auto-update framework
- `iffy/electron-updater-example`: ★ 630, Unlicense, score 0.094, ineligible, `below-floor`, `dead`. A complete example showing how to use `electron-updater`
- `grimdoomer/Xbox360BadUpdate`: ★ 2.3k, no license, score 0.082, ineligible, `no-license`, `below-floor`. Software only hypervisor exploit for Xbox 360

### `architecture-animation` · Animated architecture walk-through generated from code with captions

_big, unusual_

Why it matters: Avoids hand-drawing diagrams for the video.

**Decision: REFERENCE** · `tt-a1i/archify` (★ 111k, Apache-2.0) · confidence 0.72 · decided by rules+llm:claude-cli

The piece is big and unusual: an animated, captioned architecture walk-through generated from code. No candidate does the whole job as a package. tt-a1i/archify has the best fit (0.74), with story walkthroughs and 1080p video, plus strong health (pushed today, 114 contributors) and an Apache-2.0 license. Its only registry package has 0 dependents, so depending on it is a weak option. gitdiagram (MIT, narrated video with burned-in captions) shows a second approach to study. The size class calls for studying the top repos and then writing our own pipeline.

**License consequence:** Apache-2.0 (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we reference: Write our own code; do not paste or closely paraphrase the source.

**Obligations:** Clean-room: study tt-a1i/archify for the approach only; write our own code and do not paste or closely paraphrase it.

**Risks:**
- License verdict is uncertain (confidence 0.55; conflict: github-api, github-repo-field, license-file-match, manifest, readme say Apache-2.0; license-file-match says MIT; NOTICE file(s): N): confirm it by hand before copying or adapting.
- License findings disagree (Apache-2.0, MIT): check per-file headers.
- Reading the repo was incomplete (1 error(s)); evidence is partial.
- Archify is a large repo (8.8 MB, mostly JavaScript) with a broad scope, so extracting the relevant approach may take effort.
- Archify's npm package has 0 dependents, so there is little evidence of production use.
- The video-generation parts of both repos may rely on hosted services or paid LLM calls.
- Archify's license confidence is only 0.55, so verify the license before borrowing anything beyond ideas.
- The star counts and growth rates are extremely high, so check them for inflation.

**Why the pick scored 0.568:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.74 | 0.35 | lexical 0.53 (matched diagram, architectur, codebas, visualizat); search rank #2 -&gt; 0.89; LLM 2.33/3: Codebase diagrams plus Story video and PR walkthroughs; close, animation fit unconfirmed. |
| health | 1.00 | 0.2 | last push 0d ago; 114 contributors; issues closed in ~4d (median of 8); latest release 10d ago |
| popularity | 1.00 | 0.15 | 111,034 stars, above the 5,000 floor for this size |
| adoption | 0.29 | 0.1 | 0 dependents of the npm package deps.dev links to it |
| license | 1.00 | 0.1 | Apache-2.0 (permissive): Permissive: depend, copy or adapt, keeping the copyright and license notice. |
| authenticity | 1.00 | 0.1 | last 140 stars over 0.22 days (618.73/day, peak window 0.3x), 12 forks in the same feed; 0/8 sampled stargazers are new empty accounts |

**Runner-up:** `ahmedkhaleel2004/gitdiagram` (★ 20k, MIT), score 0.441

**Also considered:**
- `CodeBoarding/CodeBoarding`: ★ 2.7k, MIT, score 0.289, `below-floor`. Interactive architecture diagrams for codebases
- `mingrammer/diagrams`: ★ 43k, MIT, score 0.213. :art: Diagram as Code for prototyping cloud system architectures
- `cathrynlavery/diagram-design`: ★ 82k, MIT, score 0.208. Editorial diagram design for Claude Code, Codex, GitHub Copilot, Cursor, Factory Droid, Q…
- `DayuanJiang/next-ai-draw-io`: ★ 38k, Apache-2.0, score 0.184. Draw and edit draw.io diagrams by chatting with an AI. Web app, desktop app, and an MCP s…
- `Agents365-ai/drawio-skill`: ★ 11k, MIT, score 0.148. Agent skill that turns natural language, code, Terraform/K8s, SQL, OpenAPI, AsyncAPI, Pro…
- `coleam00/excalidraw-diagram-skill`: ★ 5.4k, no license, score 0.107, `no-license`. Skill to give Claude Code (and any coding agent) the ability to generate beautiful and pr…
- `MisterBooo/LeetCodeAnimation`: ★ 77k, no license, score 0.099, `no-license`. Demonstrate all the questions on LeetCode in the form of animation.（用动画的形式呈现解LeetCode题目的思…
- `shobrook/adrenaline`: ★ 3.7k, no license, score 0.069, `no-license`, `below-floor`, `stale`. Chat with (and visualize) your codebase
- `HarisIqbal88/PlotNeuralNet`: ★ 25k, MIT, score 0.039, `dead`. Latex code for making neural networks diagrams
- `hediet/vscode-drawio`: ★ 9.5k, GPL-3.0, score 0.024, `gpl`. This unofficial extension integrates Draw.io (also known as diagrams.net) into VS Code.

### `mac-ui-automation` · Let a coding agent click through a Mac app

_small, focused_

Why it matters: Makes the recording repeatable.

**Decision: DEPEND** · `vercel-labs/agent-desktop` (★ 29k, Apache-2.0) · confidence 0.88 · decided by rules+llm:claude-cli

agent-desktop is a CLI that lets an agent read and operate macOS apps through the accessibility tree. That covers opening the library, searching and following edges. It is actively maintained (pushed today, release 6d ago, 10 contributors, 29k stars) and published on npm. It is Apache-2.0, which is compatible with an MIT public project and allows depend. huashu-mac-use is a skill wrapper that itself delegates control actions to agent-desktop, and it is below the star floor. Appium is heavier and not agent-oriented.

Install: `npm i agent-desktop`

**License consequence:** Apache-2.0 (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we depend: Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing. Apache-2.0: carry the upstream NOTICE file if it has one; state changes.

**Obligations:** Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing. Apache-2.0: carry the upstream NOTICE file if it has one; state changes.

**Risks:**
- Requires the macOS Accessibility permission grant, which complicates repeatable or CI recordings
- Snapshots may contain private desktop content and must stay out of public logs
- Star growth is very fast (about 73 per day), though authenticity checks look fine
- The app's own UI must expose a usable accessibility tree, or agent-desktop can't see its elements

**Why the pick scored 0.535:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.71 | 0.35 | lexical 0.50 (matched maco, automat, comput, accessibility, agent); search rank #3 -&gt; 0.69; LLM 2.33/3: Computer-use CLI for agents via accessibility APIs; platform not stated. |
| health | 0.93 | 0.2 | last push 0d ago; 10 contributors; issues closed in ~21d (median of 5); latest release 6d ago |
| popularity | 1.00 | 0.15 | 29,089 stars, above the 500 floor for this size |
| adoption | 0.50 | 0.1 | no deps.dev record for this repo (neutral, not a penalty) |
| license | 1.00 | 0.1 | Apache-2.0 (permissive): Permissive: depend, copy or adapt, keeping the copyright and license notice. |
| authenticity | 1.00 | 0.1 | last 133 stars over 1.79 days (73.56/day, peak window 2x), 16 forks in the same feed; 1/8 sampled stargazers are new empty accounts |

**Runner-up:** `alchaincyf/huashu-mac-use` (★ 353, MIT), score 0.465; 353 stars vs 500 floor for small_focused

**Also considered:**
- `appium/appium`: ★ 22k, Apache-2.0, score 0.368. Cross-platform automation framework for all kinds of apps, built on top of the W3C WebDri…
- `Hammerspoon/hammerspoon`: ★ 17k, MIT, score 0.267. Staggeringly powerful macOS desktop automation with Lua
- `google-gemini/computer-use-preview`: ★ 3.3k, Apache-2.0, score 0.169
- `AirtestProject/Airtest`: ★ 9.7k, Apache-2.0, score 0.144. UI Automation Framework for Games and Apps
- `mobile-dev-inc/Maestro`: ★ 17k, Apache-2.0, score 0.143. Painless E2E Automation for Mobile and Web
- `openai/tart`: ★ 8.3k, NOASSERTION, score 0.050, `license-unclear`. macOS and Linux VMs on Apple Silicon to use in CI and other automations
- `ersinkoc/phonebox`: ★ 17k, MIT, score 0.040. Turn an old Android phone into a customizable desk panel and touch control deck for Windo…
- `nielsfaber/scheduler-component`: ★ 938, Apache-2.0, score 0.025. Custom component for HA that enables the creation of scheduler entities
- `geerlingguy/ansible-collection-mac`: ★ 394, MIT, score 0.024, `below-floor`. Collection of macOS automation tools for Ansible.
- `lab421/forel`: ★ 1.1k, GPL-3.0, score 0.023, `gpl`. File automation for macOS. The open source Hazel alternative for macOS.
- `frenck/spook`: ★ 2.3k, MIT, score 0.020. A scary 👻 powerful toolbox 🧰 for Home Assistant 🏡
- `custom-components/places`: ★ 225, GPL-3.0, score 0.009, `gpl`, `below-floor`. Component to integrate with OpenStreetMap Reverse Geocode (places)

### `screen-recorder` · Screen recording with smooth auto-zoom and MP4 export

_big, standard_

Why it matters: Polished recording of clicks without manual editing.

**Decision: ADAPT** · `getopenscreen/openscreen` (★ 9.6k, MIT) · confidence 0.50 · decided by rules+llm:claude-cli

getopenscreen/openscreen is a product-demo screen recorder in the Screen Studio category. It has the best fit (0.75, LLM 2.67/3), covering click-driven polish and export. It is MIT, so every mode is allowed. It is very healthy: pushed today, 186 contributors, issues closed in about 1 day, and a release 4 days ago. Its stars look organic (0/8 sampled stargazers are new empty accounts). OBS is GPL-2.0 (reference only) and has no click auto-zoom. Kap is MIT but stale (764 days since the last push) and doesn't state zoom support. Because this is a big standard piece, the rules say to take the leader whole instead of copying parts out of its tied-together code.

**License consequence:** MIT (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we depend: Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Obligations:** Keep the original copyright line and license text with the copied files. Mark the files as modified (header comment with date and what changed).

**Risks:**
- No registry package was found (packages is empty). 'Depend' here means embedding or running the app (part removed by Puzzle).
- The repo is a large Electron + Rust + Swift app (about 10 MB of source), so it may be hard to use as a library. Adapting parts of it may be needed.
- It is a continuation fork of an archived original project. Long-term maintenance rests on new maintainers.
- Stars grew about 65 per day recently, which suggests a launch spike. Popularity may not reflect lasting adoption.
- no installable package was found for it: the name(s) it uses are private, unpublished or someone else's on crates.io, npm

**Why the pick scored 0.549:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.75 | 0.35 | lexical 0.59 (matched screen, record, studio, maco); search rank #17 -&gt; 0.35; LLM 2.67/3: Product-demo screen recorder with ffmpeg, GPU acceleration, and cross-platform support. |
| health | 1.00 | 0.2 | last push 0d ago; 186 contributors; issues closed in ~1d (median of 5); latest release 4d ago |
| popularity | 0.64 | 0.15 | 9,554 stars, above the 5,000 floor for this size |
| adoption | 0.50 | 0.1 | no deps.dev record for this repo (neutral, not a penalty) |
| license | 1.00 | 0.1 | MIT (permissive): Permissive: depend, copy or adapt, keeping the copyright and license notice. |
| authenticity | 1.00 | 0.1 | last 133 stars over 1.95 days (67.65/day, peak window 2.1x), 11 forks in the same feed; 0/8 sampled stargazers are new empty accounts |

**Runner-up:** `wulkano/Kap` (★ 19k, MIT), score 0.359

**Also considered:**
- `obsproject/obs-studio`: ★ 81k, GPL-2.0, score 0.441, `gpl`. OBS Studio - Free and open source software for live streaming and screen recording
- `CapSoftware/Cap`: ★ 27k, NOASSERTION, score 0.346, `license-unclear`. Open source Loom alternative. Beautiful, shareable screen recordings.
- `MathewSachin/Captura`: ★ 11k, MIT, score 0.325. Capture Screen, Audio, Cursor, Mouse Clicks and Keystrokes
- `alyssaxuu/screenity`: ★ 19k, GPL-3.0, score 0.310, `gpl`. The free and privacy-friendly screen recorder with no limits 🎥
- `NickeManarin/ScreenToGif`: ★ 28k, MS-PL, score 0.305. 🎬 ScreenToGif allows you to record a selected area of your screen, edit and save it as a…
- `ShareX/ShareX`: ★ 42k, GPL-3.0, score 0.173, `gpl`. ShareX is a free and open-source application that enables users to capture or record any…
- `microsoft/skill-recorder`: ★ 6.0k, MIT, score 0.162. Desktop app that records your on-screen work session and uses the GitHub Copilot SDK to r…
- `saki4510t/ScreenRecordingSample`: ★ 192, Apache-2.0, score 0.157, `below-floor`, `dead`. Simultaneous audio and screen recording sample using MediaCodec/MediaMuxer/VirtualDisplay
- `Genymobile/scrcpy`: ★ 158k, Apache-2.0, score 0.151. Display and control your Android device
- `screenpipe/screenpipe`: ★ 23k, NOASSERTION, score 0.131, `license-unclear`. YC (S26) \| Screenpipe finds the work worth automating \| Continuously record computer work…
- `muaz-khan/RecordRTC`: ★ 6.9k, MIT, score 0.119, `stale`. RecordRTC is WebRTC JavaScript library for audio/video as well as screen activity recordi…
- `Isvisoft/flutter_screen_recording`: ★ 172, MIT, score 0.118, `below-floor`. A new Flutter plugin for record the screen.
- `flutter/flutter`: ★ 182k, BSD-3-Clause, score 0.095. Flutter makes it easy and fast to build beautiful apps for mobile and beyond
- `v8hid/infinite-zoom-automatic1111-webui`: ★ 671, MIT, score 0.029, `below-floor`. infinite zoom effect extension for AUTOMATIC1111's webui - stable diffusion
- `opennookorg/screenshot-studio`: ★ 1.1k, Apache-2.0, score 0.026, `below-floor`. A free, browser-based editor for creating stunning screenshots and visuals. No signup, no…
- `Anish-Malla/Zoom-Automation-Python`: ★ 66, MIT, score 0.022, `below-floor`, `stale`. This project sign into your zoom meetings / classes on time automatically for you.
- `Carbs0126/AutoZoomInImageView`: ★ 98, no license, score 0.017, `no-license`, `below-floor`, `dead`. an imageview which can auto zoom in by keeping center of the content draw at the center o…
- `prashanth-up/Zoom-Automation`: ★ 82, GPL-3.0, score 0.014, `gpl`, `below-floor`, `dead`. An Automation script to automatically join a scheduled zoom meeting at a specific time wi…
- `Mizan-Ali/Zoom_Automation`: ★ 93, no license, score 0.013, `no-license`, `below-floor`, `dead`. A python script that automatically joins a zoom meeting based on your timetable.
- `siddharthvaddem/openscreen`: ★ 40k, MIT, score 0.337, ineligible. Create stunning demos for free. Open-source, no subscriptions, no watermarks, and free fo…
- `born2net/studio-lite`: ★ 266, NOASSERTION, score 0.088, ineligible, `license-unclear`, `below-floor`. Discontinued open-source digital signage studio; the active product is SignStudio at Digi…

### `programmatic-video` · Assemble clips and title card into one video from a script

_big, standard · needs `architecture-animation`, `screen-recorder`_

Why it matters: Regenerating the video when the app changes.

**Decision: DEPEND** · `heygen-com/hyperframes` (★ 107k, Apache-2.0) · confidence 0.75 · decided by rules+llm:claude-cli

HyperFrames has the best fit (0.78): it renders deterministic MP4 from scripted HTML and handles bring-your-own footage, which covers joining an architecture clip, an app recording and a title card. It is Apache-2.0, so MIT-compatible. It was pushed to today, has 185 contributors and a release 1 day ago, and has no flags. Remotion is healthy, but its license is unclear (NOASSERTION), which makes it the weaker runner-up. This is a big standard piece, so depending on the leader whole beats copying parts out.

Install: `npm i hyperframes`

**License consequence:** Apache-2.0 (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we depend: Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing. Apache-2.0: carry the upstream NOTICE file if it has one; state changes.

**Obligations:** Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing. Apache-2.0: carry the upstream NOTICE file if it has one; state changes.

**Risks:**
- Reading the repo was incomplete (1 error(s)); evidence is partial.
- Star growth is very fast (about 1,800 per day), though sampled stargazers looked genuine
- Large framework (75 MB of source) for a job that is mainly concatenating three clips; ffmpeg alone might be enough
- Adoption signal is weak because packages naming the repo as their source look like republished copies
- Project is new and changing quickly, so the API may shift

**Why the pick scored 0.589:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.78 | 0.35 | lexical 0.52 (matched video, generat, edit, creat); search rank #11 -&gt; 0.12; LLM 3/3: Edits your own footage and renders MP4 from scripted HTML via ffmpeg. |
| health | 0.90 | 0.2 | last push 0d ago; 185 contributors; latest release 1d ago; n/a (neutral): issues |
| popularity | 1.00 | 0.15 | 106,951 stars, above the 5,000 floor for this size |
| adoption | 0.30 | 0.1 | packages naming this repo as source do not match its name (likely republished copies) |
| license | 1.00 | 0.1 | Apache-2.0 (permissive): Permissive: depend, copy or adapt, keeping the copyright and license notice. |
| authenticity | 1.00 | 0.1 | last 145 stars over 0.08 days (1824.55/day, peak window 0.1x), 10 forks in the same feed; 0/8 sampled stargazers are new empty accounts |

**Runner-up:** `remotion-dev/remotion` (★ 80k, NOASSERTION), score 0.449

**Also considered:**
- `nexu-io/html-video`: ★ 5.0k, Apache-2.0, score 0.400. Programmatic video for coding agents — HTML to video on your laptop. Turn HTML, CSS & dat…
- `ybouane/VideoFlow`: ★ 174, Apache-2.0, score 0.259, `below-floor`. Programmatic video for the web. Define videos with a fluent TypeScript API, compile them…
- `dmtrKovalenko/fframes`: ★ 7.2k, MIT, score 0.258. programmatic video rendering framework that is actually fast
- `0xS4N4TG/kinetograph`: ★ 581, Apache-2.0, score 0.237, `below-floor`. A blazingly fast programmatic video engine, made for agents.
- `wshuyi/remotion-video-skill`: ★ 496, no license, score 0.166, `no-license`, `below-floor`. A Claude Code Skill for creating programmatic videos with Remotion framework
- `MeiGen-AI/InfiniteTalk`: ★ 8.6k, Apache-2.0, score 0.028. ​​Unlimited-length talking video generation​​ that supports image-to-video and video-to-v…
- `Tencent-Hunyuan/HunyuanVideo`: ★ 13k, NOASSERTION, score 0.025, `license-unclear`. HunyuanVideo: A Systematic Framework For Large Video Generation Model
- `RiotGames/leaguedirector`: ★ 1.0k, Apache-2.0, score 0.018, `below-floor`. League Director is a tool for staging and recording videos from League of Legends replays
- `jhartquist/claude-remotion-kickstart`: ★ 125, MIT, score 0.139, ineligible, `below-floor`. Create videos programmatically with Claude Code and Remotion

## Build ourselves

- **`audio-tags` Read and write MP3, M4A and FLAC tags including artwork and MusicBrainz ID**: write our own, after studying `quodlibet/mutagen` (reference only, clean-room).
- **`sample-detection` Detect whether one track contains a piece of another, with timestamps**: write our own, after studying `worldveil/dejavu` (reference only, clean-room).
- **`library-manager` Mature music library manager that tags from MusicBrainz, as a reference design**: write our own, after studying `beetbox/beets` (reference only, clean-room).
- **`now-playing` Detect currently playing song in Apple Music**: write our own, after studying `kmikiy/SpotMenu` (reference only, clean-room).
- **`architecture-animation` Animated architecture walk-through generated from code with captions**: write our own, after studying `tt-a1i/archify` (reference only, clean-room).

## Risks

- **`audio-tags`** (reference)
  - pick `quodlibet/mutagen` is GPL-2.0-or-later: reference only, do not copy
  - runner-up `metabrainz/picard` is GPL-2.0-or-later: reference only, do not copy
  - Copyleft license (strong copyleft): copying or adapting would make a published project carry the same license
  - License findings disagree (GPL-2.0, GPL-2.0-or-later): check per-file headers
  - Reimplementing ID3, MP4 atom and FLAC picture block handling is more error-prone than using a library, and corrupted files are a real risk
  - Reading mutagen's GPL source closely while writing our own code could produce a derivative work, so keep the implementation independent
  - A permissive alternative may exist that this candidate list did not surface, so check before committing to build
- **`musicbrainz-client`** (depend)
  - pick `alastair/python-musicbrainzngs`: license not identified (NOASSERTION), confirm by hand
  - pick `alastair/python-musicbrainzngs` flagged `stale`
  - Below the star floor for its size class: niche, verify quality by reading it
  - No recent pushes: may be unmaintained; check open issues before relying on it
  - License not identified by tools (NOASSERTION): confirm it by hand before distributing
  - License findings disagree (BSD-2-Clause, NOASSERTION): check per-file headers
  - Package `musicbrainzngs` is unconfirmed: the PyPI page names no source repo, only this repo's own manifest claims the name; open the page and check it before installing (look-alike packages)
  - Last push 928 days ago; the library is in maintenance mode and may lag behind MusicBrainz API changes
  - GitHub license field reads NOASSERTION; the BSD-2-Clause finding comes from the license file and should be confirmed
  - Rate limiting is basic (about 1 request per second), so heavy relationship traversal may need extra caching
  - Only 296 stars and no registry package linked to the repo (part removed by Puzzle)
- **`tempo-detection`** (depend)
  - librosa's default tempo estimate can be off by a factor of 2 (octave errors), so accuracy within a couple of BPM needs validating on sample tracks
  - librosa pulls in heavy dependencies (numba, scipy, soundfile) and needs audio decoding backends for some formats
  - If the default estimator isn't accurate enough, we may need to borrow the harmonic-clustering idea from bpm-detector (reference) as a post-processing step
- **`sample-detection`** (reference)
  - pick `worldveil/dejavu` flagged `stale`
  - No recent pushes: may be unmaintained; check open issues before relying on it
  - dejavu is stale and has no releases, so its code may not run cleanly on current numpy/scipy
  - Exact-signal fingerprinting may not catch pitch-shifted, time-stretched or heavily processed samples
  - Pairwise matching across a whole library needs a different indexing design from dejavu's database-backed recognition
  - Dejavu's third_party vendored files may carry other licenses if code is copied
- **`fuzzy-matching`** (depend)
  - runner-up `seatgeek/thefuzz` flagged `stale`
  - Accent folding and feat./remaster suffix stripping are not provided and must be written by us
  - RapidFuzz requires Python 3.11+ and a compiled wheel; may be an issue on unusual platforms
  - Fuzzy thresholds need tuning against MusicBrainz data to avoid false matches
- **`library-manager`** (reference)
  - runner-up `metabrainz/picard` is GPL-2.0-or-later: reference only, do not copy
  - Known vulnerabilities (OSV): pypi:beets PYSEC-2026-2397 / CVE-2026-42052: beets has a Cross-site Scripting vulnerabilit, pypi:beets GHSA-3gxm-wfjx-m847 / CVE-2026-42052: beets has a Cross-site Scripting vulnerab
  - The rules' answer was depend, and I overrode it because the piece is stated as a reference. If the plan actually needs a working tagger, depend on pypi:beets instead
  - Two open XSS advisories (part removed by Puzzle)
  - Beets is a large codebase (164 source files), so the relevant design must be extracted selectively
  - Issue-closing time is slow (about 177 days median)
- **`retry-backoff`** (depend)
  - Adds a runtime dependency for what could be a short hand-written decorator
  - tenacity API is broad; keep usage limited to a simple retry/wait_exponential/stop_after_attempt config
  - Retries must be limited to transient errors and respect MusicBrainz rate limits
- **`progress-bar`** (depend)
  - License verdict is uncertain (confidence 0.53; single source: manifest): confirm it by hand before copying or adapting
  - License findings disagree (MPL-2.0 AND MIT, NOASSERTION): check per-file headers
  - Known vulnerabilities (OSV): pypi:tqdm PYSEC-2026-1976 / CVE-2024-34062: tqdm CLI arguments injection attack, pypi:tqdm GHSA-g7vv-2v7x-gj9p / CVE-2024-34062: tqdm CLI arguments injection attack, pypi:tqdm GHSA-r7q7-xcjw-qx8q / CVE-2016-10075: TDQM Arbitrary Code Execution, pypi:tqdm PYSEC-2017-74 / CVE-2016-10075: The tqdm._version module in tqdm versions 4.4.1
  - License detected as NOASSERTION by tools; the license-file match says MIT with only 0.55 confidence, so verify the LICENCE file by hand
  - Past CVEs (CVE-2024-34062 CLI injection, CVE-2016-10075); pin to a current release and avoid the tqdm CLI
  - Adds a runtime dependency for a small feature
- **`graph-view`** (depend)
  - G6's latest release is 243d old, though the repo is active
  - Performance with thousands of nodes depends on renderer choice (canvas/WebGL) and needs checking
  - OpenSSF scorecard is modest at 4.5/10
  - Fewer dependents (151) than Cytoscape.js, so a smaller community knowledge base
- **`artwork-colors`** (depend)
  - runner-up `indragiek/DominantColor` flagged `dead`
  - Below the star floor for its size class: niche, verify quality by reading it
  - Only 144 stars, below the popularity floor, so the community is small
  - No deps.dev adoption data to confirm real-world use
  - Supports iOS, macOS, tvOS and visionOS, so check that the deployment targets match
  - The library does more than needed (35 files), so pin the version and watch for API changes
- **`now-playing`** (reference)
  - The job is only a few dozen lines, so build is a close alternative
  - Apple Music automation or scripting permission prompts on macOS may need handling
  - Apple Music notification names and the scripting interface can change between macOS versions
  - SpotMenu's last release was 321d ago, so its approach may lag recent macOS changes
- **`global-shortcuts`** (depend)
  - runner-up `soffes/HotKey` flagged `stale`
  - OpenSSF scorecard is only 3.5/10
  - Issues are closed slowly (median ~494d)
  - Requires macOS 10.15+
  - Mostly maintained by one author, so there is some bus-factor risk
- **`app-updater`** (depend)
  - pick `sparkle-project/Sparkle`: license not identified (NOASSERTION), confirm by hand
  - runner-up `chengffei/uptick` is GPL-3.0: reference only, do not copy
  - License not identified by tools (NOASSERTION): confirm it by hand before distributing
  - License findings disagree (NOASSERTION, Zlib): check per-file headers
  - License metadata is NOASSERTION from the API; the BSD-2-Clause detection has only 0.6 confidence, so verify the LICENSE file by hand (Sparkle also bundles third-party components with their own notices)
  - OpenSSF scorecard is low (3.8/10)
  - Sparkle is mostly Objective-C, so the Swift project links a binary framework and must set up EdDSA keys and an appcast
- **`architecture-animation`** (reference)
  - License verdict is uncertain (confidence 0.55; conflict: github-api, github-repo-field, license-file-match, manifest, readme say Apache-2.0; license-file-match says MIT; NOTICE file(s): N): confirm it by hand before copying or adapting
  - License findings disagree (Apache-2.0, MIT): check per-file headers
  - Reading the repo was incomplete (1 error(s)); evidence is partial
  - Archify is a large repo (8.8 MB, mostly JavaScript) with a broad scope, so extracting the relevant approach may take effort
  - Archify's npm package has 0 dependents, so there is little evidence of production use
  - The video-generation parts of both repos may rely on hosted services or paid LLM calls
  - Archify's license confidence is only 0.55, so verify the license before borrowing anything beyond ideas
  - The star counts and growth rates are extremely high, so check them for inflation
- **`mac-ui-automation`** (depend)
  - Requires the macOS Accessibility permission grant, which complicates repeatable or CI recordings
  - Snapshots may contain private desktop content and must stay out of public logs
  - Star growth is very fast (about 73 per day), though authenticity checks look fine
  - The app's own UI must expose a usable accessibility tree, or agent-desktop can't see its elements
- **`screen-recorder`** (adapt)
  - runner-up `wulkano/Kap` flagged `stale`
  - No registry package was found (packages is empty). 'Depend' here means embedding or running the app (part removed by Puzzle)
  - The repo is a large Electron + Rust + Swift app (about 10 MB of source), so it may be hard to use as a library. Adapting parts of it may be needed
  - It is a continuation fork of an archived original project. Long-term maintenance rests on new maintainers
  - Stars grew about 65 per day recently, which suggests a launch spike. Popularity may not reflect lasting adoption
  - no installable package was found for it: the name(s) it uses are private, unpublished or someone else's on crates.io, npm
- **`programmatic-video`** (depend)
  - Reading the repo was incomplete (1 error(s)); evidence is partial
  - Star growth is very fast (about 1,800 per day), though sampled stargazers looked genuine
  - Large framework (75 MB of source) for a job that is mainly concatenating three clips; ffmpeg alone might be enough
  - Adoption signal is weak because packages naming the repo as their source look like republished copies
  - Project is new and changing quickly, so the API may shift

## Cost

| Stage | Searches | Core calls | Other calls | Cached | LLM calls | LLM tokens (in/out) | Seconds |
|---|---|---|---|---|---|---|---|
| pieces | 0 | 0 | 0 | 0 | 1 | 6,404 / 3,564 | 22.0 |
| search | 8 | 0 | 0 | 215 | 0 | 0 / 0 | 16.5 |
| score | 4 | 85 | 33 | 52 | 63 | 259,752 / 107,543 | 228.0 |
| read | 0 | 59 | 16 | 204 | 0 | 0 / 0 | 63.2 |
| decide | 0 | 0 | 0 | 0 | 17 | 152,248 / 9,814 | 29.1 |
| report | 0 | 0 | 0 | 0 | 0 | 0 / 0 | 0.0 |
| verify | 0 | 0 | 0 | 214 | 0 | 0 / 0 | 0.1 |
| **total** | **12** | **144** | **49** | **685** | **81** | **418,404 / 120,921** | **358.8** |

GitHub responses: 9.9 MB raw, trimmed to 236 KB before anything reached a model.

Repo reading pulled about 93,605 tokens of README/LICENSE/manifest/code into context.

## How to read this

- **depend**: install the package; **copy**: vendor the code unchanged and keep its notices; **adapt**: copy then change it, marking the changes; **reference**: study the approach, write our own (clean-room); **build**: nothing fit, write it.
- Scores are weighted sums of parts, each 0–1: fit, health, popularity, adoption, license, authenticity. Gates either remove a candidate (hard) or restrict its modes (soft). Weights live in `config/puzzle.yaml`.
- Licenses come from tools (GitHub's license field, LICENSE text fingerprints, SPDX headers), never from a model's guess. The license consequence assumes the project policy above. Not legal advice.
- Next: `ASSEMBLY.md` is the step-by-step plan for the implementing agent; `THIRD_PARTY_NOTICES.md` and `puzzle-ledger.json` record provenance; `board.html` shows this run as a puzzle board.

## Assembly check

- `screen-recorder`: depend → adapt: no installable package was found for it: the name(s) it uses are private, unpublished or someone else's on crates.io, npm.
- All 5 pypi depend picks resolve together (30 packages, wheels only).

Details: VERIFY.md
