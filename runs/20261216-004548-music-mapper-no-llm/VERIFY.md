# Assembly check

Metadata only: nothing installed, no third-party code run (see verify.py).

## pypi: 4 depend pick(s) resolves together

Requirements: `RapidFuzz`, `beets`, `librosa`, `tinytag`

39 packages in the resolved set (wheels only).

## Transitive licenses (deps.dev)

| Piece | Package | Version | Deps | Flagged | No license data |
|---|---|---|---|---|---|
| `1b` | npm:agent-desktop | 1.4.1 | 0 | none | 0 |
| `1b` | cargo:agent-desktop (unconfirmed) | 0.1.3 | 0 | none | 0 |
| `2a` | pypi:beets | 2.15.0 | 19 | mutagen 1.48.1: GPL-2.0-or-later (strong_copyleft)<br>unidecode 1.4.0: GPL-2.0-or-later (strong_copyleft) | 0 |
| `2b` | pypi:tinytag | 2.3.4 | 0 | none | 0 (dependency graph unavailable) |
| `2c` | pypi:librosa | 1.1.0 | 0 | none | 0 (dependency graph unavailable) |
| `2e` | pypi:RapidFuzz | 4.0.1 | 0 | none | 0 (dependency graph unavailable) |
| `3a` | go:github.com/Achno/gowall | v0.2.5 | 0 | none | 0 (dependency graph unavailable) |
| `3b` | npm:@cosmos.gl/graph | 3.6.2 | 0 | none | 0 (dependency graph unavailable) |
| `3e` | npm:dsh-plugin-wallpaper-engine | 1.5.6 | 0 | none | 0 (dependency graph unavailable) |

## Notes

- pypi:beets is the pick for 2a, 2f: one dependency covers them

## Decisions changed by this check

| Piece | Before | After | Why |
|---|---|---|---|
| `2a` | depend | depend (review) | pulls in mutagen 1.48.1, unidecode 1.4.0 (copyleft/source-available) |
| `2f` | depend | depend (review) | pulls in mutagen 1.48.1, unidecode 1.4.0 (copyleft/source-available) |
