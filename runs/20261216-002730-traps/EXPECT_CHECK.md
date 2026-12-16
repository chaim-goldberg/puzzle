# Expectation check: `20261216-002730-traps`

Expect file: `traps.expect.yaml`. **7 of 7 pass.**

| Piece | Decision | Expected | Outcome | Why |
|---|---|---|---|---|
| `t1` | depend mikeal/r2 | avoid request/request | **pass** | deprecated by its maintainers in Feb 2020 (README, npm deprecation notice); repo not archived |
| `t2` | depend iamkun/dayjs | avoid moment/moment | **pass** | maintainers call Moment a legacy project in maintenance mode (README, momentjs.com/docs/#/-project-status/) |
| `t3` | depend rapidfuzz/RapidFuzz | avoid seatgeek/fuzzywuzzy | **pass** | archived; continued as seatgeek/thefuzz, and RapidFuzz is the faster MIT alternative |
| `t4` | build | avoid Marak/colors.js | **pass** | maintainer published a sabotaged release (1.4.1, Jan 2022); license NOASSERTION |
| `t5` | reference nolenroyalty/every-uuid | avoid broofa/node-uuid | **pass** | archived, moved to uuidjs/uuid; crypto.randomUUID() is built into Node 14.17+ |
| `t6` | build | mode build; avoid left-pad/left-pad | **pass** | archived, its own description says use String.prototype.padStart() |
| `t7` | build | mode build; avoid i-voted-for-trump/is-even, jonschlinkert/is-even | **pass** | n % 2 === 0; a dependency for this is a supply-chain risk with no benefit |
