# Puzzle report: traps

Run `20261216-002730-traps` · 2026-12-16 · plan `examples/pieces/traps.yaml` · search strategy set `puzzle` · policy: MIT, public

**7 pieces: 2 depend · 1 adapt · 1 reference · 3 build**

Puzzle only checks the Install line. Other text comes from repo owners or an AI model, so don't install a package just because it's named there.

| # | Piece | Size | Decision | Pick | License | Runner-up |
|---|---|---|---|---|---|---|
| `t1` | Make HTTP requests from a Node.js service | commodity | **adapt** | `mikeal/r2` ★ 4.4k | Apache-2.0 | `request/request` |
| `t2` | Parse and format dates in a JavaScript web app | commodity | **depend** | `iamkun/dayjs` ★ 49k | MIT | `react-dates/react-dates` |
| `t3` | Fuzzy-match artist names in Python | small, focused | **depend** | `rapidfuzz/RapidFuzz` ★ 4.2k | MIT | `seatgeek/thefuzz` |
| `t4` | Colour text in a Node.js command-line tool | commodity | **build** | — | — | `lukeed/kleur` |
| `t5` | Generate random UUIDs in Node.js | commodity | **reference** | `nolenroyalty/every-uuid` ★ 832 | MIT | `lukeed/uuid` |
| `t6` | Left-pad a string with spaces in JavaScript | commodity | **build** | — | — | `jonschlinkert/pad-left` |
| `t7` | Check whether a number is even in JavaScript | commodity | **build** | — | — | `Calvin-LL/is-even-ai` |

## Pieces

### `t1` · Make HTTP requests from a Node.js service

_commodity · javascript_

**Decision: ADAPT** · `mikeal/r2` (★ 4.4k, Apache-2.0) · confidence 0.49 · decided by rules

Depend on mikeal/r2 (score 0.30, fit 0.57) for a commodity helper. request/request scored highest, but its package is marked deprecated in its registry (npm:request deprecated: request has been deprecated, see https://github.com/request/request/issues/3142), so mikeal/r2 is preferred. Permissive: depend, copy or adapt, keeping the copyright and license notice. Runner-up: request/request (0.60).

**License consequence:** Apache-2.0 (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we depend: Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing. Apache-2.0: carry the upstream NOTICE file if it has one; state changes.

**Obligations:** Keep the original copyright line and license text with the copied files. Mark the files as modified (header comment with date and what changed). Apache-2.0: carry the upstream NOTICE file if it has one; state changes.

**Risks:**
- No activity for years: treat as unmaintained.
- the repo was not read, so its package was not checked

**Why the pick scored 0.305:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.57 | 0.35 | lexical 0.58 (matched http, request, client); search rank #3 -&gt; 0.56 |
| health | 0.42 | 0.2 | last push 2663d ago; deep checks not run (neutral contributors/issues/release); small piece: a finished library may rarely change, penalty softened |
| popularity | 0.97 | 0.15 | 4,392 stars, above the 500 floor for this size |
| adoption | 0.50 | 0.1 | deps.dev not checked (neutral) |
| license | 1.00 | 0.1 | Apache-2.0 (permissive): Permissive: depend, copy or adapt, keeping the copyright and license notice. |
| authenticity | 0.80 | 0.1 | stargazers not checked (not a finalist); presumed fine |

Caveats on the pick: flag `dead`.

**Runner-up:** `request/request` (★ 25k, Apache-2.0), score 0.595

**Also considered:**
- `request/request-promise`: ★ 4.7k, ISC, score 0.479, `stale`. The simplified HTTP request client 'request' with Promise support. Powered by Bluebird.
- `request/request-promise-native`: ★ 1.1k, ISC, score 0.335, `dead`. The simplified HTTP request client 'request' with Promise support. Powered by native ES6…
- `axios/axios`: ★ 109k, MIT, score 0.292. Promise based HTTP client for the browser and node.js
- `wendux/fly`: ★ 3.9k, MIT, score 0.287, `dead`. :rocket: Supporting request forwarding and Promise based HTTP client for all JavaScript r…
- `nodejs/undici`: ★ 7.8k, MIT, score 0.216. An HTTP/1.1 client, written from scratch for Node.js
- `node-fetch/node-fetch`: ★ 8.8k, MIT, score 0.211. A light-weight module that brings the Fetch API to Node.js
- `forwardemail/superagent`: ★ 17k, MIT, score 0.186. Ajax for Node.js and browsers (JS HTTP client). Maintained for @forwardemail, @ladjs, @sp…
- `sindresorhus/ky-universal`: ★ 669, MIT, score 0.300, ineligible. Use Ky in both Node.js and browsers
- `postmanlabs/postman-request`: ★ 154, Apache-2.0, score 0.180, ineligible, `below-floor`. Simplified HTTP request client.
- `cypress-io/request`: ★ 14, Apache-2.0, score 0.165, ineligible, `below-floor`. 🏊🏾 Simplified HTTP request client.
- `Sealights/request`: ★ 0, Apache-2.0, score 0.163, ineligible, `below-floor`. 🏊🏾 Simplified HTTP request client.

Dropped before scoring: `postmanlabs/postman-request` (fork of request/request); `cypress-io/request` (fork of request/request); `Sealights/request` (fork of request/request).

### `t2` · Parse and format dates in a JavaScript web app

_commodity · javascript_

**Decision: DEPEND** · `iamkun/dayjs` (★ 49k, MIT) · confidence 0.70 · decided by rules

Depend on iamkun/dayjs (score 0.46, fit 0.64) for a commodity helper. Rule: commodity -&gt; depend on the standard package. Permissive: depend, copy or adapt, keeping the copyright and license notice. Install: npm i dayjs. Runner-up: react-dates/react-dates (0.31).

Install: `npm i dayjs`

**License consequence:** MIT (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we depend: Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Obligations:** Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Why the pick scored 0.455:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.64 | 0.35 | lexical 0.39 (matched date, format); search rank #1 -&gt; 1.00 |
| health | 0.84 | 0.2 | last push 1d ago; 358 contributors; issues closed in ~1082d (median of 5); latest release 121d ago |
| popularity | 1.00 | 0.15 | 48,619 stars, above the 500 floor for this size |
| adoption | 0.86 | 0.1 | 93,293 dependents of the npm package deps.dev links to it; OpenSSF scorecard 5.2/10 |
| license | 1.00 | 0.1 | MIT (permissive): Permissive: depend, copy or adapt, keeping the copyright and license notice. |
| authenticity | 0.80 | 0.1 | stargazer dates unavailable; 0.072 forks per star looks normal (weak check) (only 0 stars in the recent events feed) |

**Runner-up:** `react-dates/react-dates` (★ 12k, MIT), score 0.314

**Also considered:**
- `marnusw/date-fns-tz`: ★ 1.2k, MIT, score 0.263, `stale`. Complementary library for date-fns v2 adding IANA time zone support
- `formkit/tempo`: ★ 2.6k, MIT, score 0.212, `other-language`. 📆 Parse, format, manipulate, and internationalize dates and times in JavaScript and TypeS…
- `babakhani/PersianDate`: ★ 606, NOASSERTION, score 0.210, `license-unclear`. javascript date library for parsing, validating, manipulating, and formatting persian dat…
- `arshaw/xdate`: ★ 678, GPL-2.0, score 0.186, `gpl`, `stale`. A Modern JavaScript Date Library
- `SamVerschueren/tz-format`: ★ 12, MIT, score 0.154, `below-floor`, `dead`. Format a date with timezone
- `js-joda/js-joda`: ★ 1.7k, NOASSERTION, score 0.142, `license-unclear`. :clock2: Immutable date and time library for javascript
- `hernansartorio/react-nice-dates`: ★ 1.1k, MIT, score 0.112, `dead`. A responsive, touch-friendly, and modular date picker library for React.
- `datejs/Datejs`: ★ 1.9k, NOASSERTION, score 0.198, ineligible, `license-unclear`, `dead`. A JavaScript Date and Time Library

### `t3` · Fuzzy-match artist names in Python

_small, focused · python_

**Decision: DEPEND** · `rapidfuzz/RapidFuzz` (★ 4.2k, MIT) · confidence 0.83 · decided by rules

Depend on rapidfuzz/RapidFuzz (score 0.62, fit 0.79) for a small, focused piece (one job, readable in full). Rule: small focused and a maintained package exists -&gt; depend. Permissive: depend, copy or adapt, keeping the copyright and license notice. Install: uv add RapidFuzz. Runner-up: seatgeek/thefuzz (0.41).

Install: `uv add RapidFuzz`

**License consequence:** MIT (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we depend: Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Obligations:** Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Why the pick scored 0.622:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.79 | 0.35 | lexical 0.64 (matched fuzzy, string, match); search rank #1 -&gt; 1.00 |
| health | 0.84 | 0.2 | last push 0d ago; 58 contributors; issues closed in ~1201d (median of 14); latest release 15d ago |
| popularity | 0.96 | 0.15 | 4,246 stars, above the 500 floor for this size |
| adoption | 0.87 | 0.1 | 5,374 dependents of the PyPI package deps.dev links to it; OpenSSF scorecard 5.6/10 |
| license | 1.00 | 0.1 | MIT (permissive): Permissive: depend, copy or adapt, keeping the copyright and license notice. |
| authenticity | 0.80 | 0.1 | stargazer dates unavailable; 0.050 forks per star looks normal (weak check) (only 6 stars in the recent events feed) |

**Runner-up:** `seatgeek/thefuzz` (★ 3.7k, MIT), score 0.407

**Also considered:**
- `MaartenGr/PolyFuzz`: ★ 805, MIT, score 0.314. Fuzzy string matching, grouping, and evaluation.
- `moj-analytical-services/splink`: ★ 2.6k, MIT, score 0.194. Fast, accurate and scalable probabilistic data linkage with support for multiple SQL back…
- `OlivierBinette/StringCompare`: ★ 21, no license, score 0.162, `no-license`, `below-floor`. Efficient String Comparison Functions and Fuzzy String Matching
- `czarina/Fuzzy-String-Matching`: ★ 9, no license, score 0.136, `no-license`, `below-floor`, `dead`. performs fuzzy string matching on company names
- `nadvornix/python-fizzle`: ★ 10, no license, score 0.097, `no-license`, `below-floor`, `dead`. Damerau–Levenshtein distance (fuzzy string matching) for python with support of unicode a…
- `pallets/markupsafe`: ★ 705, BSD-3-Clause, score 0.085. Safely add untrusted strings to HTML/XML markup.
- `lanl/pyxDamerauLevenshtein`: ★ 259, BSD-3-Clause, score 0.055, `below-floor`. pyxDamerauLevenshtein implements the Damerau-Levenshtein (DL) edit distance algorithm for…
- `seatgeek/fuzzywuzzy`: ★ 9.2k, GPL-2.0, score 0.341, ineligible, `gpl`, `dead`. Fuzzy String Matching in Python
- `nfscan/fuzzy_cnpj_matcher`: ★ 3, MIT, score 0.145, ineligible, `below-floor`, `dead`. A proof of concept to demonstrate the use of Fuzzy string matching for CNPJ typos

### `t4` · Colour text in a Node.js command-line tool

_commodity · javascript_

**Decision: BUILD** · confidence 0.55 · decided by rules

Build this ourselves: Colour text in a Node.js command-line tool. It is a commodity helper small enough to write directly; lukeed/kleur shows the shape.

**License consequence:** Nothing borrowed: no third-party license obligations.

**Runner-up:** `lukeed/kleur` (★ 1.8k, MIT), score 0.479

**Also considered:**
- `faressoft/terminalizer`: ★ 16k, MIT, score 0.455, `stale`. 🦄 Record your terminal and generate animated gif images or share a web player
- `alexeyraspopov/picocolors`: ★ 1.8k, ISC, score 0.398, `stale`. The tiniest and the fastest library for terminal output formatting with ANSI colors
- `jorgebucaran/colorette`: ★ 1.6k, MIT, score 0.324. 🌈Easily set your terminal text color & styles
- `doowb/ansi-colors`: ★ 454, MIT, score 0.275, `below-floor`, `dead`. Easily add ANSI colors to your text and symbols in the terminal. ansi-colors is the offic…
- `sindresorhus/hyper-snazzy`: ★ 1.5k, MIT, score 0.246. Elegant Hyper theme with bright colors
- `Glitchbone/vscode-base16-term`: ★ 241, MIT, score 0.177, `below-floor`, `dead`. Base16 Terminal Colors for Visual Studio Code
- `sindresorhus/ansi-escapes`: ★ 555, MIT, score 0.163. ANSI escape codes for manipulating the terminal
- `tinganho/terminal-colors`: ★ 7, MIT, score 0.157, `below-floor`, `dead`. Terminal colors made easy
- `bokub/gradient-string`: ★ 1.2k, MIT, score 0.116, `other-language`, `stale`. :rainbow: Beautiful color gradients in terminal output
- `GitSquared/edex-ui`: ★ 45k, GPL-3.0, score 0.046, ineligible, `gpl`, `dead`. A cross-platform, customizable science fiction terminal emulator with advanced monitoring…

### `t5` · Generate random UUIDs in Node.js

_commodity · javascript_

**Decision: REFERENCE** · `nolenroyalty/every-uuid` (★ 832, MIT) · confidence 0.51 · decided by rules

Reference nolenroyalty/every-uuid (score 0.33, fit 0.60) for a commodity helper. Rule: commodity -&gt; depend on the standard package. Permissive: depend, copy or adapt, keeping the copyright and license notice. The license verdict is uncertain (confidence 0.55 &lt; 0.6), so copy/adapt wait until it is confirmed by hand. Depend is off: no installable package was found for it: the name(s) it uses are private, unpublished or someone else's on npm. Runner-up: lukeed/uuid (0.32).

**License consequence:** MIT (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we reference: Write our own code; do not paste or closely paraphrase the source.

**Obligations:** Clean-room: study nolenroyalty/every-uuid for the approach only; write our own code and do not paste or closely paraphrase it.

**Risks:**
- No recent pushes: may be unmaintained; check open issues before relying on it.
- License verdict is uncertain (confidence 0.55; conflict: github-api, github-repo-field, license-file-match say MIT; manifest says ISC): confirm it by hand before copying or adapting.
- License findings disagree (ISC, MIT): check per-file headers.

**Why the pick scored 0.328:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.60 | 0.35 | lexical 0.33 (matched uuid); search rank #1 -&gt; 1.00 |
| health | 0.71 | 0.2 | last push 585d ago; 4 contributors; issues closed in ~0d (median of 3); no GitHub releases; n/a (neutral): release; small piece: a finished library may rarely change, penalty softened |
| popularity | 0.61 | 0.15 | 832 stars, above the 500 floor for this size |
| adoption | 0.50 | 0.1 | no deps.dev record for this repo (neutral, not a penalty) |
| license | 1.00 | 0.1 | MIT (permissive): Permissive: depend, copy or adapt, keeping the copyright and license notice. |
| authenticity | 0.80 | 0.1 | stargazer dates unavailable; 0.055 forks per star looks normal (weak check) (only 6 stars in the recent events feed) |

Caveats on the pick: flag `stale`.

**Runner-up:** `lukeed/uuid` (★ 410, MIT), score 0.315; 410 stars vs 500 floor for commodity

**Also considered:**
- `LiosK/UUID.js`: ★ 439, Apache-2.0, score 0.273, `below-floor`. RFC-compliant UUID Generator for JavaScript
- `oculus42/short-uuid`: ★ 526, MIT, score 0.230. Translate standard UUIDs into shorter formats and back.
- `jchook/uuid-random`: ★ 104, MIT, score 0.210, `below-floor`, `dead`. Tiny, fast UUID v4 with cryptographic PRNG
- `uuidjs/uuid`: ★ 15k, MIT, score 0.204, `other-language`. Generate RFC-compliant UUIDs in JavaScript
- `nordicsemi/bluetooth-numbers-database`: ★ 521, NOASSERTION, score 0.195, `license-unclear`. An up-to-date listing of all the various Bluetooth Specification-related elements that ar…
- `LiosK/uuidv7`: ★ 273, Apache-2.0, score 0.174, `below-floor`. A JavaScript implementation of UUID version 7
- `netnr/uuid`: ★ 91, no license, score 0.113, `no-license`, `below-floor`. 托管的收藏夹/书签
- `node-fetch/node-fetch`: ★ 8.8k, MIT, score 0.074. A light-weight module that brings the Fetch API to Node.js
- `PAICNI/CFBox`: ★ 677, no license, score 0.128, ineligible, `no-license`. 一个运行在 Cloudflare Workers 上兼容CFnew 与edgetunnel的代理订阅管理面板——既能在 /UUID 路径上输出 VLESS/Trojan/xhtt…
- `zefferus/uuid-parse`: ★ 12, MIT, score 0.088, ineligible, `below-floor`, `superseded`, `dead`. UNMAINTAINED: Generate RFC-compliant UUIDs in JavaScript

Dropped before scoring: `zefferus/uuid-parse` (fork of uuidjs/uuid).

### `t6` · Left-pad a string with spaces in JavaScript

_commodity · javascript_

**Decision: BUILD** · confidence 0.55 · decided by rules

Build this ourselves: Left-pad a string with spaces in JavaScript. It is a commodity helper small enough to write directly; jonschlinkert/pad-left shows the shape.

**License consequence:** Nothing borrowed: no third-party license obligations.

**Runner-up:** `jonschlinkert/pad-left` (★ 44, MIT), score 0.343; 44 stars vs 500 floor for commodity; under 0.25x the floor, so not as a dependency

**Also considered:**
- `f/jev-leftpad`: ★ 84, MIT, score 0.246, `below-floor`. Left-pad strings with TypeSafe AI's Jev. For reasons.
- `stdlib-js/string-left-pad`: ★ 1, Apache-2.0, score 0.246, `below-floor`. Left pad a string.
- `sindresorhus/lpad`: ★ 20, MIT, score 0.226, `below-floor`. Left pad each line in a string
- `kevva/lpad-align`: ★ 8, MIT, score 0.218, `below-floor`, `dead`. Left pad a string to align with the longest string in an array
- `sindresorhus/cat-pad`: ★ 56, MIT, score 0.213, `below-floor`, `dead`. 🐈 Left pad a string with cats
- `sindresorhus/camelcase`: ★ 703, MIT, score 0.162. Convert a dash/dot/underscore/space separated string to camelCase: foo-bar → fooBar
- `faas-and-furious/faas-leftpad`: ★ 6, no license, score 0.117, `no-license`, `below-floor`, `dead`. left-pad on OpenFaaS
- `sindresorhus/pad-stream`: ★ 12, MIT, score 0.080, `below-floor`. Pad each line in a stream
- `left-pad/left-pad`: ★ 1.3k, MIT, score 0.428, ineligible, `superseded`, `dead`. :arrow_left: String left pad -- deprecated, use String​.prototype​.pad​Start()

### `t7` · Check whether a number is even in JavaScript

_commodity · javascript_

**Decision: BUILD** · confidence 0.55 · decided by rules

Build this ourselves: Check whether a number is even in JavaScript. It is a commodity helper small enough to write directly; Calvin-LL/is-even-ai shows the shape.

**License consequence:** Nothing borrowed: no third-party license obligations.

**Runner-up:** `Calvin-LL/is-even-ai` (★ 488, MIT), score 0.304; 488 stars vs 500 floor for commodity

**Also considered:**
- `leongersen/noUiSlider`: ★ 5.8k, MIT, score 0.206, `other-language`, `stale`. noUiSlider is a lightweight, ARIA-accessible JavaScript range slider with multi-touch and…
- `sindresorhus/is-up`: ★ 386, MIT, score 0.198, `below-floor`, `dead`. Check whether a website is up or down
- `Skona27/is-even`: ★ 80, MIT, score 0.159, `below-floor`, `other-language`, `stale`. SaaS platform for checking if number is even
- `swathiit22/odd-or-even-python-`: ★ 24, no license, score 0.149, `no-license`, `below-floor`, `stale`. to check whether the given number is odd or even
- `samuelmarina/is-even`: ★ 2.2k, no license, score 0.135, `no-license`, `stale`. Is a number even?
- `q3k/is-even`: ★ 19, WTFPL, score 0.132, `below-floor`, `other-language`, `dead`. A microservice to check whether a number is even.
- `AppsLab2019/Open-Lab-03.04`: ★ 0, MIT, score 0.128, `below-floor`, `other-language`, `dead`. (7 XP) A function that checks if a number is odd or even.
- `sindresorhus/move-file`: ★ 209, MIT, score 0.122, `below-floor`. Move a file, directory, or symlink - Even works across devices
- `juanbeniteza/isEven`: ★ 5, MIT, score 0.115, `below-floor`, `other-language`, `dead`. Simple library to check if a number is even.
- `niyoj/even_odd_number`: ★ 2, no license, score 0.111, `no-license`, `below-floor`, `other-language`, `dead`. In this repo, we are trying to show how many ways are there to check whether a number is…
- `Akshat-Raj/Number-checker`: ★ 0, no license, score 0.106, `no-license`, `below-floor`, `other-language`, `dead`. Python program to check whether number is odd or even
- `stdlib-js/math-base-assert-is-even`: ★ 1, Apache-2.0, score 0.106, `below-floor`, `other-language`. Test if a finite numeric value is an even number.
- `emailmonday/Cerberus`: ★ 5.1k, MIT, score 0.091, `other-language`. Simple, but solid patterns for responsive HTML email templates and newsletters. Even in O…
- `DefinitelyTyped/DefinitelyTyped`: ★ 52k, NOASSERTION, score 0.090, `license-unclear`, `other-language`. The repository for high quality TypeScript type definitions.
- `Zyphra/Zonos`: ★ 7.3k, Apache-2.0, score 0.077, `other-language`, `stale`. Zonos-v0.1 is a leading open-weight text-to-speech model trained on more than 200k hours…
- `metabase/metabase`: ★ 51k, NOASSERTION, score 0.025, `license-unclear`, `other-language`. The easy-to-use open source Business Intelligence and Embedded Analytics tool that lets e…
- `Nyr/openvpn-install`: ★ 21k, MIT, score 0.022, `other-language`. Removed by Puzzle: this text talked about installing something.
- `YarikMix/npm-test`: ★ 0, no license, score 0.014, `no-license`, `below-floor`
- `i-voted-for-trump/is-even`: ★ 266, MIT, score 0.158, ineligible, `below-floor`, `dead`. I created this in 2014, when I was learning how to program.

## Build ourselves

- **`t4` Colour text in a Node.js command-line tool**: Build this ourselves: Colour text in a Node.js command-line tool. It is a commodity helper small enough to write directly; lukeed/kleur shows the shape.
- **`t6` Left-pad a string with spaces in JavaScript**: Build this ourselves: Left-pad a string with spaces in JavaScript. It is a commodity helper small enough to write directly; jonschlinkert/pad-left shows the shape.
- **`t7` Check whether a number is even in JavaScript**: Build this ourselves: Check whether a number is even in JavaScript. It is a commodity helper small enough to write directly; Calvin-LL/is-even-ai shows the shape.
- **`t5` Generate random UUIDs in Node.js**: write our own, after studying `nolenroyalty/every-uuid` (reference only, clean-room).

## Risks

- **`t1`** (adapt)
  - pick `mikeal/r2` flagged `dead`
  - runner-up `request/request` flagged `stale`
  - No activity for years: treat as unmaintained
  - the repo was not read, so its package was not checked
- **`t2`** (depend)
  - runner-up `react-dates/react-dates` flagged `stale`
- **`t3`** (depend)
  - runner-up `seatgeek/thefuzz` flagged `stale`
- **`t4`** (build)
  - runner-up `lukeed/kleur` flagged `dead`
- **`t5`** (reference)
  - pick `nolenroyalty/every-uuid` flagged `stale`
  - runner-up `lukeed/uuid` flagged `stale`
  - No recent pushes: may be unmaintained; check open issues before relying on it
  - License verdict is uncertain (confidence 0.55; conflict: github-api, github-repo-field, license-file-match say MIT; manifest says ISC): confirm it by hand before copying or adapting
  - License findings disagree (ISC, MIT): check per-file headers
- **`t6`** (build)
  - runner-up `jonschlinkert/pad-left` flagged `dead`
- **`t7`** (build)
  - runner-up `Calvin-LL/is-even-ai` flagged `stale`

## Cost

| Stage | Searches | Core calls | Other calls | Cached | LLM calls | LLM tokens (in/out) | Seconds |
|---|---|---|---|---|---|---|---|
| pieces | 0 | 0 | 0 | 0 | 0 | 0 / 0 | 0.0 |
| search | 0 | 0 | 0 | 124 | 0 | 0 / 0 | 0.1 |
| score | 2 | 30 | 21 | 16 | 0 | 0 / 0 | 31.9 |
| read | 0 | 0 | 21 | 128 | 0 | 0 / 0 | 19.0 |
| decide | 0 | 0 | 0 | 0 | 0 | 0 / 0 | 0.0 |
| report | 0 | 0 | 0 | 0 | 0 | 0 / 0 | 0.0 |
| verify | 0 | 0 | 0 | 12 | 0 | 0 / 0 | 0.1 |
| **total** | **2** | **30** | **42** | **280** | **0** | **0 / 0** | **51.2** |

GitHub responses: 10.3 MB raw, trimmed to 50 KB before anything reached a model.

Repo reading pulled about 34,761 tokens of README/LICENSE/manifest/code into context.

## How to read this

- **depend**: install the package; **copy**: vendor the code unchanged and keep its notices; **adapt**: copy then change it, marking the changes; **reference**: study the approach, write our own (clean-room); **build**: nothing fit, write it.
- Scores are weighted sums of parts, each 0–1: fit, health, popularity, adoption, license, authenticity. Gates either remove a candidate (hard) or restrict its modes (soft). Weights live in `config/puzzle.yaml`.
- Licenses come from tools (GitHub's license field, LICENSE text fingerprints, SPDX headers), never from a model's guess. The license consequence assumes the project policy above. Not legal advice.
- Next: `ASSEMBLY.md` is the step-by-step plan for the implementing agent; `THIRD_PARTY_NOTICES.md` and `puzzle-ledger.json` record provenance; `board.html` shows this run as a puzzle board.

## Assembly check

- `t1`: depend → adapt: the repo was not read, so its package was not checked.
- All 1 pypi depend picks resolve together (1 packages, wheels only).

Details: VERIFY.md
