# Puzzle report: music mapper no llm

Run `20261216-004548-music-mapper-no-llm` · 2026-12-16 · plan `examples/pieces/music-mapper.yaml` · search strategy set `puzzle` · policy: MIT, public

**15 pieces: 11 depend · 1 adapt · 3 reference**

Puzzle only checks the Install line. Other text comes from repo owners or an AI model, so don't install a package just because it's named there.

| # | Piece | Size | Decision | Pick | License | Runner-up |
|---|---|---|---|---|---|---|
| `1a` | Turn a codebase into a captioned diagram walkthrough video | big, unusual | **reference** | `tt-a1i/archify` ★ 111k | Apache-2.0 | `ahmedkhaleel2004/gitdiagram` |
| `1b` | Let a coding agent click through and control a desktop app | big, standard | **depend** | `vercel-labs/agent-desktop` ★ 29k | Apache-2.0 | `trycua/cua` |
| `1c` | Record the screen with auto-zoom and export a polished demo video | big, standard | **reference** | `NickeManarin/ScreenToGif` ★ 28k | MS-PL | `alyssaxuu/screenity` |
| `1d` | Join video clips and a title card into one video from code | big, standard | **adapt** | `nexu-io/html-video` ★ 5.0k | Apache-2.0 | `dmtrKovalenko/fframes` |
| `2a` | Query the MusicBrainz API from Python | small, focused | **depend** | `beetbox/beets` ★ 16k | MIT | `metabrainz/picard` |
| `2b` | Read and write audio file tags (ID3, MP4, FLAC) | small, focused | **depend** | `tinytag/tinytag` ★ 843 | MIT | `quodlibet/mutagen` |
| `2c` | Detect a song's tempo (BPM) from audio | big, standard | **depend** | `librosa/librosa` ★ 10k | ISC | `ultralytics/ultralytics` |
| `2d` | Fingerprint audio to find where one song samples another _(central)_ | big, unusual | **reference** | `worldveil/dejavu` ★ 6.8k | MIT | `AddictedCS/soundfingerprinting` |
| `2e` | Fuzzy-match artist and track names across sources | small, focused | **depend** | `rapidfuzz/RapidFuzz` ★ 4.2k | MIT | `seatgeek/thefuzz` |
| `2f` | Reference design: a music library manager that tags from MusicBrainz | big, standard | **depend** | `beetbox/beets` ★ 16k | MIT | `metabrainz/picard` |
| `3a` | Pull accent colors from album artwork | small, focused | **depend** | `Achno/gowall` ★ 2.3k | MIT | `pixelogik/ColorCube` |
| `3b` | Interactive graph view of artist and sample relationships | big, standard | **depend** | `cosmosgl/graph` ★ 1.3k | MIT | `vasturiano/3d-force-graph` |
| `3c` | Auto-update a Mac app shipped outside the App Store | big, standard | **depend** | `sparkle-project/Sparkle` ★ 10k | NOASSERTION | `electron-userland/electron-builder` |
| `3d` | User-set global keyboard shortcuts in a Mac app | small, focused | **depend** | `sindresorhus/KeyboardShortcuts` ★ 2.7k | MIT | `soffes/HotKey` |
| `3e` | Read what's playing in Apple Music on macOS | small, focused | **depend** | `elysia395/dsh-wallpaper-engine` ★ 9.9k | MIT | `HarshilShah/DeckTransition` |

## Pieces

### `1a` · Turn a codebase into a captioned diagram walkthrough video

_big, unusual_

Why it matters: The launch video needs an architecture explainer without hand-drawn diagrams.

**Decision: REFERENCE** · `tt-a1i/archify` (★ 111k, Apache-2.0) · confidence 0.69 · decided by rules

Reference tt-a1i/archify (score 0.61, fit 0.78) for a big, unusual piece (few direct matches). Rule: big unusual -&gt; reference: study the top 2+ repos, then build our own. Permissive: depend, copy or adapt, keeping the copyright and license notice. The license verdict is uncertain (confidence 0.55 &lt; 0.6), so copy/adapt wait until it is confirmed by hand. Depend is off: no installable package was found for it: the name(s) it uses are private, unpublished or someone else's on npm. Study tt-a1i/archify and ahmedkhaleel2004/gitdiagram side by side before designing ours. Runner-up: ahmedkhaleel2004/gitdiagram (0.55).

**License consequence:** Apache-2.0 (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we reference: Write our own code; do not paste or closely paraphrase the source.

**Obligations:** Clean-room: study tt-a1i/archify for the approach only; write our own code and do not paste or closely paraphrase it.

**Risks:**
- License verdict is uncertain (confidence 0.55; conflict: github-api, github-repo-field, license-file-match, manifest, readme say Apache-2.0; license-file-match says MIT; NOTICE file(s): N): confirm it by hand before copying or adapting.
- License findings disagree (Apache-2.0, MIT): check per-file headers.
- Reading the repo was incomplete (1 error(s)); evidence is partial.

**Why the pick scored 0.609:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.78 | 0.35 | lexical 0.72 (matched codebas, diagram, architectur, visualizat, video, walkthrough); search rank #2 -&gt; 0.87 |
| health | 1.00 | 0.2 | last push 0d ago; 114 contributors; issues closed in ~4d (median of 8); latest release 10d ago |
| popularity | 1.00 | 0.15 | 111,034 stars, above the 5,000 floor for this size |
| adoption | 0.29 | 0.1 | 0 dependents of the npm package deps.dev links to it |
| license | 1.00 | 0.1 | Apache-2.0 (permissive): Permissive: depend, copy or adapt, keeping the copyright and license notice. |
| authenticity | 1.00 | 0.1 | last 140 stars over 0.22 days (618.73/day, peak window 0.3x), 12 forks in the same feed; 0/8 sampled stargazers are new empty accounts |

**Runner-up:** `ahmedkhaleel2004/gitdiagram` (★ 20k, MIT), score 0.546

**Also considered:**
- `CodeBoarding/CodeBoarding`: ★ 2.7k, MIT, score 0.289, `below-floor`. Interactive architecture diagrams for codebases
- `oh-my-mermaid/oh-my-mermaid`: ★ 3.5k, MIT, score 0.205, `below-floor`. Turn complex codebases into clear, navigable architecture diagrams with Claude Code.
- `dyatko/arkit`: ★ 973, MIT, score 0.174, `below-floor`. JavaScript architecture diagrams and dependency graphs
- `unslop-xyz/noodles`: ★ 1.4k, MIT, score 0.099, `below-floor`. Your codebase was probably AI-generated. Get a better handle on it. Noodles creates inter…
- `mingrammer/diagrams`: ★ 43k, MIT, score 0.084. :art: Diagram as Code for prototyping cloud system architectures
- `alexanderop/walkthrough`: ★ 157, no license, score 0.081, `no-license`, `below-floor`. A Claude Code skill that generates interactive HTML walkthroughs with clickable Mermaid d…
- `ArcadeAI/blueprint-mcp`: ★ 734, no license, score 0.076, `no-license`, `below-floor`. Diagram generation for understanding codebases and system architecture using Nano Banana…
- `admica/FileScopeMCP`: ★ 300, NOASSERTION, score 0.054, `license-unclear`, `below-floor`. Analyzes your codebase identifying important files based on dependency relationships. Gen…
- `jesse-r-s-hines/CodeBaseRelationshipVisualizer`: ★ 15, GPL-3.0, score 0.053, `gpl`, `below-floor`, `dead`. A VSCode extension to display relationships between files in a codebase, overlaid on a ci…
- `algorithm-visualizer/algorithm-visualizer`: ★ 50k, MIT, score 0.050, `stale`. :fireworks:Interactive Online Platform that Visualizes Algorithms from Code

### `1b` · Let a coding agent click through and control a desktop app

_big, standard_

Why it matters: Repeatable app recordings instead of manual takes.

**Decision: DEPEND** · `vercel-labs/agent-desktop` (★ 29k, Apache-2.0) · confidence 0.66 · decided by rules

Depend on vercel-labs/agent-desktop (score 0.56, fit 0.76) for a big, standard piece (an obvious leader usually exists). Rule: big standard -&gt; depend on the leader whole; copying parts out drags tied-together code. Permissive: depend, copy or adapt, keeping the copyright and license notice. Install: npm i agent-desktop. Runner-up: trycua/cua (0.50).

Install: `npm i agent-desktop`

**License consequence:** Apache-2.0 (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we depend: Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing. Apache-2.0: carry the upstream NOTICE file if it has one; state changes.

**Obligations:** Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing. Apache-2.0: carry the upstream NOTICE file if it has one; state changes.

**Why the pick scored 0.561:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.76 | 0.35 | lexical 0.59 (matched comput, desktop, automat, agent); search rank #1 -&gt; 1.00 |
| health | 0.86 | 0.2 | last push 0d ago; 10 contributors; issues closed in ~21d (median of 5); latest release 6d ago |
| popularity | 0.88 | 0.15 | 29,089 stars, above the 5,000 floor for this size |
| adoption | 0.50 | 0.1 | no deps.dev record for this repo (neutral, not a penalty) |
| license | 1.00 | 0.1 | Apache-2.0 (permissive): Permissive: depend, copy or adapt, keeping the copyright and license notice. |
| authenticity | 1.00 | 0.1 | last 133 stars over 1.79 days (73.56/day, peak window 2x), 16 forks in the same feed; 1/8 sampled stargazers are new empty accounts |

**Runner-up:** `trycua/cua` (★ 36k, MIT), score 0.502

**Also considered:**
- `iFurySt/open-computer-use`: ★ 3.3k, MIT, score 0.359, `below-floor`. 👾 Open Computer Use – Open-Source Alternative to Codex Computer Use
- `NanmiCoder/cc-haha`: ★ 16k, NOASSERTION, score 0.194, `license-unclear`. 本地优先的跨平台 Claude Code / AI Agent 桌面工作台：多 Agent 协作、Git Worktree、代码 Diff、技能市场、多模型、Computer U…
- `octalmage/robotjs`: ★ 13k, MIT, score 0.184. Node.js Desktop Automation.
- `flameshot-org/flameshot`: ★ 32k, GPL-3.0, score 0.182, `gpl`. Powerful yet simple to use screenshot software :desktop_computer: :camera_flash:
- `browser-use/browser-use`: ★ 124k, MIT, score 0.164. Stealth browser infrastructure for AI agents. 90.5% through bot walls on Stealth Bench V2…
- `e2b-dev/open-computer-use`: ★ 2.4k, Apache-2.0, score 0.158, `below-floor`. AI computer use powered by open source LLMs and E2B Desktop Sandbox
- `google-gemini/computer-use-preview`: ★ 3.3k, Apache-2.0, score 0.120, `below-floor`
- `alandtse/alexa_media_player`: ★ 2.0k, Apache-2.0, score 0.106, `below-floor`. This is a custom component to allow control of Amazon Alexa devices in Home Assistant usi…
- `custom-components/places`: ★ 225, GPL-3.0, score 0.028, `gpl`, `below-floor`. Component to integrate with OpenStreetMap Reverse Geocode (places)

### `1c` · Record the screen with auto-zoom and export a polished demo video

_big, standard · needs `1b`_

Why it matters: Captures the agent-driven walkthrough with zoom into the action.

**Decision: REFERENCE** · `NickeManarin/ScreenToGif` (★ 28k, MS-PL) · confidence 0.58 · decided by rules

Reference NickeManarin/ScreenToGif (score 0.39, fit 0.62) for a big, standard piece (an obvious leader usually exists). Rule: big standard -&gt; depend on the leader whole; copying parts out drags tied-together code. Weak copyleft (LGPL/MPL): fine as a dependency; copying its code in pulls those files under its terms, so copy/adapt is off by default. Depend is off: no installable package was found for it. Runner-up: alyssaxuu/screenity (0.34).

**License consequence:** MS-PL (weak_copyleft; project license MIT, public). Weak copyleft (LGPL/MPL): fine as a dependency; copying its code in pulls those files under its terms, so copy/adapt is off by default. If we reference: Write our own code; do not paste or closely paraphrase the source.

**Obligations:** Clean-room: study NickeManarin/ScreenToGif for the approach only; write our own code and do not paste or closely paraphrase it.

**Why the pick scored 0.392:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.62 | 0.35 | lexical 0.36 (matched screen, record, video); search rank #1 -&gt; 1.00 |
| health | 0.97 | 0.2 | last push 3d ago; 121 contributors; issues closed in ~12d (median of 15); latest release 140d ago |
| popularity | 0.87 | 0.15 | 28,090 stars, above the 5,000 floor for this size |
| adoption | 0.32 | 0.1 | OpenSSF scorecard 3.3/10; no registry package built from this repo |
| license | 0.65 | 0.1 | MS-PL (weak_copyleft): Weak copyleft (LGPL/MPL): fine as a dependency; copying its code in pulls those files under its terms, so copy/adapt is off by default. |
| authenticity | 1.00 | 0.1 | last 144 stars over 22.57 days (6.34/day, peak window 2.5x), 21 forks in the same feed; 0/8 sampled stargazers are new empty accounts |

**Runner-up:** `alyssaxuu/screenity` (★ 19k, GPL-3.0), score 0.338

**Also considered:**
- `wulkano/Kap`: ★ 19k, MIT, score 0.326, `stale`. An open-source screen recorder built with web technology
- `CapSoftware/Cap`: ★ 27k, NOASSERTION, score 0.208, `license-unclear`. Open source Loom alternative. Beautiful, shareable screen recordings.
- `obsproject/obs-studio`: ★ 81k, GPL-2.0, score 0.181, `gpl`. OBS Studio - Free and open source software for live streaming and screen recording
- `lihaoyun6/QuickRecorder`: ★ 8.9k, AGPL-3.0, score 0.155, `gpl`, `agpl`, `stale`. A lightweight screen recorder based on ScreenCapture Kit for macOS / 基于 ScreenCapture Kit…
- `xushengfeng/eSearch`: ★ 7.6k, GPL-3.0, score 0.145, `gpl`. 截屏 离线OCR 搜索翻译 以图搜图 贴图 录屏 万向滚动截屏 屏幕翻译 Screenshot Offline OCR Search Translate Search for p…
- `ShareX/ShareX`: ★ 42k, GPL-3.0, score 0.136, `gpl`. ShareX is a free and open-source application that enables users to capture or record any…
- `yrom/ScreenRecorder`: ★ 1.9k, no license, score 0.108, `no-license`, `below-floor`, `dead`. Implement screen capture without root on Android 5.0+ by using MediaProjectionManager, Vi…
- `myrao/ScreenRecorder`: ★ 503, no license, score 0.087, `no-license`, `below-floor`, `dead`. A demo of Android screen recorder, no root but SDK version should more than Android 5.0 A…
- `phw/peek`: ★ 11k, GPL-3.0, score 0.126, ineligible, `gpl`. Simple animated GIF screen recorder with an easy to use interface

### `1d` · Join video clips and a title card into one video from code

_big, standard · needs `1a`, `1c`_

Why it matters: Lets the demo be regenerated when the app changes.

**Decision: ADAPT** · `nexu-io/html-video` (★ 5.0k, Apache-2.0) · confidence 0.51 · decided by rules

Adapt nexu-io/html-video (score 0.35, fit 0.60) for a big, standard piece (an obvious leader usually exists). Rule: big standard -&gt; depend on the leader whole; copying parts out drags tied-together code. Permissive: depend, copy or adapt, keeping the copyright and license notice. Depend is off: no installable package was found for it: the name(s) it uses are private, unpublished or someone else's on npm. About 577 KB of source at ae9a8cd. Runner-up: dmtrKovalenko/fframes (0.34).

**License consequence:** Apache-2.0 (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we adapt: Keep the original copyright line and license text with the copied files. Mark the files as modified (header comment with date and what changed). Apache-2.0: carry the upstream NOTICE file if it has one; state changes.

**Obligations:** Keep the original copyright line and license text with the copied files. Mark the files as modified (header comment with date and what changed). Apache-2.0: carry the upstream NOTICE file if it has one; state changes.

**Why the pick scored 0.349:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.60 | 0.35 | lexical 0.41 (matched programmatic, video); search rank #2 -&gt; 0.88 |
| health | 0.82 | 0.2 | last push 29d ago; 10 contributors; issues closed in ~1d (median of 8); no GitHub releases; n/a (neutral): release |
| popularity | 0.50 | 0.15 | 5,029 stars, above the 5,000 floor for this size |
| adoption | 0.50 | 0.1 | no deps.dev record for this repo (neutral, not a penalty) |
| license | 1.00 | 0.1 | Apache-2.0 (permissive): Permissive: depend, copy or adapt, keeping the copyright and license notice. |
| authenticity | 1.00 | 0.1 | last 145 stars over 22.38 days (6.44/day, peak window 5.5x), 28 forks in the same feed; 0/8 sampled stargazers are new empty accounts |

**Runner-up:** `dmtrKovalenko/fframes` (★ 7.2k, MIT), score 0.345

**Also considered:**
- `remotion-dev/remotion`: ★ 80k, NOASSERTION, score 0.263, `license-unclear`. 🎥 Make videos programmatically with React
- `ybouane/VideoFlow`: ★ 174, Apache-2.0, score 0.190, `below-floor`. Programmatic video for the web. Define videos with a fluent TypeScript API, compile them…
- `Zulko/moviepy`: ★ 15k, MIT, score 0.186. Video editing with Python
- `0xS4N4TG/kinetograph`: ★ 581, Apache-2.0, score 0.139, `below-floor`. A blazingly fast programmatic video engine, made for agents.
- `heygen-com/hyperframes`: ★ 107k, Apache-2.0, score 0.136. Open-source AI video editor: edit your own footage, or create and remake any video with C…
- `robbyant-research/CoDeF`: ★ 4.8k, NOASSERTION, score 0.095, `license-unclear`, `below-floor`, `stale`. \[CVPR'24 Highlight\] Official PyTorch implementation of CoDeF: Content Deformation Fields…
- `wshuyi/remotion-video-skill`: ★ 496, no license, score 0.092, `no-license`, `below-floor`. A Claude Code Skill for creating programmatic videos with Remotion framework
- `RiotGames/leaguedirector`: ★ 1.0k, Apache-2.0, score 0.079, `below-floor`. League Director is a tool for staging and recording videos from League of Legends replays
- `jhartquist/claude-remotion-kickstart`: ★ 125, MIT, score 0.114, ineligible, `below-floor`. Create videos programmatically with Claude Code and Remotion

### `2a` · Query the MusicBrainz API from Python

_small, focused · python · needs `2e`_

Why it matters: Source of recordings, credits and sample relationships.

**Decision: DEPEND** · `beetbox/beets` (★ 16k, MIT) · confidence 0.40 · decided by rules

Depend on beetbox/beets (score 0.49, fit 0.66) for a small, focused piece (one job, readable in full). Rule: small focused and a maintained package exists -&gt; depend. Permissive: depend, copy or adapt, keeping the copyright and license notice. Install: uv add beets. Runner-up: metabrainz/picard (0.27).

Install: `uv add beets`

**License consequence:** MIT (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we depend: Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing. Transitively pulls in mutagen 1.48.1, unidecode 1.4.0 (copyleft/source-available): check these before distributing.

**Obligations:** Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Risks:**
- Known vulnerabilities (OSV): pypi:beets PYSEC-2026-2397 / CVE-2026-42052: beets has a Cross-site Scripting vulnerabilit, pypi:beets GHSA-3gxm-wfjx-m847 / CVE-2026-42052: beets has a Cross-site Scripting vulnerab
- pulls in mutagen 1.48.1, unidecode 1.4.0 (copyleft/source-available)

**Why the pick scored 0.487:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.66 | 0.35 | lexical 0.43 (matched musicbrainz, music, brainz); search rank #1 -&gt; 1.00 |
| health | 0.88 | 0.2 | last push 2d ago; 821 contributors; issues closed in ~177d (median of 11); latest release 10d ago |
| popularity | 1.00 | 0.15 | 16,087 stars, above the 500 floor for this size |
| adoption | 0.69 | 0.1 | 83 dependents of the PyPI package deps.dev links to it; OpenSSF scorecard 5.8/10 |
| license | 1.00 | 0.1 | MIT (permissive): Permissive: depend, copy or adapt, keeping the copyright and license notice. |
| authenticity | 1.00 | 0.1 | last 41 stars over 7.96 days (5.03/day, peak window 1.8x), 11 forks in the same feed; 0/8 sampled stargazers are new empty accounts |

**Runner-up:** `metabrainz/picard` (★ 5.4k, GPL-2.0-or-later), score 0.265

**Also considered:**
- `DevMatei/make-a-wrapped`: ★ 254, AGPL-3.0-only, score 0.198, `gpl`, `agpl`, `below-floor`. A Spotify Wrapped clone using ListenBrainz, Last.fm and Navidrome instead as a source!
- `Julian/txmusicbrainz`: ★ 0, MIT, score 0.139, `below-floor`, `dead`. Twisted client for the MusicBrainz JSON API
- `alastair/python-musicbrainzngs`: ★ 296, NOASSERTION, score 0.129, `license-unclear`, `below-floor`, `stale`. Python bindings for Musicbrainz' NGS webservice
- `pydantic/httpx2`: ★ 1.7k, BSD-3-Clause, score 0.106. A next generation HTTP client for Python. 🦋
- `TheWicklowWolf/Lidify`: ★ 616, MIT, score 0.095. Music discovery tool that provides recommendations based on selected Lidarr artists, usin…
- `metabrainz/mbdata`: ★ 115, MIT, score 0.078, `below-floor`. MusicBrainz SQLAlchemy Models
- `metabrainz/picard-plugins`: ★ 180, no license, score 0.062, `no-license`, `below-floor`. Picard plugins: use 1.0 branch for Picard &lt; 2.0 (python 2/Qt4) and 2.0 branch for Picard…
- `lalinsky/musicbrainz-bot`: ★ 45, no license, score 0.059, `no-license`, `below-floor`, `dead`
- `metabrainz/mbspotify`: ★ 68, GPL-2.0, score 0.074, ineligible, `gpl`, `below-floor`, `dead`. MusicBrainz Spotify integration hack for SF Music Hack Day 2014

### `2b` · Read and write audio file tags (ID3, MP4, FLAC)

_small, focused · python_

Why it matters: Reads the library and writes corrected tags back.

**Decision: DEPEND** · `tinytag/tinytag` (★ 843, MIT) · confidence 0.63 · decided by rules

Depend on tinytag/tinytag (score 0.58, fit 0.75) for a small, focused piece (one job, readable in full). Rule: small focused and a maintained package exists -&gt; depend. Permissive: depend, copy or adapt, keeping the copyright and license notice. Install: uv add tinytag. Runner-up: quodlibet/mutagen (0.55).

Install: `uv add tinytag`

**License consequence:** MIT (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we depend: Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Obligations:** Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Risks:**
- Known vulnerabilities (OSV): pypi:tinytag GHSA-24cc-9352-h2pg / CVE-2026-104266: tinytag: Infinite loop when parsing ce, pypi:tinytag PYSEC-2026-3386 / CVE-2026-32889: Denial of service via non-terminating SYLT , pypi:tinytag GHSA-f4rq-2259-hv29 / CVE-2026-32889: Denial of service via non-terminating S

**Why the pick scored 0.575:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.75 | 0.35 | lexical 0.61 (matched audio, tag, music, read, file, flac); search rank #2 -&gt; 0.97 |
| health | 1.00 | 0.2 | last push 3d ago; 28 contributors; issues closed in ~2d (median of 5); latest release 3d ago |
| popularity | 0.61 | 0.15 | 843 stars, above the 500 floor for this size |
| adoption | 1.00 | 0.1 | 1,537 dependents of the PyPI package deps.dev links to it |
| license | 1.00 | 0.1 | MIT (permissive): Permissive: depend, copy or adapt, keeping the copyright and license notice. |
| authenticity | 0.80 | 0.1 | stargazer dates unavailable; 0.126 forks per star looks normal (weak check) (only 2 stars in the recent events feed) |

**Runner-up:** `quodlibet/mutagen` (★ 2.0k, GPL-2.0-or-later), score 0.549

**Also considered:**
- `NeptuneHub/AudioMuse-AI`: ★ 3.1k, AGPL-3.0, score 0.248, `gpl`, `agpl`. AudioMuse-AI uses sonic analysis to rediscover forgotten songs, uncover hidden connection…
- `thebigmunch/audio-metadata`: ★ 61, MIT, score 0.203, `below-floor`, `dead`. A library for reading and, in the future, writing audio metadata. https://audio-metadata.…
- `metabrainz/picard`: ★ 5.4k, GPL-2.0-or-later, score 0.199, `gpl`. Picard is a cross-platform music tagger powered by the MusicBrainz database
- `librosa/librosa`: ★ 10k, ISC, score 0.146. Python library for audio and music analysis
- `wiltodelta/remove-ai-watermarks`: ★ 6.8k, Apache-2.0, score 0.139. Remove visible and invisible AI watermarks from images and video, clean supported audio w…
- `zanllp/infinite-image-browsing`: ★ 1.4k, MIT, score 0.132. A full-featured image/video management app with AI-powered organization and semantic sear…
- `bbye98/minim`: ★ 112, GPL-3.0, score 0.120, `gpl`, `below-floor`. A collection of music service (Deezer, Discogs, iTunes, Musixmatch, Qobuz, Spotify, TIDAL…
- `supermihi/pytaglib`: ★ 205, GPL-3.0, score 0.109, `gpl`, `below-floor`. Python audio tagging library
- `macr0dev/Audiobooks.bundle`: ★ 612, no license, score 0.097, `no-license`, `dead`. Plex metadata scraper for Audiobooks
- `puddletag/puddletag`: ★ 667, NOASSERTION, score 0.094, `license-unclear`. Powerful, simple, audio tag editor for GNU/Linux
- `robbeofficial/spotifyripper`: ★ 662, no license, score 0.072, `no-license`, `dead`. small ripper script for spotify (rips playlists to mp3 and includes ID3 tags and album co…

### `2c` · Detect a song's tempo (BPM) from audio

_big, standard · python_

Why it matters: Tags often lack BPM; the "same tempo" edges need it.

**Decision: DEPEND** · `librosa/librosa` (★ 10k, ISC) · confidence 0.77 · decided by rules

Depend on librosa/librosa (score 0.48, fit 0.69) for a big, standard piece (an obvious leader usually exists). Rule: big standard -&gt; depend on the leader whole; copying parts out drags tied-together code. Permissive: depend, copy or adapt, keeping the copyright and license notice. Install: uv add librosa. Runner-up: ultralytics/ultralytics (0.27).

Install: `uv add librosa`

**License consequence:** ISC (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we depend: Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Obligations:** Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Why the pick scored 0.482:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.69 | 0.35 | lexical 0.54 (matched music, analysis, audio); search rank #2 -&gt; 0.90 |
| health | 0.89 | 0.2 | last push 0d ago; 155 contributors; issues closed in ~148d (median of 5); latest release 2d ago |
| popularity | 0.65 | 0.15 | 10,127 stars, above the 5,000 floor for this size |
| adoption | 0.76 | 0.1 | 427 dependents of the PyPI package deps.dev links to it; OpenSSF scorecard 3.9/10 |
| license | 1.00 | 0.1 | ISC (permissive): Permissive: depend, copy or adapt, keeping the copyright and license notice. |
| authenticity | 1.00 | 0.1 | last 145 stars over 3.05 days (47.29/day, peak window 3.3x), 33 forks in the same feed; 0/8 sampled stargazers are new empty accounts |

**Runner-up:** `ultralytics/ultralytics` (★ 64k, AGPL-3.0), score 0.269

**Also considered:**
- `beetbox/beets`: ★ 16k, MIT, score 0.226. music library manager and MusicBrainz tagger
- `Music-and-Culture-Technology-Lab/omnizart`: ★ 2.0k, MIT, score 0.220, `below-floor`. Omniscient Mozart, being able to transcribe everything in the music, including vocal, dru…
- `scaperot/the-BPM-detector-python`: ★ 257, no license, score 0.205, `no-license`, `below-floor`, `dead`. BPM detection for audio files (currently just .wav). Takes in the whole file, and prints…
- `RVC-Project/Retrieval-based-Voice-Conversion-WebUI`: ★ 40k, MIT, score 0.189. Easily train a good VC model with voice data &lt;= 10 mins!
- `google-deepmind/Temporal-3D-Pose-Kinetics`: ★ 223, Apache-2.0, score 0.151, `below-floor`, `stale`. Exploiting temporal context for 3D human pose estimation in the wild: 3D poses for the Ki…
- `olivesgatech/Estimation-of-acoustic-impedance-from-seismic-data-using-temporal-convolutional-network`: ★ 52, MIT, score 0.129, `below-floor`, `dead`. The repository has the PyTorch codes to reproduce the results for our recently accepted p…
- `jtlicardo/bpmn-assistant`: ★ 183, MIT, score 0.115, `below-floor`. LLM-powered assistant for creating, editing, and interpreting business process diagrams
- `pyNLSE/bpm`: ★ 44, no license, score 0.084, `no-license`, `below-floor`, `dead`. A simple Python-based open source software library for the numerical simulation of the li…
- `KrzyHonk/bpmn-python`: ★ 80, GPL-3.0, score 0.060, `gpl`, `below-floor`, `stale`. Project for creating a Python library that allows to import/export BPMN diagram (as an XM…
- `Gervasiolab/OpenBPMD`: ★ 91, MIT, score 0.055, `below-floor`, `dead`

### `2d` · Fingerprint audio to find where one song samples another

_big, unusual · python · needs `2b` · central piece_

Why it matters: The novel core of Music Mapper; most sample relations are not in MusicBrainz.

**Decision: REFERENCE** · `worldveil/dejavu` (★ 6.8k, MIT) · confidence 0.55 · decided by rules

Reference worldveil/dejavu (score 0.31, fit 0.64) for a big, unusual piece (few direct matches). Rule: big unusual -&gt; reference: study the top 2+ repos, then build our own; central/novel piece -&gt; lean reference: own the core, learn from others. Permissive: depend, copy or adapt, keeping the copyright and license notice. Depend is off: no installable package was found for it. Study worldveil/dejavu and AddictedCS/soundfingerprinting side by side before designing ours. Runner-up: AddictedCS/soundfingerprinting (0.25).

**License consequence:** MIT (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we reference: Write our own code; do not paste or closely paraphrase the source.

**Obligations:** Clean-room: study worldveil/dejavu for the approach only; write our own code and do not paste or closely paraphrase it.

**Risks:**
- No recent pushes: may be unmaintained; check open issues before relying on it.

**Why the pick scored 0.310:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.64 | 0.35 | lexical 0.39 (matched audio, fingerprint, recognit); search rank #1 -&gt; 1.00 |
| health | 0.52 | 0.2 | last push 967d ago; 23 contributors; issues closed in ~26d (median of 22); no GitHub releases; n/a (neutral): release |
| popularity | 0.57 | 0.15 | 6,795 stars, above the 5,000 floor for this size |
| adoption | 0.29 | 0.1 | OpenSSF scorecard 2.9/10; packages naming this repo as source do not match its name (likely republished copies) |
| license | 1.00 | 0.1 | MIT (permissive): Permissive: depend, copy or adapt, keeping the copyright and license notice. |
| authenticity | 0.80 | 0.1 | stargazer dates unavailable; 0.215 forks per star looks normal (weak check) (only 11 stars in the recent events feed) |

Caveats on the pick: flag `stale`.

**Runner-up:** `AddictedCS/soundfingerprinting` (★ 1.0k, MIT), score 0.254; 1,046 stars vs 5,000 floor for big_unusual; under 0.25x the floor, so not as a dependency

**Also considered:**
- `modelscope/FunASR`: ★ 21k, MIT, score 0.211. Open-source speech recognition toolkit for training, inference, streaming ASR, VAD, punct…
- `fingerprintjs/fingerprintjs`: ★ 29k, MIT, score 0.160. The most advanced free and open-source browser fingerprinting library
- `AhmadHassan-BTed/NaSuno-SongHumanizer`: ★ 5.9k, MIT, score 0.139. AI audio watermark removal & forensic anti-attribution toolkit. Neutralizes Suno, Udio, a…
- `huggingface/transformers`: ★ 170k, Apache-2.0, score 0.129. 🤗 Transformers: the model-definition framework for state-of-the-art machine learning mode…
- `JorenSix/Olaf`: ★ 431, AGPL-3.0, score 0.127, `gpl`, `agpl`, `below-floor`. Olaf: Overly Lightweight Acoustic Fingerprinting is a portable acoustic fingerprinting sy…
- `acoustid/chromaprint`: ★ 1.5k, NOASSERTION, score 0.113, `license-unclear`, `below-floor`. C library for generating audio fingerprints used by AcoustID
- `dpwe/audfprint`: ★ 627, MIT, score 0.097, `below-floor`, `dead`. Landmark-based audio fingerprinting
- `JiahuiYu/audio_recognition`: ★ 167, no license, score 0.091, `no-license`, `below-floor`, `dead`. Audio fingerprinting and recognition in C++
- `huggingface/diffusers`: ★ 35k, Apache-2.0, score 0.070. 🤗 Diffusers: State-of-the-art diffusion models for image, video, and audio generation in…
- `Uberi/speech_recognition`: ★ 9.0k, BSD-3-Clause, score 0.063. Speech recognition module for Python, supporting several engines and APIs, online and off…
- `sbousseaden/PCAP-ATTACK`: ★ 379, no license, score 0.036, `no-license`, `below-floor`, `dead`. PCAP Samples for Different Post Exploitation Techniques
- `adblockradio/stream-audio-fingerprint`: ★ 780, MPL-2.0, score 0.083, ineligible, `below-floor`, `dead`. Audio landmark fingerprinting as a Node Stream module

### `2e` · Fuzzy-match artist and track names across sources

_small, focused · python_

Why it matters: Lines up local tags with MusicBrainz names before trusting a match.

**Decision: DEPEND** · `rapidfuzz/RapidFuzz` (★ 4.2k, MIT) · confidence 0.82 · decided by rules

Depend on rapidfuzz/RapidFuzz (score 0.60, fit 0.77) for a small, focused piece (one job, readable in full). Rule: small focused and a maintained package exists -&gt; depend. Permissive: depend, copy or adapt, keeping the copyright and license notice. Install: uv add RapidFuzz. Runner-up: seatgeek/thefuzz (0.33).

Install: `uv add RapidFuzz`

**License consequence:** MIT (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we depend: Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Obligations:** Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Why the pick scored 0.601:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.77 | 0.35 | lexical 0.61 (matched fuzzy, match, string); search rank #1 -&gt; 1.00 |
| health | 0.84 | 0.2 | last push 0d ago; 58 contributors; issues closed in ~1201d (median of 14); latest release 15d ago |
| popularity | 0.96 | 0.15 | 4,246 stars, above the 500 floor for this size |
| adoption | 0.87 | 0.1 | 5,374 dependents of the PyPI package deps.dev links to it; OpenSSF scorecard 5.6/10 |
| license | 1.00 | 0.1 | MIT (permissive): Permissive: depend, copy or adapt, keeping the copyright and license notice. |
| authenticity | 0.80 | 0.1 | stargazer dates unavailable; 0.050 forks per star looks normal (weak check) (only 6 stars in the recent events feed) |

**Runner-up:** `seatgeek/thefuzz` (★ 3.7k, MIT), score 0.332

**Also considered:**
- `MaartenGr/PolyFuzz`: ★ 805, MIT, score 0.297. Fuzzy string matching, grouping, and evaluation.
- `dedupeio/dedupe`: ★ 4.5k, MIT, score 0.223. :id: A python library for accurate and scalable fuzzy matching, record deduplication and…
- `Christopher-Thornton/hmni`: ★ 270, MIT, score 0.140, `below-floor`, `stale`. 📛 Fuzzy Name Matching with Machine Learning
- `moj-analytical-services/splink`: ★ 2.6k, MIT, score 0.117. Fast, accurate and scalable probabilistic data linkage with support for multiple SQL back…
- `gandersen101/spaczz`: ★ 259, MIT, score 0.112, `below-floor`, `stale`. Fuzzy matching and more functionality for spaCy.
- `axiak/fuzzyset`: ★ 233, no license, score 0.100, `no-license`, `below-floor`, `stale`. A simple fuzzy matching set for python strings
- `anhaidgroup/py_stringsimjoin`: ★ 37, BSD-3-Clause, score 0.088, `below-floor`, `stale`. Scalable String Similarity Joins in Python
- `databricks-industry-solutions/fuzzy-item-matching`: ★ 12, NOASSERTION, score 0.073, `license-unclear`, `below-floor`, `dead`. Use machine learning and the Databricks Lakehouse Platform for product matching that can…
- `seatgeek/fuzzywuzzy`: ★ 9.2k, GPL-2.0, score 0.293, ineligible, `gpl`, `dead`. Fuzzy String Matching in Python
- `google/unisim`: ★ 149, MIT, score 0.099, ineligible, `below-floor`, `stale`. UniSim is a package for efficient similarity computation, fuzzy matching, and clustering…

### `2f` · Reference design: a music library manager that tags from MusicBrainz

_big, standard · python_

Why it matters: Learn import, matching-confidence and plugin design before building ours.

**Decision: DEPEND** · `beetbox/beets` (★ 16k, MIT) · confidence 0.40 · decided by rules

Depend on beetbox/beets (score 0.60, fit 0.79) for a big, standard piece (an obvious leader usually exists). Rule: big standard -&gt; depend on the leader whole; copying parts out drags tied-together code. Permissive: depend, copy or adapt, keeping the copyright and license notice. Install: uv add beets. Runner-up: metabrainz/picard (0.25).

Install: `uv add beets`

**License consequence:** MIT (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we depend: Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing. Transitively pulls in mutagen 1.48.1, unidecode 1.4.0 (copyleft/source-available): check these before distributing.

**Obligations:** Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Risks:**
- Known vulnerabilities (OSV): pypi:beets PYSEC-2026-2397 / CVE-2026-42052: beets has a Cross-site Scripting vulnerabilit, pypi:beets GHSA-3gxm-wfjx-m847 / CVE-2026-42052: beets has a Cross-site Scripting vulnerab
- pulls in mutagen 1.48.1, unidecode 1.4.0 (copyleft/source-available)

**Why the pick scored 0.601:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.79 | 0.35 | lexical 0.65 (matched music, tag, manag, musicbrainz, brainz); search rank #1 -&gt; 1.00 |
| health | 0.88 | 0.2 | last push 2d ago; 821 contributors; issues closed in ~177d (median of 11); latest release 10d ago |
| popularity | 0.75 | 0.15 | 16,087 stars, above the 5,000 floor for this size |
| adoption | 0.69 | 0.1 | 83 dependents of the PyPI package deps.dev links to it; OpenSSF scorecard 5.8/10 |
| license | 1.00 | 0.1 | MIT (permissive): Permissive: depend, copy or adapt, keeping the copyright and license notice. |
| authenticity | 1.00 | 0.1 | last 41 stars over 7.96 days (5.03/day, peak window 1.8x), 11 forks in the same feed; 0/8 sampled stargazers are new empty accounts |

**Runner-up:** `metabrainz/picard` (★ 5.4k, GPL-2.0-or-later), score 0.248

**Also considered:**
- `Marekkon5/onetagger`: ★ 1.1k, GPL-3.0, score 0.106, `gpl`, `below-floor`. Music tagger for Windows, MacOS and Linux with Beatport, Discogs, Musicbrainz, Spotify, T…
- `quodlibet/quodlibet`: ★ 1.8k, GPL-2.0, score 0.098, `gpl`, `below-floor`. Music player and music library manager for Linux, Windows, and macOS
- `chrisle/rbxport`: ★ 470, NOASSERTION, score 0.086, `license-unclear`, `below-floor`. A focused music library manager inspired by rekordbox, with USB export and PRO DJ LINK. B…
- `keunwoochoi/music-auto_tagging-keras`: ★ 609, MIT, score 0.070, `below-floor`, `dead`. Music auto-tagging models and trained weights in keras/theano
- `librosa/librosa`: ★ 10k, ISC, score 0.066. Python library for audio and music analysis
- `NickvisionApps/Tagger`: ★ 320, MIT, score 0.063, `below-floor`, `stale`. Tag your music
- `kitao/pyxel`: ★ 19k, NOASSERTION, score 0.011, `license-unclear`. A retro game engine for Python
- `Bilalh/Tagger`: ★ 183, no license, score 0.057, ineligible, `no-license`, `below-floor`, `dead`. Tagger music metadata editor which supports batch tag editing and getting tags from VGMdb

### `3a` · Pull accent colors from album artwork

_small, focused · swift_

Why it matters: Gives nodes and panels colors from their artwork.

**Decision: DEPEND** · `Achno/gowall` (★ 2.3k, MIT) · confidence 0.61 · decided by rules

Depend on Achno/gowall (score 0.44, fit 0.65) for a small, focused piece (one job, readable in full). Rule: small focused and a maintained package exists -&gt; depend. Permissive: depend, copy or adapt, keeping the copyright and license notice. Install: go get github.com/Achno/gowall. Runner-up: pixelogik/ColorCube (0.38).

Install: `go get github.com/Achno/gowall`

**License consequence:** MIT (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we depend: Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Obligations:** Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Why the pick scored 0.436:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.65 | 0.35 | lexical 0.62 (matched color, detect, imag); search rank #2 -&gt; 0.68 |
| health | 0.95 | 0.2 | last push 9d ago; 9 contributors; issues closed in ~2d (median of 7); latest release 250d ago |
| popularity | 0.83 | 0.15 | 2,331 stars, above the 500 floor for this size |
| adoption | 0.30 | 0.1 | no registry package built from this repo |
| license | 1.00 | 0.1 | MIT (permissive): Permissive: depend, copy or adapt, keeping the copyright and license notice. |
| authenticity | 1.00 | 0.1 | last 15 stars over 30.09 days (0.47/day, peak window 1.2x), 2 forks in the same feed; 0/8 sampled stargazers are new empty accounts |

**Runner-up:** `pixelogik/ColorCube` (★ 613, MIT), score 0.375

**Also considered:**
- `2dubu/PaletteKit`: ★ 32, MIT, score 0.270, `below-floor`. Extract color palettes from images and make compact image placeholders, in Swift.
- `zygisS22/color-palette-extraction`: ★ 121, MIT, score 0.189, `below-floor`, `dead`. Create a color palette using median cut with Javascript
- `tj/palette`: ★ 292, no license, score 0.173, `no-license`, `below-floor`, `dead`. Node.js image color palette extraction with node-canvas
- `obskyr/colorgram.py`: ★ 471, MIT, score 0.164, `below-floor`, `dead`. A Python module for extracting colors from images. Get a palette of any picture!
- `codrops/ColorExtraction`: ★ 153, no license, score 0.160, `no-license`, `below-floor`, `dead`. Creating a color palette from images in a fun way using CSS Filters and Vibrant.js
- `dqhieu/UIGradient`: ★ 271, MIT, score 0.154, `below-floor`, `dead`. A simple and powerful library for using gradient layer, image, color
- `lokesh/color-thief`: ★ 14k, MIT, score 0.146. Grab the color palette from an image using just Javascript. Works in the browser and in N…
- `morawi/FashionColor-0`: ★ 43, MIT, score 0.133, `below-floor`, `dead`. Color extraction from clothing items
- `indragiek/DominantColor`: ★ 986, MIT, score 0.126, `dead`. Finding dominant colors of an image using k-means clustering
- `Boris-Em/ColorKit`: ★ 786, MIT, score 0.083, `stale`. Advanced color manipulation for iOS.
- `KeplSiv/FolderForge`: ★ 121, MIT, score 0.029, `below-floor`. Open-source macOS folder customization with presets, rules, and recursive workspace styli…
- `jathu/UIImageColors`: ★ 3.3k, MIT, score 0.204, ineligible, `dead`. Fetches the most dominant and prominent colors from an image.

### `3b` · Interactive graph view of artist and sample relationships

_big, standard · swift · needs `3a`_

Why it matters: The main screen of the app; can run in a web view.

**Decision: DEPEND** · `cosmosgl/graph` (★ 1.3k, MIT) · confidence 0.65 · decided by rules

Depend on cosmosgl/graph (score 0.44, fit 0.74) for a big, standard piece (an obvious leader usually exists). Rule: big standard -&gt; depend on the leader whole; copying parts out drags tied-together code. Permissive: depend, copy or adapt, keeping the copyright and license notice. Install: npm i @cosmos.gl/graph. Runner-up: vasturiano/3d-force-graph (0.34).

Install: `npm i @cosmos.gl/graph`

**License consequence:** MIT (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we depend: Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Obligations:** Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Risks:**
- Below the star floor for its size class: niche, verify quality by reading it.

**Why the pick scored 0.437:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.74 | 0.35 | lexical 0.57 (matched graph, visualizat, layout); search rank #1 -&gt; 1.00 |
| health | 0.82 | 0.2 | last push 0d ago; 12 contributors; issues closed in ~74d (median of 3); latest release 42d ago |
| popularity | 0.21 | 0.15 | 1,323 stars, below the 5,000 floor for this size |
| adoption | 0.50 | 0.1 | no deps.dev record for this repo (neutral, not a penalty) |
| license | 1.00 | 0.1 | MIT (permissive): Permissive: depend, copy or adapt, keeping the copyright and license notice. |
| authenticity | 1.00 | 0.1 | last 17 stars over 27.94 days (0.57/day, peak window 1.1x), 4 forks in the same feed; 0/8 sampled stargazers are new empty accounts |

Caveats on the pick: gate `star_floor` failed (1,323 stars vs 5,000 floor for big_standard); flag `below-floor`.

**Runner-up:** `vasturiano/3d-force-graph` (★ 6.7k, MIT), score 0.338

**Also considered:**
- `antvis/G6`: ★ 12k, MIT, score 0.333. ♾ A Graph Visualization Framework in JavaScript.
- `dagrejs/dagre`: ★ 5.9k, MIT, score 0.216. Directed graph layout for JavaScript
- `d3/d3-force`: ★ 2.0k, ISC, score 0.214, `below-floor`. Force-directed graph layout using velocity Verlet integration.
- `vasturiano/react-force-graph`: ★ 3.4k, MIT, score 0.201, `below-floor`. React component for 2D, 3D, VR and AR force directed graphs
- `AykutSarac/jsoncrack.com`: ★ 45k, Apache-2.0, score 0.193. ✨ Innovative and open-source visualization application that transforms various data forma…
- `dhotson/springy`: ★ 1.9k, MIT, score 0.171, `below-floor`, `stale`. A force directed graph layout algorithm in JavaScript
- `cytoscape/cytoscape.js`: ★ 11k, MIT, score 0.157. Graph theory (network) library for visualisation and analysis
- `vasturiano/force-graph`: ★ 2.2k, MIT, score 0.156, `below-floor`. Force-directed graph rendered on HTML5 canvas
- `microsoft/automatic-graph-layout`: ★ 1.5k, NOASSERTION, score 0.155, `license-unclear`, `below-floor`. A set of tools for graph layout and viewing
- `DeusData/codebase-memory-mcp`: ★ 50k, MIT, score 0.151. Local code intelligence for developers and AI agents. Connect code, docs and infrastructu…
- `yangcc-lab/histcite-mac`: ★ 2, MIT, score 0.110, `below-floor`. HistCite Mac: free, native macOS bibliometric analysis for Web of Science. LCS/GCS and ci…
- `pyg-team/pytorch_geometric`: ★ 24k, MIT, score 0.110. Graph Neural Network Library for PyTorch
- `uber/react-vis-force`: ★ 408, NOASSERTION, score 0.105, `license-unclear`, `below-floor`, `dead`. d3-force graphs as React Components.
- `brendangregg/FlameGraph`: ★ 20k, no license, score 0.101, `no-license`, `stale`. Stack trace visualizer
- `grafana/grafana`: ★ 79k, AGPL-3.0, score 0.079, `gpl`, `agpl`. The open and composable observability and data visualization platform. Visualize metrics,…
- `ShiinaLabs/wifi-lens`: ★ 137, Apache-2.0, score 0.065, `below-floor`. Native macOS Wi-Fi analyzer and network diagnostics app.
- `tkipf/pygcn`: ★ 5.4k, MIT, score 0.060, `dead`. Graph Convolutional Networks in PyTorch
- `FighterLYL/GraphNeuralNetwork`: ★ 1.9k, no license, score 0.048, `no-license`, `below-floor`, `dead`. 《深入浅出图神经网络：GNN原理解析》配套代码
- `thunlp/GNNPapers`: ★ 17k, no license, score 0.047, `no-license`, `stale`. Must-read papers on graph neural networks (GNN)
- `tekikaito/tmop`: ★ 71, GPL-3.0, score 0.019, `gpl`, `below-floor`. TMOP – Task Manager OverPowered: a fast, skinnable task manager and system monitor for Wi…

### `3c` · Auto-update a Mac app shipped outside the App Store

_big, standard · swift_

Why it matters: Signed downloads outside the App Store need a standard update path.

**Decision: DEPEND** · `sparkle-project/Sparkle` (★ 10k, NOASSERTION) · confidence 0.72 · decided by rules

Depend on sparkle-project/Sparkle (score 0.44, fit 0.71) for a big, standard piece (an obvious leader usually exists). Rule: big standard -&gt; depend on the leader whole; copying parts out drags tied-together code. License not identified by tools (NOASSERTION): check by hand before copying; depend or reference meanwhile. Install: .package(url: "https://github.com/sparkle-project/Sparkle", from: "&lt;latest release tag&gt;"). Runner-up: electron-userland/electron-builder (0.28).

Install: `.package(url: "https://github.com/sparkle-project/Sparkle", from: "<latest release tag>")`

**License consequence:** NOASSERTION (unknown; project license MIT, public). License not identified by tools (NOASSERTION): check by hand before copying; depend or reference meanwhile. If we depend: Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing. Confirm the license by hand (or with scancode) before distributing.

**Obligations:** Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing. Confirm the license by hand (or with scancode) before distributing.

**Risks:**
- License not identified by tools (NOASSERTION): confirm it by hand before distributing.
- License findings disagree (NOASSERTION, Zlib): check per-file headers.

**Why the pick scored 0.444:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.71 | 0.35 | lexical 0.52 (matched maco, updat, softwar); search rank #1 -&gt; 1.00 |
| health | 1.00 | 0.2 | last push 0d ago; 236 contributors; issues closed in ~0d (median of 5); latest release 2d ago |
| popularity | 0.65 | 0.15 | 10,065 stars, above the 5,000 floor for this size |
| adoption | 0.35 | 0.1 | OpenSSF scorecard 3.8/10; no registry package built from this repo |
| license | 0.50 | 0.1 | NOASSERTION (unknown): License not identified by tools (NOASSERTION): check by hand before copying; depend or reference meanwhile. |
| authenticity | 1.00 | 0.1 | last 108 stars over 19.32 days (5.54/day, peak window 1.6x), 5 forks in the same feed; 1/8 sampled stargazers are new empty accounts |

Caveats on the pick: flag `license-unclear`.

**Runner-up:** `electron-userland/electron-builder` (★ 15k, MIT), score 0.278

**Also considered:**
- `mas-cli/mas`: ★ 12k, MIT, score 0.201. :package: Mac App Store command-line interface
- `vslavik/winsparkle`: ★ 1.5k, MIT, score 0.172, `below-floor`. App update framework for Windows, inspired by Sparkle for macOS
- `chengffei/uptick`: ★ 6, GPL-3.0, score 0.162, `gpl`, `below-floor`. Free, open-source Mac app updater and MacUpdater alternative. Finds updates from the App…
- `fwupd/fwupd`: ★ 4.3k, LGPL-2.1, score 0.129, `below-floor`. A system daemon to allow session software to update firmware
- `sbabic/swupdate`: ★ 1.9k, GPL-2.0, score 0.119, `gpl`, `below-floor`. Software Update for Embedded Systems
- `kizitonwose/PodsUpdater`: ★ 523, MIT, score 0.109, `below-floor`, `dead`. A macOS app that helps you manage dependency releases in your Podfile.
- `mangerlahn/Latest`: ★ 4.9k, GPL-3.0, score 0.085, `gpl`, `below-floor`. A small utility app for macOS that makes sure you know about all the latest updates to th…
- `MonitorControl/MonitorControl`: ★ 35k, MIT, score 0.085. 🖥 Control your display's brightness & volume on your Mac as if it was a native Apple Disp…
- `flutter/flutter`: ★ 182k, BSD-3-Clause, score 0.048. Flutter makes it easy and fast to build beautiful apps for mobile and beyond
- `iffy/electron-updater-example`: ★ 630, Unlicense, score 0.077, ineligible, `below-floor`, `dead`. A complete example showing how to use `electron-updater`

### `3d` · User-set global keyboard shortcuts in a Mac app

_small, focused · swift_

Why it matters: Bring up the app and search from anywhere.

**Decision: DEPEND** · `sindresorhus/KeyboardShortcuts` (★ 2.7k, MIT) · confidence 0.81 · decided by rules

Depend on sindresorhus/KeyboardShortcuts (score 0.59, fit 0.82) for a small, focused piece (one job, readable in full). Rule: small focused and a maintained package exists -&gt; depend. Permissive: depend, copy or adapt, keeping the copyright and license notice. Install: .package(url: "https://github.com/sindresorhus/KeyboardShortcuts", from: "&lt;latest release tag&gt;"). Runner-up: soffes/HotKey (0.25).

Install: `.package(url: "https://github.com/sindresorhus/KeyboardShortcuts", from: "<latest release tag>")`

**License consequence:** MIT (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we depend: Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Obligations:** Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Why the pick scored 0.588:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.82 | 0.35 | lexical 0.71 (matched shortcut, global, user, maco); search rank #1 -&gt; 1.00 |
| health | 0.84 | 0.2 | last push 95d ago; 36 contributors; issues closed in ~494d (median of 24); latest release 95d ago |
| popularity | 0.87 | 0.15 | 2,749 stars, above the 500 floor for this size |
| adoption | 0.33 | 0.1 | OpenSSF scorecard 3.5/10; no registry package built from this repo |
| license | 1.00 | 0.1 | MIT (permissive): Permissive: depend, copy or adapt, keeping the copyright and license notice. |
| authenticity | 0.80 | 0.1 | stargazer dates unavailable; 0.092 forks per star looks normal (weak check) (only 13 stars in the recent events feed) |

**Runner-up:** `soffes/HotKey` (★ 1.1k, MIT), score 0.248

**Also considered:**
- `zenangst/KeyboardCowboy`: ★ 2.3k, MIT, score 0.233, `license-unclear`. :keyboard: The missing keyboard shortcut utility for macOS
- `rxhanson/Rectangle`: ★ 31k, NOASSERTION, score 0.218, `license-unclear`. Move and resize windows on macOS with keyboard shortcuts and snap areas
- `MonitorControl/MonitorControl`: ★ 35k, MIT, score 0.167. 🖥 Control your display's brightness & volume on your Mac as if it was a native Apple Disp…
- `mikusnuz/nudge`: ★ 28, MIT, score 0.099, `below-floor`. A free, open-source macOS window manager. Magnet-compatible keyboard shortcuts + drag-sna…
- `fnesveda/ExternalDisplayBrightness`: ★ 377, MIT, score 0.097, `below-floor`, `dead`. A Mac app to control the brightness of external displays using keyboard shortcuts
- `Wunderlandmedia/HotkeyClash`: ★ 265, GPL-2.0, score 0.096, `gpl`, `below-floor`. Find where your keyboard shortcuts clash. A free, open-source macOS menu bar app that det…
- `nimitbhargava/luna-screen-recorder`: ★ 4, MIT, score 0.090, `below-floor`. Screen recording your AI can read. Free, open source Mac app: press a hotkey, show the bu…
- `rahatsagor/CmdPalm`: ★ 246, AGPL-3.0, score 0.076, `gpl`, `agpl`, `below-floor`, `other-language`. See and control your Mac from iPhone, iPad or Android: screen mirroring, trackpad, keyboa…
- `keytyapp/Keyty`: ★ 284, BSD-3-Clause, score 0.071, `below-floor`. Keyty - modern open-source keyboard and mouse visualizer for macOS
- `deseven/iCanHazShortcut`: ★ 424, Unlicense, score 0.052, `below-floor`. simple shortcut manager for macOS

### `3e` · Read what's playing in Apple Music on macOS

_small, focused · swift_

Why it matters: Highlights the current song in the graph.

**Decision: DEPEND** · `elysia395/dsh-wallpaper-engine` (★ 9.9k, MIT) · confidence 0.64 · decided by rules

Depend on elysia395/dsh-wallpaper-engine (score 0.49, fit 0.65) for a small, focused piece (one job, readable in full). Rule: small focused and a maintained package exists -&gt; depend. Permissive: depend, copy or adapt, keeping the copyright and license notice. Install: npm i dsh-plugin-wallpaper-engine. Runner-up: HarshilShah/DeckTransition (0.42).

Install: `npm i dsh-plugin-wallpaper-engine`

**License consequence:** MIT (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we depend: Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Obligations:** Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Why the pick scored 0.487:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.65 | 0.35 | lexical 0.42 (matched now, play, maco, os); search rank #2 -&gt; 1.00 |
| health | 1.00 | 0.2 | last push 1d ago; 43 contributors; issues closed in ~0d (median of 18); latest release 3d ago |
| popularity | 1.00 | 0.15 | 9,875 stars, above the 500 floor for this size |
| adoption | 0.50 | 0.1 | no deps.dev record for this repo (neutral, not a penalty) |
| license | 1.00 | 0.1 | MIT (permissive): Permissive: depend, copy or adapt, keeping the copyright and license notice. |
| authenticity | 1.00 | 0.1 | last 78 stars over 0.72 days (106.73/day, peak window 2x), 0 forks in the same feed; 1/8 sampled stargazers are new empty accounts |

**Runner-up:** `HarshilShah/DeckTransition` (★ 2.2k, MIT), score 0.420

**Also considered:**
- `ivanvorobei/SPStorkController`: ★ 2.7k, MIT, score 0.390, `dead`. Now playing controller from Apple Music, Mail & Podcasts Apple's apps.
- `nickustinov/itsytv-macos`: ★ 677, MIT, score 0.338. The missing Apple TV remote app for macOS
- `davicorreiajr/spotify-now-playing`: ★ 214, MIT, score 0.301, `below-floor`, `dead`. Spotify now playing information and control popup for macOS menu bar
- `Yvsleyen00941/Needle`: ★ 5, MIT, score 0.300, `below-floor`. Free now playing widget for Mac, beside the Dock: album cover, title and artist. Works wi…
- `kirtan-shah/nowplaying-cli`: ★ 307, GPL-3.0, score 0.296, `gpl`, `below-floor`. macOS command-line utility for retrieving currently playing media
- `wsmd/github-now-playing`: ★ 76, MIT, score 0.246, `below-floor`, `dead`. 🎵 Display what you're listening to right on your Github profile
- `bvrtu/bartu`: ★ 2, MIT, score 0.141, `below-floor`. A free, open-source Dynamic Island for the Mac notch: notifications, music, live activiti…
- `ozgurdesign/nowplaying-for-tidal`: ★ 31, NOASSERTION, score 0.139, `license-unclear`, `below-floor`. A Mac menu-bar app that shows the track playing in TIDAL.
- `geekau/mediastack`: ★ 1.9k, no license, score 0.131, `no-license`. The ultimate Docker Compose files and configs to build your desired media stack, quickly…
- `jonashcroft/Nowify`: ★ 274, MIT, score 0.116, `below-floor`, `stale`. A Spotify 'Now Playing' screen designed for Raspberry Pi
- `paced/now-playing`: ★ 84, MIT, score 0.227, ineligible, `below-floor`, `dead`. A macOS application for Spotify notifications and a now playing visual widget!
- `tanguyantoine/react-native-music-control`: ★ 694, MIT, score 0.163, ineligible, `dead`. Display and manage media controls on lock screen and notification center for iOS and Andr…

## Build ourselves

- **`1a` Turn a codebase into a captioned diagram walkthrough video**: write our own, after studying `tt-a1i/archify` (reference only, clean-room).
- **`1c` Record the screen with auto-zoom and export a polished demo video**: write our own, after studying `NickeManarin/ScreenToGif` (reference only, clean-room).
- **`2d` Fingerprint audio to find where one song samples another**: write our own, after studying `worldveil/dejavu` (reference only, clean-room).

## Risks

- **`1a`** (reference)
  - License verdict is uncertain (confidence 0.55; conflict: github-api, github-repo-field, license-file-match, manifest, readme say Apache-2.0; license-file-match says MIT; NOTICE file(s): N): confirm it by hand before copying or adapting
  - License findings disagree (Apache-2.0, MIT): check per-file headers
  - Reading the repo was incomplete (1 error(s)); evidence is partial
- **`1c`** (reference)
  - runner-up `alyssaxuu/screenity` is GPL-3.0: reference only, do not copy
- **`2a`** (depend)
  - runner-up `metabrainz/picard` is GPL-2.0-or-later: reference only, do not copy
  - Known vulnerabilities (OSV): pypi:beets PYSEC-2026-2397 / CVE-2026-42052: beets has a Cross-site Scripting vulnerabilit, pypi:beets GHSA-3gxm-wfjx-m847 / CVE-2026-42052: beets has a Cross-site Scripting vulnerab
  - pulls in mutagen 1.48.1, unidecode 1.4.0 (copyleft/source-available)
- **`2b`** (depend)
  - runner-up `quodlibet/mutagen` is GPL-2.0-or-later: reference only, do not copy
  - Known vulnerabilities (OSV): pypi:tinytag GHSA-24cc-9352-h2pg / CVE-2026-104266: tinytag: Infinite loop when parsing ce, pypi:tinytag PYSEC-2026-3386 / CVE-2026-32889: Denial of service via non-terminating SYLT , pypi:tinytag GHSA-f4rq-2259-hv29 / CVE-2026-32889: Denial of service via non-terminating S
- **`2c`** (depend)
  - runner-up `ultralytics/ultralytics` is AGPL-3.0: reference only, do not copy
- **`2d`** (reference)
  - pick `worldveil/dejavu` flagged `stale`
  - No recent pushes: may be unmaintained; check open issues before relying on it
- **`2e`** (depend)
  - runner-up `seatgeek/thefuzz` flagged `stale`
- **`2f`** (depend)
  - runner-up `metabrainz/picard` is GPL-2.0-or-later: reference only, do not copy
  - Known vulnerabilities (OSV): pypi:beets PYSEC-2026-2397 / CVE-2026-42052: beets has a Cross-site Scripting vulnerabilit, pypi:beets GHSA-3gxm-wfjx-m847 / CVE-2026-42052: beets has a Cross-site Scripting vulnerab
  - pulls in mutagen 1.48.1, unidecode 1.4.0 (copyleft/source-available)
- **`3a`** (depend)
  - runner-up `pixelogik/ColorCube` flagged `dead`
- **`3b`** (depend)
  - Below the star floor for its size class: niche, verify quality by reading it
- **`3c`** (depend)
  - pick `sparkle-project/Sparkle`: license not identified (NOASSERTION), confirm by hand
  - License not identified by tools (NOASSERTION): confirm it by hand before distributing
  - License findings disagree (NOASSERTION, Zlib): check per-file headers
- **`3d`** (depend)
  - runner-up `soffes/HotKey` flagged `stale`
- **`3e`** (depend)
  - runner-up `HarshilShah/DeckTransition` flagged `dead`

## Cost

| Stage | Searches | Core calls | Other calls | Cached | LLM calls | LLM tokens (in/out) | Seconds |
|---|---|---|---|---|---|---|---|
| pieces | 0 | 0 | 0 | 0 | 0 | 0 / 0 | 0.0 |
| search | 0 | 0 | 0 | 190 | 0 | 0 / 0 | 0.7 |
| score | 0 | 0 | 0 | 31 | 0 | 0 / 0 | 0.2 |
| read | 0 | 0 | 15 | 256 | 0 | 0 / 0 | 17.2 |
| decide | 0 | 0 | 0 | 0 | 0 | 0 / 0 | 0.0 |
| report | 0 | 0 | 0 | 0 | 0 | 0 / 0 | 0.0 |
| verify | 0 | 0 | 0 | 45 | 0 | 0 / 0 | 0.1 |
| **total** | **0** | **0** | **15** | **522** | **0** | **0 / 0** | **18.3** |

GitHub responses: 2.8 MB raw, trimmed to 173 KB before anything reached a model.

Repo reading pulled about 84,231 tokens of README/LICENSE/manifest/code into context.

## How to read this

- **depend**: install the package; **copy**: vendor the code unchanged and keep its notices; **adapt**: copy then change it, marking the changes; **reference**: study the approach, write our own (clean-room); **build**: nothing fit, write it.
- Scores are weighted sums of parts, each 0–1: fit, health, popularity, adoption, license, authenticity. Gates either remove a candidate (hard) or restrict its modes (soft). Weights live in `config/puzzle.yaml`.
- Licenses come from tools (GitHub's license field, LICENSE text fingerprints, SPDX headers), never from a model's guess. The license consequence assumes the project policy above. Not legal advice.
- Next: `ASSEMBLY.md` is the step-by-step plan for the implementing agent; `THIRD_PARTY_NOTICES.md` and `puzzle-ledger.json` record provenance; `board.html` shows this run as a puzzle board.

## Assembly check

- `2a`: depend → depend (review): pulls in mutagen 1.48.1, unidecode 1.4.0 (copyleft/source-available).
- `2f`: depend → depend (review): pulls in mutagen 1.48.1, unidecode 1.4.0 (copyleft/source-available).
- All 4 pypi depend picks resolve together (39 packages, wheels only).

Details: VERIFY.md
