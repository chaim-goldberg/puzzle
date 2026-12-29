# Puzzle report: Music Mapper engine (Python)

Run `20261215-120000-music-mapper-engine` · 2026-12-15 · plan `plans/music-mapper-engine.md` · search strategy set `puzzle` · policy: MIT, public

**7 pieces: 3 depend · 1 copy · 1 adapt · 1 reference · 1 build**

Puzzle only checks the Install line. Other text comes from repo owners or an AI model, so don't install a package just because it's named there.

| # | Piece | Size | Decision | Pick | License | Runner-up |
|---|---|---|---|---|---|---|
| `musicbrainz` | Query the MusicBrainz API from Python | small, focused | **depend** | `alastair/python-musicbrainzngs` ★ 305 | BSD-2-Clause | `metabrainz/picard` |
| `tags` | Read audio file tags (ID3, MP4, FLAC) | small, focused | **copy** | `tinytag/tinytag` ★ 800 | MIT | `quodlibet/mutagen` |
| `tempo` | Detect a song's tempo (BPM) from audio | big, standard | **depend** | `librosa/librosa` ★ 10k | ISC | `aubio/aubio` |
| `fingerprint` | Fingerprint audio to find where one song samples another | big, unusual | **adapt** | `worldveil/dejavu` ★ 6.8k | MIT | `acoustid/chromaprint` |
| `sample-scoring` | Score how likely one track samples another from fingerprint matches _(central)_ | big, unusual | **build** | — | — | `sample-hunter/whosampled-ml` |
| `library-design` | Reference design: a music library manager that tags from MusicBrainz | big, standard | **reference** | `beetbox/beets` ★ 16k | MIT | `metabrainz/picard` |
| `http` | HTTP client with retries and a user agent | commodity | **depend** | `psf/requests` ★ 53k | Apache-2.0 | `encode/httpx` |

## Pieces

### `musicbrainz` · Query the MusicBrainz API from Python

_small, focused · python · needs `http`_

Why it matters: Artist, release and recording ids anchor every other lookup.

**Decision: DEPEND** · `alastair/python-musicbrainzngs` (★ 305, BSD-2-Clause) · confidence 0.75 · decided by rules+llm:claude-cli

musicbrainzngs is the standard Python binding for the MusicBrainz web service and already handles rate limiting and the XML schema. It sits below the 500-star floor for small pieces, but the floor is soft and nothing else is a library. Picard is an application, GPL, and only useful as a reference for which endpoints it calls.

Install: `uv add musicbrainzngs` (unconfirmed: the PyPI page names no source repo, only this repo's own manifest claims the name; open the page and check it before installing)

**License consequence:** GitHub reports NOASSERTION; the COPYING file matches BSD-2-Clause and one file carries an ISC header. Both are permissive, so depending on it is fine; record both.

**Obligations:** Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Risks:**
- GitHub could not identify the license (NOASSERTION); resolved from the COPYING text at 0.9 confidence.
- 305 stars, below the 500 floor for small pieces.

**Why the pick scored 0.722:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.91 | 0.35 | query words in name/description/topics; fused rank 1 |
| health | 0.55 | 0.2 | last push 43 days ago |
| popularity | 0.42 | 0.15 | 305 stars vs floor 500 |
| adoption | 0.70 | 0.1 | deps.dev dependents |
| license | 0.70 | 0.1 | NOASSERTION (unknown) vs MIT/public policy |
| authenticity | 0.90 | 0.1 | no star bursts in sampled stargazers |

Caveats on the pick: gate `star_floor` failed (305 stars &lt; 500 floor for small_focused); flag `below-floor`.

**Runner-up:** `metabrainz/picard` (★ 4.3k, GPL-2.0), score 0.673; GPL-2.0 with a public project: reference only

**Also considered:**
- `beetbox/beets`: ★ 16k, MIT, score 0.758. music library manager and MusicBrainz tagger

### `tags` · Read audio file tags (ID3, MP4, FLAC)

_small, focused · python_

Why it matters: Local files are matched to MusicBrainz by their tags.

**Decision: COPY** · `tinytag/tinytag` (★ 800, MIT) · confidence 0.70 · decided by rules+llm:claude-cli

We only need to read tags. tinytag is pure Python, has no dependencies and its reader fits in one 48 KB module, small enough to read in full and vendor unchanged. mutagen is the more complete library and also writes tags, but it is GPL-2.0, which a public MIT project cannot copy or link without becoming GPL.

**License consequence:** MIT: copying is fine as long as tinytag's copyright line and license text travel with the copied file.

**Obligations:** Keep the original copyright line and license text with the copied files.

**Risks:**
- Read-only: if writing tags becomes a requirement, revisit (mutagen is GPL; mediafile wraps mutagen).

**Why the pick scored 0.803:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.80 | 0.35 | query words in name/description/topics; fused rank 1 |
| health | 0.85 | 0.2 | last push 70 days ago |
| popularity | 0.62 | 0.15 | 800 stars vs floor 500 |
| adoption | 0.65 | 0.1 | deps.dev dependents |
| license | 1.00 | 0.1 | MIT (permissive) vs MIT/public policy |
| authenticity | 0.95 | 0.1 | no star bursts in sampled stargazers |

**Runner-up:** `quodlibet/mutagen` (★ 2.0k, GPL-2.0), score 0.804; GPL-2.0 with a public project: reference only

**Also considered:**
- `beetbox/mediafile`: ★ 120, MIT, score 0.691, `wraps-mutagen`. A simple interface to the metadata tags for many audio file formats

### `tempo` · Detect a song's tempo (BPM) from audio

_big, standard · python_

Why it matters: Tempo narrows sample candidates and drives the visual rhythm of the map.

**Decision: DEPEND** · `librosa/librosa` (★ 10k, ISC) · confidence 0.88 · decided by rules+llm:claude-cli

Tempo estimation is a solved problem with an obvious leader. librosa.beat.beat_track and librosa.feature.tempo are well documented, ISC licensed and widely used. aubio is faster and its onset detector is excellent, but it is GPL-3.0, so in a public MIT project it is reference only.

Install: `uv add librosa`

**License consequence:** ISC (permissive) as a dependency: list it in THIRD_PARTY_NOTICES.

**Obligations:** Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Risks:**
- Heavy dependency tree (numpy, scipy, numba, soundfile).
- Runner-up aubio is GPL-3.0: do not copy from it.

**Why the pick scored 0.895:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.84 | 0.35 | query words in name/description/topics; fused rank 1 |
| health | 0.91 | 0.2 | last push 14 days ago |
| popularity | 0.86 | 0.15 | 10,100 stars vs floor 5,000 |
| adoption | 0.95 | 0.1 | deps.dev dependents |
| license | 1.00 | 0.1 | ISC (permissive) vs MIT/public policy |
| authenticity | 0.95 | 0.1 | no star bursts in sampled stargazers |

**Runner-up:** `aubio/aubio` (★ 3.8k, GPL-3.0), score 0.716; GPL-3.0 with a public project: reference only; 3,800 stars &lt; 5,000 floor for big_standard

**Also considered:**
- `MTG/essentia`: ★ 3.8k, AGPL-3.0, score 0.677. C++ library for audio and music analysis, description and synthesis, including Python bin…
- `CPJKU/madmom`: ★ 1.5k, NOASSERTION, score 0.616, `stale`. Python audio and music signal processing library

### `fingerprint` · Fingerprint audio to find where one song samples another

_big, unusual · python_

Why it matters: Sample detection is the heart of the map; fingerprints are its raw signal.

**Decision: ADAPT** · `worldveil/dejavu` (★ 6.8k, MIT) · confidence 0.62 · decided by rules+llm:claude-cli

dejavu's spectrogram peak finding and hash generation (dejavu/logic/fingerprint.py, about 200 lines) are exactly the Shazam-style landmark fingerprints sample detection needs. The rest of the repo does not fit: it is tied to MySQL/Postgres and has not been pushed since 2020. Adapt the fingerprint module to our SQLite store and current numpy/scipy; keep the matching logic. chromaprint is maintained but produces whole-track fingerprints that cannot localise a sample inside a song.

**License consequence:** MIT: adapted files keep Will Drevo's copyright line and the MIT text, plus a header saying what we changed.

**Obligations:** Keep the original copyright line and license text with the copied files. Mark the files as modified (header comment with date and what changed).

**Risks:**
- Stale: last push June 2020; scipy and numpy APIs have moved.
- Hashing parameters are tuned for full-song lookup; samples are short and may be pitched or time-stretched.

**Why the pick scored 0.723:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.90 | 0.35 | query words in name/description/topics; fused rank 1 |
| health | 0.25 | 0.2 | last push 2003 days ago |
| popularity | 0.72 | 0.15 | 6,800 stars vs floor 5,000 |
| adoption | 0.60 | 0.1 | deps.dev dependents |
| license | 1.00 | 0.1 | MIT (permissive) vs MIT/public policy |
| authenticity | 0.90 | 0.1 | no star bursts in sampled stargazers |

Caveats on the pick: flag `stale`.

**Runner-up:** `acoustid/chromaprint` (★ 1.4k, LGPL-2.1), score 0.730; 1,400 stars &lt; 5,000 floor for big_unusual; LGPL-2.1: depend or reference

**Also considered:**
- `itspoma/audio-fingerprint-identifying-python`: ★ 900, no license, score 0.457, `no-license`, `stale`. Audio fingerprinting and identification in Python (Shazam-like)

Dropped before scoring: `someone/dejavu` (fork of worldveil/dejavu (replaced by parent)).

### `sample-scoring` · Score how likely one track samples another from fingerprint matches

_big, unusual · python · needs `fingerprint`, `tempo`, `musicbrainz` · central piece_

Why it matters: The novel part of Music Mapper: turning raw matches into a confident sample relation.

**Decision: BUILD** · confidence 0.80 · decided by rules

Nothing found does this. The best match (fit 0.31, under the 0.35 threshold) has no license, a suspicious one-week star burst and no scoring code in it; acoss is AGPL and benchmarks cover songs rather than samples. This is the novel core of Music Mapper, so we write it: combine fingerprint offset agreement, tempo ratio and MusicBrainz release dates into a calibrated score.

**License consequence:** Our own code under the project license (MIT).

**Risks:**
- Top candidate shows a star burst (14x the median weekly rate): treat its claims with suspicion.
- No ground truth yet: needs a small labelled set of known samples.

**Runner-up:** `sample-hunter/whosampled-ml` (★ 2.1k, no license), score 0.339; no license: all rights reserved; 2,100 stars &lt; 5,000 floor for big_unusual

**Also considered:**
- `furkanyesiler/acoss`: ★ 110, AGPL-3.0, score 0.283, `stale`. Audio cover song similarity benchmark and feature extraction

### `library-design` · Reference design: a music library manager that tags from MusicBrainz

_big, standard · python · needs `musicbrainz`, `tags`_

Why it matters: How mature tools match files to releases (distance weighting, candidate ranking).

**Decision: REFERENCE** · `beetbox/beets` (★ 16k, MIT) · confidence 0.70 · decided by rules+llm:claude-cli

We want beets' approach, not beets: its autotagger ranks MusicBrainz candidates by a weighted distance over title, artist, track count and duration, and recommends only above a confidence gap. The application itself (importer, plugin system, its own database) is far larger than what Music Mapper needs. Study beets/autotag/ and write a small matcher of our own.

**License consequence:** Reference only: no code is copied, so no notice is required. MIT would allow copying later if we change our minds.

**Obligations:** Clean-room: study beetbox/beets for the approach only; write our own code and do not paste or closely paraphrase it.

**Risks:**
- Clean-room: do not paste or closely paraphrase beets' distance code.

**Why the pick scored 0.911:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.88 | 0.35 | query words in name/description/topics; fused rank 1 |
| health | 0.93 | 0.2 | last push 14 days ago |
| popularity | 0.95 | 0.15 | 16,100 stars vs floor 5,000 |
| adoption | 0.80 | 0.1 | deps.dev dependents |
| license | 1.00 | 0.1 | MIT (permissive) vs MIT/public policy |
| authenticity | 0.95 | 0.1 | no star bursts in sampled stargazers |

Caveats on the pick: flag `app-not-library`.

**Runner-up:** `metabrainz/picard` (★ 4.3k, GPL-2.0), score 0.722; GPL-2.0 with a public project: reference only; 4,300 stars &lt; 5,000 floor for big_standard

### `http` · HTTP client with retries and a user agent

_commodity · python_

Why it matters: MusicBrainz and cover-art calls need polite, retried HTTP.

**Decision: DEPEND** · `psf/requests` (★ 53k, Apache-2.0) · confidence 0.90 · decided by rules+llm:claude-cli

A commodity helper: the obvious library does it. requests is the most adopted Python HTTP client and supports retries through urllib3's Retry adapter, which is all MusicBrainz's one-request-per-second etiquette needs. httpx is a close second and would matter only if we go async.

Install: `uv add requests`

**License consequence:** Apache-2.0 as a dependency: list it in THIRD_PARTY_NOTICES and carry its NOTICE file if we ship a bundled build.

**Obligations:** Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing. Apache-2.0: carry the upstream NOTICE file if it has one; state changes.

**Why the pick scored 0.904:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.82 | 0.35 | query words in name/description/topics; fused rank 1 |
| health | 0.86 | 0.2 | last push 14 days ago |
| popularity | 1.00 | 0.15 | 53,200 stars vs floor 500 |
| adoption | 1.00 | 0.1 | deps.dev dependents |
| license | 1.00 | 0.1 | Apache-2.0 (permissive) vs MIT/public policy |
| authenticity | 0.95 | 0.1 | no star bursts in sampled stargazers |

**Runner-up:** `encode/httpx` (★ 14k, BSD-3-Clause), score 0.878

## Build ourselves

- **`sample-scoring` Score how likely one track samples another from fingerprint matches** (central): Nothing found does this. The best match (fit 0.31, under the 0.35 threshold) has no license, a suspicious one-week star burst and no scoring code in it; acoss is AGPL and benchmarks cover songs rather than samples. This is the novel core o…
- **`library-design` Reference design: a music library manager that tags from MusicBrainz**: write our own, after studying `beetbox/beets` (reference only, clean-room).

## Risks

- **`musicbrainz`** (depend)
  - runner-up `metabrainz/picard` is GPL-2.0: reference only, do not copy
  - GitHub could not identify the license (NOASSERTION); resolved from the COPYING text at 0.9 confidence
  - 305 stars, below the 500 floor for small pieces
- **`tags`** (copy)
  - runner-up `quodlibet/mutagen` is GPL-2.0: reference only, do not copy
  - Read-only: if writing tags becomes a requirement, revisit (mutagen is GPL; mediafile wraps mutagen)
- **`tempo`** (depend)
  - runner-up `aubio/aubio` is GPL-3.0: reference only, do not copy
  - Heavy dependency tree (numpy, scipy, numba, soundfile)
  - Runner-up aubio is GPL-3.0: do not copy from it
- **`fingerprint`** (adapt)
  - pick `worldveil/dejavu` flagged `stale`
  - Stale: last push June 2020; scipy and numpy APIs have moved
  - Hashing parameters are tuned for full-song lookup; samples are short and may be pitched or time-stretched
- **`sample-scoring`** (build)
  - runner-up `sample-hunter/whosampled-ml` has no license: reference only
  - runner-up `sample-hunter/whosampled-ml` flagged `star-burst`
  - Top candidate shows a star burst (14x the median weekly rate): treat its claims with suspicion
  - No ground truth yet: needs a small labelled set of known samples
- **`library-design`** (reference)
  - runner-up `metabrainz/picard` is GPL-2.0: reference only, do not copy
  - Clean-room: do not paste or closely paraphrase beets' distance code

## Cost

| Stage | Searches | Core calls | Other calls | Cached | LLM calls | LLM tokens (in/out) | Seconds |
|---|---|---|---|---|---|---|---|
| search | 24 | 0 | 0 | 3 | 0 | 0 / 0 | 58.2 |
| score | 0 | 41 | 12 | 6 | 7 | 24,100 / 2,900 | 71.5 |
| read | 0 | 62 | 0 | 4 | 0 | 0 / 0 | 44.0 |
| decide | 0 | 0 | 0 | 0 | 7 | 31,500 / 4,200 | 96.3 |
| report | 0 | 0 | 0 | 0 | 0 | 0 / 0 | 0.0 |
| **total** | **24** | **103** | **12** | **13** | **14** | **55,600 / 7,100** | **270.0** |

GitHub responses: 2.7 MB raw, trimmed to 138 KB before anything reached a model.

Repo reading pulled about 35,000 tokens of README/LICENSE/manifest/code into context.

## How to read this

- **depend**: install the package; **copy**: vendor the code unchanged and keep its notices; **adapt**: copy then change it, marking the changes; **reference**: study the approach, write our own (clean-room); **build**: nothing fit, write it.
- Scores are weighted sums of parts, each 0–1: fit, health, popularity, adoption, license, authenticity. Gates either remove a candidate (hard) or restrict its modes (soft). Weights live in `config/puzzle.yaml`.
- Licenses come from tools (GitHub's license field, LICENSE text fingerprints, SPDX headers), never from a model's guess. The license consequence assumes the project policy above. Not legal advice.
- Next: `ASSEMBLY.md` is the step-by-step plan for the implementing agent; `THIRD_PARTY_NOTICES.md` and `puzzle-ledger.json` record provenance; `board.html` shows this run as a puzzle board.
