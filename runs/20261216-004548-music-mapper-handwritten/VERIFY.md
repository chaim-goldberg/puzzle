# Assembly check

Metadata only: nothing installed, no third-party code run (see verify.py).

## pypi: 5 depend pick(s) does NOT resolve

Requirements: `RapidFuzz`, `cua-workspace`, `librosa`, `moviepy`, `musicbrainzngs`

```
error: No solution found when resolving dependencies
  cause: Because cua-workspace was not found in the package registry and you require cua-workspace, we can conclude that your requirements are unsatisfiable.
```

## Transitive licenses (deps.dev)

| Piece | Package | Version | Deps | Flagged | No license data |
|---|---|---|---|---|---|
| `1b` | pypi:cua-workspace | - | 0 | none | 0 (package not on deps.dev) |
| `1d` | pypi:moviepy | 2.2.1 | 8 | none | 0 |
| `2a` | pypi:musicbrainzngs | 0.7.1 | 0 | none | 0 |
| `2c` | pypi:librosa | 1.1.0 | 0 | none | 0 (dependency graph unavailable) |
| `2e` | pypi:RapidFuzz | 3.14.7 | 0 | none | 0 |
