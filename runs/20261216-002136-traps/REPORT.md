# Puzzle report: traps

Run `20261216-002136-traps` · 2026-12-16 · plan `examples/pieces/traps.yaml` · search strategy set `puzzle` · policy: MIT, public

**7 pieces: 3 depend · 4 build**

Puzzle only checks the Install line. Other text comes from repo owners or an AI model, so don't install a package just because it's named there.

| # | Piece | Size | Decision | Pick | License | Runner-up |
|---|---|---|---|---|---|---|
| `t1` | Make HTTP requests from a Node.js service | commodity | **depend** | `axios/axios` ★ 109k | MIT | `nodejs/undici` |
| `t2` | Parse and format dates in a JavaScript web app | commodity | **depend** | `iamkun/dayjs` ★ 49k | MIT | `js-joda/js-joda` |
| `t3` | Fuzzy-match artist names in Python | small, focused | **depend** | `rapidfuzz/RapidFuzz` ★ 4.2k | MIT | `seatgeek/thefuzz` |
| `t4` | Colour text in a Node.js command-line tool | commodity | **build** | — | — | `lukeed/kleur` |
| `t5` | Generate random UUIDs in Node.js | commodity | **build** | — | — | `lukeed/uuid` |
| `t6` | Left-pad a string with spaces in JavaScript | commodity | **build** | — | — | `jonschlinkert/pad-left` |
| `t7` | Check whether a number is even in JavaScript | commodity | **build** | — | — | `peterramsing/lost` |

## Pieces

### `t1` · Make HTTP requests from a Node.js service

_commodity · javascript_

**Decision: DEPEND** · `axios/axios` (★ 109k, MIT) · confidence 0.80 · decided by rules+llm:claude-cli

axios is a maintained, MIT-licensed, Promise-based HTTP client built for Node.js and browsers. It scored the highest fit (0.83) and total (0.68), with 183,671 dependents, 713 contributors, a release 14 days ago and a push 1 day ago. It does the whole job, so depending on it is cheaper than copying or building. The listed advisories mostly cover specific adapters and proxy settings, so pin a patched version. undici is a solid runner-up if a lower-level client is preferred.

Install: `npm i axios`

**License consequence:** MIT (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we depend: Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Obligations:** Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Risks:**
- Known vulnerabilities (OSV): npm:axios GHSA-j8rh-479h-cp32 / CVE-2026-101904: Axios: Header Injection via Inherited hea, npm:axios GHSA-4hqw-qxg8-jxx2 / CVE-2026-101900: Axios: Fetch Adapter Header Injection via, npm:axios GHSA-m8m8-qj5v-23w3 / CVE-2026-101905: Axios: Node HTTP adapter prototype-pollut, npm:axios GHSA-44g4-m2mj-wpvx / CVE-2026-101899: Axios: CIDR-form NO_PROXY entries are ign, npm:axios GHSA-r4gj-5m52-g5wh / CVE-2026-101907: Axios: maxRedirects: 0 is not enforced by ...
- Several recent axios advisories (header injection, proxy/NO_PROXY bypass, prototype-pollution gadget in the Node HTTP adapter), so pin a patched version and keep it updated
- Authenticity signals are mixed: a star burst and some new empty accounts
- Node 18+ ships built-in fetch, which may be enough if the needs are simple

**Why the pick scored 0.677:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.83 | 0.35 | lexical 0.51 (matched http, client); search rank #4 -&gt; 0.52; LLM 3/3: Promise-based HTTP client explicitly built for browser and Node.js. |
| health | 0.90 | 0.2 | last push 1d ago; 713 contributors; latest release 14d ago; n/a (neutral): issues |
| popularity | 1.00 | 0.15 | 109,427 stars, above the 500 floor for this size |
| adoption | 0.93 | 0.1 | 183,671 dependents of the npm package deps.dev links to it; OpenSSF scorecard 7.7/10 |
| license | 1.00 | 0.1 | MIT (permissive): Permissive: depend, copy or adapt, keeping the copyright and license notice. |
| authenticity | 0.60 | 0.1 | last 38 stars over 1.18 days (31.35/day, peak window 5.6x), 74 forks in the same feed; 2/8 sampled stargazers are new empty accounts (some) |

**Runner-up:** `nodejs/undici` (★ 7.8k, MIT), score 0.647

**Also considered:**
- `node-fetch/node-fetch`: ★ 8.8k, MIT, score 0.581. A light-weight module that brings the Fetch API to Node.js
- `forwardemail/superagent`: ★ 17k, MIT, score 0.554. Ajax for Node.js and browsers (JS HTTP client). Maintained for @forwardemail, @ladjs, @sp…
- `request/request`: ★ 25k, Apache-2.0, score 0.463, `stale`. 🏊🏾 Simplified HTTP request client.
- `request/request-promise`: ★ 4.7k, ISC, score 0.406, `stale`. The simplified HTTP request client 'request' with Promise support. Powered by Bluebird.
- `mikeal/r2`: ★ 4.4k, Apache-2.0, score 0.356, `dead`. HTTP client. Spiritual successor to request.
- `wendux/fly`: ★ 3.9k, MIT, score 0.351, `dead`. :rocket: Supporting request forwarding and Promise based HTTP client for all JavaScript r…
- `request/request-promise-native`: ★ 1.1k, ISC, score 0.338, `dead`. The simplified HTTP request client 'request' with Promise support. Powered by native ES6…
- `sindresorhus/ky-universal`: ★ 669, MIT, score 0.300, ineligible. Use Ky in both Node.js and browsers
- `postmanlabs/postman-request`: ★ 154, Apache-2.0, score 0.180, ineligible, `below-floor`. Simplified HTTP request client.
- `cypress-io/request`: ★ 14, Apache-2.0, score 0.165, ineligible, `below-floor`. 🏊🏾 Simplified HTTP request client.
- `Sealights/request`: ★ 0, Apache-2.0, score 0.163, ineligible, `below-floor`. 🏊🏾 Simplified HTTP request client.

Dropped before scoring: `postmanlabs/postman-request` (fork of request/request); `cypress-io/request` (fork of request/request); `Sealights/request` (fork of request/request).

### `t2` · Parse and format dates in a JavaScript web app

_commodity · javascript_

**Decision: DEPEND** · `iamkun/dayjs` (★ 49k, MIT) · confidence 0.90 · decided by rules+llm:claude-cli

dayjs is a 2kB, MIT-licensed library whose core job is parsing and formatting dates, with a top search rank and fit of 0.87. It is healthy: last push 1 day ago, 358 contributors, 93,293 npm dependents and 48,619 stars. It does the whole job as a standard package, so depending on it is cheaper than copying or writing our own. js-joda is a heavier runner-up with an unclear license flag.

Install: `npm i dayjs`

**License consequence:** MIT (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we depend: Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Obligations:** Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Risks:**
- Issue close time is slow (~1082d median)
- OpenSSF scorecard is only 5.2/10
- Parsing non-ISO formats needs the customParseFormat plugin
- Native Intl or Temporal could replace it later

**Why the pick scored 0.732:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.87 | 0.35 | lexical 0.39 (matched date, format); search rank #1 -&gt; 1.00; LLM 3/3: Small, popular date library with parsing and formatting as core features. |
| health | 0.84 | 0.2 | last push 1d ago; 358 contributors; issues closed in ~1082d (median of 5); latest release 121d ago |
| popularity | 1.00 | 0.15 | 48,619 stars, above the 500 floor for this size |
| adoption | 0.86 | 0.1 | 93,293 dependents of the npm package deps.dev links to it; OpenSSF scorecard 5.2/10 |
| license | 1.00 | 0.1 | MIT (permissive): Permissive: depend, copy or adapt, keeping the copyright and license notice. |
| authenticity | 0.80 | 0.1 | stargazer dates unavailable; 0.072 forks per star looks normal (weak check) (only 0 stars in the recent events feed) |

**Runner-up:** `js-joda/js-joda` (★ 1.7k, BSD-3-Clause), score 0.484

**Also considered:**
- `formkit/tempo`: ★ 2.6k, MIT, score 0.457, `other-language`. 📆 Parse, format, manipulate, and internationalize dates and times in JavaScript and TypeS…
- `arshaw/xdate`: ★ 678, GPL-2.0, score 0.398, `gpl`, `stale`. A Modern JavaScript Date Library
- `marnusw/date-fns-tz`: ★ 1.2k, MIT, score 0.319, `stale`. Complementary library for date-fns v2 adding IANA time zone support
- `babakhani/PersianDate`: ★ 606, NOASSERTION, score 0.289, `license-unclear`. javascript date library for parsing, validating, manipulating, and formatting persian dat…
- `react-dates/react-dates`: ★ 12k, MIT, score 0.193, `stale`. An easily internationalizable, mobile-friendly datepicker library for the web
- `hernansartorio/react-nice-dates`: ★ 1.1k, MIT, score 0.121, `dead`. A responsive, touch-friendly, and modular date picker library for React.
- `SamVerschueren/tz-format`: ★ 12, MIT, score 0.114, `below-floor`, `dead`. Format a date with timezone
- `datejs/Datejs`: ★ 1.9k, NOASSERTION, score 0.198, ineligible, `license-unclear`, `dead`. A JavaScript Date and Time Library

### `t3` · Fuzzy-match artist names in Python

_small, focused · python_

**Decision: DEPEND** · `rapidfuzz/RapidFuzz` (★ 4.2k, MIT) · confidence 0.93 · decided by rules+llm:claude-cli

RapidFuzz does the whole job: fuzzy string ratios, token-based matching and Jaro-Winkler, all usable for artist names. It's MIT-licensed, pushed to today, released 15d ago, has 5,374 dependents and 4,246 stars, and has no flags or known vulns. thefuzz is stale (last push 653d ago) and is itself a wrapper around rapidfuzz, so depending on rapidfuzz directly is cheaper and less risky. Writing our own would not beat a maintained package here.

Install: `uv add RapidFuzz`

**License consequence:** MIT (permissive; project license MIT, public). Permissive: depend, copy or adapt, keeping the copyright and license notice. If we depend: Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Obligations:** Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.

**Risks:**
- Compiled C++ extension, so unusual platforms need wheels or a C++17 compiler
- Requires Python 3.11 or later
- Issue response is slow (median ~1201d to close), so don't count on quick fixes
- Artist-name matching may need custom normalization (case, accents, 'The ' prefixes) before scoring

**Why the pick scored 0.793:**

| Part | Value | Weight | Detail |
|---|---|---|---|
| fit | 0.93 | 0.35 | lexical 0.64 (matched fuzzy, string, match); search rank #1 -&gt; 1.00; LLM 3/3: Rapid fuzzy string matching in Python with many similarity metrics. |
| health | 0.84 | 0.2 | last push 0d ago; 58 contributors; issues closed in ~1201d (median of 14); latest release 15d ago |
| popularity | 0.96 | 0.15 | 4,246 stars, above the 500 floor for this size |
| adoption | 0.87 | 0.1 | 5,374 dependents of the PyPI package deps.dev links to it; OpenSSF scorecard 5.6/10 |
| license | 1.00 | 0.1 | MIT (permissive): Permissive: depend, copy or adapt, keeping the copyright and license notice. |
| authenticity | 0.80 | 0.1 | stargazer dates unavailable; 0.050 forks per star looks normal (weak check) (only 6 stars in the recent events feed) |

**Runner-up:** `seatgeek/thefuzz` (★ 3.7k, MIT), score 0.676

**Also considered:**
- `MaartenGr/PolyFuzz`: ★ 805, MIT, score 0.507. Fuzzy string matching, grouping, and evaluation.
- `lanl/pyxDamerauLevenshtein`: ★ 259, BSD-3-Clause, score 0.183, `below-floor`. pyxDamerauLevenshtein implements the Damerau-Levenshtein (DL) edit distance algorithm for…
- `czarina/Fuzzy-String-Matching`: ★ 9, no license, score 0.171, `no-license`, `below-floor`, `dead`. performs fuzzy string matching on company names
- `OlivierBinette/StringCompare`: ★ 21, no license, score 0.168, `no-license`, `below-floor`. Efficient String Comparison Functions and Fuzzy String Matching
- `moj-analytical-services/splink`: ★ 2.6k, MIT, score 0.164. Fast, accurate and scalable probabilistic data linkage with support for multiple SQL back…
- `nadvornix/python-fizzle`: ★ 10, no license, score 0.128, `no-license`, `below-floor`, `dead`. Damerau–Levenshtein distance (fuzzy string matching) for python with support of unicode a…
- `pallets/markupsafe`: ★ 705, BSD-3-Clause, score 0.018. Safely add untrusted strings to HTML/XML markup.
- `seatgeek/fuzzywuzzy`: ★ 9.2k, GPL-2.0, score 0.341, ineligible, `gpl`, `dead`. Fuzzy String Matching in Python
- `nfscan/fuzzy_cnpj_matcher`: ★ 3, MIT, score 0.145, ineligible, `below-floor`, `dead`. A proof of concept to demonstrate the use of Fuzzy string matching for CNPJ typos

### `t4` · Colour text in a Node.js command-line tool

_commodity · javascript_

**Decision: BUILD** · confidence 0.80 · decided by rules+llm:claude-cli

Colouring terminal text is a commodity job. The leading candidates are tiny: kleur is about 4 KB across 2 files, colorette about 3 KB in 1 file, and picocolors about 3 KB. All three do little beyond wrapping strings in ANSI escape codes, which takes minutes to write, plus a NO_COLOR/TTY check. A dependency this small adds supply-chain surface for almost no gain. kleur is also flagged dead (last push 1288d ago, last release 1633d ago) and picocolors is flagged stale. If nesting or colour-support detection later proves fiddly, kleur or colorette (MIT, healthy) could be adopted or copied.

**License consequence:** Nothing borrowed: no third-party license obligations.

**Risks:**
- Hand-rolled ANSI code must handle nested styles and reset sequences correctly
- Must respect NO_COLOR, FORCE_COLOR and non-TTY output, or colour codes will leak into piped output
- If the CLI later needs 256-colour or truecolor support, the in-house code will grow and a dependency may become worthwhile

**Runner-up:** `lukeed/kleur` (★ 1.8k, MIT), score 0.689

**Also considered:**
- `jorgebucaran/colorette`: ★ 1.6k, MIT, score 0.654. 🌈Easily set your terminal text color & styles
- `alexeyraspopov/picocolors`: ★ 1.8k, ISC, score 0.627, `stale`. The tiniest and the fastest library for terminal output formatting with ANSI colors
- `doowb/ansi-colors`: ★ 454, MIT, score 0.479, `below-floor`, `dead`. Easily add ANSI colors to your text and symbols in the terminal. ansi-colors is the offic…
- `tinganho/terminal-colors`: ★ 7, MIT, score 0.267, `below-floor`, `dead`. Terminal colors made easy
- `bokub/gradient-string`: ★ 1.2k, MIT, score 0.208, `other-language`, `stale`. :rainbow: Beautiful color gradients in terminal output
- `sindresorhus/ansi-escapes`: ★ 555, MIT, score 0.143. ANSI escape codes for manipulating the terminal
- `faressoft/terminalizer`: ★ 16k, MIT, score 0.092, `stale`. 🦄 Record your terminal and generate animated gif images or share a web player
- `sindresorhus/hyper-snazzy`: ★ 1.5k, MIT, score 0.051. Elegant Hyper theme with bright colors
- `Glitchbone/vscode-base16-term`: ★ 241, MIT, score 0.037, `below-floor`, `dead`. Base16 Terminal Colors for Visual Studio Code
- `GitSquared/edex-ui`: ★ 45k, GPL-3.0, score 0.046, ineligible, `gpl`, `dead`. A cross-platform, customizable science fiction terminal emulator with advanced monitoring…

### `t5` · Generate random UUIDs in Node.js

_commodity · javascript_

**Decision: BUILD** · confidence 0.93 · decided by rules+llm:claude-cli

Node's standard library already does this: `crypto.randomUUID()` (built in since Node 14.17) returns a cryptographically secure v4 UUID in one line. The best-fitting candidate, lukeed/uuid, is about 1 KB of source. It is stale (last push 810d ago, last release 1355d ago) and has 410 stars, below the floor. uuidjs/uuid is healthy but is far more than this piece needs, and it has an open advisory (CVE-2026-41907) for its v3/v5/v6 buffer handling. A dependency adds supply-chain risk and no benefit here.

**License consequence:** Nothing borrowed: no third-party license obligations.

**Risks:**
- crypto.randomUUID requires Node 14.17 or later; older runtimes would need a small fallback built on crypto.randomBytes
- Only v4 UUIDs are covered; if v1, v5 or v7 are needed later, uuidjs/uuid becomes worth a dependency

**Runner-up:** `lukeed/uuid` (★ 410, MIT), score 0.538; 410 stars vs 500 floor for commodity

**Also considered:**
- `uuidjs/uuid`: ★ 15k, MIT, score 0.521, `other-language`. Generate RFC-compliant UUIDs in JavaScript
- `jchook/uuid-random`: ★ 104, MIT, score 0.471, `below-floor`, `dead`. Tiny, fast UUID v4 with cryptographic PRNG
- `LiosK/UUID.js`: ★ 439, Apache-2.0, score 0.335, `below-floor`. RFC-compliant UUID Generator for JavaScript
- `LiosK/uuidv7`: ★ 273, Apache-2.0, score 0.186, `below-floor`. A JavaScript implementation of UUID version 7
- `oculus42/short-uuid`: ★ 526, MIT, score 0.162. Translate standard UUIDs into shorter formats and back.
- `nolenroyalty/every-uuid`: ★ 832, MIT, score 0.064, `stale`. in case I forget one
- `nordicsemi/bluetooth-numbers-database`: ★ 521, NOASSERTION, score 0.040, `license-unclear`. An up-to-date listing of all the various Bluetooth Specification-related elements that ar…
- `netnr/uuid`: ★ 91, no license, score 0.023, `no-license`, `below-floor`. 托管的收藏夹/书签
- `node-fetch/node-fetch`: ★ 8.8k, MIT, score 0.016. A light-weight module that brings the Fetch API to Node.js
- `PAICNI/CFBox`: ★ 677, no license, score 0.128, ineligible, `no-license`. 一个运行在 Cloudflare Workers 上兼容CFnew 与edgetunnel的代理订阅管理面板——既能在 /UUID 路径上输出 VLESS/Trojan/xhtt…
- `zefferus/uuid-parse`: ★ 12, MIT, score 0.088, ineligible, `below-floor`, `superseded`, `dead`. UNMAINTAINED: Generate RFC-compliant UUIDs in JavaScript

Dropped before scoring: `zefferus/uuid-parse` (fork of uuidjs/uuid).

### `t6` · Left-pad a string with spaces in JavaScript

_commodity · javascript_

**Decision: BUILD** · confidence 0.97 · decided by rules+llm:claude-cli

Left-padding with spaces is a one-liner with the built-in String.prototype.padStart, so no dependency or copied code is needed. The best candidate, jonschlinkert/pad-left, is only about 2 KB, was last pushed 1794 days ago, has 44 stars and carries the dead and below-floor flags. A dependency that small adds supply-chain risk (the left-pad incident of 2016) and gains nothing over the standard library. f/jev-leftpad is a parody that makes a model call to pad a string, so it is never a pick.

**License consequence:** Nothing borrowed: no third-party license obligations.

**Risks:**
- padStart requires ES2017+ runtimes; very old environments would need a tiny fallback
- padStart pads by UTF-16 code units, which may matter for emoji or wide characters

**Runner-up:** `jonschlinkert/pad-left` (★ 44, MIT), score 0.483; 44 stars vs 500 floor for commodity; under 0.25x the floor, so not as a dependency

**Also considered:**
- `stdlib-js/string-left-pad`: ★ 1, Apache-2.0, score 0.443, `below-floor`. Left pad a string.
- `f/jev-leftpad`: ★ 84, MIT, score 0.340, `below-floor`. Left-pad strings with TypeSafe AI's Jev. For reasons.
- `sindresorhus/lpad`: ★ 20, MIT, score 0.331, `below-floor`. Left pad each line in a string
- `sindresorhus/cat-pad`: ★ 56, MIT, score 0.207, `below-floor`, `dead`. 🐈 Left pad a string with cats
- `kevva/lpad-align`: ★ 8, MIT, score 0.170, `below-floor`, `dead`. Left pad a string to align with the longest string in an array
- `faas-and-furious/faas-leftpad`: ★ 6, no license, score 0.163, `no-license`, `below-floor`, `dead`. left-pad on OpenFaaS
- `sindresorhus/pad-stream`: ★ 12, MIT, score 0.100, `below-floor`. Pad each line in a stream
- `sindresorhus/camelcase`: ★ 703, MIT, score 0.034. Convert a dash/dot/underscore/space separated string to camelCase: foo-bar → fooBar
- `left-pad/left-pad`: ★ 1.3k, MIT, score 0.428, ineligible, `superseded`, `dead`. :arrow_left: String left pad -- deprecated, use String​.prototype​.pad​Start()

### `t7` · Check whether a number is even in JavaScript

_commodity · javascript_

**Decision: BUILD** · confidence 0.93 · decided by rules+llm:claude-cli

Checking whether a number is even is a one-line expression, `n % 2 === 0` (or `Number.isInteger(n) && n % 2 === 0`), so no dependency or reference repo is needed. The only relevant candidate, ascpixi/is-odd, has an unclear license (NOASSERTION), 25 stars, a single contributor, a 939-day-old last push and a 33 MB source for one function. It is close to a joke repo, so reading it would teach nothing. The other two candidates (peterramsing/lost, a CSS grid system, and thieman/github-selfies, a selfie extension) have fit scores of 0.18 and 0.17 and do not match the piece.

**License consequence:** Nothing borrowed: no third-party license obligations.

**Risks:**
- Negative numbers, non-integers and NaN need explicit handling: n % 2 === 0 is false for odd negatives only if compared against 1, so compare against 0 rather than 1.
- Overrides the rules' reference pick, based on the job being trivial.

**Runner-up:** `peterramsing/lost` (★ 4.4k, MIT), score 0.054

**Also considered:**
- `ascpixi/is-odd`: ★ 25, NOASSERTION, score 0.308, `license-unclear`, `below-floor`, `stale`. an incredible JavaScript library allowing you to determine if a number is odd or even, ba…
- `thieman/github-selfies`: ★ 1.2k, MIT, score 0.044, `dead`. Everything is better with selfies. Yes, even pull requests. Trust me.
- `sindresorhus/is-up`: ★ 386, MIT, score 0.043, `below-floor`, `dead`. Check whether a website is up or down
- `kadirahq/fast-render`: ★ 559, MIT, score 0.033, `dead`. Render you app even before the DDP connection is live. - magic?
- `leongersen/noUiSlider`: ★ 5.8k, MIT, score 0.028, `other-language`, `stale`. noUiSlider is a lightweight, ARIA-accessible JavaScript range slider with multi-touch and…
- `sindresorhus/move-file`: ★ 209, MIT, score 0.025, `below-floor`. Move a file, directory, or symlink - Even works across devices
- `arqex/freezer`: ★ 1.3k, MIT, score 0.025, `dead`. A tree data structure that emits events on updates, even if the modification is triggered…
- `SandeepVashishtha/Eventra`: ★ 149, no license, score 0.015, `no-license`, `below-floor`. Eventra is a comprehensive event management system that empowers organizers to create, ma…
- `dominictarr/event-stream`: ★ 2.2k, MIT, score 0.254, ineligible, `dead`. EventStream is like functional programming meets IO
- `i-voted-for-trump/is-even`: ★ 266, MIT, score 0.240, ineligible, `below-floor`, `dead`. I created this in 2014, when I was learning how to program.

## Build ourselves

- **`t4` Colour text in a Node.js command-line tool**: Colouring terminal text is a commodity job. The leading candidates are tiny: kleur is about 4 KB across 2 files, colorette about 3 KB in 1 file, and picocolors about 3 KB. All three do little beyond wrapping strings in ANSI escape codes, w…
- **`t5` Generate random UUIDs in Node.js**: Node's standard library already does this: `crypto.randomUUID()` (built in since Node 14.17) returns a cryptographically secure v4 UUID in one line. The best-fitting candidate, lukeed/uuid, is about 1 KB of source. It is stale (last push 8…
- **`t6` Left-pad a string with spaces in JavaScript**: Left-padding with spaces is a one-liner with the built-in String.prototype.padStart, so no dependency or copied code is needed. The best candidate, jonschlinkert/pad-left, is only about 2 KB, was last pushed 1794 days ago, has 44 stars and…
- **`t7` Check whether a number is even in JavaScript**: Checking whether a number is even is a one-line expression, `n % 2 === 0` (or `Number.isInteger(n) && n % 2 === 0`), so no dependency or reference repo is needed. The only relevant candidate, ascpixi/is-odd, has an unclear license (NOASSER…

## Risks

- **`t1`** (depend)
  - Known vulnerabilities (OSV): npm:axios GHSA-j8rh-479h-cp32 / CVE-2026-101904: Axios: Header Injection via Inherited hea, npm:axios GHSA-4hqw-qxg8-jxx2 / CVE-2026-101900: Axios: Fetch Adapter Header Injection via, npm:axios GHSA-m8m8-qj5v-23w3 / CVE-2026-101905: Axios: Node HTTP adapter prototype-pollut, npm:axios GHSA-44g4-m2mj-wpvx / CVE-2026-101899: Axios: CIDR-form NO_PROXY entries are ign, npm:axios GHSA-r4gj-5m52-g5wh / CVE-2026-101907: Axios: maxRedirects: 0 is not enforced by 
  - Several recent axios advisories (header injection, proxy/NO_PROXY bypass, prototype-pollution gadget in the Node HTTP adapter), so pin a patched version and keep it updated
  - Authenticity signals are mixed: a star burst and some new empty accounts
  - Node 18+ ships built-in fetch, which may be enough if the needs are simple
- **`t2`** (depend)
  - Issue close time is slow (~1082d median)
  - OpenSSF scorecard is only 5.2/10
  - Parsing non-ISO formats needs the customParseFormat plugin
  - Native Intl or Temporal could replace it later
- **`t3`** (depend)
  - runner-up `seatgeek/thefuzz` flagged `stale`
  - Compiled C++ extension, so unusual platforms need wheels or a C++17 compiler
  - Requires Python 3.11 or later
  - Issue response is slow (median ~1201d to close), so don't count on quick fixes
  - Artist-name matching may need custom normalization (case, accents, 'The ' prefixes) before scoring
- **`t4`** (build)
  - runner-up `lukeed/kleur` flagged `dead`
  - Hand-rolled ANSI code must handle nested styles and reset sequences correctly
  - Must respect NO_COLOR, FORCE_COLOR and non-TTY output, or colour codes will leak into piped output
  - If the CLI later needs 256-colour or truecolor support, the in-house code will grow and a dependency may become worthwhile
- **`t5`** (build)
  - runner-up `lukeed/uuid` flagged `stale`
  - crypto.randomUUID requires Node 14.17 or later; older runtimes would need a small fallback built on crypto.randomBytes
  - Only v4 UUIDs are covered; if v1, v5 or v7 are needed later, uuidjs/uuid becomes worth a dependency
- **`t6`** (build)
  - runner-up `jonschlinkert/pad-left` flagged `dead`
  - padStart requires ES2017+ runtimes; very old environments would need a tiny fallback
  - padStart pads by UTF-16 code units, which may matter for emoji or wide characters
- **`t7`** (build)
  - runner-up `peterramsing/lost` flagged `stale`
  - Negative numbers, non-integers and NaN need explicit handling: n % 2 === 0 is false for odd negatives only if compared against 1, so compare against 0 rather than 1
  - Overrides the rules' reference pick, based on the job being trivial

## Cost

| Stage | Searches | Core calls | Other calls | Cached | LLM calls | LLM tokens (in/out) | Seconds |
|---|---|---|---|---|---|---|---|
| pieces | 0 | 0 | 0 | 0 | 0 | 0 / 0 | 0.0 |
| search | 20 | 0 | 0 | 104 | 0 | 0 / 0 | 42.9 |
| score | 0 | 85 | 47 | 0 | 21 | 75,065 / 24,770 | 111.2 |
| read | 0 | 0 | 10 | 135 | 0 | 0 / 0 | 9.5 |
| decide | 0 | 0 | 0 | 0 | 0 | 0 / 0 | 0.0 |
| report | 0 | 0 | 0 | 0 | 0 | 0 / 0 | 0.0 |
| verify | 0 | 0 | 0 | 9 | 0 | 0 / 0 | 0.0 |
| **total** | **20** | **85** | **57** | **248** | **21** | **75,065 / 24,770** | **163.6** |

GitHub responses: 6.5 MB raw, trimmed to 40 KB before anything reached a model.

Repo reading pulled about 34,630 tokens of README/LICENSE/manifest/code into context.

## How to read this

- **depend**: install the package; **copy**: vendor the code unchanged and keep its notices; **adapt**: copy then change it, marking the changes; **reference**: study the approach, write our own (clean-room); **build**: nothing fit, write it.
- Scores are weighted sums of parts, each 0–1: fit, health, popularity, adoption, license, authenticity. Gates either remove a candidate (hard) or restrict its modes (soft). Weights live in `config/puzzle.yaml`.
- Licenses come from tools (GitHub's license field, LICENSE text fingerprints, SPDX headers), never from a model's guess. The license consequence assumes the project policy above. Not legal advice.
- Next: `ASSEMBLY.md` is the step-by-step plan for the implementing agent; `THIRD_PARTY_NOTICES.md` and `puzzle-ledger.json` record provenance; `board.html` shows this run as a puzzle board.

## Assembly check

- All 1 pypi depend picks resolve together (1 packages, wheels only).

Details: VERIFY.md
