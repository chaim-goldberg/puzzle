# prover: does the pick actually work?

`puzzle verify` reads metadata, so it can say picks fit together but not that they work. The prover
installs one pick's published package, runs one small test for our use, and runs the repo's own tests
where that's possible. It does this on a throwaway GitHub-hosted machine with no secrets.

| File | What it is |
|---|---|
| `schema.json` | the job spec and the result, as JSON Schema. The only place field rules live |
| `run_one.py` | runs one job, writes one result. Standard library only |
| `harness/` | what runs inside the sandbox, and the macOS sandbox profile |
| `canary.json` | hostile jobs of our own, one per OS, that try to get out |
| `examples/spec.json` | a small valid spec: one PyPI, one npm, one Swift, one that can't run |
| `../.github/workflows/prove.yml` | runs a whole spec |

## Running it

1. `puzzle prove plan --run <run>` writes a spec, `prove-jobs.json`, in the run's folder. Read it, then put it at
   `prover/jobs.json` on a branch named `sandbox/<something>` and push it.
2. The workflow checks the spec, runs both canaries, and only then runs one machine per job.
3. Download the artifacts: `result-<job number>/result.json`, and `canary-0` and `canary-1`.
4. `puzzle prove collect --run <run> --from <folder> --actions-run <id>` reads them into the report.
   `puzzle prove repair` then lets the LLM fix the code of its own failing tests once, for a second round.

A green job means "it ran", not "it passed". The verdict is in the result. A spec is public once pushed.

`run_one.py` refuses to run anything unless `RUNNER_ENVIRONMENT` is `github-hosted`. `--local-docker`
lifts that for Docker jobs on a machine you choose. Nothing lifts it for Swift.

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
| `code` | our test. Defines `use(input)`, returns a string |
| `cases` | two of `{input, expected, tolerance}` with different `expected`. A `tolerance` compares as numbers |
| `expected_from` | where the expected values came from. For people |
| `cannot` | the reason, if the plan already knows a smoke test can't run. Then it isn't tried |
| `own` | `pytest`, `npm-test`, `swift-test` or `none` |
| `key` | the planner's cache key, 64 hex digits. Copied to the result |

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

`schema_version`, `piece_id`, `key`, `smoke`, `own`, and `isolation` (`docker`, `sandbox-exec`, or `none` if
nothing ran). At most 4 KB. `smoke` and `own` are separate and have the same shape:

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

**couldnt-run:** `no-package`, `no-test` (the plan has no test of ours for it), `no-tests` (the repo has none of its
own), `build-failed` (own tests couldn't be built or collected),
`needs-service`, `needs-gui`, `needs-browser`, `timeout`, `unsupported` (wrong platform, missing system
library, newer Swift), `test-wrong` (our test code is at fault), `infra` (our machinery, a registry outage,
out of memory), `no-result`.

Don't cache `infra`, `timeout` or `no-result`. When reading results back, treat a file that is missing,
over 4 KB, invalid, or has another job's `key` or `piece_id` as `no-result`.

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
| 47 | `needs-gui` | other | no report: `load-failed`, `raised`, or `no-result` for own tests |

Install and load use our templates, so a failure there counts against the package. In `use`, Python and
JavaScript look at the innermost stack frame: ours means `test-wrong`, the package's means `raised`. Swift
errors don't say where they came from, so a thrown error or a crash is always `raised`. Read a `raised` as
"our test, check it".

`swift test` has no harness of ours around it. It passes on exit 0 plus a count of at least one test.

## What keeps it contained

**Linux:** one container per test, removed afterwards. No mounts, user `nobody`, all capabilities dropped,
no new privileges, limits on memory and processes. After install the network is disconnected, and nothing
loads until Docker confirms the container has none.

**macOS:** `swift package resolve` runs first, online; the only outside code it runs is each `Package.swift`,
in SwiftPM's own sandbox. Everything after that (build, load, use, tests) runs under `harness/offline.sb`,
which denies by default: no sockets, no sudo, no launchd, no signals to other processes, no reading `/Users`,
no writing outside the job's folder.

**The log:** GitHub Actions obeys log lines starting with `::`. So the log only gets job numbers and words from
our own lists. Tested output is reduced to the `evidence` line in the result.

**The workflow:** runs on `sandbox/**` pushes and by hand, never on pull requests. Read-only token, not kept
after checkout. No secrets, no cache, actions pinned by commit. Job numbers and runner labels are the only
things passed along.

**The canaries** try the network, sudo, the result file and a few other doors, then exit 0. If a door opens
they exit 42, which would read as a pass. The workflow goes on only if both ran to the end and exited 0.

## Limits worth knowing

- A pass is not a security review. A package runs in the same process as our harness, so a hostile one can
  fake its own pass. It can't touch another pick's result.
- Own tests run offline. A suite that needs the network fails, and that shows as `tests-failed`.
- `npm test` has no standard report, so exit 0 is all there is to go on.
- `pytest` gets the `test`, `tests` and `testing` extras. Projects that list test tools elsewhere will often
  end as `build-failed`.
- PyPI packages install from wheels only, like `puzzle verify`.
- There is no memory limit on macOS.

## Tests

`uv run pytest -q tests/test_prover.py` runs offline with fake `docker`, `swift`, `sandbox-exec` and `git`.
It starts no container and runs no third-party package.
