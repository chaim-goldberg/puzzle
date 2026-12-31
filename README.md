# Puzzle

A lot of what you're about to build already exists on GitHub. Puzzle helps you find it.

Give it a plan for an app or a tool. It splits the plan into pieces, searches GitHub for each one, checks what
turns up, and tells you whether to use a library, borrow some code or write it yourself. You also get the license
terms for each pick and a plan for putting it all together.

Here's part of [a real run](runs/20261216-002136-traps/REPORT.md), on some pieces we picked to trip it up:

- Fuzzy-match artist names in Python: **depend** on `rapidfuzz/RapidFuzz`. It's MIT, maintained and does the whole job.
- Parse and format dates in a JavaScript web app: **depend** on `iamkun/dayjs`. The famous one, Moment, is in
  maintenance mode.
- Left-pad a string with spaces in JavaScript: **build** it. The language already does this.

It's an early prototype, started in December 2026. It works, but check its picks before you rely on them.

## Try it

You need [uv](https://docs.astral.sh/uv/), the [GitHub CLI](https://cli.github.com/) logged in, and
[Claude Code](https://code.claude.com/docs) logged in for the parts that use an LLM.

```bash
git clone https://github.com/chaim-goldberg/puzzle
cd puzzle
uv sync
uv run puzzle check                          # is everything logged in?
uv run puzzle run examples/plans/doc-qa.md   # or your own plan, in plain markdown
uv run puzzle open                           # see the result in your browser
```

A first run can take ten minutes, mostly waiting on GitHub's search limit. Reruns are quicker.

No LLM? List the pieces yourself. The picks are weaker this way:

```bash
uv run puzzle run --pieces examples/pieces/doc-qa.yaml --no-llm
```

## What you get

Every piece gets one of five answers:

| Answer | Meaning |
|---|---|
| **depend** | install the package |
| **copy** | take the code as it is |
| **adapt** | take the code and change it |
| **reference** | read it, then write your own |
| **build** | nothing fits, or it's too small to bother |

Each run is a folder in `runs/`. Start with `board.html` or `REPORT.md`. `ASSEMBLY.md` has the steps in order,
`VERIFY.md` says whether the Python packages fit together and what licenses come along with the picks, and
`puzzle-ledger.json` and `THIRD_PARTY_NOTICES.md` keep track of where everything came from.

If a pick looks odd, ask why. You can also redo one stage without starting over:

```bash
uv run puzzle explain <piece> --run runs/<id>  # piece ids are in REPORT.md
uv run puzzle score --run runs/<id>            # also: search, read, decide, verify, report
```

Puzzle assumes your project is public and MIT. If it isn't, change `policy` in a small YAML file and put
`--config <file>` right after `puzzle`. Every other setting is in [config/puzzle.yaml](config/puzzle.yaml).

## Use it from your coding agent

### Ask from any agent session (MCP)

This lets an agent ask about one piece or one repo while it works, without a full run. In Claude Code, with Puzzle
cloned to `~/puzzle`:

```bash
claude mcp add --scope user puzzle -- uv run --project ~/puzzle --extra mcp puzzle mcp
```

| Tool | Question it answers |
|---|---|
| `find_piece` | is there something for this piece, and should I use it? |
| `check_repo` | is this repo safe to depend on or copy from? |
| `explain_piece` | why did a saved run decide that? |

The agent judges how well something fits, and Puzzle brings the evidence. A new lookup can take up to 45 seconds. If it
couldn't check something, it says "unknown" and what's missing. It checks packages on npm, PyPI, crates.io, Go and
Swift, so for other languages it can't tell you to depend on one.

<details>
<summary>Setup for one project, with <code>.mcp.json</code></summary>

Use the full path, because `~` doesn't work here:

```json
{"mcpServers": {"puzzle": {"command": "uv",
  "args": ["run", "--project", "/path/to/puzzle", "--extra", "mcp", "puzzle", "mcp"]}}}
```

</details>

### As a Claude Code skill

Copy `.claude/skills/puzzle/` to `~/.claude/skills/puzzle/` and type `/puzzle` in any project. It expects Puzzle in
`~/puzzle`.

## Other things it does

**Find skills for a role.** Same idea, for published agent skills. Puzzle reads each skill's license, looks for risky
instructions, and writes install steps for you to go through. It never runs them.

```bash
uv run puzzle skills "Product marketing lead at a B2B SaaS: launches, positioning, newsletter"
```

**Watch your picks.** Repos get archived, change owners and change licenses. This tells you what changed since last time
([example](docs/examples/watch-report.md)). Nothing runs on a schedule, so take a snapshot when you want one.

```bash
uv run puzzle watch add --run runs/<id>
uv run puzzle watch snapshot
uv run puzzle watch report --out report.md
```

**Look things up later.** Everything Puzzle learns about a repo is kept, with its source and date.

```bash
uv run puzzle db repo prisma/prisma
```

## Off by default

Two newer parts are switched off in [config/puzzle.yaml](config/puzzle.yaml):

- **Shared dependencies** (`merge`): use one library for two pieces when it does both jobs. It stays off until we've
  measured whether it helps.
- **Test sandbox** (`prove`): install the picks and try them on throwaway GitHub machines. Python and npm packages
  only for now. [How it works](prover/README.md).

Either way, Puzzle never runs other people's code on your machine. It only reads it.

## How good is it?

We don't really know yet. Here's what we have:

- **Search:** on 30 test pieces, a repo we'd expect was in the top five for 24
  ([Dec 28](evals/20261228-185547-takestock-live/SUMMARY.md)). The search words came with the test. When Puzzle had to
  come up with its own, it was 19 ([Dec 15](evals/20261215-221546-blind/SUMMARY.md)).
- **Traps:** it got all [7 of 7](runs/20261216-002136-traps/EXPECT_CHECK.md) pieces where the popular answer is
  deprecated or broken, or the job is too small for a package.
- **Not measured:** we tuned Puzzle on those 30 pieces, and an AI picked 26 of the 30 expected answers. The fair test
  is a separate exam that nobody tunes to. The code for it is there, but it hasn't been run.

To run the checks yourself:

```bash
uv run puzzle eval --label mine                         # search, on the 30 pieces
uv run puzzle run --pieces examples/pieces/traps.yaml   # the traps
uv run puzzle eval-run --run runs/<id> --expect examples/pieces/traps.expect.yaml
```

## More

- [docs/DESIGN.md](docs/DESIGN.md): how it works, and why
- [PROGRESS.md](PROGRESS.md): where the build is
- [CONTRIBUTING.md](CONTRIBUTING.md): how to help. The tests run offline with `uv run pytest -q`

MIT, see [LICENSE](LICENSE). There's no third-party code in Puzzle's own source. The saved runs quote public repo details,
like names, descriptions and licenses.
