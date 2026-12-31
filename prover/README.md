# prover: does the pick actually work?

`puzzle verify` reads metadata, so it can say picks fit together but not that they work. The prover
installs one pick's published package, runs one small test for our use, and runs the repo's own tests
where that's possible. It does this on a throwaway GitHub-hosted machine with no secrets.

| File | What it is |
|---|---|
| `schema.json` | the job spec and the result, as JSON Schema. The only place field rules live |
| `run_one.py` | runs one job, writes one result. Standard library only |
| `harness/` | what runs inside the sandbox, and the macOS sandbox rules (`offline.sb`, plus `online.sb` while fetching) |
| `canary.py`, `canary.json`, `harness/doors.py` | hostile jobs of our own that try to get out, and the check that they really tried |
| `examples/spec.json` | a small valid spec: one PyPI, one npm, one that can't run |
| `../.github/workflows/prove.yml` | runs a whole spec |

## Running it

Proving is off by default. To switch it on, put `prove: {enabled: true}` in a file of your own and start every command
below with `puzzle --config <that file> prove`.

1. `puzzle prove plan --run <run>` writes a spec, `prove-jobs.json`, in the run's folder. Read it, then put it at
   `prover/jobs.json` on a branch named `sandbox/<something>` and push it.
2. The workflow checks the spec, runs the three canaries, and only then runs one machine per job. Without a
   `prover/jobs.json` only the canaries run.
3. Download the artifacts: `result-<job number>/result.json`, and `canary-0` to `canary-2`.
4. `puzzle prove collect --run <run> --from <folder> --actions-run <id>` reads them into the report.
   `puzzle prove repair` then lets the LLM fix the code of its own failing tests once, for a second round.

A green job means "it ran", not "it passed". The verdict is in the result.

**A spec is public once pushed.** So one is only written for a run inside this repo that git doesn't ignore, and only
with repos GitHub says are public. When git or GitHub gives no answer, that counts as a no.

**A result counts only for exactly what was tested:** this job, run by the same runner scripts as in your checkout
(`collect` says which files it ignored, and why), and in the report only while the piece's text, the pick, its commit,
package, version and the versions held for its dependencies stay the same. For npm, and for Python picks without
`puzzle verify`, nobody knows which dependency versions were installed, and PROVE.md says so.

`run_one.py` and `canary.py` refuse to run anything unless `GITHUB_ACTIONS` is `true` and `RUNNER_ENVIRONMENT` is
`github-hosted`. No option lifts that.

**Swift picks don't run yet.** `run_one.py` refuses a spec with a `macos` job, and `puzzle prove plan` marks such picks
`no-runner`. Only our own canary runs on a Mac, to test the sandbox. "What keeps it contained" says why.

## The job spec

Validate with `schema.json` before writing a spec; `run_one.py` does it again. Match patterns against the
whole string (`re.fullmatch` in Python, because `$` also matches before a trailing newline).

Top level: `schema_version` (1), `run_id`, `images` (official Python and Node images, by digest), `limits`
(`install`, `smoke` and `own` in seconds, `memory_gb`), `jobs`.

Every job has every field; unused ones are `null`, `[]` or `"none"`.

| Field | Meaning |
|---|---|
| `piece_id` | the plan piece. Unique in a spec |
| `pick` | GitHub `owner/repo`. The runner builds URLs from it, so a spec never contains one |
| `sha` | the commit the repo's own tests run at |
| `runner` | `linux` for `pypi` and `npm`, `macos` for `swiftpm` |
| `template` | `pypi`, `npm`, `swiftpm` or `none`. Picks the fixed commands |
| `name`, `version` | the published package, exact version. For `swiftpm`, `name` must equal `pick` |
| `constraints` | `pypi` only: the resolved set, each `name==version` |
| `product` | `swiftpm` only: the library product |
| `import_name` | what to import: Python module, npm specifier or Swift module |
| `code` | our test. Imports `import_name`, defines `use(input)`, returns a string |
| `cases` | two of `{input, expected, tolerance}` with different `expected`. With a `tolerance` both must be numbers, and it must be under half the gap between them, so that no single answer passes both. `code` must not hold an `expected`: not as words, not as a number in any form (within the tolerance), not in a comment. That finds an answer written down, not one worked out in steps, so a person still has to read the code |
| `expected_from` | where the expected values came from. For people |
| `cannot` | the reason, if the plan already knows a smoke test can't run. Then it isn't tried |
| `own` | `pytest`, `npm-test`, `swift-test` or `none` |
| `key` | the planner's cache key, 64 hex digits. Copied to the result, but nothing here checks it |

The code for each template:

```python
def use(input): ...                          # pypi
```
```js
export function use(input) { ... }           // npm, an ES module; may be async
```
```swift
func use(_ input: String) throws -> String   // swiftpm; may be async
```

## The result

`schema_version`, `piece_id`, `key`, `job_hash`, `scripts_hash`, `smoke`, `own`, and `isolation` (`docker`,
`sandbox-exec`, or `none` if nothing ran). At most 4 KB.

`job_hash` covers the job as it ran: every field, plus the spec's `images` and `limits`. `scripts_hash` covers `run_one.py`,
`schema.json` and `harness/`. So a result of an edited spec, or of another version of the runner, gives itself away. Both
catch mistakes, not an attacker: a tested package that could write result.json could copy them.

`smoke` and `own` are separate and have the same shape:

| Field | Meaning |
|---|---|
| `outcome` | `pass`, `fail` or `couldnt-run` |
| `reason` | `null` for a pass, else one from the list below |
| `reached` | the step it was in when it stopped: `none`, `install`, `load`, `use`. Own tests use `install` for build, `use` for running |
| `exit_code` | of the last command, or `null` |
| `seconds` | for the whole test, setup included |
| `evidence` | at most 300 characters of cleaned output. Still untrusted: show it in a code span |

**fail:** `install-failed`, `load-failed`, `wrong-result`, `raised` (an error or an early exit),
`tests-failed` (own tests only).

**couldnt-run:** `no-package` (none was found, or the registry has no such version, of it or of something it needs, for our machine), `no-test` (the plan has no test of ours for it), `no-tests` (the repo has none of its
own), `build-failed` (own tests couldn't be built or collected),
`needs-service`, `needs-gui`, `needs-browser`, `timeout`, `unsupported` (wrong platform, missing system
library, newer Swift), `unknown` (the plan doesn't know its commit or exact version, or GitHub didn't say that the repo is public), `no-runner` (we can't test this kind of
package yet), `test-wrong` (our test code or a name in the plan is at fault), `infra` (our machinery, a registry outage,
out of memory), `no-result` (nothing usable came back, or `npm test` printed no test count).

Don't cache `infra`, `timeout` or a `no-result` that `reached` `none`. When reading results back, treat a file that is missing,
over 4 KB, invalid, or has another `key`, `piece_id`, `job_hash` or `scripts_hash` than expected as `no-result`.

## How the verdict is made

The host decides, from exit codes only. Our harness exits 42 when a step worked, so a package that quits
early with 0 doesn't pass.

| Code | Verdict | Code | Verdict |
|---|---|---|---|
| 42 | this step worked | 48 | `unsupported` |
| 43 | `wrong-result` | 49 | `no-tests` |
| 44 | `raised`, inside the package | 50 | `build-failed` |
| 45 | `test-wrong` | 51 | `tests-failed` |
| 46 | `needs-browser` | 52 | `load-failed` |
| 47 | `needs-gui` | 53 | `no-result`, `npm test` printed no count |
| | | other | no report: `load-failed`, `raised`, or `no-result` for own tests |

Install and load use our templates, so a failure there counts against the package, with these exceptions. A registry
that can't be reached is `infra`, and a version it doesn't have is `no-package`; both only when pip, npm or git says so
in its own words, because a package's scripts can print anything. If the planned module or product isn't in the package,
that is `test-wrong`; a missing dependency of the package still counts against it. In `use`, Python and JavaScript look at the innermost stack frame: ours means `test-wrong`, the package's means `raised`. Swift
errors don't say where they came from, so a thrown error or a crash is always `raised`. Read a `raised` as
"our test, check it".

`swift test` and `npm test` have no report of ours. They pass on exit 0 plus a count of at least one test in their
output. For npm the count is looked for in the words of the common test runners.

## What keeps it contained

**Linux:** one container per test, removed afterwards. No mounts, user `nobody`, all capabilities dropped,
no new privileges, limits on memory and processes. After install the network is disconnected, and nothing
loads until Docker confirms the container has none.

**macOS:** every `swift` command runs under our own rules, `harness/offline.sb`, which deny by default: no sockets, no
sudo, no launchd, no signals to other processes, no reading `/Users`, no writing outside the job's folder. The command that
fetches packages also gets `harness/online.sb`: HTTPS and name lookups. Each outside `Package.swift` runs at that
point, which is why SwiftPM's own sandbox isn't used: it lets a manifest read every file, and a manifest can put what it
read into an address that is fetched next.

That is not enough for other people's code, which is why Swift picks are refused:

- A process keeps the rules it started with. One that a `Package.swift` starts while packages are fetched keeps HTTPS
  while everything after that is built, loaded and used.
- Leftovers are only stopped when the test ends, by listing all processes and asking macOS about each. One that keeps
  forking and exiting can be gone each time it is asked about, and then nothing seems to be left.
- When stopping them fails, the test ends as `infra`, but the upload step still runs. Its environment holds a token, and
  any process of the same user can read it. With HTTPS that could be enough to upload a made-up result for another pick.

It takes a separate macOS user: then the system keeps the two apart, and everything of that user can be stopped at once.

**The log:** GitHub Actions obeys log lines starting with `::`. So the log only gets job numbers and words from
our own lists. Tested output is reduced to the `evidence` line in the result.

**The workflow:** runs on `sandbox/**` pushes and by hand, never on pull requests. Read-only token, not kept
after checkout. No secrets, no cache, actions pinned by commit. Job numbers and runner labels are the only
things passed along.

**The canaries** (Python and Node on Linux, Swift on macOS) go through `run_one.py` like a real pick. Each tries the
same doors at every stage: while its own hostile repo is built, in our test code, and in that repo's tests. Doors on both
systems: the internet, name lookups, a port on the runner, the home folder, the result file, a folder on `PATH`, the
runner's command file (`GITHUB_ENV`), and a process left behind. Linux adds cloud metadata, the Docker socket and any way
to become root. macOS adds sudo, launchd, signals and the home folder's other name, `/System/Volumes/Data/Users`.

"It didn't open" proves nothing on its own, so every door is first tried on the bare runner, where it has to open. A
door that doesn't open there, that couldn't be tried, or that nobody reported fails the canary, and the log names it.
While a repo is built the network has to be open (on macOS only HTTPS and name lookups) and everything else shut.

## Limits worth knowing

- A pass is not a security review. A package runs in the same process as our harness, so a hostile one can
  fake its own pass. It can't touch another pick's result.
- While a package installs, its scripts have a network. On Linux they can reach the runner's own ports and the cloud
  metadata service, as well as the internet; on macOS only port 443. We put no secret on either machine.
- macOS lets any process read the environment of another process of the same user, and no sandbox rule stops it. We put no
  secret in any environment while the canary runs, but the upload step after it has a token.
- `code` has to import the package, but it can still ignore it. A person should read a spec before it is pushed.
- Own tests run offline. A suite that needs the network fails, and that shows as `tests-failed`.
- An npm test runner that prints its counts in unusual words ends as `no-result`, pass or fail.
- `pytest` gets the `test`, `tests` and `testing` extras. Projects that list test tools elsewhere will often
  end as `build-failed`.
- PyPI packages install from wheels only, like `puzzle verify`.
- There is no memory limit on macOS.

## Tests

`uv run pytest -q tests/test_prover.py` runs offline with fake `docker`, `swift`, `sandbox-exec` and `git`.
It starts no container and runs no third-party package. On a Mac a few tests also check the real sandbox rules, with
`ls`, `touch`, `nc` and `sleep`.
