# Puzzle report: music-mapper-pieces-llm

Run `20261215-222855-music-mapper-pieces-llm` · 2026-12-16 · plan `examples/pieces/music-mapper.yaml` · search strategy set `puzzle` · policy: MIT, public

**15 pieces: 9 depend · 1 copy · 5 reference**

| # | Piece | Size | Decision | Pick | License | Runner-up |
|---|---|---|---|---|---|---|
| `1a` | Turn a codebase into a captioned diagram walkthrough video | big, unusual | **reference** | `tt-a1i/archify` ★ 111k | Apache-2.0 OR MIT | `ahmedkhaleel2004/gitdiagram` |
| `1b` | Let a coding agent click through and control a desktop app | big, standard | **depend** | `trycua/cua` ★ 36k | MIT | `vercel-labs/agent-desktop` |
| `1c` | Record the screen with auto-zoom and export a polished demo video | big, standard | **depend** | `NickeManarin/ScreenToGif` ★ 28k | MS-PL | `alyssaxuu/screenity` |
| `1d` | Join video clips and a title card into one video from code | big, standard | **depend** | `Zulko/moviepy` ★ 15k | MIT | `remotion-dev/remotion` |
| `2a` | Query the MusicBrainz API from Python | small, focused | **depend** | `alastair/python-musicbrainzngs` ★ 296 | BSD-2-Clause | `beetbox/beets` |
| `2b` | Read and write audio file tags (ID3, MP4, FLAC) | small, focused | **reference** | `quodlibet/mutagen` ★ 2.0k | GPL-2.0-or-later | `tinytag/tinytag` |
| `2c` | Detect a song's tempo (BPM) from audio | big, standard | **depend** | `librosa/librosa` ★ 10k | ISC | `scaperot/the-BPM-detector-python` |
| `2d` | Fingerprint audio to find where one song samples another _(central)_ | big, unusual | **reference** | `worldveil/dejavu` ★ 6.8k | MIT | `dpwe/audfprint` |
| `2e` | Fuzzy-match artist and track names across sources | small, focused | **depend** | `rapidfuzz/RapidFuzz` ★ 4.2k | MIT | `seatgeek/thefuzz` |
| `2f` | Reference design: a music library manager that tags from MusicBrainz | big, standard | **reference** | `beetbox/beets` ★ 16k | MIT | `metabrainz/picard` |
| `3a` | Pull accent colors from album artwork | small, focused | **copy** | `2dubu/PaletteKit` ★ 32 | MIT | `pixelogik/ColorCube` |
| `3b` | Interactive graph view of artist and sample relationships | big, standard | **depend** | `antvis/G6` ★ 12k | MIT | `eisman/neo4jd3` |
| `3c` | Auto-update a Mac app shipped outside the App Store | big, standard | **depend** | `sparkle-project/Sparkle` ★ 10k | BSD-2-Clause | `vslavik/winsparkle` |
| `3d` | User-set global keyboard shortcuts in a Mac app | small, focused | **depend** | `sindresorhus/KeyboardShortcuts` ★ 2.7k | MIT | `soffes/HotKey` |
| `3e` | Read what's playing in Apple Music on macOS | small, focused | **reference** | `kirtan-shah/nowplaying-cli` ★ 307 | GPL-3.0 | `Yvsleyen00941/Needle` |

## Pieces

### `1a` · Turn a codebase into a captioned diagram walkthrough video

_big, unusual_

Why it matters: The launch video needs an architecture explainer without hand-drawn diagrams.

**Decision: REFERENCE** · `tt-a1i/archify` (★ 111k, Apache-2.0 OR MIT) · confidence 0.78 · decided by rules+llm:claude-cli

This piece is big and unusual, and neither top candidate is a drop-in package. archify (fit 0.74, 111k stars, active, 114 contributors) offers story walkthroughs with 1080p video, but it is a large JS/TS/Rust repo of 8.8 MB with 0 dependents of its npm package. gitdiagram (fit 0.75, MIT) makes codebase diagrams and narrated captioned videos, but it is a 5.8 MB web app built on Cloudflare workers. Reading both for the diagram-to-video approach and then writing our own pipeline is cheaper and safer than adopting either whole, so I agree with the rules' answer.

**License consequence:** Apache-2.0 OR MIT (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we reference: Write our own code; do not paste or closely paraphrase the source.

**Obligations:** Clean-room: study tt-a1i/archify for the approach only; write our own code and do not paste or closely paraphrase it.

**Risks:**
- License findings disagree (Apache-2.0, Apache-2.0 OR MIT, MIT): check per-file headers.
- Reading the repo was incomplete (1 error(s)); evidence is partial.
- archify's README gives Apache-2.0 OR MIT while the license detail says Apache-2.0, so the notice terms should be checked before any code is copied.
- Both repos are large, so learning the approach may take real time.
- gitdiagram's video feature appears tied to its hosted service, so the rendering pipeline may not be easy to reuse.
- Fit scores rest on README excerpts and LLM ratings of 2/3, not on tests of the video output.

**Why the pick scored 0.549:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.74 | 0.35 | lexical 0.89 (matched codebas, diagram, architectur, visualizat, video, walkthrough); search rank #2 -&gt; 0.87; LLM 2/3: Offers Story video and PR walkthroughs from codebases, but video is one feature among many. |
| health | 1.00 | 0.2 | last push 0d ago; 114 contributors; issues closed in ~4d (median of 8); latest release 10d ago |
| popularity | 1.00 | 0.15 | 111,034 stars, above the 5,000 floor for this size |
| adoption | 0.29 | 0.1 | 0 dependents of npm:@tt-a1i/archify-dsh@1.2.0; published as npm:@tt-a1i/archify-dsh |
| license | 1.00 | 0.1 | Apache-2.0 (permissive): Permissive: depend, copy or adapt, keeping the copyright and license notice. |
| authenticity | 0.80 | 0.1 | stargazer dates unavailable; 0.069 forks per star looks normal (weak check) |

**Runner-up:** `ahmedkhaleel2004/gitdiagram` (★ 20k, MIT), score 0.471

**Also considered:**
- `CodeBoarding/CodeBoarding`: ★ 2.7k, MIT, score 0.207, `below-floor`. Interactive architecture diagrams for codebases
- `oh-my-mermaid/oh-my-mermaid`: ★ 3.5k, MIT, score 0.176, `below-floor`. Turn complex codebases into clear, navigable architecture diagrams with Claude Code.
- `dyatko/arkit`: ★ 973, MIT, score 0.156, `below-floor`. JavaScript architecture diagrams and dependency graphs
- `unslop-xyz/noodles`: ★ 1.4k, MIT, score 0.137, `below-floor`. Your codebase was probably AI-generated. Get a better handle on it. Noodles creates inter…
- `ArcadeAI/blueprint-mcp`: ★ 734, no license, score 0.100, `no-license`, `below-floor`. Diagram generation for understanding codebases and system architecture using Nano Banana…
- `admica/FileScopeMCP`: ★ 300, NOASSERTION, score 0.097, `license-unclear`, `below-floor`. Analyzes your codebase identifying important files based on dependency relationships. Gen…
- `alexanderop/walkthrough`: ★ 157, no license, score 0.097, `no-license`, `below-floor`. A Claude Code skill that generates interactive HTML walkthroughs with clickable Mermaid d…
- `jesse-r-s-hines/CodeBaseRelationshipVisualizer`: ★ 15, GPL-3.0, score 0.096, `gpl`, `below-floor`, `dead`. A VSCode extension to display relationships between files in a codebase, overlaid on a ci…

### `1b` · Let a coding agent click through and control a desktop app

_big, standard_

Why it matters: Repeatable app recordings instead of manual takes.

**Decision: DEPEND** · `trycua/cua` (★ 36k, MIT) · confidence 0.78 · decided by rules+llm:claude-cli

trycua/cua fits the piece (fit 0.89). It provides computer-use drivers and sandboxes for controlling desktop apps. It is MIT-licensed, so depending is allowed. Health is 1.0: the last push was today, it has 170 contributors and a release 1 day ago. It has 35.9k stars and is published as npm:@trycua/cua. agent-desktop is a close alternative (fit 0.93, Apache-2.0). It has fewer contributors, slower issue closure (~21d) and no adoption record. The size class says to depend on the leader whole, so I agree with the rules' answer.

Install: `uv add cua-workspace`

**License consequence:** MIT (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we depend: Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Obligations:** Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Risks:**
- Reading the repo was incomplete (1 error(s)); evidence is partial.
- The repo is a large monorepo (about 85 MB, mixed Rust, TypeScript, Python and Swift). Only the driver or SDK part is needed, so pulling in the whole thing could add weight.
- The README is focused on Cua Spaces, so the API surface may change quickly.
- Authenticity is a weak check, since stargazer dates are unavailable.
- Repeatable recordings may need extra scaffolding on top of the driver.

**Why the pick scored 0.799:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.89 | 0.35 | lexical 0.67 (matched comput, desktop, automat, agent); search rank #2 -&gt; 0.70; LLM 3/3: Open-source computer-use agent drivers and cross-OS sandboxes for controlling desktops. |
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
- `NanmiCoder/cc-haha`: ★ 16k, NOASSERTION, score 0.169, `license-unclear`. 本地优先的跨平台 Claude Code / AI Agent 桌面工作台：多 Agent 协作、Git Worktree、代码 Diff、技能市场、多模型、Computer U…
- `alandtse/alexa_media_player`: ★ 2.0k, Apache-2.0, score 0.110, `below-floor`. This is a custom component to allow control of Amazon Alexa devices in Home Assistant usi…
- `flameshot-org/flameshot`: ★ 32k, GPL-3.0, score 0.047, `gpl`. Powerful yet simple to use screenshot software :desktop_computer: :camera_flash:
- `custom-components/places`: ★ 225, GPL-3.0, score 0.028, `gpl`, `below-floor`. Component to integrate with OpenStreetMap Reverse Geocode (places)

### `1c` · Record the screen with auto-zoom and export a polished demo video

_big, standard · needs `1b`_

Why it matters: Captures the agent-driven walkthrough with zoom into the action.

**Decision: DEPEND** · `NickeManarin/ScreenToGif` (★ 28k, MS-PL) · confidence 0.60 · decided by rules+llm:claude-cli

ScreenToGif is the best fit (0.69). It records a selected screen area and exports video. It is healthy: last push 3 days ago, 121 contributors, 28k stars. Its MS-PL license is permissive and compatible with a public MIT project, so depending on it whole is allowed. It has no auto-zoom, so that step needs our own post-processing or cursor-tracking layer. Screenity is GPL-3.0, so only reference is allowed. Cap's license is unclear (likely AGPL), so it is also reference-only.

Install: `no published package found; install or vendor from https://github.com/NickeManarin/ScreenToGif`

**License consequence:** MS-PL (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we depend: Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Obligations:** Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Risks:**
- ScreenToGif has no auto-zoom, so zoom into the action must be built separately
- It is a Windows-only WPF desktop app requiring the .NET 9 runtime, not a library, so depending on it means driving the app
- OpenSSF scorecard is low (3.3/10) and no registry package is built from the repo
- Latest release is 140 days old

**Why the pick scored 0.478:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.69 | 0.35 | lexical 0.57 (matched screen, record, video); search rank #1 -&gt; 1.00; LLM 2/3: Records selected screen area and edits/exports video; lacks auto-zoom, but a strong base. |
| health | 0.97 | 0.2 | last push 3d ago; 121 contributors; issues closed in ~12d (median of 15); latest release 140d ago |
| popularity | 0.87 | 0.15 | 28,090 stars, above the 5,000 floor for this size |
| adoption | 0.32 | 0.1 | OpenSSF scorecard 3.3/10; no registry package built from this repo |
| license | 1.00 | 0.1 | MS-PL (permissive): Permissive: depend, copy or adapt, keeping the copyright and license notice. |
| authenticity | 0.80 | 0.1 | stargazer dates unavailable; 0.085 forks per star looks normal (weak check) |

**Runner-up:** `alyssaxuu/screenity` (★ 19k, GPL-3.0), score 0.347

**Also considered:**
- `CapSoftware/Cap`: ★ 27k, AGPL-3.0, score 0.341, `license-unclear`. Open source Loom alternative. Beautiful, shareable screen recordings.
- `wulkano/Kap`: ★ 19k, MIT, score 0.200, `stale`. An open-source screen recorder built with web technology
- `xushengfeng/eSearch`: ★ 7.6k, GPL-3.0, score 0.171, `gpl`. 截屏 离线OCR 搜索翻译 以图搜图 贴图 录屏 万向滚动截屏 屏幕翻译 Screenshot Offline OCR Search Translate Search for p…
- `obsproject/obs-studio`: ★ 81k, GPL-2.0, score 0.160, `gpl`. OBS Studio - Free and open source software for live streaming and screen recording
- `lihaoyun6/QuickRecorder`: ★ 8.9k, AGPL-3.0, score 0.127, `gpl`, `agpl`, `stale`. A lightweight screen recorder based on ScreenCapture Kit for macOS / 基于 ScreenCapture Kit…
- `yrom/ScreenRecorder`: ★ 1.9k, no license, score 0.090, `no-license`, `below-floor`, `dead`. Implement screen capture without root on Android 5.0+ by using MediaProjectionManager, Vi…
- `myrao/ScreenRecorder`: ★ 503, no license, score 0.074, `no-license`, `below-floor`, `dead`. A demo of Android screen recorder, no root but SDK version should more than Android 5.0 A…
- `phw/peek`: ★ 11k, GPL-3.0, score 0.145, ineligible, `gpl`. Simple animated GIF screen recorder with an easy to use interface

### `1d` · Join video clips and a title card into one video from code

_big, standard · needs `1a`, `1c`_

Why it matters: Lets the demo be regenerated when the app changes.

**Decision: DEPEND** · `Zulko/moviepy` (★ 15k, MIT) · confidence 0.62 · decided by rules+llm:claude-cli

MoviePy does the whole job: its README lists concatenation and title insertion, and its fit is 0.80 (LLM 3/3). It has a clear MIT license (0.99 confidence), 813 dependents on PyPI, and no flags, so it fits an MIT public project. Remotion fits slightly better (0.86) and is very healthy. But GitHub reports its license as NOASSERTION and the rules flagged license-unclear. Its adoption figure comes from an unrelated port package (@ohos-ports/remotion-cli). It also needs a React and headless-browser toolchain for a simple clip-join task. MoviePy's weaker health (last push 112d ago, last release 573d ago) is acceptable for a stable, small library.

Install: `uv add moviepy`

**License consequence:** MIT (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we depend: Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Obligations:** Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Risks:**
- MoviePy's last release was 573 days ago and issues take about 641 days to close, so maintenance is slow.
- MoviePy needs ffmpeg installed, and rendering title text needs a font file.
- I could not confirm Remotion's real license from the evidence. It may carry a custom company-license clause, so check it by hand if you switch to Remotion.
- The project's language is unspecified. If it is a JS/TS project, adding a Python dependency may be awkward, and Remotion would then be the better choice.

**Why the pick scored 0.586:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.80 | 0.35 | lexical 0.49 (matched video, edit); search rank #5 -&gt; 0.35; LLM 3/3: Python library for concatenating video clips and adding text title cards. |
| health | 0.79 | 0.2 | last push 112d ago; 193 contributors; issues closed in ~641d (median of 18); latest release 573d ago |
| popularity | 0.74 | 0.15 | 15,322 stars, above the 5,000 floor for this size |
| adoption | 0.80 | 0.1 | 813 dependents of pypi:moviepy@2.2.1; OpenSSF scorecard 3.9/10; published as pypi:moviepy |
| license | 1.00 | 0.1 | MIT (permissive): Permissive: depend, copy or adapt, keeping the copyright and license notice. |
| authenticity | 0.80 | 0.1 | stargazer dates unavailable; 0.144 forks per star looks normal (weak check) |

**Runner-up:** `remotion-dev/remotion` (★ 80k, MIT-0), score 0.622

**Also considered:**
- `dmtrKovalenko/fframes`: ★ 7.2k, MIT, score 0.391. programmatic video rendering framework that is actually fast
- `nexu-io/html-video`: ★ 5.0k, Apache-2.0, score 0.367. Programmatic video for coding agents — HTML to video on your laptop. Turn HTML, CSS & dat…
- `ybouane/VideoFlow`: ★ 174, Apache-2.0, score 0.272, `below-floor`. Programmatic video for the web. Define videos with a fluent TypeScript API, compile them…
- `0xS4N4TG/kinetograph`: ★ 581, Apache-2.0, score 0.259, `below-floor`. A blazingly fast programmatic video engine, made for agents.
- `RiotGames/leaguedirector`: ★ 1.0k, Apache-2.0, score 0.122, `below-floor`. League Director is a tool for staging and recording videos from League of Legends replays
- `wshuyi/remotion-video-skill`: ★ 496, no license, score 0.088, `no-license`, `below-floor`. A Claude Code Skill for creating programmatic videos with Remotion framework
- `robbyant-research/CoDeF`: ★ 4.8k, NOASSERTION, score 0.030, `license-unclear`, `below-floor`, `stale`. \[CVPR'24 Highlight\] Official PyTorch implementation of CoDeF: Content Deformation Fields…
- `jhartquist/claude-remotion-kickstart`: ★ 125, MIT, score 0.137, ineligible, `below-floor`. Create videos programmatically with Claude Code and Remotion

### `2a` · Query the MusicBrainz API from Python

_small, focused · python · needs `2e`_

Why it matters: Source of recordings, credits and sample relationships.

**Decision: DEPEND** · `alastair/python-musicbrainzngs` (★ 296, BSD-2-Clause) · confidence 0.85 · decided by rules+llm:claude-cli

python-musicbrainzngs is a focused Python binding for the MusicBrainz /ws/2 webservice (fit 0.79, LLM 3/3). It is published on PyPI as musicbrainzngs, and the README shows the usage and the required user-agent setup. The license scan reads it as BSD-2-Clause (permissive, confidence 0.99), though the repo-level signal said NOASSERTION. That is compatible with an MIT project, and a dependency only needs the notice kept. At about 85 KB it is too big to copy sensibly. Beets has a MusicBrainz client, but it is part of a 1.6 MB app and not a standalone library. Picard is GPL-2.0, so it is reference-only.

Install: `uv add musicbrainzngs`

**License consequence:** BSD-2-Clause (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we depend: Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Obligations:** Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Risks:**
- Below the star floor for its size class: niche, verify quality by reading it.
- No recent pushes: may be unmaintained; check open issues before relying on it.
- License findings disagree (BSD-2-Clause, NOASSERTION): check per-file headers.
- Last push was 927 days ago and the repo is flagged stale, so new MusicBrainz API changes may not be covered.
- The repo-level license reads NOASSERTION, though the license file matches BSD-2-Clause. Confirm before shipping.
- Only 296 stars, which is below the popularity floor.
- The library parses the XML webservice. If the project later needs JSON-only features, a thin custom client may be required.

**Why the pick scored 0.379:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.79 | 0.35 | lexical 0.52 (matched musicbrainz, music, brainz); search rank #4 -&gt; 0.26; LLM 3/3: Python bindings for the MusicBrainz NGS webservice; does exactly this job. |
| health | 0.65 | 0.2 | last push 927d ago; 26 contributors; issues closed in ~94d (median of 8); no GitHub releases; n/a (neutral): release; small piece: a finished library may rarely change, penalty softened |
| popularity | 0.39 | 0.15 | 296 stars, below the 500 floor for this size |
| adoption | 0.30 | 0.1 | no registry package built from this repo |
| license | 0.50 | 0.1 | NOASSERTION (unknown): License not identified by tools (NOASSERTION): check by hand before copying; depend or reference meanwhile. |
| authenticity | 0.80 | 0.1 | stargazers not checked (under 300 stars); presumed fine |

Caveats on the pick: gate `star_floor` failed (296 stars vs 500 floor for small_focused); flag `license-unclear`; flag `below-floor`; flag `stale`.

**Runner-up:** `beetbox/beets` (★ 16k, MIT), score 0.301

**Also considered:**
- `metabrainz/picard`: ★ 5.4k, GPL-2.0-or-later, score 0.211, `gpl`. Picard is a cross-platform music tagger powered by the MusicBrainz database
- `DevMatei/make-a-wrapped`: ★ 254, AGPL-3.0, score 0.140, `gpl`, `agpl`, `below-floor`. A Spotify Wrapped clone using ListenBrainz, Last.fm and Navidrome instead as a source!
- `TheWicklowWolf/Lidify`: ★ 616, MIT, score 0.136. Music discovery tool that provides recommendations based on selected Lidarr artists, usin…
- `pydantic/httpx2`: ★ 1.7k, BSD-3-Clause, score 0.132. A next generation HTTP client for Python. 🦋
- `metabrainz/mbdata`: ★ 115, MIT, score 0.117, `below-floor`. MusicBrainz SQLAlchemy Models
- `metabrainz/picard-plugins`: ★ 180, no license, score 0.092, `no-license`, `below-floor`. Picard plugins: use 1.0 branch for Picard &lt; 2.0 (python 2/Qt4) and 2.0 branch for Picard…
- `lalinsky/musicbrainz-bot`: ★ 45, no license, score 0.078, `no-license`, `below-floor`, `dead`
- `metabrainz/mbspotify`: ★ 68, GPL-2.0, score 0.116, ineligible, `gpl`, `below-floor`, `dead`. MusicBrainz Spotify integration hack for SF Music Hack Day 2014

### `2b` · Read and write audio file tags (ID3, MP4, FLAC)

_small, focused · python_

Why it matters: Reads the library and writes corrected tags back.

**Decision: REFERENCE** · `quodlibet/mutagen` (★ 2.0k, GPL-2.0-or-later) · confidence 0.80 · decided by rules+llm:claude-cli

mutagen is the best fit (fit 0.96, LLM 3/3). It reads and writes ID3, MP4 and FLAC tags, is healthy (pushed 43d ago, 54 contributors) and has 1,254 dependents. It is GPL-2.0-or-later, and the project is MIT, public, with GPL dependencies disallowed. That leaves only reference, so we should study its approach and write our own code. tinytag is MIT and well maintained, but it cannot write tags, which this piece needs. It also has open DoS CVEs in its M4A and ID3 parsing. Picard is a full GPL application, so it fits worse.

**License consequence:** GPL-2.0-or-later (strong_copyleft; project license MIT, public). GPL and the project will be published: copying or adapting makes it GPL, and even linking is risky. Reference only unless the project can be GPL. If we reference: Write our own code; do not paste or closely paraphrase the source.

**Obligations:** Clean-room: study quodlibet/mutagen for the approach only; write our own code and do not paste or closely paraphrase it.

**Risks:**
- Copyleft license (strong copyleft): copying or adapting would make a published project carry the same license.
- License findings disagree (GPL-2.0, GPL-2.0-or-later): check per-file headers.
- Writing our own tag writer for ID3, MP4 and FLAC is error-prone: ID3 frame versions, unsynchronisation, padding and MP4 atom resizing can corrupt files.
- Reading mutagen's GPL code closely could lead to derivative code, so write from the format specs and keep a clean-room approach.
- If the project policy changes to allow GPL dependencies, depending on mutagen would be much cheaper.
- tinytag could cover the read side only, but it has recent parser DoS CVEs and would not cover writing.

**Why the pick scored 0.711:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.96 | 0.35 | lexical 0.79 (matched audio, tag, music, mp4, flac); search rank #1 -&gt; 1.00; LLM 3/3: Core Python library for reading and writing ID3, MP4, and FLAC tags. |
| health | 0.88 | 0.2 | last push 43d ago; 54 contributors; issues closed in ~175d (median of 11); latest release 174d ago |
| popularity | 0.80 | 0.15 | 2,001 stars, above the 500 floor for this size |
| adoption | 0.93 | 0.1 | 1,254 dependents of pypi:mutagen@1.48.1; OpenSSF scorecard 7.6/10; published as pypi:mutagen |
| license | 0.25 | 0.1 | GPL-2.0 (strong_copyleft): GPL and the project will be published: copying or adapting makes it GPL, and even linking is risky. Reference only unless the project can be GPL. |
| authenticity | 0.80 | 0.1 | stargazer dates unavailable; 0.121 forks per star looks normal (weak check) |

Caveats on the pick: flag `gpl`.

**Runner-up:** `tinytag/tinytag` (★ 843, MIT), score 0.342

**Also considered:**
- `metabrainz/picard`: ★ 5.4k, GPL-2.0-or-later, score 0.348, `gpl`. Picard is a cross-platform music tagger powered by the MusicBrainz database
- `librosa/librosa`: ★ 10k, ISC, score 0.223. Python library for audio and music analysis
- `wiltodelta/remove-ai-watermarks`: ★ 6.8k, Apache-2.0, score 0.181. Remove visible and invisible AI watermarks from images and video, clean supported audio w…
- `thebigmunch/audio-metadata`: ★ 61, MIT, score 0.144, `below-floor`, `dead`. A library for reading and, in the future, writing audio metadata. https://audio-metadata.…
- `supermihi/pytaglib`: ★ 205, GPL-3.0, score 0.130, `gpl`, `below-floor`. Python audio tagging library
- `NeptuneHub/AudioMuse-AI`: ★ 3.1k, AGPL-3.0, score 0.064, `gpl`, `agpl`. AudioMuse-AI uses sonic analysis to rediscover forgotten songs, uncover hidden connection…
- `zanllp/infinite-image-browsing`: ★ 1.4k, MIT, score 0.045. A full-featured image/video management app with AI-powered organization and semantic sear…
- `macr0dev/Audiobooks.bundle`: ★ 612, no license, score 0.031, `no-license`, `dead`. Plex metadata scraper for Audiobooks

### `2c` · Detect a song's tempo (BPM) from audio

_big, standard · python_

Why it matters: Tags often lack BPM; the "same tempo" edges need it.

**Decision: DEPEND** · `librosa/librosa` (★ 10k, ISC) · confidence 0.90 · decided by rules+llm:claude-cli

librosa has beat_track and related tempo functions that estimate BPM straight from audio, so it covers the whole piece. It is healthy: pushed today, a release 2 days ago, 155 contributors, 427 dependents and 10k stars. Its ISC license is permissive and fits the MIT project, with no flags and no known vulnerabilities. The BPM-detector repo fits well but has no license (reference only), has been dead for about 1,400 days, and only reads WAV files. beets is a library manager, so it does not fit.

Install: `uv add librosa`

**License consequence:** ISC (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we depend: Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Obligations:** Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Risks:**
- librosa pulls in heavy dependencies (numpy, scipy, numba, soundfile, audioread) that make installs large
- beat_track tempo can be off by half or double on some songs, which could create wrong 'same tempo' edges
- Audio decoding of compressed formats such as MP3 depends on system backends like ffmpeg
- OpenSSF scorecard is low (3.9/10)

**Why the pick scored 0.461:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.68 | 0.35 | lexical 0.58 (matched music, analysis, audio); search rank #2 -&gt; 0.90; LLM 2/3: Strong base: its beat and tempo analysis functions estimate BPM from audio. |
| health | 0.89 | 0.2 | last push 0d ago; 155 contributors; issues closed in ~148d (median of 5); latest release 2d ago |
| popularity | 0.65 | 0.15 | 10,127 stars, above the 5,000 floor for this size |
| adoption | 0.76 | 0.1 | 427 dependents of pypi:librosa@0.11.0; OpenSSF scorecard 3.9/10; published as pypi:librosa |
| license | 1.00 | 0.1 | ISC (permissive): Permissive: depend, copy or adapt, keeping the copyright and license notice. |
| authenticity | 0.80 | 0.1 | stargazer dates unavailable; 0.129 forks per star looks normal (weak check) |

**Runner-up:** `scaperot/the-BPM-detector-python` (★ 257, no license), score 0.262; no license: reference only; 257 stars vs 5,000 floor for big_standard; under 0.25x the floor, so not as a dependency

**Also considered:**
- `beetbox/beets`: ★ 16k, MIT, score 0.192. music library manager and MusicBrainz tagger
- `ultralytics/ultralytics`: ★ 64k, AGPL-3.0, score 0.065, `gpl`, `agpl`. Ultralytics YOLO27, YOLO26, YOLO11, YOLOv8 — object detection, instance segmentation, sem…
- `KrzyHonk/bpmn-python`: ★ 80, GPL-3.0, score 0.060, `gpl`, `below-floor`, `stale`. Project for creating a Python library that allows to import/export BPMN diagram (as an XM…
- `Gervasiolab/OpenBPMD`: ★ 91, MIT, score 0.055, `below-floor`, `dead`
- `google-deepmind/Temporal-3D-Pose-Kinetics`: ★ 223, Apache-2.0, score 0.037, `below-floor`, `stale`. Exploiting temporal context for 3D human pose estimation in the wild: 3D poses for the Ki…
- `olivesgatech/Estimation-of-acoustic-impedance-from-seismic-data-using-temporal-convolutional-network`: ★ 52, MIT, score 0.032, `below-floor`, `dead`. The repository has the PyTorch codes to reproduce the results for our recently accepted p…
- `jtlicardo/bpmn-assistant`: ★ 183, MIT, score 0.024, `below-floor`. LLM-powered assistant for creating, editing, and interpreting business process diagrams
- `pyNLSE/bpm`: ★ 44, no license, score 0.020, `no-license`, `below-floor`, `dead`. A simple Python-based open source software library for the numerical simulation of the li…

### `2d` · Fingerprint audio to find where one song samples another

_big, unusual · python · needs `2b` · central piece_

Why it matters: The novel core of Music Mapper; most sample relations are not in MusicBrainz.

**Decision: REFERENCE** · `worldveil/dejavu` (★ 6.8k, MIT) · confidence 0.78 · decided by rules+llm:claude-cli

This is the central, novel piece, and the size class is big_unusual. Dejavu (MIT, 6.8k stars, 67 KB of Python) shows the spectrogram-peak and hash-pair approach with offset matching. It is built for whole-track recognition against exact signals, though, and it has been stale for 967 days. Detecting samples needs matching of short, altered excerpts inside tracks. audfprint (MIT, fit 0.78) does landmark matching of excerpts within longer tracks, but it is dead (2640 days since the last push) and has only 627 stars. Chromaprint's license is unclear and it targets whole-file identification. So we should study dejavu and audfprint and write our own core.

**License consequence:** MIT (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we reference: Write our own code; do not paste or closely paraphrase the source.

**Obligations:** Clean-room: study worldveil/dejavu for the approach only; write our own code and do not paste or closely paraphrase it.

**Risks:**
- No recent pushes: may be unmaintained; check open issues before relying on it.
- Both reference repos are stale or dead, so their dependencies and algorithms may be outdated.
- Sample detection with pitch, tempo and layering changes is harder than the exact-match recognition these repos target, so the approach may need real research.
- Writing our own fingerprinting core costs more than reuse, and recall and precision are uncertain.
- Chromaprint's license is unclear (NOASSERTION, guessed as LGPL), so avoid copying from it.

**Why the pick scored 0.338:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.67 | 0.35 | lexical 0.48 (matched audio, fingerprint, recognit); search rank #1 -&gt; 1.00; LLM 2/3: Python fingerprinting with offset matching, but built for whole-track recognition. |
| health | 0.52 | 0.2 | last push 967d ago; 23 contributors; issues closed in ~26d (median of 22); no GitHub releases; n/a (neutral): release |
| popularity | 0.57 | 0.15 | 6,795 stars, above the 5,000 floor for this size |
| adoption | 0.29 | 0.1 | OpenSSF scorecard 2.9/10; packages naming this repo as source do not match its name (likely republished copies) |
| license | 1.00 | 0.1 | MIT (permissive): Permissive: depend, copy or adapt, keeping the copyright and license notice. |
| authenticity | 0.80 | 0.1 | stargazer dates unavailable; 0.215 forks per star looks normal (weak check) |

Caveats on the pick: flag `stale`.

**Runner-up:** `dpwe/audfprint` (★ 627, MIT), score 0.295; 627 stars vs 5,000 floor for big_unusual; under 0.25x the floor, so not as a dependency

**Also considered:**
- `acoustid/chromaprint`: ★ 1.5k, LGPL-2.1, score 0.243, `license-unclear`, `below-floor`. C library for generating audio fingerprints used by AcoustID
- `AddictedCS/soundfingerprinting`: ★ 1.0k, MIT, score 0.158, `below-floor`. Open source audio fingerprinting in .NET. An efficient algorithm for acoustic fingerprint…
- `huggingface/diffusers`: ★ 35k, Apache-2.0, score 0.110. 🤗 Diffusers: State-of-the-art diffusion models for image, video, and audio generation in…
- `JiahuiYu/audio_recognition`: ★ 167, no license, score 0.072, `no-license`, `below-floor`, `dead`. Audio fingerprinting and recognition in C++
- `modelscope/FunASR`: ★ 21k, MIT, score 0.052. Open-source speech recognition toolkit for training, inference, streaming ASR, VAD, punct…
- `AhmadHassan-BTed/NaSuno-SongHumanizer`: ★ 5.9k, MIT, score 0.042. AI audio watermark removal & forensic anti-attribution toolkit. Neutralizes Suno, Udio, a…
- `huggingface/transformers`: ★ 170k, Apache-2.0, score 0.040. 🤗 Transformers: the model-definition framework for state-of-the-art machine learning mode…
- `adblockradio/stream-audio-fingerprint`: ★ 780, MPL-2.0, score 0.095, ineligible, `below-floor`, `dead`. Audio landmark fingerprinting as a Node Stream module

### `2e` · Fuzzy-match artist and track names across sources

_small, focused · python_

Why it matters: Lines up local tags with MusicBrainz names before trusting a match.

**Decision: DEPEND** · `rapidfuzz/RapidFuzz` (★ 4.2k, MIT) · confidence 0.92 · decided by rules+llm:claude-cli

RapidFuzz is the best fit for fuzzy-matching artist and track names. It offers token_sort_ratio, token_set_ratio and Jaro-Winkler scorers, plus batch extraction against candidate lists. It is actively maintained (pushed today, release 14 days ago, 58 contributors), has 5,374 dependents, and is MIT-licensed, so it is compatible with the MIT public project and has no flags. thefuzz is stale (last push 652 days ago) and itself depends on rapidfuzz. Copying or adapting a 1 MB C++-backed codebase would add no value over a pip install. The piece needs a thin normalization layer of our own (case, punctuation, "feat." handling) on top of the library.

Install: `uv add RapidFuzz`

**License consequence:** MIT (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we depend: Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Obligations:** Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Risks:**
- No music-specific normalization (feat., punctuation, diacritics); we must write that layer ourselves.
- Fuzzy scores need a tuned threshold to avoid false matches against MusicBrainz.
- Native extension requires prebuilt wheels or a C++17 compiler; Python 3.11+ required.
- OpenSSF scorecard is moderate (5.6/10).

**Why the pick scored 0.539:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.71 | 0.35 | lexical 0.67 (matched fuzzy, match, string); search rank #1 -&gt; 1.00; LLM 2/3: Fast, mature fuzzy string metrics; strong base, but no artist or track logic. |
| health | 0.84 | 0.2 | last push 0d ago; 58 contributors; issues closed in ~1201d (median of 14); latest release 14d ago |
| popularity | 0.96 | 0.15 | 4,246 stars, above the 500 floor for this size |
| adoption | 0.87 | 0.1 | 5,374 dependents of pypi:rapidfuzz@3.14.7; OpenSSF scorecard 5.6/10; published as pypi:rapidfuzz |
| license | 1.00 | 0.1 | MIT (permissive): Permissive: depend, copy or adapt, keeping the copyright and license notice. |
| authenticity | 0.80 | 0.1 | stargazer dates unavailable; 0.050 forks per star looks normal (weak check) |

**Runner-up:** `seatgeek/thefuzz` (★ 3.7k, MIT), score 0.439

**Also considered:**
- `MaartenGr/PolyFuzz`: ★ 805, MIT, score 0.395. Fuzzy string matching, grouping, and evaluation.
- `Christopher-Thornton/hmni`: ★ 270, MIT, score 0.273, `below-floor`, `stale`. 📛 Fuzzy Name Matching with Machine Learning
- `axiak/fuzzyset`: ★ 233, no license, score 0.206, `no-license`, `below-floor`, `stale`. A simple fuzzy matching set for python strings
- `dedupeio/dedupe`: ★ 4.5k, MIT, score 0.185. :id: A python library for accurate and scalable fuzzy matching, record deduplication and…
- `gandersen101/spaczz`: ★ 259, MIT, score 0.126, `below-floor`, `stale`. Fuzzy matching and more functionality for spaCy.
- `databricks-industry-solutions/fuzzy-item-matching`: ★ 12, NOASSERTION, score 0.087, `license-unclear`, `below-floor`, `dead`. Use machine learning and the Databricks Lakehouse Platform for product matching that can…
- `seatgeek/fuzzywuzzy`: ★ 9.2k, GPL-2.0, score 0.350, ineligible, `gpl`, `dead`. Fuzzy String Matching in Python
- `google/unisim`: ★ 149, MIT, score 0.133, ineligible, `below-floor`, `stale`. UniSim is a package for efficient similarity computation, fuzzy matching, and clustering…

### `2f` · Reference design: a music library manager that tags from MusicBrainz

_big, standard · python_

Why it matters: Learn import, matching-confidence and plugin design before building ours.

**Decision: REFERENCE** · `beetbox/beets` (★ 16k, MIT) · confidence 0.72 · decided by rules+llm:claude-cli

This piece is a reference design. Its stated purpose is to learn import, matching-confidence and plugin design before building our own, so we don't need the package as a dependency. beets fits best (fit 0.96, MIT, last push 2d ago, 821 contributors, 16k stars). Its code shows the exact subjects we want to study: the import flow with similarity scoring, beetsplug/musicbrainz.py, and the plugin architecture. Picard and Quod Libet are GPL-2.0 and reference-only, so they are only secondary reading. The rules chose depend, but that mode doesn't match the piece's intent.

**License consequence:** MIT (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we reference: Write our own code; do not paste or closely paraphrase the source.

**Obligations:** Clean-room: study beetbox/beets for the approach only; write our own code and do not paste or closely paraphrase it.

**Risks:**
- Known vulnerabilities (OSV): pypi:beets PYSEC-2026-2397 / CVE-2026-42052: beets has a Cross-site Scripting vulnerabilit, pypi:beets GHSA-3gxm-wfjx-m847 / CVE-2026-42052: beets has a Cross-site Scripting vulnerab
- The rules engine chose depend. If the team later wants beets as a runtime component, the mode should change.
- beets has open XSS advisories (CVE-2026-42052). This matters only if we later depend on it, not for reading it.
- Reading GPL code (Picard, Quod Libet) for ideas is fine, but we must not copy it into an MIT project.

**Why the pick scored 0.774:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.96 | 0.35 | lexical 0.79 (matched music, tag, manag, musicbrainz, brainz); search rank #1 -&gt; 1.00; LLM 3/3: Python music library manager with built-in MusicBrainz tagging; exactly this job. |
| health | 0.88 | 0.2 | last push 2d ago; 821 contributors; issues closed in ~177d (median of 11); latest release 9d ago |
| popularity | 0.75 | 0.15 | 16,087 stars, above the 5,000 floor for this size |
| adoption | 0.69 | 0.1 | 83 dependents of pypi:beets@2.15.0; OpenSSF scorecard 5.8/10; published as pypi:beets |
| license | 1.00 | 0.1 | MIT (permissive): Permissive: depend, copy or adapt, keeping the copyright and license notice. |
| authenticity | 0.80 | 0.1 | stargazer dates unavailable; 0.139 forks per star looks normal (weak check) |

**Runner-up:** `metabrainz/picard` (★ 5.4k, GPL-2.0-or-later), score 0.327

**Also considered:**
- `quodlibet/quodlibet`: ★ 1.8k, GPL-2.0-or-later, score 0.226, `gpl`, `below-floor`. Music player and music library manager for Linux, Windows, and macOS
- `Marekkon5/onetagger`: ★ 1.1k, GPL-3.0, score 0.102, `gpl`, `below-floor`. Music tagger for Windows, MacOS and Linux with Beatport, Discogs, Musicbrainz, Spotify, T…
- `NickvisionApps/Tagger`: ★ 320, MIT, score 0.100, `below-floor`, `stale`. Tag your music
- `chrisle/rbxport`: ★ 470, NOASSERTION, score 0.096, `license-unclear`, `below-floor`. A focused music library manager inspired by rekordbox, with USB export and PRO DJ LINK. B…
- `keunwoochoi/music-auto_tagging-keras`: ★ 609, MIT, score 0.025, `below-floor`, `dead`. Music auto-tagging models and trained weights in keras/theano
- `librosa/librosa`: ★ 10k, ISC, score 0.024. Python library for audio and music analysis
- `kitao/pyxel`: ★ 19k, NOASSERTION, score 0.011, `license-unclear`. A retro game engine for Python
- `Bilalh/Tagger`: ★ 183, no license, score 0.066, ineligible, `no-license`, `below-floor`, `dead`. Tagger music metadata editor which supports batch tag editing and getting tags from VGMdb

### `3a` · Pull accent colors from album artwork

_small, focused · swift_

Why it matters: Gives nodes and panels colors from their artwork.

**Decision: COPY** · `2dubu/PaletteKit` (★ 32, MIT) · confidence 0.80 · decided by rules+llm:claude-cli

2dubu/PaletteKit fits best (fit 0.87). It's a Swift library that extracts palettes and dominant colors from images, with no dependencies. It's MIT licensed, was pushed to 9 days ago, and has a release from the same week. Depending on it isn't allowed because it has only 32 stars and carries the below-floor flag, so I agree with the rules and copy the extraction code, keeping the MIT notice. pixelogik/ColorCube is Objective-C and has been dead for about 6 years. Achno/gowall is Go, so neither is a better choice.

**License consequence:** MIT (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we copy: Keep the original copyright line and license text with the copied files.

**Obligations:** Keep the original copyright line and license text with the copied files.

**Risks:**
- Below the star floor for its size class: niche, verify quality by reading it.
- Low popularity (32 stars) and only 2 contributors, so long-term maintenance is uncertain
- The whole repo is 188 KB across 52 files, so copy only the extraction and color-space files, not the placeholder or graphic views
- Requires iOS 17+/macOS 14+ and Xcode 16+; this may not match the project's deployment target
- The copied code must keep the MIT copyright and license notice

**Why the pick scored 0.477:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.87 | 0.35 | lexical 0.67 (matched color, detect, imag); search rank #3 -&gt; 0.55; LLM 3/3: Swift library that extracts color palettes from images directly. |
| health | 0.75 | 0.2 | last push 9d ago; 2 contributors; latest release 9d ago; n/a (neutral): issues |
| popularity | 0.02 | 0.15 | 32 stars, below the 500 floor for this size |
| adoption | 0.50 | 0.1 | no deps.dev record for this repo (neutral, not a penalty) |
| license | 1.00 | 0.1 | MIT (permissive): Permissive: depend, copy or adapt, keeping the copyright and license notice. |
| authenticity | 0.80 | 0.1 | stargazers not checked (under 300 stars); presumed fine |

Caveats on the pick: gate `star_floor` failed (32 stars vs 500 floor for small_focused; under 0.25x the floor, so not as a dependency); flag `below-floor`.

**Runner-up:** `pixelogik/ColorCube` (★ 613, MIT), score 0.340

**Also considered:**
- `Achno/gowall`: ★ 2.3k, MIT, score 0.247. A tool to convert a Wallpaper's color scheme / palette, OCR with VLM's Traditional & Hybr…
- `zygisS22/color-palette-extraction`: ★ 121, MIT, score 0.125, `below-floor`, `dead`. Create a color palette using median cut with Javascript
- `morawi/FashionColor-0`: ★ 43, MIT, score 0.116, `below-floor`, `dead`. Color extraction from clothing items
- `tj/palette`: ★ 292, no license, score 0.107, `no-license`, `below-floor`, `dead`. Node.js image color palette extraction with node-canvas
- `codrops/ColorExtraction`: ★ 153, no license, score 0.106, `no-license`, `below-floor`, `dead`. Creating a color palette from images in a fun way using CSS Filters and Vibrant.js
- `dqhieu/UIGradient`: ★ 271, MIT, score 0.038, `below-floor`, `dead`. A simple and powerful library for using gradient layer, image, color
- `KeplSiv/FolderForge`: ★ 121, MIT, score 0.029, `below-floor`. Open-source macOS folder customization with presets, rules, and recursive workspace styli…
- `jathu/UIImageColors`: ★ 3.3k, MIT, score 0.229, ineligible, `dead`. Fetches the most dominant and prominent colors from an image.

### `3b` · Interactive graph view of artist and sample relationships

_big, standard · swift · needs `3a`_

Why it matters: The main screen of the app; can run in a web view.

**Decision: DEPEND** · `antvis/G6` (★ 12k, MIT) · confidence 0.85 · decided by rules+llm:claude-cli

antvis/G6 is the strongest fit: a mature interactive node-link graph framework (fit 0.66, search rank #2) with layouts, interaction behaviors and events that cover an artist/sample relationship graph. It is actively maintained (pushed 2d ago, 231 contributors, 12,430 stars, 151 npm dependents) and MIT-licensed, so it can be used in a public MIT project with no flags or vulnerabilities. It is JavaScript/TypeScript rather than Swift, but the piece can run in a web view, so depending on the published npm package @antv/g6 inside that web view is cheaper than adapting its 1.1 MB source. The runner-up neo4jd3 is flagged dead (last push 2061d ago) and below the popularity floor.

Install: `.package(url: "https://github.com/antvis/G6", from: "<latest release tag>")`

**License consequence:** MIT (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we depend: Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Obligations:** Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Risks:**
- G6 is JavaScript, so the Swift app needs a WKWebView bridge to pass data and handle events.
- OpenSSF scorecard is only 4.5/10 and the latest release is 243 days old.
- G6 is a large library, so the bundle added to the web view may be heavy.
- Median issue close time is about 72 days, so bug fixes may be slow.

**Why the pick scored 0.440:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.66 | 0.35 | lexical 0.45 (matched graph, visualizat); search rank #2 -&gt; 0.92; LLM 2/3: Mature interactive node-link graph framework; strong reference, but JavaScript, not Swift. |
| health | 0.91 | 0.2 | last push 2d ago; 231 contributors; issues closed in ~72d (median of 8); latest release 243d ago |
| popularity | 0.70 | 0.15 | 12,430 stars, above the 5,000 floor for this size |
| adoption | 0.70 | 0.1 | 151 dependents of npm:@antv/g6@5.1.1; OpenSSF scorecard 4.5/10; published as npm:@antv/g6 |
| license | 1.00 | 0.1 | MIT (permissive): Permissive: depend, copy or adapt, keeping the copyright and license notice. |
| authenticity | 0.80 | 0.1 | stargazer dates unavailable; 0.133 forks per star looks normal (weak check) |

**Runner-up:** `eisman/neo4jd3` (★ 1.5k, MIT), score 0.224; 1,488 stars vs 5,000 floor for big_standard

**Also considered:**
- `AykutSarac/jsoncrack.com`: ★ 45k, Apache-2.0, score 0.205. ✨ Innovative and open-source visualization application that transforms various data forma…
- `vasturiano/3d-force-graph`: ★ 6.7k, MIT, score 0.183. 3D force-directed graph component using ThreeJS/WebGL
- `plotly/plotly.py`: ★ 19k, MIT, score 0.181. The interactive graphing library for Python :sparkles:
- `dominikbraun/graph`: ★ 2.2k, Apache-2.0, score 0.155, `below-floor`, `stale`. A library for creating generic graph data structures and modifying, analyzing, and visual…
- `swimlane/ngx-graph`: ★ 996, MIT, score 0.148, `below-floor`. Graph visualization library for angular
- `yangcc-lab/histcite-mac`: ★ 2, MIT, score 0.134, `below-floor`. HistCite Mac: free, native macOS bibliometric analysis for Web of Science. LCS/GCS and ci…
- `ShiinaLabs/wifi-lens`: ★ 137, Apache-2.0, score 0.116, `below-floor`. Native macOS Wi-Fi analyzer and network diagnostics app.
- `brendangregg/FlameGraph`: ★ 20k, no license, score 0.059, `no-license`, `stale`. Stack trace visualizer

### `3c` · Auto-update a Mac app shipped outside the App Store

_big, standard · swift_

Why it matters: Signed downloads outside the App Store need a standard update path.

**Decision: DEPEND** · `sparkle-project/Sparkle` (★ 10k, BSD-2-Clause) · confidence 0.93 · decided by rules+llm:claude-cli

Sparkle is the standard macOS update framework for apps shipped outside the App Store. Fit is 0.93, and the LLM check gave 3/3. It is very active: last push 0d ago, a release 2d ago, 236 contributors, and 10,065 stars. It ships a SwiftPM package, so adding it as a dependency is cheap. At about 1.5 MB of mixed ObjC, C and Swift, with separate installer and downloader helpers, it is too large and too tightly coupled to copy parts out. WinSparkle is Windows-only and doesn't fit.

Install: `.package(url: "https://github.com/sparkle-project/Sparkle", from: "<latest release tag>")`

**License consequence:** BSD-2-Clause (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we depend: Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Obligations:** Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Risks:**
- License findings disagree (BSD-2-Clause, NOASSERTION, Zlib): check per-file headers.
- License is flagged unclear (NOASSERTION from the GitHub API); the license file matched BSD-2-Clause at only 0.6 confidence, and Sparkle bundles vendored third-party code, so verify the license by hand before shipping.
- OpenSSF scorecard is only 3.8/10.
- Sparkle 2 needs correct code signing, EdDSA key setup, and sandbox/XPC configuration, so integration takes some work.

**Why the pick scored 0.635:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.93 | 0.35 | lexical 0.65 (matched maco, updat, softwar); search rank #1 -&gt; 1.00; LLM 3/3: Standard macOS framework for self-updating apps distributed outside the App Store. |
| health | 1.00 | 0.2 | last push 0d ago; 236 contributors; issues closed in ~0d (median of 5); latest release 2d ago |
| popularity | 0.65 | 0.15 | 10,065 stars, above the 5,000 floor for this size |
| adoption | 0.35 | 0.1 | OpenSSF scorecard 3.8/10; no registry package built from this repo |
| license | 0.50 | 0.1 | NOASSERTION (unknown): License not identified by tools (NOASSERTION): check by hand before copying; depend or reference meanwhile. |
| authenticity | 0.80 | 0.1 | stargazer dates unavailable; 0.116 forks per star looks normal (weak check) |

Caveats on the pick: flag `license-unclear`.

**Runner-up:** `vslavik/winsparkle` (★ 1.5k, MIT), score 0.169; 1,485 stars vs 5,000 floor for big_standard

**Also considered:**
- `MonitorControl/MonitorControl`: ★ 35k, MIT, score 0.150. 🖥 Control your display's brightness & volume on your Mac as if it was a native Apple Disp…
- `mangerlahn/Latest`: ★ 4.9k, GPL-3.0, score 0.122, `gpl`, `below-floor`. A small utility app for macOS that makes sure you know about all the latest updates to th…
- `chengffei/uptick`: ★ 6, GPL-3.0, score 0.118, `gpl`, `below-floor`. Free, open-source Mac app updater and MacUpdater alternative. Finds updates from the App…
- `electron-userland/electron-builder`: ★ 15k, MIT, score 0.060. A complete solution to package and build a ready for distribution Electron app with “auto…
- `kizitonwose/PodsUpdater`: ★ 523, MIT, score 0.035, `below-floor`, `dead`. A macOS app that helps you manage dependency releases in your Podfile.
- `fwupd/fwupd`: ★ 4.3k, LGPL-2.1, score 0.030, `below-floor`. A system daemon to allow session software to update firmware
- `sbabic/swupdate`: ★ 1.9k, GPL-2.0, score 0.028, `gpl`, `below-floor`. Software Update for Embedded Systems
- `iffy/electron-updater-example`: ★ 630, Unlicense, score 0.132, ineligible, `below-floor`, `dead`. A complete example showing how to use `electron-updater`

### `3d` · User-set global keyboard shortcuts in a Mac app

_small, focused · swift_

Why it matters: Bring up the app and search from anywhere.

**Decision: DEPEND** · `sindresorhus/KeyboardShortcuts` (★ 2.7k, MIT) · confidence 0.93 · decided by rules+llm:claude-cli

sindresorhus/KeyboardShortcuts is purpose-built for user-customizable global shortcuts on macOS. It has a SwiftUI/Cocoa recorder, persistence and conflict handling, so it covers the whole piece. Its fit is 0.95 and it is MIT licensed, so depend is allowed under the MIT/public policy. Health is good: 2,749 stars, 36 contributors, a release 95 days ago, and no vulnerabilities or flags. soffes/HotKey only registers hotkeys, with no user recording UI or persistence, and it is flagged stale (last push 717 days ago).

Install: `.package(url: "https://github.com/sindresorhus/KeyboardShortcuts", from: "<latest release tag>")`

**License consequence:** MIT (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we depend: Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Obligations:** Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Risks:**
- OpenSSF scorecard is only 3.5/10
- Issues take a long time to close (median ~494 days)
- Requires macOS 10.15+ and is maintained mainly by one author
- Swift Package Manager only, no registry package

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
- `MonitorControl/MonitorControl`: ★ 35k, MIT, score 0.217. 🖥 Control your display's brightness & volume on your Mac as if it was a native Apple Disp…
- `zenangst/KeyboardCowboy`: ★ 2.3k, NOASSERTION, score 0.178, `license-unclear`. :keyboard: The missing keyboard shortcut utility for macOS
- `rxhanson/Rectangle`: ★ 31k, NOASSERTION, score 0.177, `license-unclear`. Move and resize windows on macOS with keyboard shortcuts and snap areas
- `mikusnuz/nudge`: ★ 28, MIT, score 0.122, `below-floor`. A free, open-source macOS window manager. Magnet-compatible keyboard shortcuts + drag-sna…
- `fnesveda/ExternalDisplayBrightness`: ★ 377, MIT, score 0.121, `below-floor`, `dead`. A Mac app to control the brightness of external displays using keyboard shortcuts
- `Wunderlandmedia/HotkeyClash`: ★ 265, GPL-2.0, score 0.112, `gpl`, `below-floor`. Find where your keyboard shortcuts clash. A free, open-source macOS menu bar app that det…
- `keytyapp/Keyty`: ★ 284, BSD-3-Clause, score 0.032, `below-floor`. Keyty - modern open-source keyboard and mouse visualizer for macOS
- `rahatsagor/CmdPalm`: ★ 246, AGPL-3.0, score 0.021, `gpl`, `agpl`, `below-floor`. See and control your Mac from iPhone, iPad or Android: screen mirroring, trackpad, keyboa…

### `3e` · Read what's playing in Apple Music on macOS

_small, focused · swift_

Why it matters: Highlights the current song in the graph.

**Decision: REFERENCE** · `kirtan-shah/nowplaying-cli` (★ 307, GPL-3.0) · confidence 0.72 · decided by rules+llm:claude-cli

nowplaying-cli (fit 0.68, health 0.87, 254d since last push) shows how to read now-playing info through the private MediaRemote framework. It is GPL-3.0 and our project is MIT and public, so the only allowed mode is reference. Needle is MIT and could be copied or adapted, but it is a 194 KB widget app with 5 stars and needs macOS 26. That is too large and too unproven to lift a small piece from. Writing our own small Swift reader, or using Apple Music scripting, after studying the approach is the cheapest safe route.

**License consequence:** GPL-3.0 (strong_copyleft; project license MIT, public). GPL and the project will be published: copying or adapting makes it GPL, and even linking is risky. Reference only unless the project can be GPL. If we reference: Write our own code; do not paste or closely paraphrase the source.

**Obligations:** Clean-room: study kirtan-shah/nowplaying-cli for the approach only; write our own code and do not paste or closely paraphrase it.

**Risks:**
- Below the star floor for its size class: niche, verify quality by reading it.
- Copyleft license (strong copyleft): copying or adapting would make a published project carry the same license.
- License findings disagree (BSD-3-Clause, GPL-3.0): check per-file headers.
- MediaRemote is a private framework and may break on macOS updates
- Do not copy GPL code into the MIT project
- Needle is a young, low-star project that requires macOS 26
- The piece only needs Apple Music, so ScriptingBridge or AppleScript may be simpler than MediaRemote

**Why the pick scored 0.335:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.68 | 0.35 | lexical 0.51 (matched play, maco, media, os); search rank #1 -&gt; 1.00; LLM 2/3: macOS CLI retrieving currently playing media; strong base, but Objective-C and not Apple Music-specific. |
| health | 0.87 | 0.2 | last push 254d ago; 6 contributors; issues closed in ~6d (median of 19); latest release 254d ago |
| popularity | 0.39 | 0.15 | 307 stars, below the 500 floor for this size |
| adoption | 0.50 | 0.1 | no deps.dev record for this repo (neutral, not a penalty) |
| license | 0.25 | 0.1 | GPL-3.0 (strong_copyleft): GPL and the project will be published: copying or adapting makes it GPL, and even linking is risky. Reference only unless the project can be GPL. |
| authenticity | 0.80 | 0.1 | stargazer dates unavailable; 0.068 forks per star looks normal (weak check) |

Caveats on the pick: gate `star_floor` failed (307 stars vs 500 floor for small_focused); flag `gpl`; flag `below-floor`.

**Runner-up:** `Yvsleyen00941/Needle` (★ 5, MIT), score 0.333; 5 stars vs 500 floor for small_focused; under 0.25x the floor, so not as a dependency

**Also considered:**
- `bvrtu/bartu`: ★ 2, MIT, score 0.179, `below-floor`. A free, open-source Dynamic Island for the Mac notch: notifications, music, live activiti…
- `davicorreiajr/spotify-now-playing`: ★ 214, MIT, score 0.177, `below-floor`, `dead`. Spotify now playing information and control popup for macOS menu bar
- `wsmd/github-now-playing`: ★ 76, MIT, score 0.157, `below-floor`, `dead`. 🎵 Display what you're listening to right on your Github profile
- `elysia395/dsh-wallpaper-engine`: ★ 9.9k, MIT, score 0.098. 把本机 Wallpaper Engine 的壁纸搬进 DSH 网页界面：场景壁纸由内置 MIT 开源引擎 WebWallGL 实时 WebGL 渲染（粒子 / puppet 骨骼…
- `HarshilShah/DeckTransition`: ★ 2.2k, MIT, score 0.089, `dead`. A library to recreate the iOS Apple Music now playing transition
- `nickustinov/itsytv-macos`: ★ 677, MIT, score 0.083. The missing Apple TV remote app for macOS
- `ivanvorobei/SPStorkController`: ★ 2.7k, MIT, score 0.081, `dead`. Now playing controller from Apple Music, Mail & Podcasts Apple's apps.
- `paced/now-playing`: ★ 84, MIT, score 0.259, ineligible, `below-floor`, `dead`. A macOS application for Spotify notifications and a now playing visual widget!

## Build ourselves

- **`1a` Turn a codebase into a captioned diagram walkthrough video**: write our own, after studying `tt-a1i/archify` (reference only, clean-room).
- **`2b` Read and write audio file tags (ID3, MP4, FLAC)**: write our own, after studying `quodlibet/mutagen` (reference only, clean-room).
- **`2d` Fingerprint audio to find where one song samples another**: write our own, after studying `worldveil/dejavu` (reference only, clean-room).
- **`2f` Reference design: a music library manager that tags from MusicBrainz**: write our own, after studying `beetbox/beets` (reference only, clean-room).
- **`3e` Read what's playing in Apple Music on macOS**: write our own, after studying `kirtan-shah/nowplaying-cli` (reference only, clean-room).

## Risks

- **`1a`** (reference)
  - License findings disagree (Apache-2.0, Apache-2.0 OR MIT, MIT): check per-file headers
  - Reading the repo was incomplete (1 error(s)); evidence is partial
  - archify's README gives Apache-2.0 OR MIT while the license detail says Apache-2.0, so the notice terms should be checked before any code is copied
  - Both repos are large, so learning the approach may take real time
  - gitdiagram's video feature appears tied to its hosted service, so the rendering pipeline may not be easy to reuse
  - Fit scores rest on README excerpts and LLM ratings of 2/3, not on tests of the video output
- **`1b`** (depend)
  - Reading the repo was incomplete (1 error(s)); evidence is partial
  - The repo is a large monorepo (about 85 MB, mixed Rust, TypeScript, Python and Swift). Only the driver or SDK part is needed, so pulling in the whole thing could add weight
  - The README is focused on Cua Spaces, so the API surface may change quickly
  - Authenticity is a weak check, since stargazer dates are unavailable
  - Repeatable recordings may need extra scaffolding on top of the driver
- **`1c`** (depend)
  - runner-up `alyssaxuu/screenity` is GPL-3.0: reference only, do not copy
  - ScreenToGif has no auto-zoom, so zoom into the action must be built separately
  - It is a Windows-only WPF desktop app requiring the .NET 9 runtime, not a library, so depending on it means driving the app
  - OpenSSF scorecard is low (3.3/10) and no registry package is built from the repo
  - Latest release is 140 days old
- **`1d`** (depend)
  - MoviePy's last release was 573 days ago and issues take about 641 days to close, so maintenance is slow
  - MoviePy needs ffmpeg installed, and rendering title text needs a font file
  - I could not confirm Remotion's real license from the evidence. It may carry a custom company-license clause, so check it by hand if you switch to Remotion
  - The project's language is unspecified. If it is a JS/TS project, adding a Python dependency may be awkward, and Remotion would then be the better choice
- **`2a`** (depend)
  - pick `alastair/python-musicbrainzngs` flagged `stale`
  - Below the star floor for its size class: niche, verify quality by reading it
  - No recent pushes: may be unmaintained; check open issues before relying on it
  - License findings disagree (BSD-2-Clause, NOASSERTION): check per-file headers
  - Last push was 927 days ago and the repo is flagged stale, so new MusicBrainz API changes may not be covered
  - The repo-level license reads NOASSERTION, though the license file matches BSD-2-Clause. Confirm before shipping
  - Only 296 stars, which is below the popularity floor
  - The library parses the XML webservice. If the project later needs JSON-only features, a thin custom client may be required
- **`2b`** (reference)
  - pick `quodlibet/mutagen` is GPL-2.0-or-later: reference only, do not copy
  - Copyleft license (strong copyleft): copying or adapting would make a published project carry the same license
  - License findings disagree (GPL-2.0, GPL-2.0-or-later): check per-file headers
  - Writing our own tag writer for ID3, MP4 and FLAC is error-prone: ID3 frame versions, unsynchronisation, padding and MP4 atom resizing can corrupt files
  - Reading mutagen's GPL code closely could lead to derivative code, so write from the format specs and keep a clean-room approach
  - If the project policy changes to allow GPL dependencies, depending on mutagen would be much cheaper
  - tinytag could cover the read side only, but it has recent parser DoS CVEs and would not cover writing
- **`2c`** (depend)
  - runner-up `scaperot/the-BPM-detector-python` has no license: reference only
  - runner-up `scaperot/the-BPM-detector-python` flagged `dead`
  - librosa pulls in heavy dependencies (numpy, scipy, numba, soundfile, audioread) that make installs large
  - beat_track tempo can be off by half or double on some songs, which could create wrong 'same tempo' edges
  - Audio decoding of compressed formats such as MP3 depends on system backends like ffmpeg
  - OpenSSF scorecard is low (3.9/10)
- **`2d`** (reference)
  - pick `worldveil/dejavu` flagged `stale`
  - runner-up `dpwe/audfprint` flagged `dead`
  - No recent pushes: may be unmaintained; check open issues before relying on it
  - Both reference repos are stale or dead, so their dependencies and algorithms may be outdated
  - Sample detection with pitch, tempo and layering changes is harder than the exact-match recognition these repos target, so the approach may need real research
  - Writing our own fingerprinting core costs more than reuse, and recall and precision are uncertain
  - Chromaprint's license is unclear (NOASSERTION, guessed as LGPL), so avoid copying from it
- **`2e`** (depend)
  - runner-up `seatgeek/thefuzz` flagged `stale`
  - No music-specific normalization (feat., punctuation, diacritics); we must write that layer ourselves
  - Fuzzy scores need a tuned threshold to avoid false matches against MusicBrainz
  - Native extension requires prebuilt wheels or a C++17 compiler; Python 3.11+ required
  - OpenSSF scorecard is moderate (5.6/10)
- **`2f`** (reference)
  - runner-up `metabrainz/picard` is GPL-2.0-or-later: reference only, do not copy
  - Known vulnerabilities (OSV): pypi:beets PYSEC-2026-2397 / CVE-2026-42052: beets has a Cross-site Scripting vulnerabilit, pypi:beets GHSA-3gxm-wfjx-m847 / CVE-2026-42052: beets has a Cross-site Scripting vulnerab
  - The rules engine chose depend. If the team later wants beets as a runtime component, the mode should change
  - beets has open XSS advisories (CVE-2026-42052). This matters only if we later depend on it, not for reading it
  - Reading GPL code (Picard, Quod Libet) for ideas is fine, but we must not copy it into an MIT project
- **`3a`** (copy)
  - runner-up `pixelogik/ColorCube` flagged `dead`
  - Below the star floor for its size class: niche, verify quality by reading it
  - Low popularity (32 stars) and only 2 contributors, so long-term maintenance is uncertain
  - The whole repo is 188 KB across 52 files, so copy only the extraction and color-space files, not the placeholder or graphic views
  - Requires iOS 17+/macOS 14+ and Xcode 16+; this may not match the project's deployment target
  - The copied code must keep the MIT copyright and license notice
- **`3b`** (depend)
  - runner-up `eisman/neo4jd3` flagged `dead`
  - G6 is JavaScript, so the Swift app needs a WKWebView bridge to pass data and handle events
  - OpenSSF scorecard is only 4.5/10 and the latest release is 243 days old
  - G6 is a large library, so the bundle added to the web view may be heavy
  - Median issue close time is about 72 days, so bug fixes may be slow
- **`3c`** (depend)
  - License findings disagree (BSD-2-Clause, NOASSERTION, Zlib): check per-file headers
  - License is flagged unclear (NOASSERTION from the GitHub API); the license file matched BSD-2-Clause at only 0.6 confidence, and Sparkle bundles vendored third-party code, so verify the license by hand before shipping
  - OpenSSF scorecard is only 3.8/10
  - Sparkle 2 needs correct code signing, EdDSA key setup, and sandbox/XPC configuration, so integration takes some work
- **`3d`** (depend)
  - runner-up `soffes/HotKey` flagged `stale`
  - OpenSSF scorecard is only 3.5/10
  - Issues take a long time to close (median ~494 days)
  - Requires macOS 10.15+ and is maintained mainly by one author
  - Swift Package Manager only, no registry package
- **`3e`** (reference)
  - pick `kirtan-shah/nowplaying-cli` is GPL-3.0: reference only, do not copy
  - Below the star floor for its size class: niche, verify quality by reading it
  - Copyleft license (strong copyleft): copying or adapting would make a published project carry the same license
  - License findings disagree (BSD-3-Clause, GPL-3.0): check per-file headers
  - MediaRemote is a private framework and may break on macOS updates
  - Do not copy GPL code into the MIT project
  - Needle is a young, low-star project that requires macOS 26
  - The piece only needs Apple Music, so ScriptingBridge or AppleScript may be simpler than MediaRemote

## Cost

| Stage | Searches | Core calls | Other calls | Cached | LLM calls | LLM tokens (in/out) | Seconds |
|---|---|---|---|---|---|---|---|
| pieces | 0 | 0 | 0 | 0 | 0 | 0 / 0 | 0.0 |
| search | 0 | 0 | 0 | 190 | 0 | 0 / 0 | 1.5 |
| score | 0 | 33 | 19 | 0 | 15 | 54,664 / 17,562 | 47.1 |
| read | 0 | 51 | 5 | 182 | 0 | 0 / 0 | 29.8 |
| decide | 0 | 0 | 0 | 0 | 15 | 133,206 / 9,662 | 32.6 |
| report | 0 | 0 | 0 | 0 | 0 | 0 / 0 | 0.0 |
| **total** | **0** | **84** | **24** | **372** | **30** | **187,870 / 27,224** | **111.1** |

GitHub responses: 5.3 MB raw, trimmed to 146 KB before anything reached a model.

Repo reading pulled about 73,745 tokens of README/LICENSE/manifest/code into context.

## How to read this

- **depend**: install the package; **copy**: vendor the code unchanged and keep its notices; **adapt**: copy then change it, marking the changes; **reference**: study the approach, write our own (clean-room); **build**: nothing fit, write it.
- Scores are weighted sums of parts, each 0–1: fit, health, popularity, adoption, license, authenticity. Gates either remove a candidate (hard) or restrict its modes (soft). Weights live in `config/puzzle.yaml`.
- Licenses come from tools (GitHub's license field, LICENSE text fingerprints, SPDX headers), never from a model's guess. The license consequence assumes the project policy above. Not legal advice.
- Next: `ASSEMBLY.md` is the step-by-step plan for the implementing agent; `THIRD_PARTY_NOTICES.md` and `puzzle-ledger.json` record provenance; `board.html` shows this run as a puzzle board.
