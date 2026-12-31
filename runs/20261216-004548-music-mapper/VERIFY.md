# Assembly check

Metadata only: nothing installed, no third-party code run (see verify.py).

## pypi: 5 depend pick(s) resolves together

Requirements: `RapidFuzz`, `librosa`, `musicbrainzngs`, `tenacity`, `tqdm`

30 packages in the resolved set (wheels only).

## Transitive licenses (deps.dev)

| Piece | Package | Version | Deps | Flagged | No license data |
|---|---|---|---|---|---|
| `musicbrainz-client` | pypi:musicbrainzngs (unconfirmed) | 0.7.1 | 0 | none | 0 |
| `tempo-detection` | pypi:librosa | 1.1.0 | 0 | none | 0 (dependency graph unavailable) |
| `fuzzy-matching` | pypi:RapidFuzz | 4.0.1 | 0 | none | 0 (dependency graph unavailable) |
| `retry-backoff` | pypi:tenacity | 9.2.1 | 0 | none | 0 |
| `progress-bar` | pypi:tqdm | 4.70.2 | 0 | none | 0 (dependency graph unavailable) |
| `graph-view` | npm:@antv/g6 | 5.1.1 | 93 | none | 0 (only the first 80 of 93 dependencies were checked) |
| `mac-ui-automation` | npm:agent-desktop | 1.4.1 | 0 | none | 0 |
| `mac-ui-automation` | cargo:agent-desktop (unconfirmed) | 0.1.3 | 0 | none | 0 |
| `programmatic-video` | npm:hyperframes | 0.10.80 | 0 | none | 0 (dependency graph unavailable) |

## Decisions changed by this check

| Piece | Before | After | Why |
|---|---|---|---|
| `screen-recorder` | depend | adapt | no installable package was found for it: the name(s) it uses are private, unpublished or someone else's on crates.io, npm |
