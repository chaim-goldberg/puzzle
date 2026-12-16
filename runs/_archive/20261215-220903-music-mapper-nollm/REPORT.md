# Puzzle report: music-mapper-nollm

Run `20261215-220903-music-mapper-nollm` · 2026-12-16 · plan `examples/pieces/music-mapper.yaml` · search strategy set `puzzle` · policy: MIT, public

**15 pieces: 13 depend · 2 reference**

| # | Piece | Size | Decision | Pick | License | Runner-up |
|---|---|---|---|---|---|---|
| `1a` | Turn a codebase into a captioned diagram walkthrough video | big, unusual | **depend** | `tt-a1i/archify` ★ 111k | Apache-2.0 OR MIT | `ahmedkhaleel2004/gitdiagram` |
| `1b` | Let a coding agent click through and control a desktop app | big, standard | **depend** | `vercel-labs/agent-desktop` ★ 29k | Apache-2.0 | `trycua/cua` |
| `1c` | Record the screen with auto-zoom and export a polished demo video | big, standard | **depend** | `NickeManarin/ScreenToGif` ★ 28k | MS-PL | `alyssaxuu/screenity` |
| `1d` | Join video clips and a title card into one video from code | big, standard | **depend** | `nexu-io/html-video` ★ 5.0k | Apache-2.0 | `dmtrKovalenko/fframes` |
| `2a` | Query the MusicBrainz API from Python | small, focused | **depend** | `beetbox/beets` ★ 16k | MIT | `metabrainz/picard` |
| `2b` | Read and write audio file tags (ID3, MP4, FLAC) | small, focused | **depend** | `tinytag/tinytag` ★ 843 | MIT | `quodlibet/mutagen` |
| `2c` | Detect a song's tempo (BPM) from audio | big, standard | **depend** | `CPJKU/madmom` ★ 1.8k | BSD-2-Clause | `SuperKogito/spafe` |
| `2d` | Fingerprint audio to find where one song samples another _(central)_ | big, unusual | **reference** | `worldveil/dejavu` ★ 6.8k | MIT | `AddictedCS/soundfingerprinting` |
| `2e` | Fuzzy-match artist and track names across sources | small, focused | **depend** | `rapidfuzz/RapidFuzz` ★ 4.2k | MIT | `MaartenGr/PolyFuzz` |
| `2f` | Reference design: a music library manager that tags from MusicBrainz | big, standard | **depend** | `beetbox/beets` ★ 16k | MIT | `metabrainz/picard` |
| `3a` | Pull accent colors from album artwork | small, focused | **depend** | `Achno/gowall` ★ 2.3k | MIT | `pixelogik/ColorCube` |
| `3b` | Interactive graph view of artist and sample relationships | big, standard | **depend** | `antvis/G6` ★ 12k | MIT | `vasturiano/3d-force-graph` |
| `3c` | Auto-update a Mac app shipped outside the App Store | big, standard | **depend** | `sparkle-project/Sparkle` ★ 10k | BSD-2-Clause | `electron-userland/electron-builder` |
| `3d` | User-set global keyboard shortcuts in a Mac app | small, focused | **depend** | `sindresorhus/KeyboardShortcuts` ★ 2.7k | MIT | `soffes/HotKey` |
| `3e` | Read what's playing in Apple Music on macOS | small, focused | **reference** | `HarshilShah/DeckTransition` ★ 2.2k | MIT | `Yvsleyen00941/Needle` |

## Pieces

### `1a` · Turn a codebase into a captioned diagram walkthrough video

_big, unusual_

Why it matters: The launch video needs an architecture explainer without hand-drawn diagrams.

**Decision: DEPEND** · `tt-a1i/archify` (★ 111k, Apache-2.0 OR MIT) · confidence 0.65 · decided by rules

Depend on tt-a1i/archify (score 0.64, fit 0.83) for a big, unusual piece (few direct matches). Rule: big unusual, but a direct match fits well (fit 0.83 &gt;= 0.8) -&gt; depend on it whole. Permissive: depend, copy or adapt, keeping the copyright and license notice. Install: npm i archify-repository. Runner-up: ahmedkhaleel2004/gitdiagram (0.63).

Install: `npm i archify-repository`

**License consequence:** Apache-2.0 OR MIT (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we depend: Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing. Apache-2.0: carry the upstream NOTICE file if it has one; state changes.

**Obligations:** Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing. Apache-2.0: carry the upstream NOTICE file if it has one; state changes.

**Risks:**
- License findings disagree (Apache-2.0, Apache-2.0 OR MIT, MIT): check per-file headers.
- Reading the repo was incomplete (1 error(s)); evidence is partial.

**Why the pick scored 0.644:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.83 | 0.35 | lexical 0.89 (matched codebas, diagram, architectur, visualizat, video, walkthrough); search rank #2 -&gt; 0.73 |
| health | 1.00 | 0.2 | last push 0d ago; 114 contributors; issues closed in ~4d (median of 8); latest release 10d ago |
| popularity | 1.00 | 0.15 | 111,025 stars, above the 5,000 floor for this size |
| adoption | 0.29 | 0.1 | 0 dependents of npm:@tt-a1i/archify-dsh@1.2.0; published as npm:@tt-a1i/archify-dsh |
| license | 1.00 | 0.1 | Apache-2.0 (permissive): Permissive: depend, copy or adapt, keeping the copyright and license notice. |
| authenticity | 0.80 | 0.1 | stargazer dates unavailable; 0.069 forks per star looks normal (weak check) |

**Runner-up:** `ahmedkhaleel2004/gitdiagram` (★ 20k, MIT), score 0.631

**Also considered:**
- `CodeBoarding/CodeBoarding`: ★ 2.7k, MIT, score 0.353, `below-floor`. Interactive architecture diagrams for codebases
- `oh-my-mermaid/oh-my-mermaid`: ★ 3.5k, MIT, score 0.252, `below-floor`. Turn complex codebases into clear, navigable architecture diagrams with Claude Code.
- `dyatko/arkit`: ★ 973, MIT, score 0.222, `below-floor`. JavaScript architecture diagrams and dependency graphs
- `DayuanJiang/next-ai-draw-io`: ★ 38k, Apache-2.0, score 0.173. Draw and edit draw.io diagrams by chatting with an AI. Web app, desktop app, and an MCP s…
- `mingrammer/diagrams`: ★ 43k, MIT, score 0.172. :art: Diagram as Code for prototyping cloud system architectures
- `ArcadeAI/blueprint-mcp`: ★ 734, no license, score 0.117, `no-license`, `below-floor`. Diagram generation for understanding codebases and system architecture using Nano Banana…
- `algorithm-visualizer/algorithm-visualizer`: ★ 50k, MIT, score 0.094, `stale`. :fireworks:Interactive Online Platform that Visualizes Algorithms from Code
- `nikolaydubina/go-recipes`: ★ 4.8k, MIT, score 0.092, ineligible, `below-floor`. 🦩 Tools for Go projects

### `1b` · Let a coding agent click through and control a desktop app

_big, standard_

Why it matters: Repeatable app recordings instead of manual takes.

**Decision: DEPEND** · `vercel-labs/agent-desktop` (★ 29k, Apache-2.0) · confidence 0.65 · decided by rules

Depend on vercel-labs/agent-desktop (score 0.59, fit 0.80) for a big, standard piece (an obvious leader usually exists). Rule: big standard -&gt; depend on the leader whole; copying parts out drags tied-together code. Permissive: depend, copy or adapt, keeping the copyright and license notice. Install: npm i agent-desktop. Runner-up: trycua/cua (0.56).

Install: `npm i agent-desktop`

**License consequence:** Apache-2.0 (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we depend: Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing. Apache-2.0: carry the upstream NOTICE file if it has one; state changes.

**Obligations:** Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing. Apache-2.0: carry the upstream NOTICE file if it has one; state changes.

**Why the pick scored 0.590:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.80 | 0.35 | lexical 0.67 (matched comput, desktop, automat, agent); search rank #1 -&gt; 1.00 |
| health | 0.86 | 0.2 | last push 0d ago; 10 contributors; issues closed in ~21d (median of 5); latest release 6d ago |
| popularity | 0.88 | 0.15 | 29,089 stars, above the 5,000 floor for this size |
| adoption | 0.50 | 0.1 | no deps.dev record for this repo (neutral, not a penalty) |
| license | 1.00 | 0.1 | Apache-2.0 (permissive): Permissive: depend, copy or adapt, keeping the copyright and license notice. |
| authenticity | 0.80 | 0.1 | stargazer dates unavailable; 0.075 forks per star looks normal (weak check) |

**Runner-up:** `trycua/cua` (★ 36k, MIT), score 0.555

**Also considered:**
- `iFurySt/open-computer-use`: ★ 3.3k, MIT, score 0.369, `below-floor`. 👾 Open Computer Use – Open-Source Alternative to Codex Computer Use
- `simular-ai/Agent-S`: ★ 13k, Apache-2.0, score 0.295. Agent S: the state-of-the-art open source computer use agents
- `NanmiCoder/cc-haha`: ★ 16k, NOASSERTION, score 0.261, `license-unclear`. 本地优先的跨平台 Claude Code / AI Agent 桌面工作台：多 Agent 协作、Git Worktree、代码 Diff、技能市场、多模型、Computer U…
- `wzyn20051216/solidworks-automation-skill`: ★ 3.3k, MIT, score 0.211, `below-floor`. Reliable AI Skill + MCP toolkit for agent-driven desktop CAD automation.
- `flameshot-org/flameshot`: ★ 32k, GPL-3.0, score 0.187, `gpl`. Powerful yet simple to use screenshot software :desktop_computer: :camera_flash:
- `autokey/autokey`: ★ 3.9k, GPL-3.0, score 0.140, `gpl`, `below-floor`. AutoKey, a desktop automation utility for Linux and X11.
- `google-gemini/computer-use-preview`: ★ 3.3k, Apache-2.0, score 0.107, `below-floor`
- `bytebot-ai/bytebot`: ★ 11k, Apache-2.0, score 0.289, ineligible. Bytebot is a self-hosted AI desktop agent that automates computer tasks through natural l…

### `1c` · Record the screen with auto-zoom and export a polished demo video

_big, standard · needs `1b`_

Why it matters: Captures the agent-driven walkthrough with zoom into the action.

**Decision: DEPEND** · `NickeManarin/ScreenToGif` (★ 28k, MS-PL) · confidence 0.65 · decided by rules

Depend on NickeManarin/ScreenToGif (score 0.48, fit 0.69) for a big, standard piece (an obvious leader usually exists). Rule: big standard -&gt; depend on the leader whole; copying parts out drags tied-together code. Permissive: depend, copy or adapt, keeping the copyright and license notice. Install: no published package found; install or vendor from https://github.com/NickeManarin/ScreenToGif. Runner-up: alyssaxuu/screenity (0.39).

Install: `no published package found; install or vendor from https://github.com/NickeManarin/ScreenToGif`

**License consequence:** MS-PL (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we depend: Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Obligations:** Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Why the pick scored 0.479:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.69 | 0.35 | lexical 0.57 (matched screen, record, video); search rank #3 -&gt; 0.87 |
| health | 0.97 | 0.2 | last push 3d ago; 121 contributors; issues closed in ~12d (median of 15); latest release 140d ago |
| popularity | 0.87 | 0.15 | 28,090 stars, above the 5,000 floor for this size |
| adoption | 0.32 | 0.1 | OpenSSF scorecard 3.3/10; no registry package built from this repo |
| license | 1.00 | 0.1 | MS-PL (permissive): Permissive: depend, copy or adapt, keeping the copyright and license notice. |
| authenticity | 0.80 | 0.1 | stargazer dates unavailable; 0.085 forks per star looks normal (weak check) |

**Runner-up:** `alyssaxuu/screenity` (★ 19k, GPL-3.0), score 0.393

**Also considered:**
- `wulkano/Kap`: ★ 19k, MIT, score 0.375, `stale`. An open-source screen recorder built with web technology
- `CapSoftware/Cap`: ★ 27k, NOASSERTION, score 0.259, `license-unclear`. Open source Loom alternative. Beautiful, shareable screen recordings.
- `MathewSachin/Captura`: ★ 11k, MIT, score 0.210. Capture Screen, Audio, Cursor, Mouse Clicks and Keystrokes
- `xushengfeng/eSearch`: ★ 7.6k, GPL-3.0, score 0.200, `gpl`. 截屏 离线OCR 搜索翻译 以图搜图 贴图 录屏 万向滚动截屏 屏幕翻译 Screenshot Offline OCR Search Translate Search for p…
- `ShareX/ShareX`: ★ 42k, GPL-3.0, score 0.189, `gpl`. ShareX is a free and open-source application that enables users to capture or record any…
- `lihaoyun6/QuickRecorder`: ★ 8.9k, AGPL-3.0, score 0.189, `gpl`, `agpl`, `stale`. A lightweight screen recorder based on ScreenCapture Kit for macOS / 基于 ScreenCapture Kit…
- `yrom/ScreenRecorder`: ★ 1.9k, no license, score 0.116, `no-license`, `below-floor`, `dead`. Implement screen capture without root on Android 5.0+ by using MediaProjectionManager, Vi…
- `phw/peek`: ★ 11k, GPL-3.0, score 0.147, ineligible, `gpl`. Simple animated GIF screen recorder with an easy to use interface

### `1d` · Join video clips and a title card into one video from code

_big, standard · needs `1a`, `1c`_

Why it matters: Lets the demo be regenerated when the app changes.

**Decision: DEPEND** · `nexu-io/html-video` (★ 5.0k, Apache-2.0) · confidence 0.63 · decided by rules

Depend on nexu-io/html-video (score 0.42, fit 0.70) for a big, standard piece (an obvious leader usually exists). Rule: big standard -&gt; depend on the leader whole; copying parts out drags tied-together code. Permissive: depend, copy or adapt, keeping the copyright and license notice. Install: npm i html-video-monorepo. Runner-up: dmtrKovalenko/fframes (0.33).

Install: `npm i html-video-monorepo`

**License consequence:** Apache-2.0 (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we depend: Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing. Apache-2.0: carry the upstream NOTICE file if it has one; state changes.

**Obligations:** Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing. Apache-2.0: carry the upstream NOTICE file if it has one; state changes.

**Why the pick scored 0.419:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.70 | 0.35 | lexical 0.49 (matched programmatic, video); search rank #1 -&gt; 1.00 |
| health | 0.82 | 0.2 | last push 29d ago; 10 contributors; issues closed in ~1d (median of 8); no GitHub releases; n/a (neutral): release |
| popularity | 0.50 | 0.15 | 5,029 stars, above the 5,000 floor for this size |
| adoption | 0.50 | 0.1 | no deps.dev record for this repo (neutral, not a penalty) |
| license | 1.00 | 0.1 | Apache-2.0 (permissive): Permissive: depend, copy or adapt, keeping the copyright and license notice. |
| authenticity | 0.80 | 0.1 | stargazer dates unavailable; 0.123 forks per star looks normal (weak check) |

**Runner-up:** `dmtrKovalenko/fframes` (★ 7.2k, MIT), score 0.326

**Also considered:**
- `remotion-dev/remotion`: ★ 80k, MIT-0, score 0.290, `license-unclear`. 🎥 Make videos programmatically with React
- `Zulko/moviepy`: ★ 15k, MIT, score 0.240. Video editing with Python
- `heygen-com/hyperframes`: ★ 107k, Apache-2.0, score 0.221. Open-source AI video editor: edit your own footage, or create and remake any video with C…
- `0xS4N4TG/kinetograph`: ★ 581, Apache-2.0, score 0.204, `below-floor`. A blazingly fast programmatic video engine, made for agents.
- `hypit-ai/hypit`: ★ 33k, NOASSERTION, score 0.187, `license-unclear`. Clone any viral video with AI agents. Not just a script, the whole workflow: swap the fac…
- `wshuyi/remotion-video-skill`: ★ 496, no license, score 0.105, `no-license`, `below-floor`. A Claude Code Skill for creating programmatic videos with Remotion framework
- `RiotGames/leaguedirector`: ★ 1.0k, Apache-2.0, score 0.104, `below-floor`. League Director is a tool for staging and recording videos from League of Legends replays
- `jhartquist/claude-remotion-kickstart`: ★ 125, MIT, score 0.169, ineligible, `below-floor`. Create videos programmatically with Claude Code and Remotion

### `2a` · Query the MusicBrainz API from Python

_small, focused · python · needs `2e`_

Why it matters: Source of recordings, credits and sample relationships.

**Decision: DEPEND** · `beetbox/beets` (★ 16k, MIT) · confidence 0.82 · decided by rules

Depend on beetbox/beets (score 0.60, fit 0.77) for a small, focused piece (one job, readable in full). Rule: small focused and a maintained package exists -&gt; depend. Permissive: depend, copy or adapt, keeping the copyright and license notice. Install: uv add beets. Runner-up: metabrainz/picard (0.38).

Install: `uv add beets`

**License consequence:** MIT (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we depend: Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Obligations:** Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Risks:**
- Known vulnerabilities (OSV): pypi:beets PYSEC-2026-2397 / CVE-2026-42052: beets has a Cross-site Scripting vulnerabilit, pypi:beets GHSA-3gxm-wfjx-m847 / CVE-2026-42052: beets has a Cross-site Scripting vulnerab

**Why the pick scored 0.600:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.77 | 0.35 | lexical 0.62 (matched musicbrainz, music, brainz); search rank #1 -&gt; 1.00 |
| health | 0.88 | 0.2 | last push 2d ago; 821 contributors; issues closed in ~177d (median of 11); latest release 9d ago |
| popularity | 1.00 | 0.15 | 16,087 stars, above the 500 floor for this size |
| adoption | 0.69 | 0.1 | 83 dependents of pypi:beets@2.15.0; OpenSSF scorecard 5.8/10; published as pypi:beets |
| license | 1.00 | 0.1 | MIT (permissive): Permissive: depend, copy or adapt, keeping the copyright and license notice. |
| authenticity | 0.80 | 0.1 | stargazer dates unavailable; 0.139 forks per star looks normal (weak check) |

**Runner-up:** `metabrainz/picard` (★ 5.4k, GPL-2.0-or-later), score 0.385

**Also considered:**
- `DevMatei/make-a-wrapped`: ★ 254, AGPL-3.0-only, score 0.271, `gpl`, `agpl`, `below-floor`. A Spotify Wrapped clone using ListenBrainz, Last.fm and Navidrome instead as a source!
- `Julian/txmusicbrainz`: ★ 0, MIT, score 0.236, `below-floor`, `dead`. Twisted client for the MusicBrainz JSON API
- `TheWicklowWolf/Lidify`: ★ 616, MIT, score 0.140. Music discovery tool that provides recommendations based on selected Lidarr artists, usin…
- `alastair/python-musicbrainzngs`: ★ 296, NOASSERTION, score 0.138, `license-unclear`, `below-floor`, `stale`. Python bindings for Musicbrainz' NGS webservice
- `pydantic/httpx2`: ★ 1.7k, BSD-3-Clause, score 0.125. A next generation HTTP client for Python. 🦋
- `metabrainz/mbdata`: ★ 115, MIT, score 0.119, `below-floor`. MusicBrainz SQLAlchemy Models
- `metabrainz/picard-plugins`: ★ 180, no license, score 0.106, `no-license`, `below-floor`. Picard plugins: use 1.0 branch for Picard &lt; 2.0 (python 2/Qt4) and 2.0 branch for Picard…
- `metabrainz/mbspotify`: ★ 68, GPL-2.0, score 0.130, ineligible, `gpl`, `below-floor`, `dead`. MusicBrainz Spotify integration hack for SF Music Hack Day 2014

### `2b` · Read and write audio file tags (ID3, MP4, FLAC)

_small, focused · python_

Why it matters: Reads the library and writes corrected tags back.

**Decision: DEPEND** · `tinytag/tinytag` (★ 843, MIT) · confidence 0.90 · decided by rules

Depend on tinytag/tinytag (score 0.77, fit 0.91) for a small, focused piece (one job, readable in full). Rule: small focused and a maintained package exists -&gt; depend. Permissive: depend, copy or adapt, keeping the copyright and license notice. Install: uv add tinytag. Runner-up: quodlibet/mutagen (0.57).

Install: `uv add tinytag`

**License consequence:** MIT (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we depend: Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Obligations:** Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Risks:**
- Known vulnerabilities (OSV): pypi:tinytag GHSA-24cc-9352-h2pg / CVE-2026-104266: tinytag: Infinite loop when parsing ce, pypi:tinytag PYSEC-2026-3386 / CVE-2026-32889: Denial of service via non-terminating SYLT , pypi:tinytag GHSA-f4rq-2259-hv29 / CVE-2026-32889: Denial of service via non-terminating S

**Why the pick scored 0.767:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.91 | 0.35 | lexical 0.85 (matched audio, tag, music, read, file, flac); search rank #1 -&gt; 1.00 |
| health | 1.00 | 0.2 | last push 3d ago; 28 contributors; issues closed in ~2d (median of 5); latest release 3d ago |
| popularity | 0.61 | 0.15 | 843 stars, above the 500 floor for this size |
| adoption | 1.00 | 0.1 | 1,537 dependents of pypi:tinytag@2.3.3; published as pypi:tinytag |
| license | 1.00 | 0.1 | MIT (permissive): Permissive: depend, copy or adapt, keeping the copyright and license notice. |
| authenticity | 0.80 | 0.1 | stargazer dates unavailable; 0.126 forks per star looks normal (weak check) |

**Runner-up:** `quodlibet/mutagen` (★ 2.0k, GPL-2.0-or-later), score 0.567

**Also considered:**
- `metabrainz/picard`: ★ 5.4k, GPL-2.0-or-later, score 0.330, `gpl`. Picard is a cross-platform music tagger powered by the MusicBrainz database
- `thebigmunch/audio-metadata`: ★ 61, MIT, score 0.285, `below-floor`, `dead`. A library for reading and, in the future, writing audio metadata. https://audio-metadata.…
- `NeptuneHub/AudioMuse-AI`: ★ 3.1k, AGPL-3.0, score 0.269, `gpl`, `agpl`. AudioMuse-AI uses sonic analysis to rediscover forgotten songs, uncover hidden connection…
- `wiltodelta/remove-ai-watermarks`: ★ 6.8k, Apache-2.0, score 0.202. Remove visible and invisible AI watermarks from images and video, clean supported audio w…
- `supermihi/pytaglib`: ★ 205, GPL-3.0, score 0.138, `gpl`, `below-floor`. Python audio tagging library
- `macr0dev/Audiobooks.bundle`: ★ 612, no license, score 0.131, `no-license`, `dead`. Plex metadata scraper for Audiobooks
- `Blue9/AudioJack-GUI`: ★ 128, no license, score 0.118, `no-license`, `below-floor`, `dead`. :headphones: A YouTube-to-MP3 converter that automatically finds and adds ID3 tags to dow…
- `Blue9/AudioJack`: ★ 35, no license, score 0.094, `no-license`, `below-floor`, `dead`. :sound: A smart YouTube-to-MP3 converter that automatically finds and adds metadata/ID3 t…

### `2c` · Detect a song's tempo (BPM) from audio

_big, standard · python_

Why it matters: Tags often lack BPM; the "same tempo" edges need it.

**Decision: DEPEND** · `CPJKU/madmom` (★ 1.8k, BSD-2-Clause) · confidence 0.62 · decided by rules

Depend on CPJKU/madmom (score 0.48, fit 0.89) for a big, standard piece (an obvious leader usually exists). Rule: big standard -&gt; depend on the leader whole; copying parts out drags tied-together code. Permissive: depend, copy or adapt, keeping the copyright and license notice. Install: uv add madmom. Runner-up: SuperKogito/spafe (0.42).

Install: `uv add madmom`

**License consequence:** BSD-2-Clause (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we depend: Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Obligations:** Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Risks:**
- Below the star floor for its size class: niche, verify quality by reading it.
- License findings disagree (BSD-2-Clause, NOASSERTION): check per-file headers.

**Why the pick scored 0.482:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.89 | 0.35 | lexical 0.82 (matched music, analysis, informat, retrieval, audio); search rank #1 -&gt; 1.00 |
| health | 0.75 | 0.2 | last push 271d ago; 24 contributors; issues closed in ~7d (median of 21); latest release 2954d ago |
| popularity | 0.27 | 0.15 | 1,752 stars, below the 5,000 floor for this size |
| adoption | 0.52 | 0.1 | 17 dependents of pypi:madmom@0.16.1; OpenSSF scorecard 3.8/10; published as pypi:madmom |
| license | 0.50 | 0.1 | NOASSERTION (unknown): License not identified by tools (NOASSERTION): check by hand before copying; depend or reference meanwhile. |
| authenticity | 0.80 | 0.1 | stargazer dates unavailable; 0.171 forks per star looks normal (weak check) |

Caveats on the pick: gate `star_floor` failed (1,752 stars vs 5,000 floor for big_standard); flag `license-unclear`; flag `below-floor`.

**Runner-up:** `SuperKogito/spafe` (★ 485, BSD-3-Clause), score 0.425; 485 stars vs 5,000 floor for big_standard; under 0.25x the floor, so not as a dependency

**Also considered:**
- `RVC-Project/Retrieval-based-Voice-Conversion-WebUI`: ★ 40k, MIT, score 0.347. Easily train a good VC model with voice data &lt;= 10 mins!
- `librosa/librosa`: ★ 10k, ISC, score 0.339. Python library for audio and music analysis
- `Music-and-Culture-Technology-Lab/omnizart`: ★ 2.0k, MIT, score 0.331, `below-floor`. Omniscient Mozart, being able to transcribe everything in the music, including vocal, dru…
- `ultralytics/ultralytics`: ★ 64k, AGPL-3.0, score 0.255, `gpl`, `agpl`. Ultralytics YOLO27, YOLO26, YOLO11, YOLOv8 — object detection, instance segmentation, sem…
- `scaperot/the-BPM-detector-python`: ★ 257, no license, score 0.165, `no-license`, `below-floor`, `dead`. BPM detection for audio files (currently just .wav). Takes in the whole file, and prints…
- `pyNLSE/bpm`: ★ 44, no license, score 0.084, `no-license`, `below-floor`, `dead`. A simple Python-based open source software library for the numerical simulation of the li…
- `jtlicardo/bpmn-assistant`: ★ 183, MIT, score 0.076, `below-floor`. LLM-powered assistant for creating, editing, and interpreting business process diagrams
- `KrzyHonk/bpmn-python`: ★ 80, GPL-3.0, score 0.043, `gpl`, `below-floor`, `stale`. Project for creating a Python library that allows to import/export BPMN diagram (as an XM…

### `2d` · Fingerprint audio to find where one song samples another

_big, unusual · python · needs `2b` · central piece_

Why it matters: The novel core of Music Mapper; most sample relations are not in MusicBrainz.

**Decision: REFERENCE** · `worldveil/dejavu` (★ 6.8k, MIT) · confidence 0.53 · decided by rules

Reference worldveil/dejavu (score 0.35, fit 0.69) for a big, unusual piece (few direct matches). Rule: big unusual -&gt; reference: study the top 2+ repos, then build our own; central/novel piece -&gt; lean reference: own the core, learn from others. Permissive: depend, copy or adapt, keeping the copyright and license notice. Study worldveil/dejavu and AddictedCS/soundfingerprinting side by side before designing ours. Runner-up: AddictedCS/soundfingerprinting (0.32).

**License consequence:** MIT (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we reference: Write our own code; do not paste or closely paraphrase the source.

**Obligations:** Clean-room: study worldveil/dejavu for the approach only; write our own code and do not paste or closely paraphrase it.

**Risks:**
- No recent pushes: may be unmaintained; check open issues before relying on it.

**Why the pick scored 0.347:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.69 | 0.35 | lexical 0.48 (matched audio, fingerprint, recognit); search rank #1 -&gt; 1.00 |
| health | 0.52 | 0.2 | last push 967d ago; 23 contributors; issues closed in ~26d (median of 22); no GitHub releases; n/a (neutral): release |
| popularity | 0.57 | 0.15 | 6,795 stars, above the 5,000 floor for this size |
| adoption | 0.29 | 0.1 | OpenSSF scorecard 2.9/10; packages naming this repo as source do not match its name (likely republished copies) |
| license | 1.00 | 0.1 | MIT (permissive): Permissive: depend, copy or adapt, keeping the copyright and license notice. |
| authenticity | 0.80 | 0.1 | stargazer dates unavailable; 0.215 forks per star looks normal (weak check) |

Caveats on the pick: flag `stale`.

**Runner-up:** `AddictedCS/soundfingerprinting` (★ 1.0k, MIT), score 0.319; 1,046 stars vs 5,000 floor for big_unusual; under 0.25x the floor, so not as a dependency

**Also considered:**
- `modelscope/FunASR`: ★ 21k, MIT, score 0.264. Open-source speech recognition toolkit for training, inference, streaming ASR, VAD, punct…
- `beetbox/pyacoustid`: ★ 416, MIT, score 0.195, `below-floor`. Python bindings for Chromaprint acoustic fingerprinting and the Acoustid Web service
- `nelemans1971/AudioFingerprinting`: ★ 76, MIT, score 0.194, `below-floor`, `dead`. Create and search very large datasets (&gt; 7 million) of audio music fingerprints (also cal…
- `AhmadHassan-BTed/NaSuno-SongHumanizer`: ★ 5.9k, MIT, score 0.192. AI audio watermark removal & forensic anti-attribution toolkit. Neutralizes Suno, Udio, a…
- `JorenSix/Olaf`: ★ 431, AGPL-3.0, score 0.182, `gpl`, `agpl`, `below-floor`. Olaf: Overly Lightweight Acoustic Fingerprinting is a portable acoustic fingerprinting sy…
- `acoustid/chromaprint`: ★ 1.5k, NOASSERTION, score 0.156, `license-unclear`, `below-floor`. C library for generating audio fingerprints used by AcoustID
- `JiahuiYu/audio_recognition`: ★ 167, no license, score 0.111, `no-license`, `below-floor`, `dead`. Audio fingerprinting and recognition in C++
- `dpwe/audfprint`: ★ 627, MIT, score 0.101, `below-floor`, `dead`. Landmark-based audio fingerprinting

### `2e` · Fuzzy-match artist and track names across sources

_small, focused · python_

Why it matters: Lines up local tags with MusicBrainz names before trusting a match.

**Decision: DEPEND** · `rapidfuzz/RapidFuzz` (★ 4.2k, MIT) · confidence 0.84 · decided by rules

Depend on rapidfuzz/RapidFuzz (score 0.64, fit 0.80) for a small, focused piece (one job, readable in full). Rule: small focused and a maintained package exists -&gt; depend. Permissive: depend, copy or adapt, keeping the copyright and license notice. Install: uv add RapidFuzz. Runner-up: MaartenGr/PolyFuzz (0.42).

Install: `uv add RapidFuzz`

**License consequence:** MIT (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we depend: Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Obligations:** Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Why the pick scored 0.643:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.80 | 0.35 | lexical 0.67 (matched fuzzy, match, string); search rank #1 -&gt; 1.00 |
| health | 0.84 | 0.2 | last push 0d ago; 58 contributors; issues closed in ~1201d (median of 14); latest release 14d ago |
| popularity | 0.96 | 0.15 | 4,246 stars, above the 500 floor for this size |
| adoption | 0.87 | 0.1 | 5,374 dependents of pypi:rapidfuzz@3.14.7; OpenSSF scorecard 5.6/10; published as pypi:rapidfuzz |
| license | 1.00 | 0.1 | MIT (permissive): Permissive: depend, copy or adapt, keeping the copyright and license notice. |
| authenticity | 0.80 | 0.1 | stargazer dates unavailable; 0.050 forks per star looks normal (weak check) |

**Runner-up:** `MaartenGr/PolyFuzz` (★ 805, MIT), score 0.420

**Also considered:**
- `seatgeek/thefuzz`: ★ 3.7k, MIT, score 0.391, `stale`. Fuzzy String Matching in Python
- `Bergvca/string_grouper`: ★ 372, MIT, score 0.258, `below-floor`. Super Fast String Matching in Python
- `dedupeio/dedupe`: ★ 4.5k, MIT, score 0.234. :id: A python library for accurate and scalable fuzzy matching, record deduplication and…
- `iesl/stance`: ★ 35, Apache-2.0, score 0.201, `below-floor`, `dead`. Learned string similarity for entity names using optimal transport.
- `Christopher-Thornton/hmni`: ★ 270, MIT, score 0.200, `below-floor`, `stale`. 📛 Fuzzy Name Matching with Machine Learning
- `rapidfuzz/JaroWinkler`: ★ 79, MIT, score 0.194, `below-floor`, `stale`. Python library for fast approximate string matching using Jaro and Jaro-Winkler similarity
- `gandersen101/spaczz`: ★ 259, MIT, score 0.164, `below-floor`, `stale`. Fuzzy matching and more functionality for spaCy.
- `seatgeek/fuzzywuzzy`: ★ 9.2k, GPL-2.0, score 0.312, ineligible, `gpl`, `dead`. Fuzzy String Matching in Python

### `2f` · Reference design: a music library manager that tags from MusicBrainz

_big, standard · python_

Why it matters: Learn import, matching-confidence and plugin design before building ours.

**Decision: DEPEND** · `beetbox/beets` (★ 16k, MIT) · confidence 0.85 · decided by rules

Depend on beetbox/beets (score 0.68, fit 0.87) for a big, standard piece (an obvious leader usually exists). Rule: big standard -&gt; depend on the leader whole; copying parts out drags tied-together code. Permissive: depend, copy or adapt, keeping the copyright and license notice. Install: uv add beets. Runner-up: metabrainz/picard (0.31).

Install: `uv add beets`

**License consequence:** MIT (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we depend: Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Obligations:** Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Risks:**
- Known vulnerabilities (OSV): pypi:beets PYSEC-2026-2397 / CVE-2026-42052: beets has a Cross-site Scripting vulnerabilit, pypi:beets GHSA-3gxm-wfjx-m847 / CVE-2026-42052: beets has a Cross-site Scripting vulnerab

**Why the pick scored 0.675:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.87 | 0.35 | lexical 0.79 (matched music, tag, manag, musicbrainz, brainz); search rank #1 -&gt; 1.00 |
| health | 0.88 | 0.2 | last push 2d ago; 821 contributors; issues closed in ~177d (median of 11); latest release 9d ago |
| popularity | 0.75 | 0.15 | 16,087 stars, above the 5,000 floor for this size |
| adoption | 0.69 | 0.1 | 83 dependents of pypi:beets@2.15.0; OpenSSF scorecard 5.8/10; published as pypi:beets |
| license | 1.00 | 0.1 | MIT (permissive): Permissive: depend, copy or adapt, keeping the copyright and license notice. |
| authenticity | 0.80 | 0.1 | stargazer dates unavailable; 0.139 forks per star looks normal (weak check) |

**Runner-up:** `metabrainz/picard` (★ 5.4k, GPL-2.0-or-later), score 0.308

**Also considered:**
- `Marekkon5/onetagger`: ★ 1.1k, GPL-3.0, score 0.125, `gpl`, `below-floor`. Music tagger for Windows, MacOS and Linux with Beatport, Discogs, Musicbrainz, Spotify, T…
- `keunwoochoi/music-auto_tagging-keras`: ★ 609, MIT, score 0.119, `below-floor`, `dead`. Music auto-tagging models and trained weights in keras/theano
- `quodlibet/quodlibet`: ★ 1.8k, GPL-2.0, score 0.116, `gpl`, `below-floor`. Music player and music library manager for Linux, Windows, and macOS
- `NickvisionApps/Tagger`: ★ 320, MIT, score 0.107, `below-floor`, `stale`. Tag your music
- `librosa/librosa`: ★ 10k, ISC, score 0.096. Python library for audio and music analysis
- `kitao/pyxel`: ★ 19k, NOASSERTION, score 0.009, `license-unclear`. A retro game engine for Python
- `SPlayer-Dev/SPlayer`: ★ 7.3k, AGPL-3.0, score 0.073, ineligible, `gpl`, `agpl`. 🎵 A cross-platform music player with Jellyfin / Navidrome / Emby media server support, wo…
- `Bilalh/Tagger`: ★ 183, no license, score 0.065, ineligible, `no-license`, `below-floor`, `dead`. Tagger music metadata editor which supports batch tag editing and getting tags from VGMdb

### `3a` · Pull accent colors from album artwork

_small, focused · swift_

Why it matters: Gives nodes and panels colors from their artwork.

**Decision: DEPEND** · `Achno/gowall` (★ 2.3k, MIT) · confidence 0.62 · decided by rules

Depend on Achno/gowall (score 0.43, fit 0.66) for a small, focused piece (one job, readable in full). Rule: small focused and a maintained package exists -&gt; depend. Permissive: depend, copy or adapt, keeping the copyright and license notice. Install: .package(url: "https://github.com/Achno/gowall", from: "&lt;latest release tag&gt;"). Runner-up: pixelogik/ColorCube (0.36).

Install: `.package(url: "https://github.com/Achno/gowall", from: "<latest release tag>")`

**License consequence:** MIT (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we depend: Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Obligations:** Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Why the pick scored 0.433:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.66 | 0.35 | lexical 0.67 (matched color, detect, imag); search rank #3 -&gt; 0.64 |
| health | 0.95 | 0.2 | last push 9d ago; 9 contributors; issues closed in ~2d (median of 7); latest release 250d ago |
| popularity | 0.83 | 0.15 | 2,331 stars, above the 500 floor for this size |
| adoption | 0.30 | 0.1 | no registry package built from this repo |
| license | 1.00 | 0.1 | MIT (permissive): Permissive: depend, copy or adapt, keeping the copyright and license notice. |
| authenticity | 0.80 | 0.1 | stargazer dates unavailable; 0.017 forks per star looks normal (weak check) |

**Runner-up:** `pixelogik/ColorCube` (★ 613, MIT), score 0.358

**Also considered:**
- `2dubu/PaletteKit`: ★ 32, MIT, score 0.357, `below-floor`. Extract color palettes from images and make compact image placeholders, in Swift.
- `obskyr/colorgram.py`: ★ 471, MIT, score 0.234, `below-floor`, `dead`. A Python module for extracting colors from images. Get a palette of any picture!
- `morawi/FashionColor-0`: ★ 43, MIT, score 0.197, `below-floor`, `dead`. Color extraction from clothing items
- `dqhieu/UIGradient`: ★ 271, MIT, score 0.177, `below-floor`, `dead`. A simple and powerful library for using gradient layer, image, color
- `zygisS22/color-palette-extraction`: ★ 121, MIT, score 0.165, `below-floor`, `dead`. Create a color palette using median cut with Javascript
- `codrops/ColorExtraction`: ★ 153, no license, score 0.159, `no-license`, `below-floor`, `dead`. Creating a color palette from images in a fun way using CSS Filters and Vibrant.js
- `Boris-Em/ColorKit`: ★ 786, MIT, score 0.126, `stale`. Advanced color manipulation for iOS.
- `jathu/UIImageColors`: ★ 3.3k, MIT, score 0.263, ineligible, `dead`. Fetches the most dominant and prominent colors from an image.

### `3b` · Interactive graph view of artist and sample relationships

_big, standard · swift · needs `3a`_

Why it matters: The main screen of the app; can run in a web view.

**Decision: DEPEND** · `antvis/G6` (★ 12k, MIT) · confidence 0.66 · decided by rules

Depend on antvis/G6 (score 0.45, fit 0.67) for a big, standard piece (an obvious leader usually exists). Rule: big standard -&gt; depend on the leader whole; copying parts out drags tied-together code. Permissive: depend, copy or adapt, keeping the copyright and license notice. Install: .package(url: "https://github.com/antvis/G6", from: "&lt;latest release tag&gt;"). Runner-up: vasturiano/3d-force-graph (0.35).

Install: `.package(url: "https://github.com/antvis/G6", from: "<latest release tag>")`

**License consequence:** MIT (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we depend: Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Obligations:** Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Why the pick scored 0.454:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.67 | 0.35 | lexical 0.45 (matched graph, visualizat); search rank #1 -&gt; 1.00 |
| health | 0.91 | 0.2 | last push 2d ago; 231 contributors; issues closed in ~72d (median of 8); latest release 243d ago |
| popularity | 0.70 | 0.15 | 12,430 stars, above the 5,000 floor for this size |
| adoption | 0.70 | 0.1 | 151 dependents of npm:@antv/g6@5.1.1; OpenSSF scorecard 4.5/10; published as npm:@antv/g6 |
| license | 1.00 | 0.1 | MIT (permissive): Permissive: depend, copy or adapt, keeping the copyright and license notice. |
| authenticity | 0.80 | 0.1 | stargazer dates unavailable; 0.133 forks per star looks normal (weak check) |

**Runner-up:** `vasturiano/3d-force-graph` (★ 6.7k, MIT), score 0.350

**Also considered:**
- `AykutSarac/jsoncrack.com`: ★ 45k, Apache-2.0, score 0.271. ✨ Innovative and open-source visualization application that transforms various data forma…
- `brendangregg/FlameGraph`: ★ 20k, no license, score 0.237, `no-license`, `stale`. Stack trace visualizer
- `vasturiano/react-force-graph`: ★ 3.4k, MIT, score 0.226, `below-floor`. React component for 2D, 3D, VR and AR force directed graphs
- `dominikbraun/graph`: ★ 2.2k, Apache-2.0, score 0.192, `below-floor`, `stale`. A library for creating generic graph data structures and modifying, analyzing, and visual…
- `eisman/neo4jd3`: ★ 1.5k, MIT, score 0.170, `below-floor`, `dead`. Neo4j graph visualization using D3.js
- `yangcc-lab/histcite-mac`: ★ 2, MIT, score 0.158, `below-floor`. HistCite Mac: free, native macOS bibliometric analysis for Web of Science. LCS/GCS and ci…
- `davidpiegza/Graph-Visualization`: ★ 617, NOASSERTION, score 0.155, `license-unclear`, `below-floor`, `dead`. 3D graph visualization with WebGL / Three.js
- `uber/react-vis-force`: ★ 408, NOASSERTION, score 0.141, `license-unclear`, `below-floor`, `dead`. d3-force graphs as React Components.

### `3c` · Auto-update a Mac app shipped outside the App Store

_big, standard · swift_

Why it matters: Signed downloads outside the App Store need a standard update path.

**Decision: DEPEND** · `sparkle-project/Sparkle` (★ 10k, BSD-2-Clause) · confidence 0.76 · decided by rules

Depend on sparkle-project/Sparkle (score 0.50, fit 0.79) for a big, standard piece (an obvious leader usually exists). Rule: big standard -&gt; depend on the leader whole; copying parts out drags tied-together code. Permissive: depend, copy or adapt, keeping the copyright and license notice. Install: .package(url: "https://github.com/sparkle-project/Sparkle", from: "&lt;latest release tag&gt;"). Runner-up: electron-userland/electron-builder (0.31).

Install: `.package(url: "https://github.com/sparkle-project/Sparkle", from: "<latest release tag>")`

**License consequence:** BSD-2-Clause (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we depend: Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Obligations:** Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Risks:**
- License findings disagree (BSD-2-Clause, NOASSERTION, Zlib): check per-file headers.

**Why the pick scored 0.501:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.79 | 0.35 | lexical 0.65 (matched maco, updat, softwar); search rank #1 -&gt; 1.00 |
| health | 1.00 | 0.2 | last push 0d ago; 236 contributors; issues closed in ~0d (median of 5); latest release 2d ago |
| popularity | 0.65 | 0.15 | 10,065 stars, above the 5,000 floor for this size |
| adoption | 0.35 | 0.1 | OpenSSF scorecard 3.8/10; no registry package built from this repo |
| license | 0.50 | 0.1 | NOASSERTION (unknown): License not identified by tools (NOASSERTION): check by hand before copying; depend or reference meanwhile. |
| authenticity | 0.80 | 0.1 | stargazer dates unavailable; 0.116 forks per star looks normal (weak check) |

Caveats on the pick: flag `license-unclear`.

**Runner-up:** `electron-userland/electron-builder` (★ 15k, MIT), score 0.314

**Also considered:**
- `vslavik/winsparkle`: ★ 1.5k, MIT, score 0.280, `below-floor`. App update framework for Windows, inspired by Sparkle for macOS
- `sbabic/swupdate`: ★ 1.9k, GPL-2.0, score 0.162, `gpl`, `below-floor`. Software Update for Embedded Systems
- `rauc/rauc`: ★ 1.3k, LGPL-2.1, score 0.162, `below-floor`. Safe and secure software updates for embedded Linux
- `kizitonwose/PodsUpdater`: ★ 523, MIT, score 0.160, `below-floor`, `dead`. A macOS app that helps you manage dependency releases in your Podfile.
- `mangerlahn/Latest`: ★ 4.9k, GPL-3.0, score 0.146, `gpl`, `below-floor`. A small utility app for macOS that makes sure you know about all the latest updates to th…
- `MonitorControl/MonitorControl`: ★ 35k, MIT, score 0.141. 🖥 Control your display's brightness & volume on your Mac as if it was a native Apple Disp…
- `iffy/electron-updater-example`: ★ 630, Unlicense, score 0.126, ineligible, `below-floor`, `dead`. A complete example showing how to use `electron-updater`
- `clearlinux/swupd-client`: ★ 121, NOASSERTION, score 0.115, ineligible, `license-unclear`, `below-floor`. Software update client

### `3d` · User-set global keyboard shortcuts in a Mac app

_small, focused · swift_

Why it matters: Bring up the app and search from anywhere.

**Decision: DEPEND** · `sindresorhus/KeyboardShortcuts` (★ 2.7k, MIT) · confidence 0.83 · decided by rules

Depend on sindresorhus/KeyboardShortcuts (score 0.62, fit 0.85) for a small, focused piece (one job, readable in full). Rule: small focused and a maintained package exists -&gt; depend. Permissive: depend, copy or adapt, keeping the copyright and license notice. Install: .package(url: "https://github.com/sindresorhus/KeyboardShortcuts", from: "&lt;latest release tag&gt;"). Runner-up: soffes/HotKey (0.32).

Install: `.package(url: "https://github.com/sindresorhus/KeyboardShortcuts", from: "<latest release tag>")`

**License consequence:** MIT (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we depend: Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Obligations:** Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Why the pick scored 0.615:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.85 | 0.35 | lexical 0.75 (matched shortcut, global, user, maco); search rank #1 -&gt; 1.00 |
| health | 0.84 | 0.2 | last push 95d ago; 36 contributors; issues closed in ~494d (median of 24); latest release 95d ago |
| popularity | 0.87 | 0.15 | 2,749 stars, above the 500 floor for this size |
| adoption | 0.33 | 0.1 | OpenSSF scorecard 3.5/10; no registry package built from this repo |
| license | 1.00 | 0.1 | MIT (permissive): Permissive: depend, copy or adapt, keeping the copyright and license notice. |
| authenticity | 0.80 | 0.1 | stargazer dates unavailable; 0.092 forks per star looks normal (weak check) |

**Runner-up:** `soffes/HotKey` (★ 1.1k, MIT), score 0.320

**Also considered:**
- `MonitorControl/MonitorControl`: ★ 35k, MIT, score 0.288. 🖥 Control your display's brightness & volume on your Mac as if it was a native Apple Disp…
- `zenangst/KeyboardCowboy`: ★ 2.3k, NOASSERTION, score 0.260, `license-unclear`. :keyboard: The missing keyboard shortcut utility for macOS
- `mmathys/noswoosh`: ★ 116, MIT, score 0.232, `below-floor`. Instant, animation-free switching between macOS Spaces (3-finger swipe or Ctrl+←/→). macO…
- `rxhanson/Rectangle`: ★ 31k, NOASSERTION, score 0.225, `license-unclear`. Move and resize windows on macOS with keyboard shortcuts and snap areas
- `jordanbaird/SwiftKeys`: ★ 57, MIT, score 0.180, `below-floor`, `stale`. Global macOS key commands
- `Mike-Acb/snapdock`: ★ 109, MIT, score 0.171, `below-floor`. Launch and switch macOS apps with keyboard shortcuts that follow your Dock. A free, open-…
- `Wunderlandmedia/HotkeyClash`: ★ 265, GPL-2.0, score 0.151, `gpl`, `below-floor`. Find where your keyboard shortcuts clash. A free, open-source macOS menu bar app that det…
- `rahatsagor/CmdPalm`: ★ 246, AGPL-3.0, score 0.093, `gpl`, `agpl`, `below-floor`. See and control your Mac from iPhone, iPad or Android: screen mirroring, trackpad, keyboa…

### `3e` · Read what's playing in Apple Music on macOS

_small, focused · swift_

Why it matters: Highlights the current song in the graph.

**Decision: REFERENCE** · `HarshilShah/DeckTransition` (★ 2.2k, MIT) · confidence 0.57 · decided by rules

Reference HarshilShah/DeckTransition (score 0.44, fit 0.74) for a small, focused piece (one job, readable in full). Rule: small focused but ~64 KB of source &gt; 60 KB -&gt; too big to copy; no package found, reference it. Permissive: depend, copy or adapt, keeping the copyright and license notice. Runner-up: Yvsleyen00941/Needle (0.42).

**License consequence:** MIT (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we reference: Write our own code; do not paste or closely paraphrase the source.

**Obligations:** Clean-room: study HarshilShah/DeckTransition for the approach only; write our own code and do not paste or closely paraphrase it.

**Risks:**
- No activity for years: treat as unmaintained.

**Why the pick scored 0.442:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.74 | 0.35 | lexical 0.61 (matched now, play, appl, music, os); search rank #2 -&gt; 0.94 |
| health | 0.59 | 0.2 | last push 1673d ago; 12 contributors; issues closed in ~21d (median of 15); latest release 2663d ago; small piece: a finished library may rarely change, penalty softened |
| popularity | 0.82 | 0.15 | 2,171 stars, above the 500 floor for this size |
| adoption | 0.30 | 0.1 | no registry package built from this repo |
| license | 1.00 | 0.1 | MIT (permissive): Permissive: depend, copy or adapt, keeping the copyright and license notice. |
| authenticity | 0.80 | 0.1 | stargazer dates unavailable; 0.074 forks per star looks normal (weak check) |

Caveats on the pick: flag `dead`.

**Runner-up:** `Yvsleyen00941/Needle` (★ 5, MIT), score 0.425; 5 stars vs 500 floor for small_focused; under 0.25x the floor, so not as a dependency

**Also considered:**
- `ivanvorobei/SPStorkController`: ★ 2.7k, MIT, score 0.421, `dead`. Now playing controller from Apple Music, Mail & Podcasts Apple's apps.
- `elysia395/dsh-wallpaper-engine`: ★ 9.9k, MIT, score 0.375. 把本机 Wallpaper Engine 的壁纸搬进 DSH 网页界面：场景壁纸由内置 MIT 开源引擎 WebWallGL 实时 WebGL 渲染（粒子 / puppet 骨骼…
- `wsmd/github-now-playing`: ★ 76, MIT, score 0.336, `below-floor`, `dead`. 🎵 Display what you're listening to right on your Github profile
- `nickustinov/itsytv-macos`: ★ 677, MIT, score 0.324. The missing Apple TV remote app for macOS
- `davicorreiajr/spotify-now-playing`: ★ 214, MIT, score 0.304, `below-floor`, `dead`. Spotify now playing information and control popup for macOS menu bar
- `kirtan-shah/nowplaying-cli`: ★ 307, GPL-3.0, score 0.250, `gpl`, `below-floor`. macOS command-line utility for retrieving currently playing media
- `tanguyantoine/react-native-music-control`: ★ 694, MIT, score 0.300, ineligible, `dead`. Display and manage media controls on lock screen and notification center for iOS and Andr…
- `paced/now-playing`: ★ 84, MIT, score 0.231, ineligible, `below-floor`, `dead`. A macOS application for Spotify notifications and a now playing visual widget!

## Build ourselves

- **`2d` Fingerprint audio to find where one song samples another**: write our own, after studying `worldveil/dejavu` (reference only, clean-room).
- **`3e` Read what's playing in Apple Music on macOS**: write our own, after studying `HarshilShah/DeckTransition` (reference only, clean-room).

## Risks

- **`1a`** (depend)
  - License findings disagree (Apache-2.0, Apache-2.0 OR MIT, MIT): check per-file headers
  - Reading the repo was incomplete (1 error(s)); evidence is partial
- **`1c`** (depend)
  - runner-up `alyssaxuu/screenity` is GPL-3.0: reference only, do not copy
- **`2a`** (depend)
  - runner-up `metabrainz/picard` is GPL-2.0-or-later: reference only, do not copy
  - Known vulnerabilities (OSV): pypi:beets PYSEC-2026-2397 / CVE-2026-42052: beets has a Cross-site Scripting vulnerabilit, pypi:beets GHSA-3gxm-wfjx-m847 / CVE-2026-42052: beets has a Cross-site Scripting vulnerab
- **`2b`** (depend)
  - runner-up `quodlibet/mutagen` is GPL-2.0-or-later: reference only, do not copy
  - Known vulnerabilities (OSV): pypi:tinytag GHSA-24cc-9352-h2pg / CVE-2026-104266: tinytag: Infinite loop when parsing ce, pypi:tinytag PYSEC-2026-3386 / CVE-2026-32889: Denial of service via non-terminating SYLT , pypi:tinytag GHSA-f4rq-2259-hv29 / CVE-2026-32889: Denial of service via non-terminating S
- **`2c`** (depend)
  - runner-up `SuperKogito/spafe` flagged `stale`
  - Below the star floor for its size class: niche, verify quality by reading it
  - License findings disagree (BSD-2-Clause, NOASSERTION): check per-file headers
- **`2d`** (reference)
  - pick `worldveil/dejavu` flagged `stale`
  - No recent pushes: may be unmaintained; check open issues before relying on it
- **`2f`** (depend)
  - runner-up `metabrainz/picard` is GPL-2.0-or-later: reference only, do not copy
  - Known vulnerabilities (OSV): pypi:beets PYSEC-2026-2397 / CVE-2026-42052: beets has a Cross-site Scripting vulnerabilit, pypi:beets GHSA-3gxm-wfjx-m847 / CVE-2026-42052: beets has a Cross-site Scripting vulnerab
- **`3a`** (depend)
  - runner-up `pixelogik/ColorCube` flagged `dead`
- **`3c`** (depend)
  - License findings disagree (BSD-2-Clause, NOASSERTION, Zlib): check per-file headers
- **`3d`** (depend)
  - runner-up `soffes/HotKey` flagged `stale`
- **`3e`** (reference)
  - pick `HarshilShah/DeckTransition` flagged `dead`
  - No activity for years: treat as unmaintained

## Cost

| Stage | Searches | Core calls | Other calls | Cached | LLM calls | LLM tokens (in/out) | Seconds |
|---|---|---|---|---|---|---|---|
| pieces | 0 | 0 | 0 | 0 | 0 | 0 / 0 | 0.0 |
| search | 25 | 63 | 0 | 102 | 0 | 0 / 0 | 127.6 |
| score | 0 | 26 | 18 | 0 | 0 | 0 / 0 | 12.0 |
| read | 0 | 36 | 1 | 212 | 0 | 0 / 0 | 38.3 |
| decide | 0 | 0 | 0 | 0 | 0 | 0 / 0 | 0.0 |
| report | 0 | 0 | 0 | 0 | 0 | 0 / 0 | 0.0 |
| **total** | **25** | **125** | **19** | **314** | **0** | **0 / 0** | **178.0** |

GitHub responses: 10.1 MB raw, trimmed to 146 KB before anything reached a model.

Repo reading pulled about 81,483 tokens of README/LICENSE/manifest/code into context.

## How to read this

- **depend**: install the package; **copy**: vendor the code unchanged and keep its notices; **adapt**: copy then change it, marking the changes; **reference**: study the approach, write our own (clean-room); **build**: nothing fit, write it.
- Scores are weighted sums of parts, each 0–1: fit, health, popularity, adoption, license, authenticity. Gates either remove a candidate (hard) or restrict its modes (soft). Weights live in `config/puzzle.yaml`.
- Licenses come from tools (GitHub's license field, LICENSE text fingerprints, SPDX headers), never from a model's guess. The license consequence assumes the project policy above. Not legal advice.
- Next: `ASSEMBLY.md` is the step-by-step plan for the implementing agent; `THIRD_PARTY_NOTICES.md` and `puzzle-ledger.json` record provenance; `board.html` shows this run as a puzzle board.
