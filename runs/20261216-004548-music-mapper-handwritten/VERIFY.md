# Assembly check

Metadata only: nothing installed, no third-party code run (see verify.py).

## pypi: 4 depend pick(s) resolves together

Requirements: `RapidFuzz`, `librosa`, `moviepy`, `musicbrainzngs`

35 packages in the resolved set (wheels only).

## Transitive licenses (deps.dev)

| Piece | Package | Version | Deps | Flagged | No license data |
|---|---|---|---|---|---|
| `1d` | pypi:moviepy | 2.2.1 | 8 | none | 0 |
| `2a` | pypi:musicbrainzngs (unconfirmed) | 0.7.1 | 0 | none | 0 |
| `2c` | pypi:librosa | 1.1.0 | 0 | none | 0 (dependency graph unavailable) |
| `2e` | pypi:RapidFuzz | 4.0.1 | 0 | none | 0 (dependency graph unavailable) |
| `3b` | npm:@antv/g6 | 5.1.1 | 93 | none | 0 (only the first 80 of 93 dependencies were checked) |

## Decisions changed by this check

| Piece | Before | After | Why |
|---|---|---|---|
| `1b` | depend | adapt | pypi package `cua-workspace` is not published, so it can't be installed |
| `1a` | depend | reference | no installable package was found for it: the name(s) it uses are private, unpublished or someone else's on npm |
