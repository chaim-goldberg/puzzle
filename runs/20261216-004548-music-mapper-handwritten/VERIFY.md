# Assembly check

Metadata only: nothing installed, no third-party code run (see verify.py).

## pypi: 4 depend pick(s) resolves together

Requirements: `RapidFuzz`, `librosa`, `moviepy`, `musicbrainzngs`

35 packages in the resolved set (wheels only).

## Transitive licenses (deps.dev)

| Piece | Package | Version | Deps | Flagged | No license data |
|---|---|---|---|---|---|
| `1d` | pypi:moviepy | 2.2.1 | 8 | none | 0 |
| `2a` | pypi:musicbrainzngs | 0.7.1 | 0 | none | 0 |
| `2c` | pypi:librosa | 1.1.0 | 0 | none | 0 (dependency graph unavailable) |
| `2e` | pypi:RapidFuzz | 3.14.7 | 0 | none | 0 |

## Decisions changed by this check

| Piece | Before | After | Why |
|---|---|---|---|
| `1b` | depend | adapt | pypi package `cua-workspace` is not published, so it can't be installed |
