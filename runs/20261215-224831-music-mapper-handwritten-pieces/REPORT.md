# Puzzle report: music-mapper-handwritten-pieces

Run `20261215-224831-music-mapper-handwritten-pieces` · 2026-12-16 · plan `examples/pieces/music-mapper.yaml` · search strategy set `puzzle` · policy: MIT, public

**15 pieces: 9 depend · 1 copy · 5 reference**

| # | Piece | Size | Decision | Pick | License | Runner-up |
|---|---|---|---|---|---|---|
| `1a` | Turn a codebase into a captioned diagram walkthrough video | big, unusual | **depend** | `tt-a1i/archify` ★ 111k | Apache-2.0 | `ahmedkhaleel2004/gitdiagram` |
| `1b` | Let a coding agent click through and control a desktop app | big, standard | **depend** | `trycua/cua` ★ 36k | MIT | `vercel-labs/agent-desktop` |
| `1c` | Record the screen with auto-zoom and export a polished demo video | big, standard | **reference** | `NickeManarin/ScreenToGif` ★ 28k | MS-PL | `wulkano/Kap` |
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
| `3e` | Read what's playing in Apple Music on macOS | small, focused | **reference** | `kirtan-shah/nowplaying-cli` ★ 307 | GPL-3.0 | `Yvsleyen00941/Needle` |

## Pieces

### `1a` · Turn a codebase into a captioned diagram walkthrough video

_big, unusual_

Why it matters: The launch video needs an architecture explainer without hand-drawn diagrams.

**Decision: DEPEND** · `tt-a1i/archify` (★ 111k, Apache-2.0) · confidence 0.78 · decided by rules+llm:claude-cli

archify is the closest match (fit 0.92). Its README lists story walkthroughs with 1080p video and architecture diagrams from a codebase. It is also very healthy: pushed today, 114 contributors, issues closed in about 4 days, and a release 10 days ago. The Apache-2.0 license is permissive and compatible with the MIT public project, and the rules allow depend. gitdiagram is a solid runner-up with captioned narrated videos, but its fit is lower (0.75), it has fewer contributors, and it publishes no package, so it is harder to depend on.

Install: `npm i archify-repository`

**License consequence:** Apache-2.0 (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we depend: Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing. Apache-2.0: carry the upstream NOTICE file if it has one; state changes.

**Obligations:** Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing. Apache-2.0: carry the upstream NOTICE file if it has one; state changes.

**Risks:**
- License verdict is uncertain (confidence 0.55; conflict: github-api, github-repo-field, license-file-match, manifest, readme say Apache-2.0; license-file-match says MIT; NOTICE file(s): N): confirm it by hand before copying or adapting.
- License findings disagree (Apache-2.0, MIT): check per-file headers.
- Reading the repo was incomplete (1 error(s)); evidence is partial.
- Adoption is thin: 0 dependents of the npm package @tt-a1i/archify-dsh.
- The npm package name differs from the repo name, so confirm the package contains the video walkthrough feature.
- The star count (111k) is unusually high, and the stargazer-date check was unavailable, so popularity may be inflated.
- The license confidence is only 0.55, so verify the Apache-2.0 LICENSE file and keep the notice.
- The tool is agent-driven and produces interactive HTML, so confirm the 1080p captioned video output meets the launch video needs.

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

trycua/cua matches the piece (fit 0.89, LLM 3/3). Its Cua Driver does desktop automation, and it adds sandboxes and VMs that suit repeatable recordings. It is MIT-licensed, so it fits the MIT project. Health is the strongest of the three: last push 0d ago, 170 contributors, issues closed in about 0d, and a release 1d ago. It has about 36k stars and is published on npm as @trycua/cua. The runner-up, agent-desktop, fits slightly better (0.93) as a lean accessibility-tree CLI. It has fewer contributors (10), slower issue closure (about 21d) and no deps.dev record, so the rules' pick of cua stands.

Install: `uv add cua-workspace`

**License consequence:** MIT (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we depend: Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Obligations:** Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Risks:**
- Reading the repo was incomplete (1 error(s)); evidence is partial.
- The cua repo is a large monorepo (about 85 MB, mixed Rust, TypeScript, Python and Swift), so depend only on the driver or SDK package, not the whole repo.
- Authenticity check is weak because stargazer dates are unavailable.
- The README centers on Cua Spaces, so the driver's API and platform coverage need checking against the recording use case.
- agent-desktop is a simpler CLI and could be the better fit if only accessibility-tree control is needed.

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

**Decision: REFERENCE** · `NickeManarin/ScreenToGif` (★ 28k, MS-PL) · confidence 0.68 · decided by rules+llm:claude-cli

ScreenToGif has the best fit (0.69) and is very healthy (pushed 3d ago, 121 contributors, 28k stars). It is a large C#/WPF desktop app licensed MS-PL, which the rules classify as weak copyleft, so only reference is allowed. It records and exports video but has no auto-zoom, so we should learn its capture and export approach and write our own. Kap is MIT and allows adapt, but it is stale (last push 764d ago, last release 1510d ago), ships no package, and has no auto-zoom either. Adapting it would mean taking over an unmaintained Electron app.

**License consequence:** MS-PL (weak_copyleft; project license MIT, public). Weak copyleft (LGPL/MPL): fine as a dependency; copying its code in pulls those files under its terms, so copy/adapt is off by default. If we reference: Write our own code; do not paste or closely paraphrase the source.

**Obligations:** Clean-room: study NickeManarin/ScreenToGif for the approach only; write our own code and do not paste or closely paraphrase it.

**Risks:**
- Neither candidate implements auto-zoom, so that part must be built from scratch.
- The MS-PL license class was inferred as weak copyleft; if it is confirmed as permissive, adapt could be an option.
- ScreenToGif is C#/WPF and Windows-centric, so its code may not carry over to our stack.
- Kap is stale and its Electron/macOS focus may not match our target.

**Why the pick scored 0.478:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.69 | 0.35 | lexical 0.57 (matched screen, record, video); search rank #1 -&gt; 1.00; LLM 2/3: Records selected screen areas and includes an editor for exporting video or GIF. |
| health | 0.97 | 0.2 | last push 3d ago; 121 contributors; issues closed in ~12d (median of 15); latest release 140d ago |
| popularity | 0.87 | 0.15 | 28,090 stars, above the 5,000 floor for this size |
| adoption | 0.32 | 0.1 | OpenSSF scorecard 3.3/10; no registry package built from this repo |
| license | 1.00 | 0.1 | MS-PL (permissive): Permissive: depend, copy or adapt, keeping the copyright and license notice. |
| authenticity | 0.80 | 0.1 | stargazer dates unavailable; 0.085 forks per star looks normal (weak check) |

**Runner-up:** `wulkano/Kap` (★ 19k, MIT), score 0.354

**Also considered:**
- `alyssaxuu/screenity`: ★ 19k, GPL-3.0, score 0.347, `gpl`. The free and privacy-friendly screen recorder with no limits 🎥
- `CapSoftware/Cap`: ★ 27k, NOASSERTION, score 0.327, `license-unclear`. Open source Loom alternative. Beautiful, shareable screen recordings.
- `obsproject/obs-studio`: ★ 81k, GPL-2.0, score 0.160, `gpl`. OBS Studio - Free and open source software for live streaming and screen recording
- `ShareX/ShareX`: ★ 42k, GPL-3.0, score 0.141, `gpl`. ShareX is a free and open-source application that enables users to capture or record any…
- `xushengfeng/eSearch`: ★ 7.6k, GPL-3.0, score 0.133, `gpl`. 截屏 离线OCR 搜索翻译 以图搜图 贴图 录屏 万向滚动截屏 屏幕翻译 Screenshot Offline OCR Search Translate Search for p…
- `lihaoyun6/QuickRecorder`: ★ 8.9k, AGPL-3.0, score 0.127, `gpl`, `agpl`, `stale`. A lightweight screen recorder based on ScreenCapture Kit for macOS / 基于 ScreenCapture Kit…
- `yrom/ScreenRecorder`: ★ 1.9k, no license, score 0.090, `no-license`, `below-floor`, `dead`. Implement screen capture without root on Android 5.0+ by using MediaProjectionManager, Vi…
- `myrao/ScreenRecorder`: ★ 503, no license, score 0.074, `no-license`, `below-floor`, `dead`. A demo of Android screen recorder, no root but SDK version should more than Android 5.0 A…
- `phw/peek`: ★ 11k, GPL-3.0, score 0.145, ineligible, `gpl`. Simple animated GIF screen recorder with an easy to use interface

### `1d` · Join video clips and a title card into one video from code

_big, standard · needs `1a`, `1c`_

Why it matters: Lets the demo be regenerated when the app changes.

**Decision: DEPEND** · `remotion-dev/remotion` (★ 80k, MIT-0) · confidence 0.72 · decided by rules+llm:claude-cli

Remotion fits the piece best (fit 0.86, LLM 3/3): it sequences clips and title cards into one MP4 from code, so the demo can be regenerated. It is very healthy (pushed today, 544 contributors, issues closed in about 0 days, 79,705 stars). Its license scan said NOASSERTION, but the repo read found a license file match of MIT-0 (permissive), so depending on it is safe for an MIT public project. MoviePy is a fine fallback with a clean MIT license, but its health is weaker (last release 573 days ago, issues closed in about 641 days).

Install: `npm i remotion-monorepo`

**License consequence:** MIT-0 (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we depend: Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Obligations:** Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Risks:**
- License findings disagree (MIT-0, NOASSERTION): check per-file headers.
- Reading the repo was incomplete (1 error(s)); evidence is partial.
- License detail flagged unclear (NOASSERTION); the repo's LICENSE.md matched MIT-0 at 0.85 confidence, but Remotion's real license may carry company-use terms, so verify by hand
- Adoption signal is weak (0 dependents on the odd @ohos-ports package name); the main npm package is remotion
- Heavy dependency: it needs Node, React and a headless browser/ffmpeg render pipeline
- MoviePy is Python and lighter if the project is not JS-based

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

python-musicbrainzngs is a dedicated Python binding for the MusicBrainz /ws/2 webservice (fit 0.79, LLM 3/3). The README shows lookup, search and user-agent setup, which covers recordings, credits and relationships. The README read gives BSD-2-Clause (permissive, confidence 0.99), and it is published on PyPI as musicbrainzngs. The "license-unclear" flag comes from the GitHub API's NOASSERTION, so this is a minor risk. At about 85 KB it is too big to copy sensibly, so depending on it is cheapest. Beets is a full library manager with only one MusicBrainz component, so it fits worse. It also has an XSS CVE.

Install: `uv add musicbrainzngs`

**License consequence:** BSD-2-Clause (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we depend: Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Obligations:** Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Risks:**
- Below the star floor for its size class: niche, verify quality by reading it.
- No recent pushes: may be unmaintained; check open issues before relying on it.
- License findings disagree (BSD-2-Clause, NOASSERTION): check per-file headers.
- Last push 927 days ago and flagged stale, so the library may lag behind MusicBrainz API changes
- GitHub API reports the license as NOASSERTION, though the license file and README read as BSD-2-Clause; confirm by hand
- Only 296 stars and no GitHub releases
- It is a thin XML-based wrapper, so sample relationships may need explicit include parameters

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

mutagen is an almost exact fit (fit 0.96): it reads and writes ID3, MP4 and FLAC tags in pure Python. It is healthy too, with a push 43 days ago, 54 contributors and 1,254 dependents. It is GPL-2.0-or-later, and the project is MIT and public with GPL dependencies disallowed. That leaves only reference as an allowed mode, so we should learn its approach and write our own small tag layer. The alternatives are also GPL (puddletag is a GUI app, pytaglib is below the popularity floor), so none gives a permissive path.

**License consequence:** GPL-2.0-or-later (strong_copyleft; project license MIT, public). GPL and the project will be published: copying or adapting makes it GPL, and even linking is risky. Reference only unless the project can be GPL. If we reference: Write our own code; do not paste or closely paraphrase the source.

**Obligations:** Clean-room: study quodlibet/mutagen for the approach only; write our own code and do not paste or closely paraphrase it.

**Risks:**
- Copyleft license (strong copyleft): copying or adapting would make a published project carry the same license.
- License findings disagree (GPL-2.0, GPL-2.0-or-later): check per-file headers.
- Writing our own ID3/MP4/FLAC tag code risks subtle format bugs, such as unsynchronisation, padding and atom resizing, and could corrupt users' files.
- Reading mutagen's GPL source too closely could lead to a derivative work, so the reimplementation must be clean.
- If the project policy later allows GPL dependencies, depending on mutagen would be much cheaper.
- mutagen is possibly usable as an optional, separately installed user-side dependency, but that needs a license decision.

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

librosa provides beat_track and tempo estimation directly from audio (fit 0.90, LLM 3/3). It is healthy (pushed today, a release 2 days ago, 155 contributors, 427 dependents) and published on PyPI as librosa under the permissive ISC license, which is compatible with our MIT public project. Installing it covers the whole job. The runner-up is a 5 KB script with no license, last pushed 1405 days ago and limited to WAV, so it is only useful as a reference.

Install: `uv add librosa`

**License consequence:** ISC (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we depend: Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Obligations:** Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Risks:**
- librosa is a large dependency, with numpy, scipy, numba and soundfile pulled in transitively
- OpenSSF scorecard is only 3.9/10
- Tempo estimation can suffer octave errors (half or double BPM) on some songs
- Decoding compressed formats such as MP3 depends on the audioread or soundfile backend available on the system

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

Sample detection is the central, novel piece of Music Mapper, so we should own the core and learn from existing work. worldveil/dejavu fits best (fit 0.89, MIT, 6,795 stars). It uses landmark-style 2D spectrogram peak hashing with match offsets, which is the approach we need. It is stale (last push 967 days ago) and built for exact-signal recognition against a database, not for finding a sample inside another song, so copying it unchanged would not do the whole job. dpwe/audfprint is a good second source (fit 0.78, MIT). It does landmark matching with time offsets, but it is dead (last push 2,640 days ago) and has only 627 stars. Chromaprint is out because its license is unclear and it is built for near-identical audio.

**License consequence:** MIT (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we reference: Write our own code; do not paste or closely paraphrase the source.

**Obligations:** Clean-room: study worldveil/dejavu for the approach only; write our own code and do not paste or closely paraphrase it.

**Risks:**
- No recent pushes: may be unmaintained; check open issues before relying on it.
- dejavu is stale (about 967 days since last push) and has a low OpenSSF score, so it should not be a runtime dependency
- Landmark fingerprinting targets exact or noisy matches, so it may miss transformed samples (pitch-shifted, time-stretched, chopped)
- Writing our own fingerprinting and matching core takes more effort than adapting dejavu
- audfprint is dead, so its approach needs checking against current numpy/librosa versions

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

**Decision: DEPEND** · `rapidfuzz/RapidFuzz` (★ 4.2k, MIT) · confidence 0.93 · decided by rules+llm:claude-cli

RapidFuzz is a direct fit for fuzzy artist and track name matching. It has fuzz ratios, token_sort/token_set ratios and process helpers for matching against lists. It is MIT licensed, pushed to today, released 15 days ago, and has 5,374 dependents on PyPI and no known vulnerabilities. The piece is small and focused, so installing the maintained package is cheaper than copying 1 MB of C++/Python source. thefuzz is stale (last push 652 days ago) and already wraps RapidFuzz.

Install: `uv add RapidFuzz`

**License consequence:** MIT (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we depend: Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Obligations:** Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Risks:**
- Needs Python 3.11+; prebuilt wheels cover common platforms, but a source build needs a C++17 compiler
- OpenSSF scorecard is only 5.6/10
- Raw fuzzy scores need normalization (case, accents, 'feat.' suffixes) and a tuned threshold before trusting MusicBrainz matches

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

**Decision: REFERENCE** · `beetbox/beets` (★ 16k, MIT) · confidence 0.80 · decided by rules+llm:claude-cli

The piece is a reference design, and its stated purpose is to learn import, matching-confidence and plugin design before building our own. Installing a package wouldn't serve that purpose. beets is the best fit (0.96). It is MIT-licensed, so reading it carries no license risk. The repo is healthy: pushed 2 days ago, 821 contributors, and a release 9 days ago. It has a MusicBrainz tagger, a similarity-scored import flow, and a plugin architecture (beetsplug/musicbrainz.py, beets/dbcore). Picard is the runner-up, but it is GPL-2.0 and reference-only.

**License consequence:** MIT (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we reference: Write our own code; do not paste or closely paraphrase the source.

**Obligations:** Clean-room: study beetbox/beets for the approach only; write our own code and do not paste or closely paraphrase it.

**Risks:**
- Known vulnerabilities (OSV): pypi:beets PYSEC-2026-2397 / CVE-2026-42052: beets has a Cross-site Scripting vulnerabilit, pypi:beets GHSA-3gxm-wfjx-m847 / CVE-2026-42052: beets has a Cross-site Scripting vulnerab
- The rules chose depend; I changed it to reference because the piece's stated goal is learning design, not shipping a dependency.
- beets has open advisories (CVE-2026-42052, an XSS issue), so check for a fixed version if it is ever installed.
- Picard is GPL-2.0, so read it for ideas only and never copy code from it.
- beets is a large codebase (1.7 MB), so the reading should stay focused on the importer, the matching logic and the plugin hooks.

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

**Decision: COPY** · `2dubu/PaletteKit` (★ 32, MIT) · confidence 0.70 · decided by rules+llm:claude-cli

PaletteKit is the best fit (0.87): a Swift library that extracts palettes, dominant colors and swatches from images, which is what the piece needs. It is MIT, was pushed 9 days ago, has a release from the same week, and has no known vulnerabilities. Depend isn't allowed for it, because it has only 32 stars and falls below the popularity floor. So copy is the cheapest allowed mode, and the MIT notice must be kept. DominantColor allows depend, but it has been dead for about 1,324 days, and its k-means approach is less suited to swatch roles.

**License consequence:** MIT (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we copy: Keep the original copyright line and license text with the copied files.

**Obligations:** Keep the original copyright line and license text with the copied files.

**Risks:**
- Below the star floor for its size class: niche, verify quality by reading it.
- Only 32 stars and 2 contributors, so the project may lose maintenance or have undiscovered bugs
- Requires iOS 17+/macOS 14+ and Xcode 16+, which may not match the project's deployment targets
- Source is 188 KB across 52 files, so copying it unchanged adds more than needed; trimming to the extraction core may be better later
- Copied code won't receive upstream fixes automatically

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

**Decision: DEPEND** · `antvis/G6` (★ 12k, MIT) · confidence 0.80 · decided by rules+llm:claude-cli

antvis/G6 is a full interactive graph visualization framework (layouts, interactions, node/edge styling) that fits an artist and sample relationship graph running in a web view. It is MIT licensed, so depending on it is allowed. Health is strong (pushed 2d ago, 231 contributors, 12,430 stars, 151 dependents of the npm package). 3d-force-graph is a smaller 3D-only option, and cosmos.gl is below the popularity floor. All three are JavaScript, not Swift, so the graph must run in a WKWebView whichever is chosen.

Install: `npm i g6`

**License consequence:** MIT (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we depend: Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Obligations:** Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Risks:**
- JavaScript/TypeScript library, not Swift; needs a WKWebView bridge between Swift and the web view
- Latest release is 243d old
- OpenSSF scorecard is low (4.5/10)
- Large bundle size for a single view
- Issue close time is slow (~72d median)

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

Sparkle is the standard macOS update framework for apps shipped outside the App Store (fit 0.93, LLM 3/3). It is very healthy: last push 0 days ago, 236 contributors, a release 2 days ago, and 10k stars. It installs through SwiftPM, so depending on it whole is the cheapest option. The big, tied-together Objective-C codebase (1.5 MB) rules out copying parts of it. The license scan returned NOASSERTION, but the license file matched BSD-2-Clause (permissive, confidence 0.6), so this is compatible with an MIT project. electron-builder only updates Electron apps, and WinSparkle targets Windows, so neither fits.

Install: `.package(url: "https://github.com/sparkle-project/Sparkle", from: "<latest release tag>")`

**License consequence:** BSD-2-Clause (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we depend: Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Obligations:** Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Risks:**
- License findings disagree (BSD-2-Clause, NOASSERTION, Zlib): check per-file headers.
- The license tool reported NOASSERTION. The BSD-2-Clause match has only 0.6 confidence, so check the LICENSE file by hand. Sparkle also bundles third-party code in Vendor/ with its own licenses.
- OpenSSF scorecard is only 3.8/10.
- Sparkle is mostly Objective-C and has no registry package. It is consumed through SwiftPM or a binary framework, and sandboxed apps need extra XPC service setup.
- Updates require EdDSA signing keys and an appcast feed to be set up and kept secure.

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

sindresorhus/KeyboardShortcuts is built for user-customizable global shortcuts on macOS. It has a fit of 0.95 and ships a recorder UI in SwiftUI and Cocoa, which covers the whole piece. It is MIT, so it is compatible with the project, and it has health 0.84 (pushed 95 days ago, 36 contributors, release 3.1.0) and 2,749 stars. It is sandbox and App Store compatible, and it has no flags or vulnerabilities. HotKey has no recorder UI and is stale. iCanHazShortcut is a standalone app rather than a library for embedding.

Install: `.package(url: "https://github.com/sindresorhus/KeyboardShortcuts", from: "<latest release tag>")`

**License consequence:** MIT (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we depend: Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Obligations:** Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Risks:**
- OpenSSF scorecard is low (3.5/10) and no registry package is built from the repo; it is consumed via SwiftPM from GitHub
- Issue closing is slow (~494d median)
- Requires macOS 10.15+; depends on a single maintainer's direction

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

**Decision: REFERENCE** · `kirtan-shah/nowplaying-cli` (★ 307, GPL-3.0) · confidence 0.72 · decided by rules+llm:claude-cli

nowplaying-cli is the best fit (0.68, search rank #1) and is reasonably healthy (pushed 254 days ago, issues closed in about 6 days). It is GPL-3.0 and our MIT project will be published, so only reference is allowed. Its approach of reading MediaRemote now-playing info can guide our own small Swift code. Needle is MIT, but it is a full 194 KB widget with 5 stars, so copying or adapting it would bring in far more than this piece needs.

**License consequence:** GPL-3.0 (strong_copyleft; project license MIT, public). GPL and the project will be published: copying or adapting makes it GPL, and even linking is risky. Reference only unless the project can be GPL. If we reference: Write our own code; do not paste or closely paraphrase the source.

**Obligations:** Clean-room: study kirtan-shah/nowplaying-cli for the approach only; write our own code and do not paste or closely paraphrase it.

**Risks:**
- Below the star floor for its size class: niche, verify quality by reading it.
- Copyleft license (strong copyleft): copying or adapting would make a published project carry the same license.
- License verdict is uncertain (confidence 0.55; conflict: github-api, github-repo-field, license-file-match say GPL-3.0; readme says BSD-3-Clause): confirm it by hand before copying or adapting.
- License findings disagree (BSD-3-Clause, GPL-3.0): check per-file headers.
- MediaRemote is a private framework and may break on future macOS releases
- It reports any now-playing app, not just Apple Music, so we may need to filter by bundle ID
- Reference only: no code from the GPL repo can be copied
- Needle's license confidence is high, but it needs macOS 26 and has few stars

**Why the pick scored 0.335:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.68 | 0.35 | lexical 0.51 (matched play, maco, media, os); search rank #1 -&gt; 1.00; LLM 2/3: macOS CLI that retrieves current media info; strong base, though not Apple Music-specific. |
| health | 0.87 | 0.2 | last push 254d ago; 6 contributors; issues closed in ~6d (median of 19); latest release 254d ago |
| popularity | 0.39 | 0.15 | 307 stars, below the 500 floor for this size |
| adoption | 0.50 | 0.1 | no deps.dev record for this repo (neutral, not a penalty) |
| license | 0.25 | 0.1 | GPL-3.0 (strong_copyleft): GPL and the project will be published: copying or adapting makes it GPL, and even linking is risky. Reference only unless the project can be GPL. |
| authenticity | 0.80 | 0.1 | stargazer dates unavailable; 0.068 forks per star looks normal (weak check) |

Caveats on the pick: gate `star_floor` failed (307 stars vs 500 floor for small_focused); flag `gpl`; flag `below-floor`.

**Runner-up:** `Yvsleyen00941/Needle` (★ 5, MIT), score 0.333; 5 stars vs 500 floor for small_focused; under 0.25x the floor, so not as a dependency

**Also considered:**
- `ozgurdesign/nowplaying-for-tidal`: ★ 31, BSD-3-Clause, score 0.236, `license-unclear`, `below-floor`. A Mac menu-bar app that shows the track playing in TIDAL.
- `HarshilShah/DeckTransition`: ★ 2.2k, MIT, score 0.223, `dead`. A library to recreate the iOS Apple Music now playing transition
- `davicorreiajr/spotify-now-playing`: ★ 214, MIT, score 0.184, `below-floor`, `dead`. Spotify now playing information and control popup for macOS menu bar
- `wsmd/github-now-playing`: ★ 76, MIT, score 0.157, `below-floor`, `dead`. 🎵 Display what you're listening to right on your Github profile
- `bvrtu/bartu`: ★ 2, MIT, score 0.133, `below-floor`. A free, open-source Dynamic Island for the Mac notch: notifications, music, live activiti…
- `elysia395/dsh-wallpaper-engine`: ★ 9.9k, MIT, score 0.098. 把本机 Wallpaper Engine 的壁纸搬进 DSH 网页界面：场景壁纸由内置 MIT 开源引擎 WebWallGL 实时 WebGL 渲染（粒子 / puppet 骨骼…
- `nickustinov/itsytv-macos`: ★ 677, MIT, score 0.083. The missing Apple TV remote app for macOS
- `ivanvorobei/SPStorkController`: ★ 2.7k, MIT, score 0.081, `dead`. Now playing controller from Apple Music, Mail & Podcasts Apple's apps.
- `geekau/mediastack`: ★ 1.9k, no license, score 0.032, `no-license`. The ultimate Docker Compose files and configs to build your desired media stack, quickly…
- `jonashcroft/Nowify`: ★ 274, MIT, score 0.025, `below-floor`, `stale`. A Spotify 'Now Playing' screen designed for Raspberry Pi
- `paced/now-playing`: ★ 84, MIT, score 0.259, ineligible, `below-floor`, `dead`. A macOS application for Spotify notifications and a now playing visual widget!
- `tanguyantoine/react-native-music-control`: ★ 694, MIT, score 0.204, ineligible, `dead`. Display and manage media controls on lock screen and notification center for iOS and Andr…

## Build ourselves

- **`1c` Record the screen with auto-zoom and export a polished demo video**: write our own, after studying `NickeManarin/ScreenToGif` (reference only, clean-room).
- **`2b` Read and write audio file tags (ID3, MP4, FLAC)**: write our own, after studying `quodlibet/mutagen` (reference only, clean-room).
- **`2d` Fingerprint audio to find where one song samples another**: write our own, after studying `worldveil/dejavu` (reference only, clean-room).
- **`2f` Reference design: a music library manager that tags from MusicBrainz**: write our own, after studying `beetbox/beets` (reference only, clean-room).
- **`3e` Read what's playing in Apple Music on macOS**: write our own, after studying `kirtan-shah/nowplaying-cli` (reference only, clean-room).

## Risks

- **`1a`** (depend)
  - License verdict is uncertain (confidence 0.55; conflict: github-api, github-repo-field, license-file-match, manifest, readme say Apache-2.0; license-file-match says MIT; NOTICE file(s): N): confirm it by hand before copying or adapting
  - License findings disagree (Apache-2.0, MIT): check per-file headers
  - Reading the repo was incomplete (1 error(s)); evidence is partial
  - Adoption is thin: 0 dependents of the npm package @tt-a1i/archify-dsh
  - The npm package name differs from the repo name, so confirm the package contains the video walkthrough feature
  - The star count (111k) is unusually high, and the stargazer-date check was unavailable, so popularity may be inflated
  - The license confidence is only 0.55, so verify the Apache-2.0 LICENSE file and keep the notice
  - The tool is agent-driven and produces interactive HTML, so confirm the 1080p captioned video output meets the launch video needs
- **`1b`** (depend)
  - Reading the repo was incomplete (1 error(s)); evidence is partial
  - The cua repo is a large monorepo (about 85 MB, mixed Rust, TypeScript, Python and Swift), so depend only on the driver or SDK package, not the whole repo
  - Authenticity check is weak because stargazer dates are unavailable
  - The README centers on Cua Spaces, so the driver's API and platform coverage need checking against the recording use case
  - agent-desktop is a simpler CLI and could be the better fit if only accessibility-tree control is needed
- **`1c`** (reference)
  - runner-up `wulkano/Kap` flagged `stale`
  - Neither candidate implements auto-zoom, so that part must be built from scratch
  - The MS-PL license class was inferred as weak copyleft; if it is confirmed as permissive, adapt could be an option
  - ScreenToGif is C#/WPF and Windows-centric, so its code may not carry over to our stack
  - Kap is stale and its Electron/macOS focus may not match our target
- **`1d`** (depend)
  - License findings disagree (MIT-0, NOASSERTION): check per-file headers
  - Reading the repo was incomplete (1 error(s)); evidence is partial
  - License detail flagged unclear (NOASSERTION); the repo's LICENSE.md matched MIT-0 at 0.85 confidence, but Remotion's real license may carry company-use terms, so verify by hand
  - Adoption signal is weak (0 dependents on the odd @ohos-ports package name); the main npm package is remotion
  - Heavy dependency: it needs Node, React and a headless browser/ffmpeg render pipeline
  - MoviePy is Python and lighter if the project is not JS-based
- **`2a`** (depend)
  - pick `alastair/python-musicbrainzngs` flagged `stale`
  - Below the star floor for its size class: niche, verify quality by reading it
  - No recent pushes: may be unmaintained; check open issues before relying on it
  - License findings disagree (BSD-2-Clause, NOASSERTION): check per-file headers
  - Last push 927 days ago and flagged stale, so the library may lag behind MusicBrainz API changes
  - GitHub API reports the license as NOASSERTION, though the license file and README read as BSD-2-Clause; confirm by hand
  - Only 296 stars and no GitHub releases
  - It is a thin XML-based wrapper, so sample relationships may need explicit include parameters
- **`2b`** (reference)
  - pick `quodlibet/mutagen` is GPL-2.0-or-later: reference only, do not copy
  - runner-up `puddletag/puddletag` is GPL-3.0: reference only, do not copy
  - Copyleft license (strong copyleft): copying or adapting would make a published project carry the same license
  - License findings disagree (GPL-2.0, GPL-2.0-or-later): check per-file headers
  - Writing our own ID3/MP4/FLAC tag code risks subtle format bugs, such as unsynchronisation, padding and atom resizing, and could corrupt users' files
  - Reading mutagen's GPL source too closely could lead to a derivative work, so the reimplementation must be clean
  - If the project policy later allows GPL dependencies, depending on mutagen would be much cheaper
  - mutagen is possibly usable as an optional, separately installed user-side dependency, but that needs a license decision
- **`2c`** (depend)
  - runner-up `scaperot/the-BPM-detector-python` has no license: reference only
  - runner-up `scaperot/the-BPM-detector-python` flagged `dead`
  - librosa is a large dependency, with numpy, scipy, numba and soundfile pulled in transitively
  - OpenSSF scorecard is only 3.9/10
  - Tempo estimation can suffer octave errors (half or double BPM) on some songs
  - Decoding compressed formats such as MP3 depends on the audioread or soundfile backend available on the system
- **`2d`** (reference)
  - pick `worldveil/dejavu` flagged `stale`
  - runner-up `dpwe/audfprint` flagged `dead`
  - No recent pushes: may be unmaintained; check open issues before relying on it
  - dejavu is stale (about 967 days since last push) and has a low OpenSSF score, so it should not be a runtime dependency
  - Landmark fingerprinting targets exact or noisy matches, so it may miss transformed samples (pitch-shifted, time-stretched, chopped)
  - Writing our own fingerprinting and matching core takes more effort than adapting dejavu
  - audfprint is dead, so its approach needs checking against current numpy/librosa versions
- **`2e`** (depend)
  - runner-up `seatgeek/thefuzz` flagged `stale`
  - Needs Python 3.11+; prebuilt wheels cover common platforms, but a source build needs a C++17 compiler
  - OpenSSF scorecard is only 5.6/10
  - Raw fuzzy scores need normalization (case, accents, 'feat.' suffixes) and a tuned threshold before trusting MusicBrainz matches
- **`2f`** (reference)
  - runner-up `metabrainz/picard` is GPL-2.0-or-later: reference only, do not copy
  - Known vulnerabilities (OSV): pypi:beets PYSEC-2026-2397 / CVE-2026-42052: beets has a Cross-site Scripting vulnerabilit, pypi:beets GHSA-3gxm-wfjx-m847 / CVE-2026-42052: beets has a Cross-site Scripting vulnerab
  - The rules chose depend; I changed it to reference because the piece's stated goal is learning design, not shipping a dependency
  - beets has open advisories (CVE-2026-42052, an XSS issue), so check for a fixed version if it is ever installed
  - Picard is GPL-2.0, so read it for ideas only and never copy code from it
  - beets is a large codebase (1.7 MB), so the reading should stay focused on the importer, the matching logic and the plugin hooks
- **`3a`** (copy)
  - runner-up `indragiek/DominantColor` flagged `dead`
  - Below the star floor for its size class: niche, verify quality by reading it
  - Only 32 stars and 2 contributors, so the project may lose maintenance or have undiscovered bugs
  - Requires iOS 17+/macOS 14+ and Xcode 16+, which may not match the project's deployment targets
  - Source is 188 KB across 52 files, so copying it unchanged adds more than needed; trimming to the extraction core may be better later
  - Copied code won't receive upstream fixes automatically
- **`3b`** (depend)
  - JavaScript/TypeScript library, not Swift; needs a WKWebView bridge between Swift and the web view
  - Latest release is 243d old
  - OpenSSF scorecard is low (4.5/10)
  - Large bundle size for a single view
  - Issue close time is slow (~72d median)
- **`3c`** (depend)
  - License findings disagree (BSD-2-Clause, NOASSERTION, Zlib): check per-file headers
  - The license tool reported NOASSERTION. The BSD-2-Clause match has only 0.6 confidence, so check the LICENSE file by hand. Sparkle also bundles third-party code in Vendor/ with its own licenses
  - OpenSSF scorecard is only 3.8/10
  - Sparkle is mostly Objective-C and has no registry package. It is consumed through SwiftPM or a binary framework, and sandboxed apps need extra XPC service setup
  - Updates require EdDSA signing keys and an appcast feed to be set up and kept secure
- **`3d`** (depend)
  - runner-up `soffes/HotKey` flagged `stale`
  - OpenSSF scorecard is low (3.5/10) and no registry package is built from the repo; it is consumed via SwiftPM from GitHub
  - Issue closing is slow (~494d median)
  - Requires macOS 10.15+; depends on a single maintainer's direction
- **`3e`** (reference)
  - pick `kirtan-shah/nowplaying-cli` is GPL-3.0: reference only, do not copy
  - Below the star floor for its size class: niche, verify quality by reading it
  - Copyleft license (strong copyleft): copying or adapting would make a published project carry the same license
  - License verdict is uncertain (confidence 0.55; conflict: github-api, github-repo-field, license-file-match say GPL-3.0; readme says BSD-3-Clause): confirm it by hand before copying or adapting
  - License findings disagree (BSD-3-Clause, GPL-3.0): check per-file headers
  - MediaRemote is a private framework and may break on future macOS releases
  - It reports any now-playing app, not just Apple Music, so we may need to filter by bundle ID
  - Reference only: no code from the GPL repo can be copied
  - Needle's license confidence is high, but it needs macOS 26 and has few stars

## Cost

| Stage | Searches | Core calls | Other calls | Cached | LLM calls | LLM tokens (in/out) | Seconds |
|---|---|---|---|---|---|---|---|
| pieces | 0 | 0 | 0 | 0 | 0 | 0 / 0 | 0.0 |
| search | 0 | 0 | 0 | 190 | 0 | 0 / 0 | 0.4 |
| score | 0 | 0 | 0 | 59 | 0 | 0 / 0 | 0.2 |
| read | 0 | 0 | 0 | 255 | 0 | 0 / 0 | 1.8 |
| decide | 0 | 0 | 0 | 0 | 1 | 7,688 / 840 | 8.8 |
| report | 0 | 0 | 0 | 0 | 0 | 0 / 0 | 0.0 |
| **total** | **0** | **0** | **0** | **504** | **1** | **7,688 / 840** | **11.2** |

Repo reading pulled about 75,735 tokens of README/LICENSE/manifest/code into context.

## How to read this

- **depend**: install the package; **copy**: vendor the code unchanged and keep its notices; **adapt**: copy then change it, marking the changes; **reference**: study the approach, write our own (clean-room); **build**: nothing fit, write it.
- Scores are weighted sums of parts, each 0–1: fit, health, popularity, adoption, license, authenticity. Gates either remove a candidate (hard) or restrict its modes (soft). Weights live in `config/puzzle.yaml`.
- Licenses come from tools (GitHub's license field, LICENSE text fingerprints, SPDX headers), never from a model's guess. The license consequence assumes the project policy above. Not legal advice.
- Next: `ASSEMBLY.md` is the step-by-step plan for the implementing agent; `THIRD_PARTY_NOTICES.md` and `puzzle-ledger.json` record provenance; `board.html` shows this run as a puzzle board.
