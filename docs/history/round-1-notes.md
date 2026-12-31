# Where the pipeline picked worse than the known-good answer, and why

> Round 1 (Dec 15, 2026). The three runs below were removed from the tree on Dec 16 once round 2
> replaced them; they are still in git history, e.g.
> `git show 7498beb:runs/20261215-224507-music-mapper/REPORT.md`.

Three end-to-end runs on the Music Mapper plan (`examples/plans/music-mapper.md`,
test-set plans 1–3, 15 pieces), checked with `puzzle eval-run`:

| Run | Pieces from | LLM | pick | acceptable | outranked | not-found |
|---|---|---|---|---|---|---|
| `20261215-224507-music-mapper` (this one) | LLM decompose | yes | 10 | 2 | 2 | 1 |
| `20261215-224831-music-mapper-handwritten-pieces` | `examples/pieces/music-mapper.yaml` | yes | 10 | 2 | 3 | 0 |
| `20261215-225021-music-mapper-no-llm` | handwritten | no | 8 | 1 | 5 | 1 |

Remember: 26 of the 30 test-set answers are Claude's picks from search-run-1,
not ground truth. Several "misses" below are defensible choices.

## This run (LLM decompose + LLM scoring)

**3b graph view → `antvis/G6` instead of cytoscape.js / d3 / force-graph. Outranked.**
G6 scored 0.67, cytoscape.js 0.62, sigma.js 0.60; all three got LLM fit rating 3
("direct fit"). The gap is health and popularity, not fit. G6 is a real,
maintained graph library with drag, zoom and typed edges, so this is a narrow
key more than a wrong pick. force-graph (the known-good closest to the plan's
"force-directed" wording) fell to 0.41 because it sits below the popularity
floor for a big_standard piece. *Fix it would take:* treat "within 0.08 of the
top, same fit rating" as a tie and show all of them as co-recommendations,
which the report already does as "close alternatives" but the eval does not
credit.

**3a artwork accent colours → copy `2dubu/PaletteKit` instead of color-thief /
UIImageColors / DominantColor. Outranked.** Decompose marked the piece
`language: swift, language_strict: true`, so color-thief (TypeScript, 13.7k
stars, the strongest known-good) was never eligible. Among Swift repos,
PaletteKit (32 stars, LLM fit 3) beat DominantColor (986 stars, fit 2,
flagged `dead`). UIImageColors is archived. For a Swift app, a small,
MIT, directly fitting Swift library you copy is a reasonable answer.
*What went wrong:* strict language filtering is a decompose judgement, and
here it threw away the best-known answer. Escalation does not relax language.

**3e now playing → reference `ddddxxx/LyricsX` instead of
`ungive/media-control` / `kirtan-shah/nowplaying-cli`. Not found.** The queries
("now playing", "apple music", "media remote", Swift strict) surface UI demos
and widgets. media-control is written in Perl/ObjC with no license;
nowplaying-cli is Objective-C and GPL-3.0. Strict Swift excluded both, and even
if found, both are reference-only for a public MIT project. LyricsX is a real
app that reads the current track, so "reference it" lands in the same place.
*What went wrong:* the search vocabulary misses "MediaRemote" (the private
framework name) and the language filter is too strict for a piece whose best
code is CLI tools in other languages.

**1c screen recorder, 1d programmatic video: acceptable.** ScreenToGif
(MS-PL, now treated as weak copyleft → reference) and Remotion are both on
search-run-1's list of reasonable alternatives.

## Handwritten pieces + LLM

Same 3a and 3b outcomes as above. One extra: **1b app automation → `trycua/cua`
instead of `vercel-labs/agent-desktop`** (0.80 vs 0.74; cua fit 0.93). cua is a
larger, well-maintained computer-use framework; agent-desktop is the newer,
narrower fit. Defensible either way. The handwritten piece searches
"computer use" / "desktop automation" with no platform; the LLM-written piece
says "the Mac app" and searches "macos automation" and "accessibility
automation", which lifts agent-desktop (a computer-use CLI for agents).

## No LLM (lexical fit only)

This is where the pipeline is weakest. Without the LLM fit judge, fit is
token overlap between piece text and repo description/topics/README, so:

- **2a** picks `beetbox/beets` for "MusicBrainz client": beets talks to
  MusicBrainz and is far more popular; lexical fit can't tell "uses X" from
  "is a client for X".
- **2b** picks `tinytag` (MIT) over `mutagen` (GPL). Arguably right for a
  public MIT project that wants to depend on it; the LLM run keeps mutagen as
  *reference*.
- **3a** picks `Achno/gowall` (a wallpaper tool that extracts palettes).
- **3e** picks a wallpaper engine; **1d** picks `nexu-io/html-video`;
  **3b** never surfaces the known-good libraries in the top-K after fusion.

The fit-gated combine (total = fit^1.5 × rest) protects against popular
off-topic repos when fit is good, but lexical fit is too noisy to gate on.
The no-LLM mode is useful as a fast, deterministic baseline, not as a
recommender.
