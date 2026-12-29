# Puzzle report: music mapper handwritten

Run `20261216-004548-music-mapper-handwritten` · 2026-12-16 · plan `examples/pieces/music-mapper.yaml` · search strategy set `puzzle` · policy: MIT, public

**15 pieces: 7 depend · 1 copy · 1 adapt · 6 reference**

Puzzle only checks the Install line. Other text comes from repo owners or an AI model, so don't install a package just because it's named there.

| # | Piece | Size | Decision | Pick | License | Runner-up |
|---|---|---|---|---|---|---|
| `1a` | Turn a codebase into a captioned diagram walkthrough video | big, unusual | **reference** | `tt-a1i/archify` ★ 111k | Apache-2.0 | `ahmedkhaleel2004/gitdiagram` |
| `1b` | Let a coding agent click through and control a desktop app | big, standard | **adapt** | `trycua/cua` ★ 36k | MIT | `vercel-labs/agent-desktop` |
| `1c` | Record the screen with auto-zoom and export a polished demo video | big, standard | **reference** | `CapSoftware/Cap` ★ 27k | AGPL-3.0 | `wulkano/Kap` |
| `1d` | Join video clips and a title card into one video from code | big, standard | **depend** | `Zulko/moviepy` ★ 15k | MIT | `remotion-dev/remotion` |
| `2a` | Query the MusicBrainz API from Python | small, focused | **depend** | `alastair/python-musicbrainzngs` ★ 296 | NOASSERTION | `beetbox/beets` |
| `2b` | Read and write audio file tags (ID3, MP4, FLAC) | small, focused | **reference** | `quodlibet/mutagen` ★ 2.0k | GPL-2.0-or-later | `tinytag/tinytag` |
| `2c` | Detect a song's tempo (BPM) from audio | big, standard | **depend** | `librosa/librosa` ★ 10k | ISC | `Music-and-Culture-Technology-Lab/omnizart` |
| `2d` | Fingerprint audio to find where one song samples another _(central)_ | big, unusual | **reference** | `dpwe/audfprint` ★ 627 | MIT | `worldveil/dejavu` |
| `2e` | Fuzzy-match artist and track names across sources | small, focused | **depend** | `rapidfuzz/RapidFuzz` ★ 4.2k | MIT | `seatgeek/thefuzz` |
| `2f` | Reference design: a music library manager that tags from MusicBrainz | big, standard | **reference** | `beetbox/beets` ★ 16k | MIT | `metabrainz/picard` |
| `3a` | Pull accent colors from album artwork | small, focused | **copy** | `2dubu/PaletteKit` ★ 32 | MIT | `indragiek/DominantColor` |
| `3b` | Interactive graph view of artist and sample relationships | big, standard | **depend** | `antvis/G6` ★ 12k | MIT | `vasturiano/3d-force-graph` |
| `3c` | Auto-update a Mac app shipped outside the App Store | big, standard | **depend** | `sparkle-project/Sparkle` ★ 10k | NOASSERTION | `chengffei/uptick` |
| `3d` | User-set global keyboard shortcuts in a Mac app | small, focused | **depend** | `sindresorhus/KeyboardShortcuts` ★ 2.7k | MIT | `soffes/HotKey` |
| `3e` | Read what's playing in Apple Music on macOS | small, focused | **reference** | `Yvsleyen00941/Needle` ★ 5 | MIT | `kirtan-shah/nowplaying-cli` |

## Pieces

### `1a` · Turn a codebase into a captioned diagram walkthrough video

_big, unusual_

Why it matters: The launch video needs an architecture explainer without hand-drawn diagrams.

**Decision: REFERENCE** · `tt-a1i/archify` (★ 111k, Apache-2.0) · confidence 0.50 · decided by rules+llm:claude-cli

archify has the best fit (0.85). Its README lists story walkthroughs with 1080p video and diagram generation from codebases, which matches the piece. It is also healthy: pushed today, 114 contributors, a release 10 days ago, and issues closed in about 4 days. The Apache-2.0 license is permissive and compatible with the MIT project (part removed by Puzzle). gitdiagram fits less well (0.72) and is a hosted web app with workers, so it suits reference better than a drop-in dependency.

**License consequence:** Apache-2.0 (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we depend: Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing. Apache-2.0: carry the upstream NOTICE file if it has one; state changes.

**Obligations:** Clean-room: study tt-a1i/archify for the approach only; write our own code and do not paste or closely paraphrase it.

**Risks:**
- License verdict is uncertain (confidence 0.55; conflict: github-api, github-repo-field, license-file-match, manifest, readme say Apache-2.0; license-file-match says MIT; NOTICE file(s): N): confirm it by hand before copying or adapting.
- License findings disagree (Apache-2.0, MIT): check per-file headers.
- Reading the repo was incomplete (1 error(s)); evidence is partial.
- License detection confidence is only 0.55, so confirm the Apache-2.0 LICENSE file before shipping.
- The npm package has 0 dependents and may not expose the video walkthrough feature as a library API. It may be an agent-driven skill rather than a callable module.
- The repo is large (8.8 MB, 309 source files) and fast-moving, so the API could change.
- The star growth is very fast (618/day), which is unusual even though the authenticity check passed.
- Video output may need extra tooling such as a headless browser or ffmpeg, and captions may need tuning.
- no installable package was found for it: the name(s) it uses are private, unpublished or someone else's on npm

**Why the pick scored 0.697:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.85 | 0.35 | lexical 0.72 (matched codebas, diagram, architectur, visualizat, video, walkthrough); search rank #2 -&gt; 0.87; LLM 2.67/3: Turns codebases into diagrams and story videos plus PR walkthroughs. |
| health | 1.00 | 0.2 | last push 0d ago; 114 contributors; issues closed in ~4d (median of 8); latest release 10d ago |
| popularity | 1.00 | 0.15 | 111,034 stars, above the 5,000 floor for this size |
| adoption | 0.29 | 0.1 | 0 dependents of the npm package deps.dev links to it |
| license | 1.00 | 0.1 | Apache-2.0 (permissive): Permissive: depend, copy or adapt, keeping the copyright and license notice. |
| authenticity | 1.00 | 0.1 | last 140 stars over 0.22 days (618.73/day, peak window 0.3x), 12 forks in the same feed; 0/8 sampled stargazers are new empty accounts |

**Runner-up:** `ahmedkhaleel2004/gitdiagram` (★ 20k, MIT), score 0.455

**Also considered:**
- `CodeBoarding/CodeBoarding`: ★ 2.7k, MIT, score 0.184, `below-floor`. Interactive architecture diagrams for codebases
- `oh-my-mermaid/oh-my-mermaid`: ★ 3.5k, MIT, score 0.154, `below-floor`. Turn complex codebases into clear, navigable architecture diagrams with Claude Code.
- `dyatko/arkit`: ★ 973, MIT, score 0.135, `below-floor`. JavaScript architecture diagrams and dependency graphs
- `unslop-xyz/noodles`: ★ 1.4k, MIT, score 0.112, `below-floor`. Your codebase was probably AI-generated. Get a better handle on it. Noodles creates inter…
- `ArcadeAI/blueprint-mcp`: ★ 734, no license, score 0.082, `no-license`, `below-floor`. Diagram generation for understanding codebases and system architecture using Nano Banana…
- `alexanderop/walkthrough`: ★ 157, no license, score 0.080, `no-license`, `below-floor`. A Claude Code skill that generates interactive HTML walkthroughs with clickable Mermaid d…
- `admica/FileScopeMCP`: ★ 300, NOASSERTION, score 0.078, `license-unclear`, `below-floor`. Analyzes your codebase identifying important files based on dependency relationships. Gen…
- `jesse-r-s-hines/CodeBaseRelationshipVisualizer`: ★ 15, GPL-3.0, score 0.062, `gpl`, `below-floor`, `dead`. A VSCode extension to display relationships between files in a codebase, overlaid on a ci…
- `mingrammer/diagrams`: ★ 43k, MIT, score 0.046. :art: Diagram as Code for prototyping cloud system architectures
- `algorithm-visualizer/algorithm-visualizer`: ★ 50k, MIT, score 0.010, `stale`. :fireworks:Interactive Online Platform that Visualizes Algorithms from Code

### `1b` · Let a coding agent click through and control a desktop app

_big, standard_

Why it matters: Repeatable app recordings instead of manual takes.

**Decision: ADAPT** · `trycua/cua` (★ 36k, MIT) · confidence 0.50 · decided by rules+llm:claude-cli

trycua/cua fits the piece (fit 0.87). It is a computer-use framework with a desktop driver (Cua Driver), sandboxes and automation tooling. It is MIT licensed, so depend is allowed. Its health is the strongest of the three: 170 contributors, a push today, a release 1d ago, and issues closed in about 0d. It is also published as a package. vercel-labs/agent-desktop is a close second (fit 0.91, Apache-2.0, accessibility-tree CLI), but it has fewer contributors and slower issue turnaround. The rules' pick stands.

**License consequence:** MIT (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we depend: Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Obligations:** Keep the original copyright line and license text with the copied files. Mark the files as modified (header comment with date and what changed).

**Risks:**
- Reading the repo was incomplete (1 error(s)); evidence is partial.
- The repo is a large monorepo (about 84 MB) and its scope is wider than this piece, so we should depend on only the driver or SDK we need.
- Its focus is moving toward the Cua Spaces product, which could shift the API.
- agent-desktop is a lighter, accessibility-based alternative if cua proves too heavy.
- its pypi package is not published, so it can't be installed

**Why the pick scored 0.803:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.87 | 0.35 | lexical 0.59 (matched comput, desktop, automat, agent); search rank #2 -&gt; 0.70; LLM 3/3: Computer-use agent framework with desktop drivers, sandboxes, and automation tooling. |
| health | 1.00 | 0.2 | last push 0d ago; 170 contributors; issues closed in ~0d (median of 10); latest release 1d ago |
| popularity | 0.93 | 0.15 | 35,939 stars, above the 5,000 floor for this size |
| adoption | 1.00 | 0.1 | deps.dev links a package on npm to it; dependents unknown (best effort) |
| license | 1.00 | 0.1 | MIT (permissive): Permissive: depend, copy or adapt, keeping the copyright and license notice. |
| authenticity | 1.00 | 0.1 | last 49 stars over 0.38 days (125.04/day, peak window 1.7x), 8 forks in the same feed; 0/8 sampled stargazers are new empty accounts |

**Runner-up:** `vercel-labs/agent-desktop` (★ 29k, Apache-2.0), score 0.746

**Also considered:**
- `iFurySt/open-computer-use`: ★ 3.3k, MIT, score 0.610, `below-floor`. 👾 Open Computer Use – Open-Source Alternative to Codex Computer Use
- `e2b-dev/open-computer-use`: ★ 2.4k, Apache-2.0, score 0.453, `below-floor`. AI computer use powered by open source LLMs and E2B Desktop Sandbox
- `octalmage/robotjs`: ★ 13k, MIT, score 0.317. Node.js Desktop Automation.
- `google-gemini/computer-use-preview`: ★ 3.3k, Apache-2.0, score 0.265, `below-floor`
- `browser-use/browser-use`: ★ 124k, MIT, score 0.157. Stealth browser infrastructure for AI agents. 90.5% through bot walls on Stealth Bench V2…
- `NanmiCoder/cc-haha`: ★ 16k, NOASSERTION, score 0.150, `license-unclear`. 本地优先的跨平台 Claude Code / AI Agent 桌面工作台：多 Agent 协作、Git Worktree、代码 Diff、技能市场、多模型、Computer U…
- `flameshot-org/flameshot`: ★ 32k, GPL-3.0, score 0.038, `gpl`. Powerful yet simple to use screenshot software :desktop_computer: :camera_flash:
- `alandtse/alexa_media_player`: ★ 2.0k, Apache-2.0, score 0.022, `below-floor`. This is a custom component to allow control of Amazon Alexa devices in Home Assistant usi…
- `custom-components/places`: ★ 225, GPL-3.0, score 0.006, `gpl`, `below-floor`. Component to integrate with OpenStreetMap Reverse Geocode (places)

### `1c` · Record the screen with auto-zoom and export a polished demo video

_big, standard · needs `1b`_

Why it matters: Captures the agent-driven walkthrough with zoom into the action.

**Decision: REFERENCE** · `CapSoftware/Cap` (★ 27k, AGPL-3.0) · confidence 0.55 · decided by rules+llm:claude-cli

Kap is MIT, but it's a menu-bar Electron app with no registry package, so depending on it means embedding a whole app. Its LLM fit note says it has no auto-zoom, which is the core of this piece, and it's stale (last push 764d ago, last release 1510d ago, OpenSSF 3.4/10). Cap is the closest fit (0.72), is actively maintained, and has polished editing and export with zoom. It's AGPL-3.0 (license-file match), so only reference is allowed. Learning its zoom and export approach and writing our own code is the safest route.

**License consequence:** AGPL-3.0 (network_copyleft; project license MIT, public). AGPL and the project will be published: reference only. If we reference: Write our own code; do not paste or closely paraphrase the source.

**Obligations:** Clean-room: study CapSoftware/Cap for the approach only; write our own code and do not paste or closely paraphrase it.

**Risks:**
- Copyleft license (network copyleft): copying or adapting would make a published project carry the same license.
- License verdict is uncertain (confidence 0.55; conflict: license-file-match say AGPL-3.0; readme says MIT; GitHub said NOASSERTION, the license text matched): confirm it by hand before copying or adapting.
- License findings disagree (AGPL-3.0, MIT, NOASSERTION): check per-file headers.
- Reading the repo was incomplete (1 error(s)); evidence is partial.
- Writing our own auto-zoom and export pipeline is substantial work
- Cap's license is flagged unclear (NOASSERTION vs AGPL-3.0 file match), so no code can be copied
- Kap is a poor fallback: stale, no auto-zoom, and not a library
- Screen-recording APIs differ by OS, which adds platform effort

**Why the pick scored 0.439:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.72 | 0.35 | lexical 0.45 (matched screen, record); search rank #3 -&gt; 0.85; LLM 2.33/3: Open source Loom alternative producing polished, shareable screen recordings; closest match overall. |
| health | 0.90 | 0.2 | last push 0d ago; 178 contributors; latest release 3d ago; n/a (neutral): issues |
| popularity | 0.86 | 0.15 | 26,621 stars, above the 5,000 floor for this size |
| adoption | 0.30 | 0.1 | no registry package built from this repo |
| license | 0.50 | 0.1 | NOASSERTION (unknown): License not identified by tools (NOASSERTION): check by hand before copying; depend or reference meanwhile. |
| authenticity | 0.80 | 0.1 | stargazer dates unavailable; 0.098 forks per star looks normal (weak check) (only 12 stars in the recent events feed) |

Caveats on the pick: flag `license-unclear`.

**Runner-up:** `wulkano/Kap` (★ 19k, MIT), score 0.375

**Also considered:**
- `alyssaxuu/screenity`: ★ 19k, GPL-3.0, score 0.357, `gpl`. The free and privacy-friendly screen recorder with no limits 🎥
- `MathewSachin/Captura`: ★ 11k, MIT, score 0.344. Capture Screen, Audio, Cursor, Mouse Clicks and Keystrokes
- `NickeManarin/ScreenToGif`: ★ 28k, MS-PL, score 0.341. 🎬 ScreenToGif allows you to record a selected area of your screen, edit and save it as a…
- `obsproject/obs-studio`: ★ 81k, GPL-2.0, score 0.175, `gpl`. OBS Studio - Free and open source software for live streaming and screen recording
- `Genymobile/scrcpy`: ★ 158k, Apache-2.0, score 0.167. Display and control your Android device
- `ShareX/ShareX`: ★ 42k, GPL-3.0, score 0.143, `gpl`. ShareX is a free and open-source application that enables users to capture or record any…
- `Isvisoft/flutter_screen_recording`: ★ 172, MIT, score 0.132, `below-floor`. A new Flutter plugin for record the screen.
- `muaz-khan/RecordRTC`: ★ 6.9k, MIT, score 0.129, `stale`. RecordRTC is WebRTC JavaScript library for audio/video as well as screen activity recordi…
- `rdp/screen-capture-recorder-to-video-windows-free`: ★ 2.3k, NOASSERTION, score 0.122, `license-unclear`, `below-floor`. a free open source windows "screen capture" device and recorder (also allows VLC/ffmpeg a…
- `HBiSoft/HBRecorder`: ★ 507, MIT, score 0.115, `below-floor`, `stale`. Lightweight screen recording Android library
- `microsoft/skill-recorder`: ★ 6.0k, MIT, score 0.107. Desktop app that records your on-screen work session and uses the GitHub Copilot SDK to r…
- `saki4510t/ScreenRecordingSample`: ★ 192, Apache-2.0, score 0.103, `below-floor`, `dead`. Simultaneous audio and screen recording sample using MediaCodec/MediaMuxer/VirtualDisplay
- `v8hid/infinite-zoom-automatic1111-webui`: ★ 671, MIT, score 0.037, `below-floor`. infinite zoom effect extension for AUTOMATIC1111's webui - stable diffusion
- `Anish-Malla/Zoom-Automation-Python`: ★ 66, MIT, score 0.028, `below-floor`, `stale`. This project sign into your zoom meetings / classes on time automatically for you.
- `raman325/ha-zoom-automation`: ★ 67, MIT, score 0.025, `below-floor`. Custom Home Assistant component for Zoom. Tracks when you are connected to a Zoom call by…
- `Carbs0126/AutoZoomInImageView`: ★ 98, no license, score 0.022, `no-license`, `below-floor`, `dead`. an imageview which can auto zoom in by keeping center of the content draw at the center o…
- `prashanth-up/Zoom-Automation`: ★ 82, GPL-3.0, score 0.018, `gpl`, `below-floor`, `dead`. An Automation script to automatically join a scheduled zoom meeting at a specific time wi…
- `Mizan-Ali/Zoom_Automation`: ★ 93, no license, score 0.017, `no-license`, `below-floor`, `dead`. A python script that automatically joins a zoom meeting based on your timetable.

### `1d` · Join video clips and a title card into one video from code

_big, standard · needs `1a`, `1c`_

Why it matters: Lets the demo be regenerated when the app changes.

**Decision: DEPEND** · `Zulko/moviepy` (★ 15k, MIT) · confidence 0.70 · decided by rules+llm:claude-cli

MoviePy does the whole job directly: its README lists concatenation and title insertion, and its fit is 0.79 (LLM 3/3). It has a clear MIT license (0.99 confidence), 813 PyPI dependents and 15k stars (part removed by Puzzle). Remotion fits slightly better (0.82), but its license came back as NOASSERTION with a license-unclear flag. Its LICENSE.md is likely a custom license rather than true MIT-0, which is a risk for a public MIT project. It also pulls in a heavy React and Chromium toolchain for a small scripted-video task.

Install: `uv add moviepy`

**License consequence:** MIT (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we depend: Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Obligations:** Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Risks:**
- MoviePy last push was 112 days ago and issues close slowly (median about 641 days)
- Latest MoviePy release is 573 days old
- MoviePy needs Python and ffmpeg, which may not match the project's language
- Remotion license needs a manual check if it is reconsidered

**Why the pick scored 0.549:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.79 | 0.35 | lexical 0.43 (matched video, edit); search rank #5 -&gt; 0.35; LLM 3/3: Python library that concatenates video clips and creates text title cards directly. |
| health | 0.79 | 0.2 | last push 112d ago; 193 contributors; issues closed in ~641d (median of 18); latest release 573d ago |
| popularity | 0.74 | 0.15 | 15,322 stars, above the 5,000 floor for this size |
| adoption | 0.80 | 0.1 | 813 dependents of the PyPI package deps.dev links to it; OpenSSF scorecard 3.9/10 |
| license | 1.00 | 0.1 | MIT (permissive): Permissive: depend, copy or adapt, keeping the copyright and license notice. |
| authenticity | 0.60 | 0.1 | last 61 stars over 8.61 days (6.97/day, peak window 2.1x), 24 forks in the same feed; 2/8 sampled stargazers are new empty accounts (some) |

**Runner-up:** `remotion-dev/remotion` (★ 80k, NOASSERTION), score 0.562

**Also considered:**
- `heygen-com/hyperframes`: ★ 107k, Apache-2.0, score 0.451. Open-source AI video editor: edit your own footage, or create and remake any video with C…
- `nexu-io/html-video`: ★ 5.0k, Apache-2.0, score 0.353. Programmatic video for coding agents — HTML to video on your laptop. Turn HTML, CSS & dat…
- `dmtrKovalenko/fframes`: ★ 7.2k, MIT, score 0.271. programmatic video rendering framework that is actually fast
- `ybouane/VideoFlow`: ★ 174, Apache-2.0, score 0.267, `below-floor`. Programmatic video for the web. Define videos with a fluent TypeScript API, compile them…
- `0xS4N4TG/kinetograph`: ★ 581, Apache-2.0, score 0.248, `below-floor`. A blazingly fast programmatic video engine, made for agents.
- `wshuyi/remotion-video-skill`: ★ 496, no license, score 0.171, `no-license`, `below-floor`. A Claude Code Skill for creating programmatic videos with Remotion framework
- `robbyant-research/CoDeF`: ★ 4.8k, NOASSERTION, score 0.020, `license-unclear`, `below-floor`, `stale`. \[CVPR'24 Highlight\] Official PyTorch implementation of CoDeF: Content Deformation Fields…
- `RiotGames/leaguedirector`: ★ 1.0k, Apache-2.0, score 0.016, `below-floor`. League Director is a tool for staging and recording videos from League of Legends replays
- `jhartquist/claude-remotion-kickstart`: ★ 125, MIT, score 0.114, ineligible, `below-floor`. Create videos programmatically with Claude Code and Remotion

### `2a` · Query the MusicBrainz API from Python

_small, focused · python · needs `2e`_

Why it matters: Source of recordings, credits and sample relationships.

**Decision: DEPEND** · `alastair/python-musicbrainzngs` (★ 296, NOASSERTION) · confidence 0.85 · decided by rules+llm:claude-cli

python-musicbrainzngs is a dedicated MusicBrainz /ws/2 binding (fit 0.79, LLM 3/3) and is published on PyPI as musicbrainzngs. \[Corrected 2026-12-29: the license file is not plain BSD-2-Clause, so the license is unconfirmed; check it by hand.\] At about 85 KB it is too big to copy sensibly. It is stale (last push 928 days ago) but the API is stable and the library is finished. beets is a full music manager that only uses MusicBrainz as one component, so it is a poor fit, and it has open vulnerabilities.

Install: `uv add musicbrainzngs` (unconfirmed: the PyPI page names no source repo, only this repo's own manifest claims the name; open the page and check it before installing)

**License consequence:** NOASSERTION (unknown; project license MIT, public). License not identified by tools (NOASSERTION): check by hand before copying; depend or reference meanwhile. If we depend: Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing. Confirm the license by hand (or with scancode) before distributing.

**Obligations:** Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing. Confirm the license by hand (or with scancode) before distributing.

**Risks:**
- Below the star floor for its size class: niche, verify quality by reading it.
- No recent pushes: may be unmaintained; check open issues before relying on it.
- License not identified by tools (NOASSERTION): confirm it by hand before distributing.
- License findings disagree (BSD-2-Clause, NOASSERTION): check per-file headers.
- Package `musicbrainzngs` is unconfirmed: the PyPI page names no source repo, only this repo's own manifest claims the name; open the page and check it before installing (look-alike packages).
- Stale: last push 928 days ago, so new MusicBrainz API changes may not be supported
- No GitHub releases, and the license was flagged NOASSERTION by tooling (the read step found BSD-2-Clause)
- Rate limiting and the required user agent must be handled by the caller
- Sample relationships and credits need the right include parameters, and the library's XML parsing may not expose all of them

**Why the pick scored 0.374:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.79 | 0.35 | lexical 0.48 (matched musicbrainz, client, music, brainz); search rank #4 -&gt; 0.26; LLM 3/3: Python bindings for the MusicBrainz webservice; does exactly this job. |
| health | 0.65 | 0.2 | last push 928d ago; 26 contributors; issues closed in ~94d (median of 8); no GitHub releases; n/a (neutral): release; small piece: a finished library may rarely change, penalty softened |
| popularity | 0.39 | 0.15 | 296 stars, below the 500 floor for this size |
| adoption | 0.30 | 0.1 | no registry package built from this repo |
| license | 0.50 | 0.1 | NOASSERTION (unknown): License not identified by tools (NOASSERTION): check by hand before copying; depend or reference meanwhile. |
| authenticity | 0.80 | 0.1 | stargazers not checked (under 300 stars); presumed fine |

Caveats on the pick: gate `star_floor` failed (296 stars vs 500 floor for small_focused); flag `license-unclear`; flag `below-floor`; flag `stale`.

**Runner-up:** `beetbox/beets` (★ 16k, MIT), score 0.273

**Also considered:**
- `metabrainz/picard`: ★ 5.4k, GPL-2.0-or-later, score 0.234, `gpl`. Picard is a cross-platform music tagger powered by the MusicBrainz database
- `Julian/txmusicbrainz`: ★ 0, MIT, score 0.230, `below-floor`, `dead`. Twisted client for the MusicBrainz JSON API
- `DevMatei/make-a-wrapped`: ★ 254, AGPL-3.0, score 0.131, `gpl`, `agpl`, `below-floor`. A Spotify Wrapped clone using ListenBrainz, Last.fm and Navidrome instead as a source!
- `pydantic/httpx2`: ★ 1.7k, BSD-3-Clause, score 0.130. A next generation HTTP client for Python. 🦋
- `TheWicklowWolf/Lidify`: ★ 616, MIT, score 0.119. Music discovery tool that provides recommendations based on selected Lidarr artists, usin…
- `metabrainz/mbdata`: ★ 115, MIT, score 0.103, `below-floor`. MusicBrainz SQLAlchemy Models
- `metabrainz/picard-plugins`: ★ 180, no license, score 0.082, `no-license`, `below-floor`. Picard plugins: use 1.0 branch for Picard &lt; 2.0 (python 2/Qt4) and 2.0 branch for Picard…
- `lalinsky/musicbrainz-bot`: ★ 45, no license, score 0.066, `no-license`, `below-floor`, `dead`
- `metabrainz/mbspotify`: ★ 68, GPL-2.0, score 0.074, ineligible, `gpl`, `below-floor`, `dead`. MusicBrainz Spotify integration hack for SF Music Hack Day 2014

### `2b` · Read and write audio file tags (ID3, MP4, FLAC)

_small, focused · python_

Why it matters: Reads the library and writes corrected tags back.

**Decision: REFERENCE** · `quodlibet/mutagen` (★ 2.0k, GPL-2.0-or-later) · confidence 0.80 · decided by rules+llm:claude-cli

mutagen is the best fit (0.92): it reads and writes ID3, MP4 and FLAC, and it is healthy and widely used (1,254 dependents, 2,001 stars). It is GPL-2.0-or-later, and the project is a public MIT project that disallows GPL dependencies, so only reference is allowed. tinytag is MIT and healthy, but it only reads tags and says it will never write them. It can't do the "write corrected tags back" half of the piece. Its recent CVEs for parser infinite loops are a further mark against it. So use mutagen's frame and atom handling as the guide for our own code.

**License consequence:** GPL-2.0-or-later (strong_copyleft; project license MIT, public). GPL and the project will be published: copying or adapting makes it GPL, and even linking is risky. Reference only unless the project can be GPL. If we reference: Write our own code; do not paste or closely paraphrase the source.

**Obligations:** Clean-room: study quodlibet/mutagen for the approach only; write our own code and do not paste or closely paraphrase it.

**Risks:**
- Copyleft license (strong copyleft): copying or adapting would make a published project carry the same license.
- License findings disagree (GPL-2.0, GPL-2.0-or-later): check per-file headers.
- Writing ID3, MP4 and FLAC tags ourselves is real work, and reimplementing mutagen's behavior could introduce corruption bugs in users' files.
- Reading mutagen's GPL source closely risks creating a derivative work, so write from the format specs and the API ideas rather than copying code.
- If the project later allows GPL dependencies, depending on mutagen would be much cheaper.
- tinytag has open CVEs for denial of service in its parsers, so it is a poor stopgap for reading.

**Why the pick scored 0.703:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.92 | 0.35 | lexical 0.64 (matched audio, tag, music, mp4, flac); search rank #1 -&gt; 1.00; LLM 3/3: Canonical Python library for reading and writing ID3, MP4, and FLAC tags. |
| health | 0.88 | 0.2 | last push 43d ago; 54 contributors; issues closed in ~175d (median of 11); latest release 174d ago |
| popularity | 0.80 | 0.15 | 2,001 stars, above the 500 floor for this size |
| adoption | 0.93 | 0.1 | 1,254 dependents of the PyPI package deps.dev links to it; OpenSSF scorecard 7.6/10 |
| license | 0.25 | 0.1 | GPL-2.0 (strong_copyleft): GPL and the project will be published: copying or adapting makes it GPL, and even linking is risky. Reference only unless the project can be GPL. |
| authenticity | 1.00 | 0.1 | last 19 stars over 28.87 days (0.62/day, peak window 0.8x), 26 forks in the same feed; 0/8 sampled stargazers are new empty accounts |

Caveats on the pick: flag `gpl`.

**Runner-up:** `tinytag/tinytag` (★ 843, MIT), score 0.512

**Also considered:**
- `metabrainz/picard`: ★ 5.4k, GPL-2.0-or-later, score 0.456, `gpl`. Picard is a cross-platform music tagger powered by the MusicBrainz database
- `puddletag/puddletag`: ★ 667, NOASSERTION, score 0.404, `license-unclear`. Powerful, simple, audio tag editor for GNU/Linux
- `supermihi/pytaglib`: ★ 205, GPL-3.0, score 0.356, `gpl`, `below-floor`. Python audio tagging library
- `thebigmunch/audio-metadata`: ★ 61, MIT, score 0.249, `below-floor`, `dead`. A library for reading and, in the future, writing audio metadata. https://audio-metadata.…
- `wiltodelta/remove-ai-watermarks`: ★ 6.8k, Apache-2.0, score 0.149. Remove visible and invisible AI watermarks from images and video, clean supported audio w…
- `bbye98/minim`: ★ 112, GPL-3.0, score 0.104, `gpl`, `below-floor`. A collection of music service (Deezer, Discogs, iTunes, Musixmatch, Qobuz, Spotify, TIDAL…
- `robbeofficial/spotifyripper`: ★ 662, no license, score 0.084, `no-license`, `dead`. small ripper script for spotify (rips playlists to mp3 and includes ID3 tags and album co…
- `NeptuneHub/AudioMuse-AI`: ★ 3.1k, AGPL-3.0, score 0.075, `gpl`, `agpl`. AudioMuse-AI uses sonic analysis to rediscover forgotten songs, uncover hidden connection…
- `librosa/librosa`: ★ 10k, ISC, score 0.030. Python library for audio and music analysis
- `zanllp/infinite-image-browsing`: ★ 1.4k, MIT, score 0.027. A full-featured image/video management app with AI-powered organization and semantic sear…
- `macr0dev/Audiobooks.bundle`: ★ 612, no license, score 0.020, `no-license`, `dead`. Plex metadata scraper for Audiobooks

### `2c` · Detect a song's tempo (BPM) from audio

_big, standard · python_

Why it matters: Tags often lack BPM; the "same tempo" edges need it.

**Decision: DEPEND** · `librosa/librosa` (★ 10k, ISC) · confidence 0.90 · decided by rules+llm:claude-cli

librosa has librosa.beat.beat_track (and plp) for tempo estimation, so a single call does this piece. It scores fit 0.82 and health 0.89, with a push 0 days ago and a release 2 days ago. It has 10k stars, 427 dependents and a permissive ISC license, which is compatible with the MIT project, and it has no flags or vulnerabilities. The runner-up omnizart is a heavy transcription toolkit that needs model checkpoints and has no dependents. The BPM-detector repo has no license and has been dead for years, so it is reference-only at best.

Install: `uv add librosa`

**License consequence:** ISC (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we depend: Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Obligations:** Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Risks:**
- librosa is a large dependency (numpy, scipy, numba, soundfile) for a single function
- beat_track tempo can be off by a factor of 2 (octave errors), which affects 'same tempo' matching
- Audio decoding of compressed formats such as MP3 depends on system backends like ffmpeg or audioread
- OpenSSF scorecard is low (3.9/10)

**Why the pick scored 0.628:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.82 | 0.35 | lexical 0.54 (matched music, analysis, audio); search rank #2 -&gt; 0.90; LLM 2.67/3: Audio analysis library that includes tempo/beat estimation; a strong base. |
| health | 0.89 | 0.2 | last push 0d ago; 155 contributors; issues closed in ~148d (median of 5); latest release 2d ago |
| popularity | 0.65 | 0.15 | 10,127 stars, above the 5,000 floor for this size |
| adoption | 0.76 | 0.1 | 427 dependents of the PyPI package deps.dev links to it; OpenSSF scorecard 3.9/10 |
| license | 1.00 | 0.1 | ISC (permissive): Permissive: depend, copy or adapt, keeping the copyright and license notice. |
| authenticity | 1.00 | 0.1 | last 145 stars over 3.05 days (47.29/day, peak window 3.3x), 33 forks in the same feed; 0/8 sampled stargazers are new empty accounts |

**Runner-up:** `Music-and-Culture-Technology-Lab/omnizart` (★ 2.0k, MIT), score 0.304; 2,007 stars vs 5,000 floor for big_standard

**Also considered:**
- `scaperot/the-BPM-detector-python`: ★ 257, no license, score 0.259, `no-license`, `below-floor`, `dead`. BPM detection for audio files (currently just .wav). Takes in the whole file, and prints…
- `beetbox/beets`: ★ 16k, MIT, score 0.133. music library manager and MusicBrainz tagger
- `ultralytics/ultralytics`: ★ 64k, AGPL-3.0, score 0.053, `gpl`, `agpl`. Ultralytics YOLO27, YOLO26, YOLO11, YOLOv8 — object detection, instance segmentation, sem…
- `Gervasiolab/OpenBPMD`: ★ 91, MIT, score 0.051, `below-floor`, `dead`
- `RVC-Project/Retrieval-based-Voice-Conversion-WebUI`: ★ 40k, MIT, score 0.039. Easily train a good VC model with voice data &lt;= 10 mins!
- `google-deepmind/Temporal-3D-Pose-Kinetics`: ★ 223, Apache-2.0, score 0.031, `below-floor`, `stale`. Exploiting temporal context for 3D human pose estimation in the wild: 3D poses for the Ki…
- `olivesgatech/Estimation-of-acoustic-impedance-from-seismic-data-using-temporal-convolutional-network`: ★ 52, MIT, score 0.027, `below-floor`, `dead`. The repository has the PyTorch codes to reproduce the results for our recently accepted p…
- `jtlicardo/bpmn-assistant`: ★ 183, MIT, score 0.024, `below-floor`. LLM-powered assistant for creating, editing, and interpreting business process diagrams
- `pyNLSE/bpm`: ★ 44, no license, score 0.017, `no-license`, `below-floor`, `dead`. A simple Python-based open source software library for the numerical simulation of the li…
- `KrzyHonk/bpmn-python`: ★ 80, GPL-3.0, score 0.013, `gpl`, `below-floor`, `stale`. Project for creating a Python library that allows to import/export BPMN diagram (as an XM…

### `2d` · Fingerprint audio to find where one song samples another

_big, unusual · python · needs `2b` · central piece_

Why it matters: The novel core of Music Mapper; most sample relations are not in MusicBrainz.

**Decision: REFERENCE** · `dpwe/audfprint` (★ 627, MIT) · confidence 0.72 · decided by rules+llm:claude-cli

This is the central, novel piece, and nothing fits whole. Reference is right: study landmark fingerprinting and write our own sample-detection code. I moved the pick from the C# soundfingerprinting to dpwe/audfprint, because the project is Python and soundfingerprinting's own fit note flags the language mismatch. audfprint has the best fit (0.77, LLM 3/3), since it does landmark hashing and reports time offsets, which sample detection needs. It is MIT and small (101 KB), but dead (last push 2640d ago), so we should learn from it, not depend on or copy it. worldveil/dejavu (Python, MIT, 6.8k stars) is the second reference, but it is stale and built for whole-song identification, not partial sample matches.

**License consequence:** MIT (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we reference: Write our own code; do not paste or closely paraphrase the source.

**Obligations:** Clean-room: study dpwe/audfprint for the approach only; write our own code and do not paste or closely paraphrase it.

**Risks:**
- Below the star floor for its size class: niche, verify quality by reading it.
- No activity for years: treat as unmaintained.
- audfprint is unmaintained (last push ~7 years ago) and may not run on current Python/numpy
- Both Python references target clip-to-song identification, not finding a short sample inside a transformed or pitch-shifted track, so we still have to design the core matching ourselves
- Landmark fingerprints are fragile against pitch or tempo changes, which are common in sampling
- soundfingerprinting is C# and less useful as a code reference, though its algorithm may still be worth reading

**Why the pick scored 0.290:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.77 | 0.35 | lexical 0.33 (matched audio, fingerprint); search rank #4 -&gt; 0.39; LLM 3/3: Python landmark fingerprinting that matches clips and reports time offsets. |
| health | 0.32 | 0.2 | last push 2640d ago; 6 contributors; issues closed in ~87d (median of 28); no GitHub releases; n/a (neutral): release |
| popularity | 0.05 | 0.15 | 627 stars, below the 5,000 floor for this size |
| adoption | 0.25 | 0.1 | OpenSSF scorecard 2.1/10; no registry package built from this repo |
| license | 1.00 | 0.1 | MIT (permissive): Permissive: depend, copy or adapt, keeping the copyright and license notice. |
| authenticity | 0.80 | 0.1 | stargazer dates unavailable; 0.217 forks per star looks normal (weak check) (only 8 stars in the recent events feed) |

Caveats on the pick: gate `star_floor` failed (627 stars vs 5,000 floor for big_unusual; under 0.25x the floor, so not as a dependency); flag `below-floor`; flag `dead`.

**Runner-up:** `worldveil/dejavu` (★ 6.8k, MIT), score 0.325

**Also considered:**
- `AddictedCS/soundfingerprinting`: ★ 1.0k, MIT, score 0.331, `below-floor`. Open source audio fingerprinting in .NET. An efficient algorithm for acoustic fingerprint…
- `acoustid/chromaprint`: ★ 1.5k, NOASSERTION, score 0.226, `license-unclear`, `below-floor`. C library for generating audio fingerprints used by AcoustID
- `JorenSix/Olaf`: ★ 431, AGPL-3.0, score 0.204, `gpl`, `agpl`, `below-floor`. Olaf: Overly Lightweight Acoustic Fingerprinting is a portable acoustic fingerprinting sy…
- `JiahuiYu/audio_recognition`: ★ 167, no license, score 0.117, `no-license`, `below-floor`, `dead`. Audio fingerprinting and recognition in C++
- `modelscope/FunASR`: ★ 21k, MIT, score 0.037. Open-source speech recognition toolkit for training, inference, streaming ASR, VAD, punct…
- `fingerprintjs/fingerprintjs`: ★ 29k, MIT, score 0.033. The most advanced free and open-source browser fingerprinting library
- `AhmadHassan-BTed/NaSuno-SongHumanizer`: ★ 5.9k, MIT, score 0.029. AI audio watermark removal & forensic anti-attribution toolkit. Neutralizes Suno, Udio, a…
- `huggingface/transformers`: ★ 170k, Apache-2.0, score 0.027. 🤗 Transformers: the model-definition framework for state-of-the-art machine learning mode…
- `huggingface/diffusers`: ★ 35k, Apache-2.0, score 0.015. 🤗 Diffusers: State-of-the-art diffusion models for image, video, and audio generation in…
- `Uberi/speech_recognition`: ★ 9.0k, BSD-3-Clause, score 0.013. Speech recognition module for Python, supporting several engines and APIs, online and off…
- `sbousseaden/PCAP-ATTACK`: ★ 379, no license, score 0.007, `no-license`, `below-floor`, `dead`. PCAP Samples for Different Post Exploitation Techniques
- `adblockradio/stream-audio-fingerprint`: ★ 780, MPL-2.0, score 0.083, ineligible, `below-floor`, `dead`. Audio landmark fingerprinting as a Node Stream module

### `2e` · Fuzzy-match artist and track names across sources

_small, focused · python_

Why it matters: Lines up local tags with MusicBrainz names before trusting a match.

**Decision: DEPEND** · `rapidfuzz/RapidFuzz` (★ 4.2k, MIT) · confidence 0.93 · decided by rules+llm:claude-cli

RapidFuzz is the best fit (0.92). It has token-sort, token-set and ratio scorers that suit artist and track name matching, and it can take a processor to normalize case and punctuation. It is MIT licensed, so depending on it is allowed. It is actively maintained (pushed today, release 15d ago, 5,374 dependents, no vulns). thefuzz is stale, and it only wraps RapidFuzz, so it adds nothing here.

Install: `uv add RapidFuzz`

**License consequence:** MIT (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we depend: Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Obligations:** Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Risks:**
- RapidFuzz is a compiled C++ extension; it needs wheels or a C++17 compiler on unusual platforms
- Requires Python 3.11 or later
- Fuzzy scores need a tuned threshold to avoid false matches against MusicBrainz names (e.g. remixes, featured artists)
- Issue closure is slow (~1201d median)

**Why the pick scored 0.786:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.92 | 0.35 | lexical 0.62 (matched fuzzy, match, string); search rank #1 -&gt; 1.00; LLM 3/3: Fast Python fuzzy string matching with token and ratio scorers; ideal for names. |
| health | 0.84 | 0.2 | last push 0d ago; 58 contributors; issues closed in ~1201d (median of 14); latest release 15d ago |
| popularity | 0.96 | 0.15 | 4,246 stars, above the 500 floor for this size |
| adoption | 0.87 | 0.1 | 5,374 dependents of the PyPI package deps.dev links to it; OpenSSF scorecard 5.6/10 |
| license | 1.00 | 0.1 | MIT (permissive): Permissive: depend, copy or adapt, keeping the copyright and license notice. |
| authenticity | 0.80 | 0.1 | stargazer dates unavailable; 0.050 forks per star looks normal (weak check) (only 6 stars in the recent events feed) |

**Runner-up:** `seatgeek/thefuzz` (★ 3.7k, MIT), score 0.658

**Also considered:**
- `MaartenGr/PolyFuzz`: ★ 805, MIT, score 0.480. Fuzzy string matching, grouping, and evaluation.
- `dedupeio/dedupe`: ★ 4.5k, MIT, score 0.317. :id: A python library for accurate and scalable fuzzy matching, record deduplication and…
- `luozhouyang/python-string-similarity`: ★ 1.0k, MIT, score 0.220, `other-language`. A library implementing different string similarity and distance measures using Python.
- `sahilm/fuzzy`: ★ 1.5k, MIT, score 0.123, `other-language`. Go library that provides fuzzy string matching optimized for filenames and code symbols i…
- `adrg/strutil`: ★ 417, MIT, score 0.115, `below-floor`, `other-language`. Go metrics for calculating string similarity and other string utility functions
- `tdebatty/java-string-similarity`: ★ 2.7k, NOASSERTION, score 0.108, `license-unclear`, `other-language`. Implementation of various string similarity and distance algorithms: Levenshtein, Jaro-wi…
- `JakeBayer/FuzzySharp`: ★ 798, MIT, score 0.106, `other-language`, `stale`. C# .NET fuzzy string matching implementation of Seat Geek's well known python FuzzyWuzzy…
- `rapidfuzz/strsim-rs`: ★ 497, MIT, score 0.094, `below-floor`, `other-language`. :abc: Rust implementations of string similarity metrics
- `xdrop/fuzzywuzzy`: ★ 868, GPL-2.0, score 0.092, `gpl`, `other-language`, `dead`. Java fuzzy string matching implementation of the well known Python's fuzzywuzzy algorithm…
- `mattyork/fuzzy`: ★ 834, MIT, score 0.089, `other-language`, `dead`. Filters a list based on a fuzzy string search
- `feature23/StringSimilarity.NET`: ★ 504, NOASSERTION, score 0.088, `license-unclear`, `other-language`. A .NET port of java-string-similarity
- `krisk/Fuse`: ★ 21k, Apache-2.0, score 0.087, `other-language`. Lightweight fuzzy-search, in JavaScript
- `rrice/java-string-similarity`: ★ 162, MIT, score 0.086, `below-floor`, `other-language`, `dead`. A Java library that implements several algorithms that calculate similarity between strin…
- `Glench/fuzzyset.js`: ★ 1.4k, NOASSERTION, score 0.080, `license-unclear`, `other-language`, `dead`. fuzzyset.js - A fuzzy string set for javascript
- `alexpasmantier/television`: ★ 6.5k, MIT, score 0.024, `other-language`. A very fast, portable and hackable fuzzy finder.
- `houbb/sensitive-word`: ★ 6.1k, Apache-2.0, score 0.017, `other-language`. 👮‍♂️The sensitive word tool for java.(敏感词/违禁词/违法词/脏词。基于 DFA 算法实现的高性能 java 敏感词过滤工具框架。内置支持单…
- `FuzzyAutocomplete/FuzzyAutocompletePlugin`: ★ 3.2k, MIT, score 0.016, `other-language`, `dead`. A Xcode 5+ plugin that adds more flexible autocompletion rather than just prefix-matching.
- `junegunn/fzf`: ★ 85k, MIT, score 0.009, `other-language`. :cherry_blossom: A command-line fuzzy finder
- `seatgeek/fuzzywuzzy`: ★ 9.2k, GPL-2.0, score 0.276, ineligible, `gpl`, `dead`. Fuzzy String Matching in Python
- `aceakash/string-similarity`: ★ 2.5k, MIT, score 0.124, ineligible, `other-language`, `dead`. Finds degree of similarity between two strings, based on Dice's Coefficient, which is mos…

### `2f` · Reference design: a music library manager that tags from MusicBrainz

_big, standard · python_

Why it matters: Learn import, matching-confidence and plugin design before building ours.

**Decision: REFERENCE** · `beetbox/beets` (★ 16k, MIT) · confidence 0.80 · decided by rules+llm:claude-cli

The piece is a reference design: its stated goal is to learn import, matching-confidence and plugin design before building our own (part removed by Puzzle). beetbox/beets fits best (fit 0.93, MIT, pushed 2 days ago, 821 contributors, 16k stars). Its README shows a similarity-scored import flow, and beetsplug/musicbrainz.py shows its plugin and MusicBrainz structure. Picard is a useful second source on album-oriented matching, but it is GPL-2.0, so reference is its only allowed mode.

**License consequence:** MIT (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we reference: Write our own code; do not paste or closely paraphrase the source.

**Obligations:** Clean-room: study beetbox/beets for the approach only; write our own code and do not paste or closely paraphrase it.

**Risks:**
- Known vulnerabilities (OSV): pypi:beets PYSEC-2026-2397 / CVE-2026-42052: beets has a Cross-site Scripting vulnerabilit, pypi:beets GHSA-3gxm-wfjx-m847 / CVE-2026-42052: beets has a Cross-site Scripting vulnerab
- The rules suggested depend, but depending on beets would not teach the design we want to learn.
- beets has a published XSS advisory (CVE-2026-42052) (part removed by Puzzle).
- beets is large (about 1.7 MB of source), so the reading needs to stay focused on the importer, autotagger matching and plugin system.
- Reading GPL code from Picard is fine for learning, but we must not copy it.

**Why the pick scored 0.766:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.93 | 0.35 | lexical 0.65 (matched music, tag, manag, musicbrainz, brainz); search rank #1 -&gt; 1.00; LLM 3/3: Python music library manager with built-in MusicBrainz tagging; matches the reference design directly. |
| health | 0.88 | 0.2 | last push 2d ago; 821 contributors; issues closed in ~177d (median of 11); latest release 10d ago |
| popularity | 0.75 | 0.15 | 16,087 stars, above the 5,000 floor for this size |
| adoption | 0.69 | 0.1 | 83 dependents of the PyPI package deps.dev links to it; OpenSSF scorecard 5.8/10 |
| license | 1.00 | 0.1 | MIT (permissive): Permissive: depend, copy or adapt, keeping the copyright and license notice. |
| authenticity | 1.00 | 0.1 | last 41 stars over 7.96 days (5.03/day, peak window 1.8x), 11 forks in the same feed; 0/8 sampled stargazers are new empty accounts |

**Runner-up:** `metabrainz/picard` (★ 5.4k, GPL-2.0-or-later), score 0.308

**Also considered:**
- `quodlibet/quodlibet`: ★ 1.8k, GPL-2.0-or-later, score 0.221, `gpl`, `below-floor`. Music player and music library manager for Linux, Windows, and macOS
- `Marekkon5/onetagger`: ★ 1.1k, GPL-3.0, score 0.194, `gpl`, `below-floor`. Music tagger for Windows, MacOS and Linux with Beatport, Discogs, Musicbrainz, Spotify, T…
- `chrisle/rbxport`: ★ 470, NOASSERTION, score 0.092, `license-unclear`, `below-floor`. A focused music library manager inspired by rekordbox, with USB export and PRO DJ LINK. B…
- `NickvisionApps/Tagger`: ★ 320, MIT, score 0.083, `below-floor`, `stale`. Tag your music
- `librosa/librosa`: ★ 10k, ISC, score 0.081. Python library for audio and music analysis
- `keunwoochoi/music-auto_tagging-keras`: ★ 609, MIT, score 0.033, `below-floor`, `dead`. Music auto-tagging models and trained weights in keras/theano
- `kitao/pyxel`: ★ 19k, NOASSERTION, score 0.002, `license-unclear`. A retro game engine for Python
- `Bilalh/Tagger`: ★ 183, no license, score 0.057, ineligible, `no-license`, `below-floor`, `dead`. Tagger music metadata editor which supports batch tag editing and getting tags from VGMdb

### `3a` · Pull accent colors from album artwork

_small, focused · swift_

Why it matters: Gives nodes and panels colors from their artwork.

**Decision: COPY** · `2dubu/PaletteKit` (★ 32, MIT) · confidence 0.70 · decided by rules+llm:claude-cli

PaletteKit is a Swift library that extracts palettes, dominant colors and swatches from images (fit 0.86). It is MIT licensed, was pushed 10 days ago, and has no dependencies, so it matches the job and is actively maintained. The rules don't allow depend for it, and copy is the first allowed mode. Take the extraction files (ColorHistogram, VarianceCut, ImageRasterizer, OKLab, PaletteColor) and keep the MIT notice. The runner-up DominantColor allows depend, but it has been dead for about 1,300 days and is only a generic k-means extractor. ColorCube is Objective-C and also dead.

**License consequence:** MIT (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we copy: Keep the original copyright line and license text with the copied files.

**Obligations:** Keep the original copyright line and license text with the copied files.

**Risks:**
- Below the star floor for its size class: niche, verify quality by reading it.
- PaletteKit has only 32 stars and 2 contributors, so it is young and unproven
- The whole repo is 188 KB across 52 files, so copy only the extraction subset and watch for internal cross-dependencies
- iOS 17+ and macOS 14+ minimum, plus Swift 5/6 compatibility, must fit the project's targets
- Copied code won't get upstream fixes unless we re-sync
- The MIT copyright notice must be kept

**Why the pick scored 0.468:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.86 | 0.35 | lexical 0.62 (matched color, detect, imag); search rank #3 -&gt; 0.55; LLM 3/3: Swift library extracting color palettes from images; directly matches the job. |
| health | 0.75 | 0.2 | last push 10d ago; 2 contributors; latest release 10d ago; n/a (neutral): issues |
| popularity | 0.02 | 0.15 | 32 stars, below the 500 floor for this size |
| adoption | 0.50 | 0.1 | no deps.dev record for this repo (neutral, not a penalty) |
| license | 1.00 | 0.1 | MIT (permissive): Permissive: depend, copy or adapt, keeping the copyright and license notice. |
| authenticity | 0.80 | 0.1 | stargazers not checked (under 300 stars); presumed fine |

Caveats on the pick: gate `star_floor` failed (32 stars vs 500 floor for small_focused; under 0.25x the floor, so not as a dependency); flag `below-floor`.

**Runner-up:** `indragiek/DominantColor` (★ 986, MIT), score 0.324

**Also considered:**
- `pixelogik/ColorCube`: ★ 613, MIT, score 0.346, `dead`. Dominant color extraction for iOS, macOS and Python
- `Achno/gowall`: ★ 2.3k, MIT, score 0.225. A tool to convert a Wallpaper's color scheme / palette, OCR with VLM's Traditional & Hybr…
- `lokesh/color-thief`: ★ 14k, MIT, score 0.151. Grab the color palette from an image using just Javascript. Works in the browser and in N…
- `obskyr/colorgram.py`: ★ 471, MIT, score 0.132, `below-floor`, `dead`. A Python module for extracting colors from images. Get a palette of any picture!
- `zygisS22/color-palette-extraction`: ★ 121, MIT, score 0.132, `below-floor`, `dead`. Create a color palette using median cut with Javascript
- `tj/palette`: ★ 292, no license, score 0.112, `no-license`, `below-floor`, `dead`. Node.js image color palette extraction with node-canvas
- `Boris-Em/ColorKit`: ★ 786, MIT, score 0.109, `stale`. Advanced color manipulation for iOS.
- `morawi/FashionColor-0`: ★ 43, MIT, score 0.108, `below-floor`, `dead`. Color extraction from clothing items
- `codrops/ColorExtraction`: ★ 153, no license, score 0.078, `no-license`, `below-floor`, `dead`. Creating a color palette from images in a fun way using CSS Filters and Vibrant.js
- `dqhieu/UIGradient`: ★ 271, MIT, score 0.059, `below-floor`, `dead`. A simple and powerful library for using gradient layer, image, color
- `KeplSiv/FolderForge`: ★ 121, MIT, score 0.006, `below-floor`. Open-source macOS folder customization with presets, rules, and recursive workspace styli…
- `jathu/UIImageColors`: ★ 3.3k, MIT, score 0.204, ineligible, `dead`. Fetches the most dominant and prominent colors from an image.

### `3b` · Interactive graph view of artist and sample relationships

_big, standard · swift · needs `3a`_

Why it matters: The main screen of the app; can run in a web view.

**Decision: DEPEND** · `antvis/G6` (★ 12k, MIT) · confidence 0.78 · decided by rules+llm:claude-cli

antvis/G6 is a full interactive graph framework (nodes, edges, layouts, built-in behaviors, events) that does the whole job of the relationship view. It is MIT, so it is allowed under the project's policy. Health is strong: last push 2 days ago, 231 contributors, 12.4k stars, 151 npm dependents, and no vulnerability or authenticity flags. It is JavaScript/TypeScript, so it would run in a WKWebView inside the Swift app, which the piece description allows. 3d-force-graph is a weaker fit because it is 3D-only and less suited to a readable artist and sample map.

Install: `npm i @antv/g6`

**License consequence:** MIT (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we depend: Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Obligations:** Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Risks:**
- Runs in a web view, so the Swift app needs a WKWebView bridge for data and selection events
- Latest release is 243 days old
- OpenSSF scorecard is only 4.5/10
- G6 is a large library, so bundle size in the web view may matter
- Fit score is moderate (0.57), so custom node and edge styling for artists and samples will need work

**Why the pick scored 0.366:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.57 | 0.35 | lexical 0.36 (matched graph, visualizat); search rank #2 -&gt; 0.92; LLM 1.67/3: Full interactive graph framework with nodes, edges, and behaviors; JavaScript, so a porting reference only. |
| health | 0.91 | 0.2 | last push 2d ago; 231 contributors; issues closed in ~72d (median of 8); latest release 243d ago |
| popularity | 0.70 | 0.15 | 12,430 stars, above the 5,000 floor for this size |
| adoption | 0.70 | 0.1 | 151 dependents of the npm package deps.dev links to it; OpenSSF scorecard 4.5/10 |
| license | 1.00 | 0.1 | MIT (permissive): Permissive: depend, copy or adapt, keeping the copyright and license notice. |
| authenticity | 1.00 | 0.1 | last 32 stars over 18.1 days (1.71/day, peak window 1.2x), 8 forks in the same feed; 0/8 sampled stargazers are new empty accounts |

**Runner-up:** `vasturiano/3d-force-graph` (★ 6.7k, MIT), score 0.192

**Also considered:**
- `AykutSarac/jsoncrack.com`: ★ 45k, Apache-2.0, score 0.179. ✨ Innovative and open-source visualization application that transforms various data forma…
- `eisman/neo4jd3`: ★ 1.5k, MIT, score 0.138, `below-floor`, `dead`. Neo4j graph visualization using D3.js
- `swimlane/ngx-graph`: ★ 996, MIT, score 0.135, `below-floor`. Graph visualization library for angular
- `yangcc-lab/histcite-mac`: ★ 2, MIT, score 0.111, `below-floor`. HistCite Mac: free, native macOS bibliometric analysis for Web of Science. LCS/GCS and ci…
- `dominikbraun/graph`: ★ 2.2k, Apache-2.0, score 0.082, `below-floor`, `stale`. A library for creating generic graph data structures and modifying, analyzing, and visual…
- `plotly/plotly.py`: ★ 19k, MIT, score 0.066. The interactive graphing library for Python :sparkles:
- `DeusData/codebase-memory-mcp`: ★ 50k, MIT, score 0.054. Local code intelligence for developers and AI agents. Connect code, docs and infrastructu…
- `brendangregg/FlameGraph`: ★ 20k, no license, score 0.044, `no-license`, `stale`. Stack trace visualizer
- `ShiinaLabs/wifi-lens`: ★ 137, Apache-2.0, score 0.015, `below-floor`. Native macOS Wi-Fi analyzer and network diagnostics app.

### `3c` · Auto-update a Mac app shipped outside the App Store

_big, standard · swift_

Why it matters: Signed downloads outside the App Store need a standard update path.

**Decision: DEPEND** · `sparkle-project/Sparkle` (★ 10k, NOASSERTION) · confidence 0.93 · decided by rules+llm:claude-cli

Sparkle is the standard macOS update framework for apps shipped outside the App Store. It has fit 0.90, 10,065 stars, 236 contributors, a push today and a release 2d ago, and it ships SwiftPM support, appcast generation and EdDSA signing tools. It does the whole job, so depending on it beats copying from a 1.5 MB mixed ObjC/C codebase. \[Corrected 2026-12-29: the license file is not plain BSD-2-Clause, so the license is unconfirmed; check it by hand.\] Uptick is a GPL-3.0 app rather than a library, and WinSparkle targets Windows.

Install: `.package(url: "https://github.com/sparkle-project/Sparkle", from: "<latest release tag>")`

**License consequence:** NOASSERTION (unknown; project license MIT, public). License not identified by tools (NOASSERTION): check by hand before copying; depend or reference meanwhile. If we depend: Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing. Confirm the license by hand (or with scancode) before distributing.

**Obligations:** Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing. Confirm the license by hand (or with scancode) before distributing.

**Risks:**
- License not identified by tools (NOASSERTION): confirm it by hand before distributing.
- License findings disagree (NOASSERTION, Zlib): check per-file headers.
- License detected as NOASSERTION by the API; the license-file match says BSD-2-Clause at only 0.6 confidence. Sparkle's LICENSE also bundles third-party notices, so verify by hand.
- OpenSSF scorecard is low (3.8/10).
- Requires correct EdDSA key and appcast setup, and sandboxed apps need extra configuration.
- Adds a binary framework dependency to the app bundle.

**Why the pick scored 0.632:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.90 | 0.35 | lexical 0.52 (matched maco, updat, softwar); search rank #1 -&gt; 1.00; LLM 3/3: Standard macOS update framework for non-App Store apps, with appcast-based auto-updates. |
| health | 1.00 | 0.2 | last push 0d ago; 236 contributors; issues closed in ~0d (median of 5); latest release 2d ago |
| popularity | 0.65 | 0.15 | 10,065 stars, above the 5,000 floor for this size |
| adoption | 0.35 | 0.1 | OpenSSF scorecard 3.8/10; no registry package built from this repo |
| license | 0.50 | 0.1 | NOASSERTION (unknown): License not identified by tools (NOASSERTION): check by hand before copying; depend or reference meanwhile. |
| authenticity | 1.00 | 0.1 | last 108 stars over 19.32 days (5.54/day, peak window 1.6x), 5 forks in the same feed; 1/8 sampled stargazers are new empty accounts |

Caveats on the pick: flag `license-unclear`.

**Runner-up:** `chengffei/uptick` (★ 6, GPL-3.0), score 0.156; 6 stars vs 5,000 floor for big_standard; under 0.25x the floor, so not as a dependency

**Also considered:**
- `vslavik/winsparkle`: ★ 1.5k, MIT, score 0.152, `below-floor`. App update framework for Windows, inspired by Sparkle for macOS
- `mangerlahn/Latest`: ★ 4.9k, GPL-3.0, score 0.100, `gpl`, `below-floor`. A small utility app for macOS that makes sure you know about all the latest updates to th…
- `mas-cli/mas`: ★ 12k, MIT, score 0.069. :package: Mac App Store command-line interface
- `electron-userland/electron-builder`: ★ 15k, MIT, score 0.050. A complete solution to package and build a ready for distribution Electron app with “auto…
- `fwupd/fwupd`: ★ 4.3k, LGPL-2.1, score 0.027, `below-floor`. A system daemon to allow session software to update firmware
- `sbabic/swupdate`: ★ 1.9k, GPL-2.0, score 0.025, `gpl`, `below-floor`. Software Update for Embedded Systems
- `kizitonwose/PodsUpdater`: ★ 523, MIT, score 0.023, `below-floor`, `dead`. A macOS app that helps you manage dependency releases in your Podfile.
- `MonitorControl/MonitorControl`: ★ 35k, MIT, score 0.018. 🖥 Control your display's brightness & volume on your Mac as if it was a native Apple Disp…
- `flutter/flutter`: ★ 182k, BSD-3-Clause, score 0.010. Flutter makes it easy and fast to build beautiful apps for mobile and beyond
- `iffy/electron-updater-example`: ★ 630, Unlicense, score 0.077, ineligible, `below-floor`, `dead`. A complete example showing how to use `electron-updater`

### `3d` · User-set global keyboard shortcuts in a Mac app

_small, focused · swift_

Why it matters: Bring up the app and search from anywhere.

**Decision: DEPEND** · `sindresorhus/KeyboardShortcuts` (★ 2.7k, MIT) · confidence 0.93 · decided by rules+llm:claude-cli

sindresorhus/KeyboardShortcuts does the whole job: user-customizable global shortcuts with a recorder UI (SwiftUI and Cocoa), persistence, and conflict handling. It is MIT (part removed by Puzzle). Fit is 0.94 and health is good (36 contributors, last push 95 days ago, release 3.1.0), and no flags or vulnerabilities were found. HotKey only registers hotkeys and has no user-facing recorder, and it is stale. KeyboardCowboy is a full app with an unclear license, so it is not a fit as a dependency.

Install: `.package(url: "https://github.com/sindresorhus/KeyboardShortcuts", from: "<latest release tag>")`

**License consequence:** MIT (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we depend: Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Obligations:** Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Risks:**
- OpenSSF scorecard is low (3.5/10)
- Issue closure is slow (~494d median)
- Requires macOS 10.15+
- Single-maintainer project

**Why the pick scored 0.715:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.94 | 0.35 | lexical 0.71 (matched shortcut, global, user, maco); search rank #1 -&gt; 1.00; LLM 3/3: Library for user-customizable global keyboard shortcuts in macOS apps; exact fit. |
| health | 0.84 | 0.2 | last push 95d ago; 36 contributors; issues closed in ~494d (median of 24); latest release 95d ago |
| popularity | 0.87 | 0.15 | 2,749 stars, above the 500 floor for this size |
| adoption | 0.33 | 0.1 | OpenSSF scorecard 3.5/10; no registry package built from this repo |
| license | 1.00 | 0.1 | MIT (permissive): Permissive: depend, copy or adapt, keeping the copyright and license notice. |
| authenticity | 0.80 | 0.1 | stargazer dates unavailable; 0.092 forks per star looks normal (weak check) (only 13 stars in the recent events feed) |

**Runner-up:** `soffes/HotKey` (★ 1.1k, MIT), score 0.323

**Also considered:**
- `zenangst/KeyboardCowboy`: ★ 2.3k, MIT, score 0.328, `license-unclear`. :keyboard: The missing keyboard shortcut utility for macOS
- `deseven/iCanHazShortcut`: ★ 424, Unlicense, score 0.289, `below-floor`. simple shortcut manager for macOS
- `rxhanson/Rectangle`: ★ 31k, NOASSERTION, score 0.271, `license-unclear`. Move and resize windows on macOS with keyboard shortcuts and snap areas
- `MonitorControl/MonitorControl`: ★ 35k, MIT, score 0.211. 🖥 Control your display's brightness & volume on your Mac as if it was a native Apple Disp…
- `fnesveda/ExternalDisplayBrightness`: ★ 377, MIT, score 0.107, `below-floor`, `dead`. A Mac app to control the brightness of external displays using keyboard shortcuts
- `mikusnuz/nudge`: ★ 28, MIT, score 0.106, `below-floor`. A free, open-source macOS window manager. Magnet-compatible keyboard shortcuts + drag-sna…
- `nimitbhargava/luna-screen-recorder`: ★ 4, MIT, score 0.103, `below-floor`. Screen recording your AI can read. Free, open source Mac app: press a hotkey, show the bu…
- `Wunderlandmedia/HotkeyClash`: ★ 265, GPL-2.0, score 0.101, `gpl`, `below-floor`. Find where your keyboard shortcuts clash. A free, open-source macOS menu bar app that det…
- `rahatsagor/CmdPalm`: ★ 246, AGPL-3.0, score 0.016, `gpl`, `agpl`, `below-floor`, `other-language`. See and control your Mac from iPhone, iPad or Android: screen mirroring, trackpad, keyboa…
- `keytyapp/Keyty`: ★ 284, BSD-3-Clause, score 0.015, `below-floor`. Keyty - modern open-source keyboard and mouse visualizer for macOS

### `3e` · Read what's playing in Apple Music on macOS

_small, focused · swift_

Why it matters: Highlights the current song in the graph.

**Decision: REFERENCE** · `Yvsleyen00941/Needle` (★ 5, MIT) · confidence 0.75 · decided by rules+llm:claude-cli

Needle is MIT-licensed Swift that reads the system Now Playing feed, which includes Apple Music. It does this through a small Objective-C MediaRemote bridge (Bridge/NeedleBridge.m) and a NowPlaying.swift decoder, so it fits the piece closely (fit 0.88) and is actively maintained (last push 4 days ago). The repo is about 194 KB of widget and UI code, well over the 60 KB copy limit, and it has only 5 stars. Copying or adapting a small part would be hard to maintain, so I'd use it as a reference for the MediaRemote approach and write our own code. nowplaying-cli is GPL-3.0, so it is reference-only (part removed by Puzzle).

**License consequence:** MIT (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we reference: Write our own code; do not paste or closely paraphrase the source.

**Obligations:** Clean-room: study Yvsleyen00941/Needle for the approach only; write our own code and do not paste or closely paraphrase it.

**Risks:**
- Below the star floor for its size class: niche, verify quality by reading it.
- MediaRemote is a private framework and may break with macOS updates (Needle targets macOS 26+).
- Needle has only 5 stars and a small contributor base, so it may be abandoned.
- nowplaying-cli is GPL-3.0, so we must not copy its code into the MIT project.
- Reading private APIs may not be allowed in a sandboxed or App Store build.

**Why the pick scored 0.490:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.88 | 0.35 | lexical 0.66 (matched now, play, maco, appl, music, mediaremot); search rank #9 -&gt; 0.63; LLM 3/3: Swift Mac widget showing now-playing track and artist, works with Apple Music. |
| health | 0.78 | 0.2 | last push 4d ago; 3 contributors; latest release 37d ago; n/a (neutral): issues |
| popularity | 0.02 | 0.15 | 5 stars, below the 500 floor for this size |
| adoption | 0.50 | 0.1 | no deps.dev record for this repo (neutral, not a penalty) |
| license | 1.00 | 0.1 | MIT (permissive): Permissive: depend, copy or adapt, keeping the copyright and license notice. |
| authenticity | 0.80 | 0.1 | stargazers not checked (under 300 stars); presumed fine |

Caveats on the pick: gate `star_floor` failed (5 stars vs 500 floor for small_focused; under 0.25x the floor, so not as a dependency); flag `below-floor`.

**Runner-up:** `kirtan-shah/nowplaying-cli` (★ 307, GPL-3.0), score 0.381; 307 stars vs 500 floor for small_focused

**Also considered:**
- `ozgurdesign/nowplaying-for-tidal`: ★ 31, NOASSERTION, score 0.223, `license-unclear`, `below-floor`. A Mac menu-bar app that shows the track playing in TIDAL.
- `bvrtu/bartu`: ★ 2, MIT, score 0.202, `below-floor`. A free, open-source Dynamic Island for the Mac notch: notifications, music, live activiti…
- `HarshilShah/DeckTransition`: ★ 2.2k, MIT, score 0.170, `dead`. A library to recreate the iOS Apple Music now playing transition
- `davicorreiajr/spotify-now-playing`: ★ 214, MIT, score 0.170, `below-floor`, `dead`. Spotify now playing information and control popup for macOS menu bar
- `wsmd/github-now-playing`: ★ 76, MIT, score 0.146, `below-floor`, `dead`. 🎵 Display what you're listening to right on your Github profile
- `elysia395/dsh-wallpaper-engine`: ★ 9.9k, MIT, score 0.087. 把本机 Wallpaper Engine 的壁纸搬进 DSH 网页界面：场景壁纸由内置 MIT 开源引擎 WebWallGL 实时 WebGL 渲染（粒子 / puppet 骨骼…
- `ivanvorobei/SPStorkController`: ★ 2.7k, MIT, score 0.079, `dead`. Now playing controller from Apple Music, Mail & Podcasts Apple's apps.
- `nickustinov/itsytv-macos`: ★ 677, MIT, score 0.070. The missing Apple TV remote app for macOS
- `geekau/mediastack`: ★ 1.9k, no license, score 0.027, `no-license`. The ultimate Docker Compose files and configs to build your desired media stack, quickly…
- `jonashcroft/Nowify`: ★ 274, MIT, score 0.024, `below-floor`, `stale`. A Spotify 'Now Playing' screen designed for Raspberry Pi
- `paced/now-playing`: ★ 84, MIT, score 0.227, ineligible, `below-floor`, `dead`. A macOS application for Spotify notifications and a now playing visual widget!
- `tanguyantoine/react-native-music-control`: ★ 694, MIT, score 0.163, ineligible, `dead`. Display and manage media controls on lock screen and notification center for iOS and Andr…

## Build ourselves

- **`1a` Turn a codebase into a captioned diagram walkthrough video**: write our own, after studying `tt-a1i/archify` (reference only, clean-room).
- **`1c` Record the screen with auto-zoom and export a polished demo video**: write our own, after studying `CapSoftware/Cap` (reference only, clean-room).
- **`2b` Read and write audio file tags (ID3, MP4, FLAC)**: write our own, after studying `quodlibet/mutagen` (reference only, clean-room).
- **`2d` Fingerprint audio to find where one song samples another**: write our own, after studying `dpwe/audfprint` (reference only, clean-room).
- **`2f` Reference design: a music library manager that tags from MusicBrainz**: write our own, after studying `beetbox/beets` (reference only, clean-room).
- **`3e` Read what's playing in Apple Music on macOS**: write our own, after studying `Yvsleyen00941/Needle` (reference only, clean-room).

## Risks

- **`1a`** (reference)
  - License verdict is uncertain (confidence 0.55; conflict: github-api, github-repo-field, license-file-match, manifest, readme say Apache-2.0; license-file-match says MIT; NOTICE file(s): N): confirm it by hand before copying or adapting
  - License findings disagree (Apache-2.0, MIT): check per-file headers
  - Reading the repo was incomplete (1 error(s)); evidence is partial
  - License detection confidence is only 0.55, so confirm the Apache-2.0 LICENSE file before shipping
  - The npm package has 0 dependents and may not expose the video walkthrough feature as a library API. It may be an agent-driven skill rather than a callable module
  - The repo is large (8.8 MB, 309 source files) and fast-moving, so the API could change
  - The star growth is very fast (618/day), which is unusual even though the authenticity check passed
  - Video output may need extra tooling such as a headless browser or ffmpeg, and captions may need tuning
  - no installable package was found for it: the name(s) it uses are private, unpublished or someone else's on npm
- **`1b`** (adapt)
  - Reading the repo was incomplete (1 error(s)); evidence is partial
  - The repo is a large monorepo (about 84 MB) and its scope is wider than this piece, so we should depend on only the driver or SDK we need
  - Its focus is moving toward the Cua Spaces product, which could shift the API
  - agent-desktop is a lighter, accessibility-based alternative if cua proves too heavy
  - its pypi package is not published, so it can't be installed
- **`1c`** (reference)
  - pick `CapSoftware/Cap` is AGPL-3.0: reference only, do not copy
  - runner-up `wulkano/Kap` flagged `stale`
  - Copyleft license (network copyleft): copying or adapting would make a published project carry the same license
  - License verdict is uncertain (confidence 0.55; conflict: license-file-match say AGPL-3.0; readme says MIT; GitHub said NOASSERTION, the license text matched): confirm it by hand before copying or adapting
  - License findings disagree (AGPL-3.0, MIT, NOASSERTION): check per-file headers
  - Reading the repo was incomplete (1 error(s)); evidence is partial
  - Writing our own auto-zoom and export pipeline is substantial work
  - Cap's license is flagged unclear (NOASSERTION vs AGPL-3.0 file match), so no code can be copied
  - Kap is a poor fallback: stale, no auto-zoom, and not a library
  - Screen-recording APIs differ by OS, which adds platform effort
- **`1d`** (depend)
  - MoviePy last push was 112 days ago and issues close slowly (median about 641 days)
  - Latest MoviePy release is 573 days old
  - MoviePy needs Python and ffmpeg, which may not match the project's language
  - Remotion license needs a manual check if it is reconsidered
- **`2a`** (depend)
  - pick `alastair/python-musicbrainzngs`: license not identified (NOASSERTION), confirm by hand
  - pick `alastair/python-musicbrainzngs` flagged `stale`
  - Below the star floor for its size class: niche, verify quality by reading it
  - No recent pushes: may be unmaintained; check open issues before relying on it
  - License not identified by tools (NOASSERTION): confirm it by hand before distributing
  - License findings disagree (BSD-2-Clause, NOASSERTION): check per-file headers
  - Package `musicbrainzngs` is unconfirmed: the PyPI page names no source repo, only this repo's own manifest claims the name; open the page and check it before installing (look-alike packages)
  - Stale: last push 928 days ago, so new MusicBrainz API changes may not be supported
  - No GitHub releases, and the license was flagged NOASSERTION by tooling (the read step found BSD-2-Clause)
  - Rate limiting and the required user agent must be handled by the caller
  - Sample relationships and credits need the right include parameters, and the library's XML parsing may not expose all of them
- **`2b`** (reference)
  - pick `quodlibet/mutagen` is GPL-2.0-or-later: reference only, do not copy
  - Copyleft license (strong copyleft): copying or adapting would make a published project carry the same license
  - License findings disagree (GPL-2.0, GPL-2.0-or-later): check per-file headers
  - Writing ID3, MP4 and FLAC tags ourselves is real work, and reimplementing mutagen's behavior could introduce corruption bugs in users' files
  - Reading mutagen's GPL source closely risks creating a derivative work, so write from the format specs and the API ideas rather than copying code
  - If the project later allows GPL dependencies, depending on mutagen would be much cheaper
  - tinytag has open CVEs for denial of service in its parsers, so it is a poor stopgap for reading
- **`2c`** (depend)
  - librosa is a large dependency (numpy, scipy, numba, soundfile) for a single function
  - beat_track tempo can be off by a factor of 2 (octave errors), which affects 'same tempo' matching
  - Audio decoding of compressed formats such as MP3 depends on system backends like ffmpeg or audioread
  - OpenSSF scorecard is low (3.9/10)
- **`2d`** (reference)
  - pick `dpwe/audfprint` flagged `dead`
  - runner-up `worldveil/dejavu` flagged `stale`
  - Below the star floor for its size class: niche, verify quality by reading it
  - No activity for years: treat as unmaintained
  - audfprint is unmaintained (last push ~7 years ago) and may not run on current Python/numpy
  - Both Python references target clip-to-song identification, not finding a short sample inside a transformed or pitch-shifted track, so we still have to design the core matching ourselves
  - Landmark fingerprints are fragile against pitch or tempo changes, which are common in sampling
  - soundfingerprinting is C# and less useful as a code reference, though its algorithm may still be worth reading
- **`2e`** (depend)
  - runner-up `seatgeek/thefuzz` flagged `stale`
  - RapidFuzz is a compiled C++ extension; it needs wheels or a C++17 compiler on unusual platforms
  - Requires Python 3.11 or later
  - Fuzzy scores need a tuned threshold to avoid false matches against MusicBrainz names (e.g. remixes, featured artists)
  - Issue closure is slow (~1201d median)
- **`2f`** (reference)
  - runner-up `metabrainz/picard` is GPL-2.0-or-later: reference only, do not copy
  - Known vulnerabilities (OSV): pypi:beets PYSEC-2026-2397 / CVE-2026-42052: beets has a Cross-site Scripting vulnerabilit, pypi:beets GHSA-3gxm-wfjx-m847 / CVE-2026-42052: beets has a Cross-site Scripting vulnerab
  - The rules suggested depend, but depending on beets would not teach the design we want to learn
  - beets has a published XSS advisory (CVE-2026-42052) (part removed by Puzzle)
  - beets is large (about 1.7 MB of source), so the reading needs to stay focused on the importer, autotagger matching and plugin system
  - Reading GPL code from Picard is fine for learning, but we must not copy it
- **`3a`** (copy)
  - runner-up `indragiek/DominantColor` flagged `dead`
  - Below the star floor for its size class: niche, verify quality by reading it
  - PaletteKit has only 32 stars and 2 contributors, so it is young and unproven
  - The whole repo is 188 KB across 52 files, so copy only the extraction subset and watch for internal cross-dependencies
  - iOS 17+ and macOS 14+ minimum, plus Swift 5/6 compatibility, must fit the project's targets
  - Copied code won't get upstream fixes unless we re-sync
  - The MIT copyright notice must be kept
- **`3b`** (depend)
  - Runs in a web view, so the Swift app needs a WKWebView bridge for data and selection events
  - Latest release is 243 days old
  - OpenSSF scorecard is only 4.5/10
  - G6 is a large library, so bundle size in the web view may matter
  - Fit score is moderate (0.57), so custom node and edge styling for artists and samples will need work
- **`3c`** (depend)
  - pick `sparkle-project/Sparkle`: license not identified (NOASSERTION), confirm by hand
  - runner-up `chengffei/uptick` is GPL-3.0: reference only, do not copy
  - License not identified by tools (NOASSERTION): confirm it by hand before distributing
  - License findings disagree (NOASSERTION, Zlib): check per-file headers
  - License detected as NOASSERTION by the API; the license-file match says BSD-2-Clause at only 0.6 confidence. Sparkle's LICENSE also bundles third-party notices, so verify by hand
  - OpenSSF scorecard is low (3.8/10)
  - Requires correct EdDSA key and appcast setup, and sandboxed apps need extra configuration
  - Adds a binary framework dependency to the app bundle
- **`3d`** (depend)
  - runner-up `soffes/HotKey` flagged `stale`
  - OpenSSF scorecard is low (3.5/10)
  - Issue closure is slow (~494d median)
  - Requires macOS 10.15+
  - Single-maintainer project
- **`3e`** (reference)
  - runner-up `kirtan-shah/nowplaying-cli` is GPL-3.0: reference only, do not copy
  - Below the star floor for its size class: niche, verify quality by reading it
  - MediaRemote is a private framework and may break with macOS updates (Needle targets macOS 26+)
  - Needle has only 5 stars and a small contributor base, so it may be abandoned
  - nowplaying-cli is GPL-3.0, so we must not copy its code into the MIT project
  - Reading private APIs may not be allowed in a sandboxed or App Store build

## Cost

| Stage | Searches | Core calls | Other calls | Cached | LLM calls | LLM tokens (in/out) | Seconds |
|---|---|---|---|---|---|---|---|
| pieces | 0 | 0 | 0 | 0 | 0 | 0 / 0 | 0.0 |
| search | 0 | 0 | 0 | 190 | 0 | 0 / 0 | 0.7 |
| score | 7 | 12 | 0 | 36 | 54 | 219,233 / 91,937 | 165.4 |
| read | 0 | 6 | 6 | 249 | 0 | 0 / 0 | 14.8 |
| decide | 0 | 0 | 0 | 0 | 0 | 0 / 0 | 0.0 |
| report | 0 | 0 | 0 | 0 | 0 | 0 / 0 | 0.0 |
| verify | 0 | 0 | 0 | 206 | 0 | 0 / 0 | 0.1 |
| **total** | **7** | **18** | **6** | **681** | **54** | **219,233 / 91,937** | **180.9** |

GitHub responses: 0.9 MB raw, trimmed to 184 KB before anything reached a model.

Repo reading pulled about 75,825 tokens of README/LICENSE/manifest/code into context.

## How to read this

- **depend**: install the package; **copy**: vendor the code unchanged and keep its notices; **adapt**: copy then change it, marking the changes; **reference**: study the approach, write our own (clean-room); **build**: nothing fit, write it.
- Scores are weighted sums of parts, each 0–1: fit, health, popularity, adoption, license, authenticity. Gates either remove a candidate (hard) or restrict its modes (soft). Weights live in `config/puzzle.yaml`.
- Licenses come from tools (GitHub's license field, LICENSE text fingerprints, SPDX headers), never from a model's guess. The license consequence assumes the project policy above. Not legal advice.
- Next: `ASSEMBLY.md` is the step-by-step plan for the implementing agent; `THIRD_PARTY_NOTICES.md` and `puzzle-ledger.json` record provenance; `board.html` shows this run as a puzzle board.

## Assembly check

- `1b`: depend → adapt: its pypi package is not published, so it can't be installed.
- `1a`: depend → reference: no installable package was found for it: the name(s) it uses are private, unpublished or someone else's on npm.
- All 4 pypi depend picks resolve together (35 packages, wheels only).

Details: VERIFY.md
