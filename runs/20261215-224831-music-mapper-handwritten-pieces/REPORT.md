# Puzzle report: music-mapper-handwritten-pieces

Run `20261215-224831-music-mapper-handwritten-pieces` · 2026-12-16 · plan `examples/pieces/music-mapper.yaml` · search strategy set `puzzle` · policy: MIT, public

**15 pieces: 9 depend · 1 copy · 5 reference**

| # | Piece | Size | Decision | Pick | License | Runner-up |
|---|---|---|---|---|---|---|
| `1a` | Turn a codebase into a captioned diagram walkthrough video | big, unusual | **depend** | `tt-a1i/archify` ★ 111k | Apache-2.0 OR MIT | `ahmedkhaleel2004/gitdiagram` |
| `1b` | Let a coding agent click through and control a desktop app | big, standard | **depend** | `trycua/cua` ★ 36k | MIT | `vercel-labs/agent-desktop` |
| `1c` | Record the screen with auto-zoom and export a polished demo video | big, standard | **reference** | `CapSoftware/Cap` ★ 27k | AGPL-3.0 | `NickeManarin/ScreenToGif` |
| `1d` | Join video clips and a title card into one video from code | big, standard | **depend** | `remotion-dev/remotion` ★ 80k | MIT-0 | `Zulko/moviepy` |
| `2a` | Query the MusicBrainz API from Python | small, focused | **depend** | `alastair/python-musicbrainzngs` ★ 296 | BSD-2-Clause | `beetbox/beets` |
| `2b` | Read and write audio file tags (ID3, MP4, FLAC) | small, focused | **reference** | `quodlibet/mutagen` ★ 2.0k | GPL-2.0-or-later | `puddletag/puddletag` |
| `2c` | Detect a song's tempo (BPM) from audio | big, standard | **depend** | `librosa/librosa` ★ 10k | ISC | `scaperot/the-BPM-detector-python` |
| `2d` | Fingerprint audio to find where one song samples another _(central)_ | big, unusual | **reference** | `worldveil/dejavu` ★ 6.8k | MIT | `dpwe/audfprint` |
| `2e` | Fuzzy-match artist and track names across sources | small, focused | **depend** | `rapidfuzz/RapidFuzz` ★ 4.2k | MIT | `seatgeek/thefuzz` |
| `2f` | Reference design: a music library manager that tags from MusicBrainz | big, standard | **reference** | `beetbox/beets` ★ 16k | MIT | `metabrainz/picard` |
| `3a` | Pull accent colors from album artwork | small, focused | **copy** | `2dubu/PaletteKit` ★ 32 | MIT | `indragiek/DominantColor` |
| `3b` | Interactive graph view of artist and sample relationships | big, standard | **depend** | `antvis/G6` ★ 12k | MIT | `vasturiano/3d-force-graph` |
| `3c` | Auto-update a Mac app shipped outside the App Store | big, standard | **depend** | `sparkle-project/Sparkle` ★ 10k | BSD-2-Clause | `electron-userland/electron-builder` |
| `3d` | User-set global keyboard shortcuts in a Mac app | small, focused | **depend** | `sindresorhus/KeyboardShortcuts` ★ 2.7k | MIT | `soffes/HotKey` |
| `3e` | Read what's playing in Apple Music on macOS | small, focused | **reference** | `Yvsleyen00941/Needle` ★ 5 | MIT | `kirtan-shah/nowplaying-cli` |

## Pieces

### `1a` · Turn a codebase into a captioned diagram walkthrough video

_big, unusual_

Why it matters: The launch video needs an architecture explainer without hand-drawn diagrams.

**Decision: DEPEND** · `tt-a1i/archify` (★ 111k, Apache-2.0 OR MIT) · confidence 0.80 · decided by rules+llm:claude-cli

archify matches the piece directly. Its README lists codebase-to-diagram output and story walkthroughs with 1080p video (fit 0.92, LLM 3/3). It is healthy: last push 0 days ago, 114 contributors, a release 10 days ago, and issues closed in about 4 days. The license is permissive (Apache-2.0 OR MIT), which is compatible with our MIT public project, and no flags or vulnerabilities were reported. It is also published as npm:@tt-a1i/archify-dsh, so depending on it is the cheapest route. gitdiagram is a good fallback because it makes captioned videos, but it is a hosted web app with a lower fit (0.75) and no package.

Install: `npm i archify-repository`

**License consequence:** Apache-2.0 OR MIT (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we depend: Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing. Apache-2.0: carry the upstream NOTICE file if it has one; state changes.

**Obligations:** Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing. Apache-2.0: carry the upstream NOTICE file if it has one; state changes.

**Risks:**
- License findings disagree (Apache-2.0, Apache-2.0 OR MIT, MIT): check per-file headers.
- Reading the repo was incomplete (1 error(s)); evidence is partial.
- No dependents of the npm package, so adoption is unproven
- Package name archify-dsh may not expose the video walkthrough feature as a library; it may be an agent skill or CLI workflow
- Star count of 111k is unusually high and the authenticity check was weak because stargazer dates were unavailable
- Large repo (8.8 MB, 309 source files) with fast churn may cause API drift
- Video output may need an AI agent in the loop and not be fully automated

**Why the pick scored 0.757:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.92 | 0.35 | lexical 0.89 (matched codebas, diagram, architectur, visualizat, video, walkthrough); search rank #2 -&gt; 0.58; LLM 3/3: Codebase to diagrams, with Story video and PR walkthrough features; closest match. |
| health | 1.00 | 0.2 | last push 0d ago; 114 contributors; issues closed in ~4d (median of 8); latest release 10d ago |
| popularity | 1.00 | 0.15 | 111,034 stars, above the 5,000 floor for this size |
| adoption | 0.29 | 0.1 | 0 dependents of npm:@tt-a1i/archify-dsh@1.2.0; published as npm:@tt-a1i/archify-dsh |
| license | 1.00 | 0.1 | Apache-2.0 (permissive): Permissive: depend, copy or adapt, keeping the copyright and license notice. |
| authenticity | 0.80 | 0.1 | stargazer dates unavailable; 0.069 forks per star looks normal (weak check) |

**Runner-up:** `ahmedkhaleel2004/gitdiagram` (★ 20k, MIT), score 0.471

**Also considered:**
- `motion-canvas/motion-canvas`: ★ 21k, MIT, score 0.305. Visualize Your Ideas With Code
- `iart-ai/explainer-video-skills`: ★ 254, MIT, score 0.241, `below-floor`. Explainer video skills for Claude Code: script, storyboard, and render narrated explainer…
- `CodeBoarding/CodeBoarding`: ★ 2.7k, MIT, score 0.183, `below-floor`. Interactive architecture diagrams for codebases
- `mingrammer/diagrams`: ★ 43k, MIT, score 0.171. :art: Diagram as Code for prototyping cloud system architectures
- `oh-my-mermaid/oh-my-mermaid`: ★ 3.5k, MIT, score 0.169, `below-floor`. Turn complex codebases into clear, navigable architecture diagrams with Claude Code.
- `Cocoon-AI/architecture-diagram-generator`: ★ 7.8k, MIT, score 0.152. Generate beautiful dark-themed system architecture diagrams as standalone HTML/SVG files.…
- `Agents365-ai/drawio-skill`: ★ 11k, MIT, score 0.146. Agent skill that turns natural language, code, Terraform/K8s, SQL, OpenAPI, AsyncAPI, Pro…
- `excalidraw/excalidraw`: ★ 138k, MIT, score 0.137. Virtual whiteboard for sketching hand-drawn like diagrams
- `algorithm-visualizer/algorithm-visualizer`: ★ 50k, MIT, score 0.131, `stale`. :fireworks:Interactive Online Platform that Visualizes Algorithms from Code
- `cclank/lanshu-animated-architecture-diagram`: ★ 1.1k, MIT, score 0.122, `below-floor`. Premium hand-drawn animated architecture diagram Codex skill
- `fzaninotto/CodeFlower`: ★ 713, MIT, score 0.089, `below-floor`. Source code visualization utility written in JavaScript with d3.js. Does your code look b…
- `kennethleungty/Neural-Network-Architecture-Diagrams`: ★ 1.2k, MIT, score 0.036, `below-floor`, `stale`. Diagrams for visualizing neural network architecture
- `kymjs/TheMVP`: ★ 1.7k, Apache-2.0, score 0.023, `below-floor`. An Android MVP Architecture Diagram Framwork.
- `lawrencesystems/Draw_IO_Diagrams`: ★ 203, no license, score 0.018, `no-license`, `below-floor`, `stale`. Diagrams used in my YouTube Videos
- `NickQiZhu/d3-cookbook`: ★ 660, MIT, score 0.011, `below-floor`, `dead`. Source code for "Data Visualization with D3 Cookbook"
- `iam-veeramalla/gcp-zero-to-hero`: ★ 817, MIT, score 0.147, ineligible, `below-floor`. Learn GCP (Google Cloud Platform) from scratch. Learn through video tutorials, notes and…
- `terkelg/awesome-creative-coding`: ★ 16k, no license, score 0.094, ineligible, `no-license`. Creative Coding: Generative Art, Data visualization, Interaction Design, Resources.
- `scotthmurray/d3-book`: ★ 2.4k, NOASSERTION, score 0.072, ineligible, `license-unclear`, `below-floor`. Code examples for “Interactive Data Visualization for the Web”

### `1b` · Let a coding agent click through and control a desktop app

_big, standard_

Why it matters: Repeatable app recordings instead of manual takes.

**Decision: DEPEND** · `trycua/cua` (★ 36k, MIT) · confidence 0.72 · decided by rules+llm:claude-cli

trycua/cua fits the piece well (fit 0.89). It ships Cua Driver for desktop automation, is MIT licensed, and is published as npm:@trycua/cua. Its health is excellent: last push today, 170 contributors, and a release 1 day ago. It is a big standard piece, so depending on the leader whole beats copying parts out of an 84 MB multi-language repo. vercel-labs/agent-desktop is a close alternative. It is a lean accessibility-tree CLI with a slightly higher fit (0.93), but it has fewer contributors and slower issue turnaround (~21 days).

Install: `uv add cua-workspace`

**License consequence:** MIT (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we depend: Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Obligations:** Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Risks:**
- Reading the repo was incomplete (1 error(s)); evidence is partial.
- The repo is a large monorepo (Cua Spaces, Lume, models, bench), so the desktop driver is only one part of it and the install may be heavier than needed.
- Only a PyPI package (cua-workspace) is listed in the repo read, so confirm which package actually exposes the driver.
- Stargazer dates are unavailable, so the authenticity check is weak.
- Agent-desktop may be a leaner fit if only accessibility-tree control is needed.

**Why the pick scored 0.799:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.89 | 0.35 | lexical 0.67 (matched comput, desktop, automat, agent); search rank #2 -&gt; 0.70; LLM 3/3: Computer-use agent drivers and cross-OS sandboxes for controlling desktops. |
| health | 1.00 | 0.2 | last push 0d ago; 170 contributors; issues closed in ~0d (median of 10); latest release 1d ago |
| popularity | 0.93 | 0.15 | 35,939 stars, above the 5,000 floor for this size |
| adoption | 1.00 | 0.1 | published as npm:@trycua/cua; dependents unknown (best effort) |
| license | 1.00 | 0.1 | MIT (permissive): Permissive: depend, copy or adapt, keeping the copyright and license notice. |
| authenticity | 0.80 | 0.1 | stargazer dates unavailable; 0.075 forks per star looks normal (weak check) |

**Runner-up:** `vercel-labs/agent-desktop` (★ 29k, Apache-2.0), score 0.738

**Also considered:**
- `iFurySt/open-computer-use`: ★ 3.3k, MIT, score 0.603, `below-floor`. 👾 Open Computer Use – Open-Source Alternative to Codex Computer Use
- `e2b-dev/open-computer-use`: ★ 2.4k, Apache-2.0, score 0.479, `below-floor`. AI computer use powered by open source LLMs and E2B Desktop Sandbox
- `octalmage/robotjs`: ★ 13k, MIT, score 0.312. Node.js Desktop Automation.
- `google-gemini/computer-use-preview`: ★ 3.3k, Apache-2.0, score 0.279, `below-floor`
- `browser-use/browser-use`: ★ 124k, MIT, score 0.177. Stealth browser infrastructure for AI agents. 90.5% through bot walls on Stealth Bench V2…
- `NanmiCoder/cc-haha`: ★ 16k, NOASSERTION, score 0.169, `license-unclear`. 本地优先的跨平台 Claude Code / AI Agent 桌面工作台：多 Agent 协作、Git Worktree、代码 Diff、技能市场、多模型、Computer U…
- `flameshot-org/flameshot`: ★ 32k, GPL-3.0, score 0.047, `gpl`. Powerful yet simple to use screenshot software :desktop_computer: :camera_flash:
- `alandtse/alexa_media_player`: ★ 2.0k, Apache-2.0, score 0.023, `below-floor`. This is a custom component to allow control of Amazon Alexa devices in Home Assistant usi…
- `custom-components/places`: ★ 225, GPL-3.0, score 0.006, `gpl`, `below-floor`. Component to integrate with OpenStreetMap Reverse Geocode (places)

### `1c` · Record the screen with auto-zoom and export a polished demo video

_big, standard · needs `1b`_

Why it matters: Captures the agent-driven walkthrough with zoom into the action.

**Decision: REFERENCE** · `CapSoftware/Cap` (★ 27k, AGPL-3.0) · confidence 0.55 · decided by rules+llm:claude-cli

The piece is about auto-zoom into the action and a polished exported demo. Cap is the closest product match (fit 0.65, LLM notes auto-zoom, Studio Mode editing), and it is very healthy (pushed 0d ago, release 2d ago). Its license is AGPL-3.0 (network copyleft, low-confidence detection, license-unclear flag), so the rules allow only reference. That means we can learn how it does zoom and export but must write our own code. ScreenToGif is permissive and healthy, but it is a Windows WPF desktop app with no registry package, and its fit detail says it has no auto-zoom. Depending on it would not do the whole job.

**License consequence:** AGPL-3.0 (network_copyleft; project license MIT, public). AGPL and the project will be published: reference only. If we reference: Write our own code; do not paste or closely paraphrase the source.

**Obligations:** Clean-room: study CapSoftware/Cap for the approach only; write our own code and do not paste or closely paraphrase it.

**Risks:**
- Copyleft license (network copyleft): copying or adapting would make a published project carry the same license.
- License findings disagree (AGPL-3.0, MIT, NOASSERTION): check per-file headers.
- Writing our own auto-zoom and export code costs more than installing a package.
- Cap's license detection is low-confidence (NOASSERTION vs AGPL-3.0), so read the real license before reusing anything beyond ideas.
- ScreenToGif is a standalone Windows app, not a library, so it would be hard to drive from an agent pipeline.
- The rules' choice (depend on ScreenToGif) is overridden here, and it may be right if auto-zoom turns out to be optional.

**Why the pick scored 0.381:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.65 | 0.35 | lexical 0.48 (matched screen, record); search rank #3 -&gt; 0.85; LLM 2/3: Loom alternative making polished, shareable recordings; closest product match, auto-zoom unstated. |
| health | 0.90 | 0.2 | last push 0d ago; 178 contributors; latest release 2d ago; n/a (neutral): issues |
| popularity | 0.86 | 0.15 | 26,621 stars, above the 5,000 floor for this size |
| adoption | 0.30 | 0.1 | no registry package built from this repo |
| license | 0.50 | 0.1 | NOASSERTION (unknown): License not identified by tools (NOASSERTION): check by hand before copying; depend or reference meanwhile. |
| authenticity | 0.80 | 0.1 | stargazer dates unavailable; 0.098 forks per star looks normal (weak check) |

Caveats on the pick: flag `license-unclear`.

**Runner-up:** `NickeManarin/ScreenToGif` (★ 28k, MS-PL), score 0.426

**Also considered:**
- `wulkano/Kap`: ★ 19k, MIT, score 0.364, `stale`. An open-source screen recorder built with web technology
- `alyssaxuu/screenity`: ★ 19k, GPL-3.0, score 0.357, `gpl`. The free and privacy-friendly screen recorder with no limits 🎥
- `Genymobile/scrcpy`: ★ 158k, Apache-2.0, score 0.190. Display and control your Android device
- `MathewSachin/Captura`: ★ 11k, MIT, score 0.184. Capture Screen, Audio, Cursor, Mouse Clicks and Keystrokes
- `obsproject/obs-studio`: ★ 81k, GPL-2.0, score 0.182, `gpl`. OBS Studio - Free and open source software for live streaming and screen recording
- `microsoft/skill-recorder`: ★ 6.0k, MIT, score 0.154. Desktop app that records your on-screen work session and uses the GitHub Copilot SDK to r…
- `muaz-khan/RecordRTC`: ★ 6.9k, MIT, score 0.148, `stale`. RecordRTC is WebRTC JavaScript library for audio/video as well as screen activity recordi…
- `ShareX/ShareX`: ★ 42k, GPL-3.0, score 0.147, `gpl`. ShareX is a free and open-source application that enables users to capture or record any…
- `Isvisoft/flutter_screen_recording`: ★ 172, MIT, score 0.133, `below-floor`. A new Flutter plugin for record the screen.
- `rdp/screen-capture-recorder-to-video-windows-free`: ★ 2.3k, NOASSERTION, score 0.126, `license-unclear`, `below-floor`. a free open source windows "screen capture" device and recorder (also allows VLC/ffmpeg a…
- `HBiSoft/HBRecorder`: ★ 507, MIT, score 0.120, `below-floor`, `stale`. Lightweight screen recording Android library
- `saki4510t/ScreenRecordingSample`: ★ 192, Apache-2.0, score 0.104, `below-floor`, `dead`. Simultaneous audio and screen recording sample using MediaCodec/MediaMuxer/VirtualDisplay
- `v8hid/infinite-zoom-automatic1111-webui`: ★ 671, MIT, score 0.041, `below-floor`. infinite zoom effect extension for AUTOMATIC1111's webui - stable diffusion
- `Anish-Malla/Zoom-Automation-Python`: ★ 66, MIT, score 0.032, `below-floor`, `stale`. This project sign into your zoom meetings / classes on time automatically for you.
- `raman325/ha-zoom-automation`: ★ 67, MIT, score 0.029, `below-floor`. Custom Home Assistant component for Zoom. Tracks when you are connected to a Zoom call by…
- `prashanth-up/Zoom-Automation`: ★ 82, GPL-3.0, score 0.020, `gpl`, `below-floor`, `dead`. An Automation script to automatically join a scheduled zoom meeting at a specific time wi…
- `Mizan-Ali/Zoom_Automation`: ★ 93, no license, score 0.019, `no-license`, `below-floor`, `dead`. A python script that automatically joins a zoom meeting based on your timetable.
- `Carbs0126/AutoZoomInImageView`: ★ 98, no license, score 0.019, `no-license`, `below-floor`, `dead`. an imageview which can auto zoom in by keeping center of the content draw at the center o…

### `1d` · Join video clips and a title card into one video from code

_big, standard · needs `1a`, `1c`_

Why it matters: Lets the demo be regenerated when the app changes.

**Decision: DEPEND** · `remotion-dev/remotion` (★ 80k, MIT-0) · confidence 0.72 · decided by rules+llm:claude-cli

Remotion fits the piece best (fit 0.86, LLM 3/3). It sequences clips and title cards into one MP4 from code, so the demo can be regenerated when the app changes. It is very healthy: pushed today, 544 contributors, and a release 2 days ago. The repo license shows MIT-0 (permissive) by file match, though the registry reports NOASSERTION, so depending is safer than copying. MoviePy is a sound fallback with a clear MIT license, but its health is weaker (last release 573d ago, issues closed in ~641d).

Install: `npm i remotion-monorepo`

**License consequence:** MIT-0 (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we depend: Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Obligations:** Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Risks:**
- License findings disagree (MIT-0, NOASSERTION): check per-file headers.
- Reading the repo was incomplete (1 error(s)); evidence is partial.
- License reported as NOASSERTION by tools; file match says MIT-0, so verify by hand
- Remotion is a large React/Node/Chromium toolchain, heavy for a simple concatenation
- Adoption signal is weak because the npm package name matched is a port (@ohos-ports/remotion-cli)
- If the project is Python, MoviePy fits the stack better

**Why the pick scored 0.622:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.86 | 0.35 | lexical 0.33 (matched video); search rank #1 -&gt; 1.00; LLM 3/3: React-based programmatic video that sequences clips and title cards into one MP4. |
| health | 1.00 | 0.2 | last push 0d ago; 544 contributors; issues closed in ~0d (median of 12); latest release 2d ago |
| popularity | 1.00 | 0.15 | 79,705 stars, above the 5,000 floor for this size |
| adoption | 0.29 | 0.1 | 0 dependents of npm:@ohos-ports/remotion-cli@4.0.507-beta.5; published as npm:@ohos-ports/remotion-cli |
| license | 0.50 | 0.1 | NOASSERTION (unknown): License not identified by tools (NOASSERTION): check by hand before copying; depend or reference meanwhile. |
| authenticity | 0.80 | 0.1 | stargazer dates unavailable; 0.088 forks per star looks normal (weak check) |

Caveats on the pick: flag `license-unclear`.

**Runner-up:** `Zulko/moviepy` (★ 15k, MIT), score 0.586

**Also considered:**
- `dmtrKovalenko/fframes`: ★ 7.2k, MIT, score 0.391. programmatic video rendering framework that is actually fast
- `nexu-io/html-video`: ★ 5.0k, Apache-2.0, score 0.367. Programmatic video for coding agents — HTML to video on your laptop. Turn HTML, CSS & dat…
- `heygen-com/hyperframes`: ★ 107k, Apache-2.0, score 0.330. Open-source AI video editor: edit your own footage, or create and remake any video with C…
- `ybouane/VideoFlow`: ★ 174, Apache-2.0, score 0.272, `below-floor`. Programmatic video for the web. Define videos with a fluent TypeScript API, compile them…
- `0xS4N4TG/kinetograph`: ★ 581, Apache-2.0, score 0.259, `below-floor`. A blazingly fast programmatic video engine, made for agents.
- `wshuyi/remotion-video-skill`: ★ 496, no license, score 0.088, `no-license`, `below-floor`. A Claude Code Skill for creating programmatic videos with Remotion framework
- `robbyant-research/CoDeF`: ★ 4.8k, NOASSERTION, score 0.030, `license-unclear`, `below-floor`, `stale`. \[CVPR'24 Highlight\] Official PyTorch implementation of CoDeF: Content Deformation Fields…
- `RiotGames/leaguedirector`: ★ 1.0k, Apache-2.0, score 0.025, `below-floor`. League Director is a tool for staging and recording videos from League of Legends replays
- `jhartquist/claude-remotion-kickstart`: ★ 125, MIT, score 0.137, ineligible, `below-floor`. Create videos programmatically with Claude Code and Remotion

### `2a` · Query the MusicBrainz API from Python

_small, focused · python · needs `2e`_

Why it matters: Source of recordings, credits and sample relationships.

**Decision: DEPEND** · `alastair/python-musicbrainzngs` (★ 296, BSD-2-Clause) · confidence 0.85 · decided by rules+llm:claude-cli

python-musicbrainzngs is the Python binding for the MusicBrainz /ws/2 webservice (fit 0.79, LLM 3/3), and it is published on PyPI as musicbrainzngs. The README example shows set_useragent, which MusicBrainz requires, and the library covers lookups and searches. The GitHub license came back as NOASSERTION, but the license-file match identifies BSD-2-Clause at 0.99 confidence, which is compatible with an MIT project. At about 85 KB it is too big to copy, so depending on it is the cheapest trustworthy option. beets only has MusicBrainz as one component (fit 0.49) and is 1.7 MB.

Install: `uv add musicbrainzngs`

**License consequence:** BSD-2-Clause (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we depend: Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Obligations:** Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Risks:**
- Below the star floor for its size class: niche, verify quality by reading it.
- No recent pushes: may be unmaintained; check open issues before relying on it.
- License findings disagree (BSD-2-Clause, NOASSERTION): check per-file headers.
- Last push was 927 days ago, so upstream maintenance is slow and the library may lag behind MusicBrainz API changes.
- GitHub reports the license as NOASSERTION. The BSD-2-Clause match comes from the license file, so confirm it by hand.
- No GitHub releases, and the PyPI package is not tied to this repo, so check the pinned version.
- The library's coverage of sample or work relationships through include parameters should be verified for the piece's needs.

**Why the pick scored 0.379:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.79 | 0.35 | lexical 0.52 (matched musicbrainz, music, brainz); search rank #4 -&gt; 0.26; LLM 3/3: Python bindings for the MusicBrainz NGS webservice; exactly this job. |
| health | 0.65 | 0.2 | last push 927d ago; 26 contributors; issues closed in ~94d (median of 8); no GitHub releases; n/a (neutral): release; small piece: a finished library may rarely change, penalty softened |
| popularity | 0.39 | 0.15 | 296 stars, below the 500 floor for this size |
| adoption | 0.30 | 0.1 | no registry package built from this repo |
| license | 0.50 | 0.1 | NOASSERTION (unknown): License not identified by tools (NOASSERTION): check by hand before copying; depend or reference meanwhile. |
| authenticity | 0.80 | 0.1 | stargazers not checked (under 300 stars); presumed fine |

Caveats on the pick: gate `star_floor` failed (296 stars vs 500 floor for small_focused); flag `license-unclear`; flag `below-floor`; flag `stale`.

**Runner-up:** `beetbox/beets` (★ 16k, MIT), score 0.301

**Also considered:**
- `Julian/txmusicbrainz`: ★ 0, MIT, score 0.213, `below-floor`, `dead`. Twisted client for the MusicBrainz JSON API
- `metabrainz/picard`: ★ 5.4k, GPL-2.0-or-later, score 0.211, `gpl`. Picard is a cross-platform music tagger powered by the MusicBrainz database
- `DevMatei/make-a-wrapped`: ★ 254, AGPL-3.0, score 0.140, `gpl`, `agpl`, `below-floor`. A Spotify Wrapped clone using ListenBrainz, Last.fm and Navidrome instead as a source!
- `pydantic/httpx2`: ★ 1.7k, BSD-3-Clause, score 0.140. A next generation HTTP client for Python. 🦋
- `TheWicklowWolf/Lidify`: ★ 616, MIT, score 0.136. Music discovery tool that provides recommendations based on selected Lidarr artists, usin…
- `metabrainz/mbdata`: ★ 115, MIT, score 0.117, `below-floor`. MusicBrainz SQLAlchemy Models
- `metabrainz/picard-plugins`: ★ 180, no license, score 0.092, `no-license`, `below-floor`. Picard plugins: use 1.0 branch for Picard &lt; 2.0 (python 2/Qt4) and 2.0 branch for Picard…
- `lalinsky/musicbrainz-bot`: ★ 45, no license, score 0.078, `no-license`, `below-floor`, `dead`
- `metabrainz/mbspotify`: ★ 68, GPL-2.0, score 0.116, ineligible, `gpl`, `below-floor`, `dead`. MusicBrainz Spotify integration hack for SF Music Hack Day 2014

### `2b` · Read and write audio file tags (ID3, MP4, FLAC)

_small, focused · python_

Why it matters: Reads the library and writes corrected tags back.

**Decision: REFERENCE** · `quodlibet/mutagen` (★ 2.0k, GPL-2.0-or-later) · confidence 0.80 · decided by rules+llm:claude-cli

quodlibet/mutagen is the best fit (0.96). It reads and writes ID3, MP4 and FLAC tags, and it is healthy: pushed 43 days ago, 54 contributors, 1,254 dependents. It is GPL-2.0-or-later, though, and the project is MIT and public with GPL dependencies disallowed. So depend, copy and adapt are all blocked, and only reference is allowed. We should learn its tag-handling approach and write our own code. puddletag is also GPL and has an unclear license. pytaglib is GPL too, and it is below the star floor.

**License consequence:** GPL-2.0-or-later (strong_copyleft; project license MIT, public). GPL and the project will be published: copying or adapting makes it GPL, and even linking is risky. Reference only unless the project can be GPL. If we reference: Write our own code; do not paste or closely paraphrase the source.

**Obligations:** Clean-room: study quodlibet/mutagen for the approach only; write our own code and do not paste or closely paraphrase it.

**Risks:**
- Copyleft license (strong copyleft): copying or adapting would make a published project carry the same license.
- License findings disagree (GPL-2.0, GPL-2.0-or-later): check per-file headers.
- Writing our own tag code for ID3, MP4 and FLAC takes more effort and risks edge-case bugs, such as ID3 frame versions and MP4 atoms.
- Reading mutagen closely and then writing similar code could leave derivative-work concerns, so use a clean-room approach.
- If the project policy later allows GPL dependencies, mutagen as a depend would be much cheaper.
- A permissive-licensed tag library may exist that the candidate search did not surface.

**Why the pick scored 0.711:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.96 | 0.35 | lexical 0.79 (matched audio, tag, music, mp4, flac); search rank #1 -&gt; 1.00; LLM 3/3: Reads and writes ID3, MP4, and FLAC tags in Python. |
| health | 0.88 | 0.2 | last push 43d ago; 54 contributors; issues closed in ~175d (median of 11); latest release 174d ago |
| popularity | 0.80 | 0.15 | 2,001 stars, above the 500 floor for this size |
| adoption | 0.93 | 0.1 | 1,254 dependents of pypi:mutagen@1.48.1; OpenSSF scorecard 7.6/10; published as pypi:mutagen |
| license | 0.25 | 0.1 | GPL-2.0 (strong_copyleft): GPL and the project will be published: copying or adapting makes it GPL, and even linking is risky. Reference only unless the project can be GPL. |
| authenticity | 0.80 | 0.1 | stargazer dates unavailable; 0.121 forks per star looks normal (weak check) |

Caveats on the pick: flag `gpl`.

**Runner-up:** `puddletag/puddletag` (★ 667, GPL-3.0), score 0.437

**Also considered:**
- `supermihi/pytaglib`: ★ 205, GPL-3.0-or-later, score 0.411, `gpl`, `below-floor`. Python audio tagging library
- `metabrainz/picard`: ★ 5.4k, GPL-2.0-or-later, score 0.348, `gpl`. Picard is a cross-platform music tagger powered by the MusicBrainz database
- `tinytag/tinytag`: ★ 843, MIT, score 0.276. Python library for reading audio file metadata
- `bbye98/minim`: ★ 112, GPL-3.0, score 0.215, `gpl`, `below-floor`. A collection of music service (Deezer, Discogs, iTunes, Musixmatch, Qobuz, Spotify, TIDAL…
- `wiltodelta/remove-ai-watermarks`: ★ 6.8k, Apache-2.0, score 0.181. Remove visible and invisible AI watermarks from images and video, clean supported audio w…
- `thebigmunch/audio-metadata`: ★ 61, MIT, score 0.144, `below-floor`, `dead`. A library for reading and, in the future, writing audio metadata. https://audio-metadata.…
- `robbeofficial/spotifyripper`: ★ 662, no license, score 0.089, `no-license`, `dead`. small ripper script for spotify (rips playlists to mp3 and includes ID3 tags and album co…
- `NeptuneHub/AudioMuse-AI`: ★ 3.1k, AGPL-3.0, score 0.064, `gpl`, `agpl`. AudioMuse-AI uses sonic analysis to rediscover forgotten songs, uncover hidden connection…
- `librosa/librosa`: ★ 10k, ISC, score 0.046. Python library for audio and music analysis
- `zanllp/infinite-image-browsing`: ★ 1.4k, MIT, score 0.045. A full-featured image/video management app with AI-powered organization and semantic sear…
- `macr0dev/Audiobooks.bundle`: ★ 612, no license, score 0.031, `no-license`, `dead`. Plex metadata scraper for Audiobooks

### `2c` · Detect a song's tempo (BPM) from audio

_big, standard · python_

Why it matters: Tags often lack BPM; the "same tempo" edges need it.

**Decision: DEPEND** · `librosa/librosa` (★ 10k, ISC) · confidence 0.93 · decided by rules+llm:claude-cli

librosa provides beat_track and tempo estimation directly from audio (fit 0.90, LLM 3/3). It is healthy: pushed today, 155 contributors, a release 2 days ago, 427 dependents and a PyPI package. Its ISC license is permissive and compatible with the MIT project, and it has no flags or vulnerabilities. The only other tempo-specific candidate, the-BPM-detector-python, has no license (reference only), is WAV-only and has been dead for about 4 years. It is a 5 KB script, so installing librosa whole beats copying or adapting anything.

Install: `uv add librosa`

**License consequence:** ISC (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we depend: Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Obligations:** Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Risks:**
- librosa is a large dependency with heavy transitive requirements (numpy, scipy, numba, soundfile)
- beat_track tempo estimates can have octave errors (half or double BPM) for some songs
- Compressed formats such as mp3 need a working audio backend (ffmpeg or audioread)
- OpenSSF scorecard is lowish at 3.9/10

**Why the pick scored 0.697:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.90 | 0.35 | lexical 0.58 (matched music, analysis, audio); search rank #2 -&gt; 0.90; LLM 3/3: Provides beat_track and tempo estimation directly from audio files. |
| health | 0.89 | 0.2 | last push 0d ago; 155 contributors; issues closed in ~148d (median of 5); latest release 2d ago |
| popularity | 0.65 | 0.15 | 10,127 stars, above the 5,000 floor for this size |
| adoption | 0.76 | 0.1 | 427 dependents of pypi:librosa@0.11.0; OpenSSF scorecard 3.9/10; published as pypi:librosa |
| license | 1.00 | 0.1 | ISC (permissive): Permissive: depend, copy or adapt, keeping the copyright and license notice. |
| authenticity | 0.80 | 0.1 | stargazer dates unavailable; 0.129 forks per star looks normal (weak check) |

**Runner-up:** `scaperot/the-BPM-detector-python` (★ 257, no license), score 0.262; no license: reference only; 257 stars vs 5,000 floor for big_standard; under 0.25x the floor, so not as a dependency

**Also considered:**
- `beetbox/beets`: ★ 16k, MIT, score 0.192. music library manager and MusicBrainz tagger
- `Music-and-Culture-Technology-Lab/omnizart`: ★ 2.0k, MIT, score 0.159, `below-floor`. Omniscient Mozart, being able to transcribe everything in the music, including vocal, dru…
- `ultralytics/ultralytics`: ★ 64k, AGPL-3.0, score 0.065, `gpl`, `agpl`. Ultralytics YOLO27, YOLO26, YOLO11, YOLOv8 — object detection, instance segmentation, sem…
- `RVC-Project/Retrieval-based-Voice-Conversion-WebUI`: ★ 40k, MIT, score 0.051. Easily train a good VC model with voice data &lt;= 10 mins!
- `google-deepmind/Temporal-3D-Pose-Kinetics`: ★ 223, Apache-2.0, score 0.037, `below-floor`, `stale`. Exploiting temporal context for 3D human pose estimation in the wild: 3D poses for the Ki…
- `olivesgatech/Estimation-of-acoustic-impedance-from-seismic-data-using-temporal-convolutional-network`: ★ 52, MIT, score 0.032, `below-floor`, `dead`. The repository has the PyTorch codes to reproduce the results for our recently accepted p…
- `jtlicardo/bpmn-assistant`: ★ 183, MIT, score 0.024, `below-floor`. LLM-powered assistant for creating, editing, and interpreting business process diagrams
- `pyNLSE/bpm`: ★ 44, no license, score 0.020, `no-license`, `below-floor`, `dead`. A simple Python-based open source software library for the numerical simulation of the li…
- `KrzyHonk/bpmn-python`: ★ 80, GPL-3.0, score 0.013, `gpl`, `below-floor`, `stale`. Project for creating a Python library that allows to import/export BPMN diagram (as an XM…
- `Gervasiolab/OpenBPMD`: ★ 91, MIT, score 0.011, `below-floor`, `dead`

### `2d` · Fingerprint audio to find where one song samples another

_big, unusual · python · needs `2b` · central piece_

Why it matters: The novel core of Music Mapper; most sample relations are not in MusicBrainz.

**Decision: REFERENCE** · `worldveil/dejavu` (★ 6.8k, MIT) · confidence 0.80 · decided by rules+llm:claude-cli

This is the central, novel piece of the project, and the size class is big_unusual. dejavu fits best (fit 0.89, MIT, 6,795 stars). It is a Python landmark fingerprinter that returns match offsets, which is the core idea needed to find where one song samples another. It is stale (last push 967 days ago) and its OpenSSF score is low (2.9/10). It also targets exact-signal recognition rather than sample detection, which involves pitch and tempo changes and layering. So we should study its peak and hash approach, along with audfprint's landmark matching, and write our own code. Chromaprint is poorly suited here: it is built for near-identical audio, and its license is unclear.

**License consequence:** MIT (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we reference: Write our own code; do not paste or closely paraphrase the source.

**Obligations:** Clean-room: study worldveil/dejavu for the approach only; write our own code and do not paste or closely paraphrase it.

**Risks:**
- No recent pushes: may be unmaintained; check open issues before relying on it.
- dejavu is stale (967 days since last push) and has a low OpenSSF score, so depending on it directly is risky.
- Landmark fingerprints may not survive pitch or tempo shifts, which are common in sampling, so the approach needs prototyping.
- audfprint is dead (2640 days since last push) and below the popularity floor.
- Our own implementation needs a labelled sample-pair test set to validate it.

**Why the pick scored 0.514:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.89 | 0.35 | lexical 0.48 (matched audio, fingerprint, recognit); search rank #1 -&gt; 1.00; LLM 3/3: Python audio fingerprinting that reports match offsets, locating where a segment occurs. |
| health | 0.52 | 0.2 | last push 967d ago; 23 contributors; issues closed in ~26d (median of 22); no GitHub releases; n/a (neutral): release |
| popularity | 0.57 | 0.15 | 6,795 stars, above the 5,000 floor for this size |
| adoption | 0.29 | 0.1 | OpenSSF scorecard 2.9/10; packages naming this repo as source do not match its name (likely republished copies) |
| license | 1.00 | 0.1 | MIT (permissive): Permissive: depend, copy or adapt, keeping the copyright and license notice. |
| authenticity | 0.80 | 0.1 | stargazer dates unavailable; 0.215 forks per star looks normal (weak check) |

Caveats on the pick: flag `stale`.

**Runner-up:** `dpwe/audfprint` (★ 627, MIT), score 0.295; 627 stars vs 5,000 floor for big_unusual; under 0.25x the floor, so not as a dependency

**Also considered:**
- `acoustid/chromaprint`: ★ 1.5k, LGPL-2.1, score 0.243, `license-unclear`, `below-floor`. C library for generating audio fingerprints used by AcoustID
- `JorenSix/Olaf`: ★ 431, AGPL-3.0, score 0.207, `gpl`, `agpl`, `below-floor`. Olaf: Overly Lightweight Acoustic Fingerprinting is a portable acoustic fingerprinting sy…
- `AddictedCS/soundfingerprinting`: ★ 1.0k, MIT, score 0.158, `below-floor`. Open source audio fingerprinting in .NET. An efficient algorithm for acoustic fingerprint…
- `JiahuiYu/audio_recognition`: ★ 167, no license, score 0.072, `no-license`, `below-floor`, `dead`. Audio fingerprinting and recognition in C++
- `modelscope/FunASR`: ★ 21k, MIT, score 0.052. Open-source speech recognition toolkit for training, inference, streaming ASR, VAD, punct…
- `AhmadHassan-BTed/NaSuno-SongHumanizer`: ★ 5.9k, MIT, score 0.042. AI audio watermark removal & forensic anti-attribution toolkit. Neutralizes Suno, Udio, a…
- `fingerprintjs/fingerprintjs`: ★ 29k, MIT, score 0.041. The most advanced free and open-source browser fingerprinting library
- `huggingface/transformers`: ★ 170k, Apache-2.0, score 0.040. 🤗 Transformers: the model-definition framework for state-of-the-art machine learning mode…
- `Uberi/speech_recognition`: ★ 9.0k, BSD-3-Clause, score 0.023. Speech recognition module for Python, supporting several engines and APIs, online and off…
- `huggingface/diffusers`: ★ 35k, Apache-2.0, score 0.023. 🤗 Diffusers: State-of-the-art diffusion models for image, video, and audio generation in…
- `sbousseaden/PCAP-ATTACK`: ★ 379, no license, score 0.010, `no-license`, `below-floor`, `dead`. PCAP Samples for Different Post Exploitation Techniques
- `adblockradio/stream-audio-fingerprint`: ★ 780, MPL-2.0, score 0.095, ineligible, `below-floor`, `dead`. Audio landmark fingerprinting as a Node Stream module

### `2e` · Fuzzy-match artist and track names across sources

_small, focused · python_

Why it matters: Lines up local tags with MusicBrainz names before trusting a match.

**Decision: DEPEND** · `rapidfuzz/RapidFuzz` (★ 4.2k, MIT) · confidence 0.95 · decided by rules+llm:claude-cli

RapidFuzz is a direct fit for matching artist and track names. It offers fuzz.ratio, token_sort_ratio, token_set_ratio and a process module for batch matching, and its fit score is 0.93 (search rank #1). It is actively maintained (pushed today, release 15 days ago, 58 contributors), MIT-licensed so it is compatible with the MIT public project, has 5,374 dependents, and has no flags or vulnerabilities. thefuzz is stale (last push 652 days ago) and already depends on rapidfuzz, so it adds only a thin wrapper. PolyFuzz is heavier than this small piece needs.

Install: `uv add RapidFuzz`

**License consequence:** MIT (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we depend: Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Obligations:** Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Risks:**
- The C++ core means native wheels; installs from source need a C++17 compiler on unsupported platforms.
- Requires Python 3.11 or later.
- Issue close time is slow (~1201d median), so bug fixes may take a while.
- Raw fuzzy scores need name normalization (case, punctuation, 'feat.' suffixes) and a tuned threshold to avoid false matches against MusicBrainz.

**Why the pick scored 0.801:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.93 | 0.35 | lexical 0.67 (matched fuzzy, match, string); search rank #1 -&gt; 1.00; LLM 3/3: Fast, well-maintained fuzzy string scoring, directly usable for matching artist and track names. |
| health | 0.84 | 0.2 | last push 0d ago; 58 contributors; issues closed in ~1201d (median of 14); latest release 15d ago |
| popularity | 0.96 | 0.15 | 4,246 stars, above the 500 floor for this size |
| adoption | 0.87 | 0.1 | 5,374 dependents of pypi:rapidfuzz@3.14.7; OpenSSF scorecard 5.6/10; published as pypi:rapidfuzz |
| license | 1.00 | 0.1 | MIT (permissive): Permissive: depend, copy or adapt, keeping the copyright and license notice. |
| authenticity | 0.80 | 0.1 | stargazer dates unavailable; 0.050 forks per star looks normal (weak check) |

**Runner-up:** `seatgeek/thefuzz` (★ 3.7k, MIT), score 0.439

**Also considered:**
- `MaartenGr/PolyFuzz`: ★ 805, MIT, score 0.395. Fuzzy string matching, grouping, and evaluation.
- `dedupeio/dedupe`: ★ 4.5k, MIT, score 0.360. :id: A python library for accurate and scalable fuzzy matching, record deduplication and…
- `Christopher-Thornton/hmni`: ★ 270, MIT, score 0.273, `below-floor`, `stale`. 📛 Fuzzy Name Matching with Machine Learning
- `moj-analytical-services/splink`: ★ 2.6k, MIT, score 0.152. Fast, accurate and scalable probabilistic data linkage with support for multiple SQL back…
- `gandersen101/spaczz`: ★ 259, MIT, score 0.126, `below-floor`, `stale`. Fuzzy matching and more functionality for spaCy.
- `axiak/fuzzyset`: ★ 233, no license, score 0.103, `no-license`, `below-floor`, `stale`. A simple fuzzy matching set for python strings
- `anhaidgroup/py_stringsimjoin`: ★ 37, BSD-3-Clause, score 0.100, `below-floor`, `stale`. Scalable String Similarity Joins in Python
- `databricks-industry-solutions/fuzzy-item-matching`: ★ 12, NOASSERTION, score 0.087, `license-unclear`, `below-floor`, `dead`. Use machine learning and the Databricks Lakehouse Platform for product matching that can…
- `seatgeek/fuzzywuzzy`: ★ 9.2k, GPL-2.0, score 0.350, ineligible, `gpl`, `dead`. Fuzzy String Matching in Python
- `google/unisim`: ★ 149, MIT, score 0.133, ineligible, `below-floor`, `stale`. UniSim is a package for efficient similarity computation, fuzzy matching, and clustering…

### `2f` · Reference design: a music library manager that tags from MusicBrainz

_big, standard · python_

Why it matters: Learn import, matching-confidence and plugin design before building ours.

**Decision: REFERENCE** · `beetbox/beets` (★ 16k, MIT) · confidence 0.82 · decided by rules+llm:claude-cli

The piece is a reference design. Its stated purpose is to learn import, matching-confidence and plugin design before building our own, so installing a package wouldn't deliver it, even though the rules default to depend. beets fits best (fit 0.96, MIT, so reference is allowed). It has a MusicBrainz tagger with similarity scoring, as the README example shows (98.4%), a plugin system (beetsplug/ with musicbrainz.py), and strong health (pushed 2d ago, 821 contributors, release 9d ago). Picard is GPL-2.0 and reference-only, so it is useful only as a secondary read.

**License consequence:** MIT (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we reference: Write our own code; do not paste or closely paraphrase the source.

**Obligations:** Clean-room: study beetbox/beets for the approach only; write our own code and do not paste or closely paraphrase it.

**Risks:**
- Known vulnerabilities (OSV): pypi:beets PYSEC-2026-2397 / CVE-2026-42052: beets has a Cross-site Scripting vulnerabilit, pypi:beets GHSA-3gxm-wfjx-m847 / CVE-2026-42052: beets has a Cross-site Scripting vulnerab
- The rules chose depend; reference departs from that because the piece is explicitly a learning exercise.
- beets has two known XSS advisories (CVE-2026-42052) on pypi:beets, which matter only if we later depend on it.
- beets is large (1.7 MB, 164 files), so reading it takes focus on the importer, autotag and plugin modules.
- Picard is GPL, so we should only learn from it and never copy its code into our MIT project.

**Why the pick scored 0.774:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.96 | 0.35 | lexical 0.79 (matched music, tag, manag, musicbrainz, brainz); search rank #1 -&gt; 1.00; LLM 3/3: Music library manager with a built-in MusicBrainz tagger, matching the piece directly. |
| health | 0.88 | 0.2 | last push 2d ago; 821 contributors; issues closed in ~177d (median of 11); latest release 9d ago |
| popularity | 0.75 | 0.15 | 16,087 stars, above the 5,000 floor for this size |
| adoption | 0.69 | 0.1 | 83 dependents of pypi:beets@2.15.0; OpenSSF scorecard 5.8/10; published as pypi:beets |
| license | 1.00 | 0.1 | MIT (permissive): Permissive: depend, copy or adapt, keeping the copyright and license notice. |
| authenticity | 0.80 | 0.1 | stargazer dates unavailable; 0.139 forks per star looks normal (weak check) |

**Runner-up:** `metabrainz/picard` (★ 5.4k, GPL-2.0-or-later), score 0.327

**Also considered:**
- `quodlibet/quodlibet`: ★ 1.8k, GPL-2.0-or-later, score 0.108, `gpl`, `below-floor`. Music player and music library manager for Linux, Windows, and macOS
- `Marekkon5/onetagger`: ★ 1.1k, GPL-3.0, score 0.102, `gpl`, `below-floor`. Music tagger for Windows, MacOS and Linux with Beatport, Discogs, Musicbrainz, Spotify, T…
- `NickvisionApps/Tagger`: ★ 320, MIT, score 0.100, `below-floor`, `stale`. Tag your music
- `chrisle/rbxport`: ★ 470, NOASSERTION, score 0.096, `license-unclear`, `below-floor`. A focused music library manager inspired by rekordbox, with USB export and PRO DJ LINK. B…
- `keunwoochoi/music-auto_tagging-keras`: ★ 609, MIT, score 0.025, `below-floor`, `dead`. Music auto-tagging models and trained weights in keras/theano
- `librosa/librosa`: ★ 10k, ISC, score 0.024. Python library for audio and music analysis
- `kitao/pyxel`: ★ 19k, NOASSERTION, score 0.002, `license-unclear`. A retro game engine for Python
- `Bilalh/Tagger`: ★ 183, no license, score 0.066, ineligible, `no-license`, `below-floor`, `dead`. Tagger music metadata editor which supports batch tag editing and getting tags from VGMdb

### `3a` · Pull accent colors from album artwork

_small, focused · swift_

Why it matters: Gives nodes and panels colors from their artwork.

**Decision: COPY** · `2dubu/PaletteKit` (★ 32, MIT) · confidence 0.65 · decided by rules+llm:claude-cli

PaletteKit has the best fit (0.87). It extracts palettes, dominant colors and swatches from images, which is what accent colors from album artwork needs. It is also actively maintained (last push and release 9 days ago), MIT licensed, and has no dependencies. Depend isn't allowed because it sits below the star floor (32 stars), so copying the extraction sources with the MIT notice is the cheapest trustworthy route. DominantColor allows depend and is small, but its last push was about 3.6 years ago and it is flagged dead, so it is only the runner-up.

**License consequence:** MIT (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we copy: Keep the original copyright line and license text with the copied files.

**Obligations:** Keep the original copyright line and license text with the copied files.

**Risks:**
- Below the star floor for its size class: niche, verify quality by reading it.
- Only 32 stars and 2 contributors, so there is little community validation and it could be abandoned.
- Requires iOS 17+ and macOS 14+ with Xcode 16, which may be stricter than the project's deployment target.
- The full repo is 188 KB across 52 files. Copy only the extraction and color-space sources, or the copy will carry unneeded code such as the graphic views and ThumbnailMesh.
- A copy won't receive upstream fixes unless it is re-synced by hand.
- The MIT copyright and license notice must be kept with the copied files.

**Why the pick scored 0.477:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.87 | 0.35 | lexical 0.67 (matched color, detect, imag); search rank #3 -&gt; 0.55; LLM 3/3: Swift library extracting color palettes from images, directly matching the piece. |
| health | 0.75 | 0.2 | last push 9d ago; 2 contributors; latest release 9d ago; n/a (neutral): issues |
| popularity | 0.02 | 0.15 | 32 stars, below the 500 floor for this size |
| adoption | 0.50 | 0.1 | no deps.dev record for this repo (neutral, not a penalty) |
| license | 1.00 | 0.1 | MIT (permissive): Permissive: depend, copy or adapt, keeping the copyright and license notice. |
| authenticity | 0.80 | 0.1 | stargazers not checked (under 300 stars); presumed fine |

Caveats on the pick: gate `star_floor` failed (32 stars vs 500 floor for small_focused; under 0.25x the floor, so not as a dependency); flag `below-floor`.

**Runner-up:** `indragiek/DominantColor` (★ 986, MIT), score 0.454

**Also considered:**
- `pixelogik/ColorCube`: ★ 613, MIT, score 0.340, `dead`. Dominant color extraction for iOS, macOS and Python
- `Achno/gowall`: ★ 2.3k, MIT, score 0.233. A tool to convert a Wallpaper's color scheme / palette, OCR with VLM's Traditional & Hybr…
- `lokesh/color-thief`: ★ 14k, MIT, score 0.162. Grab the color palette from an image using just Javascript. Works in the browser and in N…
- `obskyr/colorgram.py`: ★ 471, MIT, score 0.138, `below-floor`, `dead`. A Python module for extracting colors from images. Get a palette of any picture!
- `zygisS22/color-palette-extraction`: ★ 121, MIT, score 0.125, `below-floor`, `dead`. Create a color palette using median cut with Javascript
- `morawi/FashionColor-0`: ★ 43, MIT, score 0.116, `below-floor`, `dead`. Color extraction from clothing items
- `Boris-Em/ColorKit`: ★ 786, MIT, score 0.109, `stale`. Advanced color manipulation for iOS.
- `tj/palette`: ★ 292, no license, score 0.107, `no-license`, `below-floor`, `dead`. Node.js image color palette extraction with node-canvas
- `codrops/ColorExtraction`: ★ 153, no license, score 0.106, `no-license`, `below-floor`, `dead`. Creating a color palette from images in a fun way using CSS Filters and Vibrant.js
- `dqhieu/UIGradient`: ★ 271, MIT, score 0.038, `below-floor`, `dead`. A simple and powerful library for using gradient layer, image, color
- `KeplSiv/FolderForge`: ★ 121, MIT, score 0.006, `below-floor`. Open-source macOS folder customization with presets, rules, and recursive workspace styli…
- `jathu/UIImageColors`: ★ 3.3k, MIT, score 0.229, ineligible, `dead`. Fetches the most dominant and prominent colors from an image.

### `3b` · Interactive graph view of artist and sample relationships

_big, standard · swift · needs `3a`_

Why it matters: The main screen of the app; can run in a web view.

**Decision: DEPEND** · `antvis/G6` (★ 12k, MIT) · confidence 0.78 · decided by rules+llm:claude-cli

antvis/G6 is a full interactive graph visualization framework (layouts, interactions, custom nodes and edges). It is MIT licensed, so it is allowed under the project policy. Health is strong: pushed 2 days ago, 231 contributors, 12,430 stars and 151 npm dependents. It is TypeScript, not Swift, but the piece says the view can run in a web view, so depending on the npm package whole fits. At 1.1 MB of tied-together source, copying parts out is a poor option. 3d-force-graph is a close second, but its 3D WebGL view suits a relationship explorer less well than a 2D graph with rich interactions.

Install: `.package(url: "https://github.com/antvis/G6", from: "<latest release tag>")`

**License consequence:** MIT (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we depend: Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Obligations:** Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Risks:**
- Not Swift: needs a WKWebView bridge between the Swift app and the JS graph, which adds integration work.
- OpenSSF scorecard is low at 4.5/10, and the latest release is 243 days old.
- Bundle size is large for an embedded web view; the app must ship the web assets itself.
- Issue closure is slow, at a median of about 72 days.

**Why the pick scored 0.413:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.63 | 0.35 | lexical 0.45 (matched graph, visualizat); search rank #2 -&gt; 0.73; LLM 2/3: Full interactive graph visualization framework; strong base, but JavaScript, not Swift. |
| health | 0.91 | 0.2 | last push 2d ago; 231 contributors; issues closed in ~72d (median of 8); latest release 243d ago |
| popularity | 0.70 | 0.15 | 12,430 stars, above the 5,000 floor for this size |
| adoption | 0.70 | 0.1 | 151 dependents of npm:@antv/g6@5.1.1; OpenSSF scorecard 4.5/10; published as npm:@antv/g6 |
| license | 1.00 | 0.1 | MIT (permissive): Permissive: depend, copy or adapt, keeping the copyright and license notice. |
| authenticity | 0.80 | 0.1 | stargazer dates unavailable; 0.133 forks per star looks normal (weak check) |

**Runner-up:** `vasturiano/3d-force-graph` (★ 6.7k, MIT), score 0.395

**Also considered:**
- `cosmosgl/graph`: ★ 1.3k, MIT, score 0.376, `below-floor`. GPU-accelerated force graph layout and rendering
- `cytoscape/cytoscape.js`: ★ 11k, MIT, score 0.313. Graph theory (network) library for visualisation and analysis
- `vasturiano/react-force-graph`: ★ 3.4k, MIT, score 0.306, `below-floor`. React component for 2D, 3D, VR and AR force directed graphs
- `vasturiano/force-graph`: ★ 2.2k, MIT, score 0.280, `below-floor`. Force-directed graph rendered on HTML5 canvas
- `AykutSarac/jsoncrack.com`: ★ 45k, Apache-2.0, score 0.191. ✨ Innovative and open-source visualization application that transforms various data forma…
- `dagrejs/dagre`: ★ 5.9k, MIT, score 0.168. Directed graph layout for JavaScript
- `d3/d3-force`: ★ 2.0k, ISC, score 0.161, `below-floor`. Force-directed graph layout using velocity Verlet integration.
- `dhotson/springy`: ★ 1.9k, MIT, score 0.132, `below-floor`, `stale`. A force directed graph layout algorithm in JavaScript
- `yangcc-lab/histcite-mac`: ★ 2, MIT, score 0.128, `below-floor`. HistCite Mac: free, native macOS bibliometric analysis for Web of Science. LCS/GCS and ci…
- `microsoft/automatic-graph-layout`: ★ 1.5k, NOASSERTION, score 0.125, `license-unclear`, `below-floor`. A set of tools for graph layout and viewing
- `uber/react-vis-force`: ★ 408, NOASSERTION, score 0.092, `license-unclear`, `below-floor`, `dead`. d3-force graphs as React Components.
- `thunlp/GNNPapers`: ★ 17k, no license, score 0.075, `no-license`, `stale`. Must-read papers on graph neural networks (GNN)
- `DeusData/codebase-memory-mcp`: ★ 50k, MIT, score 0.036. Local code intelligence for developers and AI agents. Connect code, docs and infrastructu…
- `pyg-team/pytorch_geometric`: ★ 24k, MIT, score 0.034. Graph Neural Network Library for PyTorch
- `brendangregg/FlameGraph`: ★ 20k, no license, score 0.030, `no-license`, `stale`. Stack trace visualizer
- `grafana/grafana`: ★ 79k, AGPL-3.0, score 0.022, `gpl`, `agpl`. The open and composable observability and data visualization platform. Visualize metrics,…
- `ShiinaLabs/wifi-lens`: ★ 137, Apache-2.0, score 0.021, `below-floor`. Native macOS Wi-Fi analyzer and network diagnostics app.
- `tkipf/pygcn`: ★ 5.4k, MIT, score 0.019, `dead`. Graph Convolutional Networks in PyTorch
- `tekikaito/tmop`: ★ 71, GPL-3.0, score 0.019, `gpl`, `below-floor`. TMOP – Task Manager OverPowered: a fast, skinnable task manager and system monitor for Wi…
- `FighterLYL/GraphNeuralNetwork`: ★ 1.9k, no license, score 0.015, `no-license`, `below-floor`, `dead`. 《深入浅出图神经网络：GNN原理解析》配套代码

### `3c` · Auto-update a Mac app shipped outside the App Store

_big, standard · swift_

Why it matters: Signed downloads outside the App Store need a standard update path.

**Decision: DEPEND** · `sparkle-project/Sparkle` (★ 10k, BSD-2-Clause) · confidence 0.93 · decided by rules+llm:claude-cli

Sparkle is the standard macOS update framework for apps shipped outside the App Store (fit 0.93, LLM 3/3). It is very healthy: last push 0 days ago, 236 contributors, a release 2 days ago, and 10k stars. It is installable through SwiftPM, and its sign_update, generate_appcast and generate_keys tools cover signed updates. The licence scan shows NOASSERTION, but the file match reads BSD-2-Clause (permissive, confidence 0.6). Depending on it, rather than copying code, avoids that question. The runner-up, electron-builder, only serves Electron apps (fit 0.4).

Install: `.package(url: "https://github.com/sparkle-project/Sparkle", from: "<latest release tag>")`

**License consequence:** BSD-2-Clause (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we depend: Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Obligations:** Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Risks:**
- License findings disagree (BSD-2-Clause, NOASSERTION, Zlib): check per-file headers.
- License detected as NOASSERTION; file match suggests BSD-2-Clause at only 0.6 confidence. Verify the LICENSE file by hand (Sparkle bundles some third-party components under other licenses).
- OpenSSF scorecard is low (3.8/10).
- Mostly Objective-C, so integration through SwiftPM is needed from Swift.
- Sandboxed apps need extra XPC service setup.

**Why the pick scored 0.635:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.93 | 0.35 | lexical 0.65 (matched maco, updat, softwar); search rank #1 -&gt; 1.00; LLM 3/3: Standard macOS update framework for apps distributed outside the App Store. |
| health | 1.00 | 0.2 | last push 0d ago; 236 contributors; issues closed in ~0d (median of 5); latest release 2d ago |
| popularity | 0.65 | 0.15 | 10,065 stars, above the 5,000 floor for this size |
| adoption | 0.35 | 0.1 | OpenSSF scorecard 3.8/10; no registry package built from this repo |
| license | 0.50 | 0.1 | NOASSERTION (unknown): License not identified by tools (NOASSERTION): check by hand before copying; depend or reference meanwhile. |
| authenticity | 0.80 | 0.1 | stargazer dates unavailable; 0.116 forks per star looks normal (weak check) |

Caveats on the pick: flag `license-unclear`.

**Runner-up:** `electron-userland/electron-builder` (★ 15k, MIT), score 0.221

**Also considered:**
- `vslavik/winsparkle`: ★ 1.5k, MIT, score 0.169, `below-floor`. App update framework for Windows, inspired by Sparkle for macOS
- `mangerlahn/Latest`: ★ 4.9k, GPL-3.0, score 0.122, `gpl`, `below-floor`. A small utility app for macOS that makes sure you know about all the latest updates to th…
- `chengffei/uptick`: ★ 6, GPL-3.0, score 0.118, `gpl`, `below-floor`. Free, open-source Mac app updater and MacUpdater alternative. Finds updates from the App…
- `mas-cli/mas`: ★ 12k, MIT, score 0.050. :package: Mac App Store command-line interface
- `kizitonwose/PodsUpdater`: ★ 523, MIT, score 0.035, `below-floor`, `dead`. A macOS app that helps you manage dependency releases in your Podfile.
- `fwupd/fwupd`: ★ 4.3k, LGPL-2.1, score 0.030, `below-floor`. A system daemon to allow session software to update firmware
- `MonitorControl/MonitorControl`: ★ 35k, MIT, score 0.029. 🖥 Control your display's brightness & volume on your Mac as if it was a native Apple Disp…
- `sbabic/swupdate`: ★ 1.9k, GPL-2.0, score 0.028, `gpl`, `below-floor`. Software Update for Embedded Systems
- `flutter/flutter`: ★ 182k, BSD-3-Clause, score 0.019. Flutter makes it easy and fast to build beautiful apps for mobile and beyond
- `iffy/electron-updater-example`: ★ 630, Unlicense, score 0.132, ineligible, `below-floor`, `dead`. A complete example showing how to use `electron-updater`

### `3d` · User-set global keyboard shortcuts in a Mac app

_small, focused · swift_

Why it matters: Bring up the app and search from anywhere.

**Decision: DEPEND** · `sindresorhus/KeyboardShortcuts` (★ 2.7k, MIT) · confidence 0.93 · decided by rules+llm:claude-cli

KeyboardShortcuts is built for user-customizable global shortcuts on macOS. It includes a recorder UI (Recorder.swift and RecorderCocoa.swift) and conflict handling, so it covers the whole piece (fit 0.95, search rank #1). It is MIT-licensed, which fits the MIT project. It looks maintained: last push and release 95 days ago, 36 contributors, 2,749 stars and no vulnerabilities or flags. It is sandbox and App Store compatible and installs through SwiftPM, so depending on it is cheaper than copying or building. HotKey has no recorder UI and is stale, so it is the weaker alternative. iCanHazShortcut is an end-user app, not a library.

Install: `.package(url: "https://github.com/sindresorhus/KeyboardShortcuts", from: "<latest release tag>")`

**License consequence:** MIT (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we depend: Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Obligations:** Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Risks:**
- OpenSSF scorecard is only 3.5/10
- Issues take a median of about 494 days to close, so bug fixes may be slow
- Requires macOS 10.15+, and the maintainer says features are limited to his own needs

**Why the pick scored 0.725:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.95 | 0.35 | lexical 0.75 (matched shortcut, global, user, maco); search rank #1 -&gt; 1.00; LLM 3/3: Purpose-built library for user-customizable global keyboard shortcuts in macOS apps. |
| health | 0.84 | 0.2 | last push 95d ago; 36 contributors; issues closed in ~494d (median of 24); latest release 95d ago |
| popularity | 0.87 | 0.15 | 2,749 stars, above the 500 floor for this size |
| adoption | 0.33 | 0.1 | OpenSSF scorecard 3.5/10; no registry package built from this repo |
| license | 1.00 | 0.1 | MIT (permissive): Permissive: depend, copy or adapt, keeping the copyright and license notice. |
| authenticity | 0.80 | 0.1 | stargazer dates unavailable; 0.092 forks per star looks normal (weak check) |

**Runner-up:** `soffes/HotKey` (★ 1.1k, MIT), score 0.347

**Also considered:**
- `deseven/iCanHazShortcut`: ★ 424, Unlicense, score 0.454, `below-floor`. simple shortcut manager for macOS
- `rxhanson/Rectangle`: ★ 31k, NOASSERTION, score 0.343, `license-unclear`. Move and resize windows on macOS with keyboard shortcuts and snap areas
- `zenangst/KeyboardCowboy`: ★ 2.3k, NOASSERTION, score 0.337, `license-unclear`. :keyboard: The missing keyboard shortcut utility for macOS
- `MonitorControl/MonitorControl`: ★ 35k, MIT, score 0.199. 🖥 Control your display's brightness & volume on your Mac as if it was a native Apple Disp…
- `fnesveda/ExternalDisplayBrightness`: ★ 377, MIT, score 0.116, `below-floor`, `dead`. A Mac app to control the brightness of external displays using keyboard shortcuts
- `mikusnuz/nudge`: ★ 28, MIT, score 0.114, `below-floor`. A free, open-source macOS window manager. Magnet-compatible keyboard shortcuts + drag-sna…
- `Wunderlandmedia/HotkeyClash`: ★ 265, GPL-2.0, score 0.112, `gpl`, `below-floor`. Find where your keyboard shortcuts clash. A free, open-source macOS menu bar app that det…
- `nimitbhargava/luna-screen-recorder`: ★ 4, MIT, score 0.035, `below-floor`. Screen recording your AI can read. Free, open source Mac app: press a hotkey, show the bu…
- `keytyapp/Keyty`: ★ 284, BSD-3-Clause, score 0.032, `below-floor`. Keyty - modern open-source keyboard and mouse visualizer for macOS
- `rahatsagor/CmdPalm`: ★ 246, AGPL-3.0, score 0.021, `gpl`, `agpl`, `below-floor`. See and control your Mac from iPhone, iPad or Android: screen mirroring, trackpad, keyboa…

### `3e` · Read what's playing in Apple Music on macOS

_small, focused · swift_

Why it matters: Highlights the current song in the graph.

**Decision: REFERENCE** · `Yvsleyen00941/Needle` (★ 5, MIT) · confidence 0.72 · decided by rules+llm:claude-cli

Needle is a Swift macOS now-playing widget (MIT, fit 0.65, pushed 4d ago) that reads Apple Music and other players through a MediaRemote bridge (Bridge/NeedleBridge.m, Player/NowPlaying.swift). That is the same job as this piece. At about 194 KB of source it is a full app and too big to copy for a small focused piece. It also has only 5 stars and needs macOS 26. The sensible choice is to learn the bridge approach and write our own small reader. nowplaying-cli is GPL-3.0, so it can only be used as a reference, and it is Objective-C.

**License consequence:** MIT (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we reference: Write our own code; do not paste or closely paraphrase the source.

**Obligations:** Clean-room: study Yvsleyen00941/Needle for the approach only; write our own code and do not paste or closely paraphrase it.

**Risks:**
- Below the star floor for its size class: niche, verify quality by reading it.
- MediaRemote is a private framework and can break with macOS updates
- Needle has only 5 stars and is a young project
- Needle targets macOS 26 or later, which may be narrower than our target
- A simpler route (ScriptingBridge or AppleScript to Music.app) may avoid private APIs and is not covered by any candidate

**Why the pick scored 0.314:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.65 | 0.35 | lexical 0.74 (matched now, play, maco, appl, music, mediaremot); search rank #10 -&gt; 0.44; LLM 2/3: Swift macOS widget showing Apple Music now-playing title, artist, and cover. |
| health | 0.78 | 0.2 | last push 4d ago; 3 contributors; latest release 37d ago; n/a (neutral): issues |
| popularity | 0.02 | 0.15 | 5 stars, below the 500 floor for this size |
| adoption | 0.50 | 0.1 | no deps.dev record for this repo (neutral, not a penalty) |
| license | 1.00 | 0.1 | MIT (permissive): Permissive: depend, copy or adapt, keeping the copyright and license notice. |
| authenticity | 0.80 | 0.1 | stargazers not checked (under 300 stars); presumed fine |

Caveats on the pick: gate `star_floor` failed (5 stars vs 500 floor for small_focused; under 0.25x the floor, so not as a dependency); flag `below-floor`.

**Runner-up:** `kirtan-shah/nowplaying-cli` (★ 307, GPL-3.0), score 0.264; 307 stars vs 500 floor for small_focused

**Also considered:**
- `ozgurdesign/nowplaying-for-tidal`: ★ 31, BSD-3-Clause, score 0.240, `license-unclear`, `below-floor`. A Mac menu-bar app that shows the track playing in TIDAL.
- `Widdit/now-playing-service`: ★ 993, MIT, score 0.175. 一款全能的「正在播放」歌曲展示工具。支持检测 20+ 款音乐软件的歌曲信息，内置精美歌曲组件、歌词组件、播放器，提供 API 接口。适配 OBS 等直播软件以及日常桌面使用。
- `solstice23/refined-now-playing-netease`: ★ 447, MIT, score 0.147, `below-floor`, `stale`. 🎵 网易云音乐沉浸式播放界面、歌词动画 - BetterNCM 插件
- `Musish/Musish`: ★ 3.2k, AGPL-3.0, score 0.146, `gpl`, `agpl`, `stale`. Apple Music...ish
- `WorldObservationLog/AppleMusicDecrypt`: ★ 739, AGPL-3.0, score 0.141, `gpl`, `agpl`. Apple Music decryption tool, inspired by zhaarey/apple-music-alac-atmos-downloader
- `wsmd/github-now-playing`: ★ 76, MIT, score 0.125, `below-floor`, `dead`. 🎵 Display what you're listening to right on your Github profile
- `bvrtu/bartu`: ★ 2, MIT, score 0.124, `below-floor`. A free, open-source Dynamic Island for the Mac notch: notifications, music, live activiti…
- `ivanvorobei/SPStorkController`: ★ 2.7k, MIT, score 0.091, `dead`. Now playing controller from Apple Music, Mail & Podcasts Apple's apps.
- `HarshilShah/DeckTransition`: ★ 2.2k, MIT, score 0.074, `dead`. A library to recreate the iOS Apple Music now playing transition
- `nickustinov/itsytv-macos`: ★ 677, MIT, score 0.057. The missing Apple TV remote app for macOS
- `xbmc/Official-Kodi-Remote-iOS`: ★ 263, NOASSERTION, score 0.047, `license-unclear`, `below-floor`. Full-featured remote control for XBMC Media Center. It features library browsing, now pla…
- `qier222/YesPlayMusic`: ★ 34k, GPL-3.0, score 0.045, `gpl`. All your music, in one refined player. An open-source desktop music player for macOS, Win…
- `elysia395/dsh-wallpaper-engine`: ★ 9.9k, MIT, score 0.045. 把本机 Wallpaper Engine 的壁纸搬进 DSH 网页界面：场景壁纸由内置 MIT 开源引擎 WebWallGL 实时 WebGL 渲染（粒子 / puppet 骨骼…
- `geekau/mediastack`: ★ 1.9k, no license, score 0.043, `no-license`. The ultimate Docker Compose files and configs to build your desired media stack, quickly…
- `raywo/MMM-NowPlayingOnSpotify`: ★ 210, MIT, score 0.042, `below-floor`. A module for MagicMirror displaying the song currently playing on Spotify.
- `kushagrasinghx/BitChord`: ★ 8.7k, GPL-3.0, score 0.037, `gpl`. BitChord - A modern YouTube music client with clean aesthetics inspired from Apple Music
- `jonashcroft/Nowify`: ★ 274, MIT, score 0.036, `below-floor`, `stale`. A Spotify 'Now Playing' screen designed for Raspberry Pi
- `shubham1172/remote-play`: ★ 36, MIT, score 0.032, `below-floor`, `stale`. Media controller for PC
- `OwenRay/Remote-MediaServer`: ★ 100, GPL-3.0, score 0.031, `gpl`, `below-floor`. A NodeJS based media server: Manage, watch and share your movies and tv series.
- `busybox11/NowPlaying-for-Spotify`: ★ 197, GPL-3.0, score 0.030, `gpl`, `below-floor`. A Spotify Connect visualizer
- `alacleaker/apple-music-alac-downloader`: ★ 888, no license, score 0.027, `no-license`, `stale`. Apple Music ALAC Downloader
- `tanguyantoine/react-native-music-control`: ★ 694, MIT, score 0.215, ineligible, `dead`. Display and manage media controls on lock screen and notification center for iOS and Andr…

## Build ourselves

- **`1c` Record the screen with auto-zoom and export a polished demo video**: write our own, after studying `CapSoftware/Cap` (reference only, clean-room).
- **`2b` Read and write audio file tags (ID3, MP4, FLAC)**: write our own, after studying `quodlibet/mutagen` (reference only, clean-room).
- **`2d` Fingerprint audio to find where one song samples another**: write our own, after studying `worldveil/dejavu` (reference only, clean-room).
- **`2f` Reference design: a music library manager that tags from MusicBrainz**: write our own, after studying `beetbox/beets` (reference only, clean-room).
- **`3e` Read what's playing in Apple Music on macOS**: write our own, after studying `Yvsleyen00941/Needle` (reference only, clean-room).

## Risks

- **`1a`** (depend)
  - License findings disagree (Apache-2.0, Apache-2.0 OR MIT, MIT): check per-file headers
  - Reading the repo was incomplete (1 error(s)); evidence is partial
  - No dependents of the npm package, so adoption is unproven
  - Package name archify-dsh may not expose the video walkthrough feature as a library; it may be an agent skill or CLI workflow
  - Star count of 111k is unusually high and the authenticity check was weak because stargazer dates were unavailable
  - Large repo (8.8 MB, 309 source files) with fast churn may cause API drift
  - Video output may need an AI agent in the loop and not be fully automated
- **`1b`** (depend)
  - Reading the repo was incomplete (1 error(s)); evidence is partial
  - The repo is a large monorepo (Cua Spaces, Lume, models, bench), so the desktop driver is only one part of it and the install may be heavier than needed
  - Only a PyPI package (cua-workspace) is listed in the repo read, so confirm which package actually exposes the driver
  - Stargazer dates are unavailable, so the authenticity check is weak
  - Agent-desktop may be a leaner fit if only accessibility-tree control is needed
- **`1c`** (reference)
  - pick `CapSoftware/Cap` is AGPL-3.0: reference only, do not copy
  - Copyleft license (network copyleft): copying or adapting would make a published project carry the same license
  - License findings disagree (AGPL-3.0, MIT, NOASSERTION): check per-file headers
  - Writing our own auto-zoom and export code costs more than installing a package
  - Cap's license detection is low-confidence (NOASSERTION vs AGPL-3.0), so read the real license before reusing anything beyond ideas
  - ScreenToGif is a standalone Windows app, not a library, so it would be hard to drive from an agent pipeline
  - The rules' choice (depend on ScreenToGif) is overridden here, and it may be right if auto-zoom turns out to be optional
- **`1d`** (depend)
  - License findings disagree (MIT-0, NOASSERTION): check per-file headers
  - Reading the repo was incomplete (1 error(s)); evidence is partial
  - License reported as NOASSERTION by tools; file match says MIT-0, so verify by hand
  - Remotion is a large React/Node/Chromium toolchain, heavy for a simple concatenation
  - Adoption signal is weak because the npm package name matched is a port (@ohos-ports/remotion-cli)
  - If the project is Python, MoviePy fits the stack better
- **`2a`** (depend)
  - pick `alastair/python-musicbrainzngs` flagged `stale`
  - Below the star floor for its size class: niche, verify quality by reading it
  - No recent pushes: may be unmaintained; check open issues before relying on it
  - License findings disagree (BSD-2-Clause, NOASSERTION): check per-file headers
  - Last push was 927 days ago, so upstream maintenance is slow and the library may lag behind MusicBrainz API changes
  - GitHub reports the license as NOASSERTION. The BSD-2-Clause match comes from the license file, so confirm it by hand
  - No GitHub releases, and the PyPI package is not tied to this repo, so check the pinned version
  - The library's coverage of sample or work relationships through include parameters should be verified for the piece's needs
- **`2b`** (reference)
  - pick `quodlibet/mutagen` is GPL-2.0-or-later: reference only, do not copy
  - runner-up `puddletag/puddletag` is GPL-3.0: reference only, do not copy
  - Copyleft license (strong copyleft): copying or adapting would make a published project carry the same license
  - License findings disagree (GPL-2.0, GPL-2.0-or-later): check per-file headers
  - Writing our own tag code for ID3, MP4 and FLAC takes more effort and risks edge-case bugs, such as ID3 frame versions and MP4 atoms
  - Reading mutagen closely and then writing similar code could leave derivative-work concerns, so use a clean-room approach
  - If the project policy later allows GPL dependencies, mutagen as a depend would be much cheaper
  - A permissive-licensed tag library may exist that the candidate search did not surface
- **`2c`** (depend)
  - runner-up `scaperot/the-BPM-detector-python` has no license: reference only
  - runner-up `scaperot/the-BPM-detector-python` flagged `dead`
  - librosa is a large dependency with heavy transitive requirements (numpy, scipy, numba, soundfile)
  - beat_track tempo estimates can have octave errors (half or double BPM) for some songs
  - Compressed formats such as mp3 need a working audio backend (ffmpeg or audioread)
  - OpenSSF scorecard is lowish at 3.9/10
- **`2d`** (reference)
  - pick `worldveil/dejavu` flagged `stale`
  - runner-up `dpwe/audfprint` flagged `dead`
  - No recent pushes: may be unmaintained; check open issues before relying on it
  - dejavu is stale (967 days since last push) and has a low OpenSSF score, so depending on it directly is risky
  - Landmark fingerprints may not survive pitch or tempo shifts, which are common in sampling, so the approach needs prototyping
  - audfprint is dead (2640 days since last push) and below the popularity floor
  - Our own implementation needs a labelled sample-pair test set to validate it
- **`2e`** (depend)
  - runner-up `seatgeek/thefuzz` flagged `stale`
  - The C++ core means native wheels; installs from source need a C++17 compiler on unsupported platforms
  - Requires Python 3.11 or later
  - Issue close time is slow (~1201d median), so bug fixes may take a while
  - Raw fuzzy scores need name normalization (case, punctuation, 'feat.' suffixes) and a tuned threshold to avoid false matches against MusicBrainz
- **`2f`** (reference)
  - runner-up `metabrainz/picard` is GPL-2.0-or-later: reference only, do not copy
  - Known vulnerabilities (OSV): pypi:beets PYSEC-2026-2397 / CVE-2026-42052: beets has a Cross-site Scripting vulnerabilit, pypi:beets GHSA-3gxm-wfjx-m847 / CVE-2026-42052: beets has a Cross-site Scripting vulnerab
  - The rules chose depend; reference departs from that because the piece is explicitly a learning exercise
  - beets has two known XSS advisories (CVE-2026-42052) on pypi:beets, which matter only if we later depend on it
  - beets is large (1.7 MB, 164 files), so reading it takes focus on the importer, autotag and plugin modules
  - Picard is GPL, so we should only learn from it and never copy its code into our MIT project
- **`3a`** (copy)
  - runner-up `indragiek/DominantColor` flagged `dead`
  - Below the star floor for its size class: niche, verify quality by reading it
  - Only 32 stars and 2 contributors, so there is little community validation and it could be abandoned
  - Requires iOS 17+ and macOS 14+ with Xcode 16, which may be stricter than the project's deployment target
  - The full repo is 188 KB across 52 files. Copy only the extraction and color-space sources, or the copy will carry unneeded code such as the graphic views and ThumbnailMesh
  - A copy won't receive upstream fixes unless it is re-synced by hand
  - The MIT copyright and license notice must be kept with the copied files
- **`3b`** (depend)
  - Not Swift: needs a WKWebView bridge between the Swift app and the JS graph, which adds integration work
  - OpenSSF scorecard is low at 4.5/10, and the latest release is 243 days old
  - Bundle size is large for an embedded web view; the app must ship the web assets itself
  - Issue closure is slow, at a median of about 72 days
- **`3c`** (depend)
  - License findings disagree (BSD-2-Clause, NOASSERTION, Zlib): check per-file headers
  - License detected as NOASSERTION; file match suggests BSD-2-Clause at only 0.6 confidence. Verify the LICENSE file by hand (Sparkle bundles some third-party components under other licenses)
  - OpenSSF scorecard is low (3.8/10)
  - Mostly Objective-C, so integration through SwiftPM is needed from Swift
  - Sandboxed apps need extra XPC service setup
- **`3d`** (depend)
  - runner-up `soffes/HotKey` flagged `stale`
  - OpenSSF scorecard is only 3.5/10
  - Issues take a median of about 494 days to close, so bug fixes may be slow
  - Requires macOS 10.15+, and the maintainer says features are limited to his own needs
- **`3e`** (reference)
  - runner-up `kirtan-shah/nowplaying-cli` is GPL-3.0: reference only, do not copy
  - Below the star floor for its size class: niche, verify quality by reading it
  - MediaRemote is a private framework and can break with macOS updates
  - Needle has only 5 stars and is a young project
  - Needle targets macOS 26 or later, which may be narrower than our target
  - A simpler route (ScriptingBridge or AppleScript to Music.app) may avoid private APIs and is not covered by any candidate

## Cost

| Stage | Searches | Core calls | Other calls | Cached | LLM calls | LLM tokens (in/out) | Seconds |
|---|---|---|---|---|---|---|---|
| pieces | 0 | 0 | 0 | 0 | 0 | 0 / 0 | 0.0 |
| search | 0 | 0 | 0 | 190 | 0 | 0 / 0 | 0.7 |
| score | 0 | 0 | 0 | 59 | 3 | 14,020 / 6,509 | 10.7 |
| read | 0 | 0 | 0 | 255 | 0 | 0 / 0 | 1.5 |
| decide | 0 | 0 | 0 | 0 | 3 | 23,218 / 2,201 | 8.5 |
| report | 0 | 0 | 0 | 0 | 0 | 0 / 0 | 0.0 |
| **total** | **0** | **0** | **0** | **504** | **6** | **37,238 / 8,710** | **21.3** |

Repo reading pulled about 74,489 tokens of README/LICENSE/manifest/code into context.

## How to read this

- **depend**: install the package; **copy**: vendor the code unchanged and keep its notices; **adapt**: copy then change it, marking the changes; **reference**: study the approach, write our own (clean-room); **build**: nothing fit, write it.
- Scores are weighted sums of parts, each 0–1: fit, health, popularity, adoption, license, authenticity. Gates either remove a candidate (hard) or restrict its modes (soft). Weights live in `config/puzzle.yaml`.
- Licenses come from tools (GitHub's license field, LICENSE text fingerprints, SPDX headers), never from a model's guess. The license consequence assumes the project policy above. Not legal advice.
- Next: `ASSEMBLY.md` is the step-by-step plan for the implementing agent; `THIRD_PARTY_NOTICES.md` and `puzzle-ledger.json` record provenance; `board.html` shows this run as a puzzle board.
