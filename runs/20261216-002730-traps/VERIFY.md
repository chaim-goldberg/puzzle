# Assembly check

Metadata only: nothing installed, no third-party code run (see verify.py).

## pypi: 1 depend pick(s) resolves together

Requirements: `RapidFuzz`

1 packages in the resolved set (wheels only).

## Transitive licenses (deps.dev)

| Piece | Package | Version | Deps | Flagged | No license data |
|---|---|---|---|---|---|
| `t2` | npm:dayjs | 1.11.23 | 0 | none | 0 |
| `t3` | pypi:RapidFuzz | 3.14.7 | 0 | none | 0 |
| `t5` | npm:every-uuid | - | 0 | none | 0 (not published on the npm registry) |

## Decisions changed by this check

| Piece | Before | After | Why |
|---|---|---|---|
| `t5` | depend | reference | npm package `every-uuid` is not published, so it can't be installed |
