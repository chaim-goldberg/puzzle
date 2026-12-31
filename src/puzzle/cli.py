"""The `puzzle` command."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import typer
from rich.console import Console
from rich.markup import escape
from rich.table import Table

from .config import PROJECT_ROOT, load_config
from .context import Context, make_context
from .exam import exam_app
from .marks import marks_app
from .prove import prove_app
from .runstore import STAGE_ORDER, RunStore, latest_run
from .watch import app as watch_app

app = typer.Typer(add_completion=False, no_args_is_help=True,
                  help="Puzzle: find what to reuse for each piece of a plan.")
db_app = typer.Typer(no_args_is_help=True, help="Inspect and export the evidence store.")
app.add_typer(db_app, name="db")
app.add_typer(watch_app, name="watch")
console = Console()

_STATE: dict = {}


@app.callback()
def main_opts(
    config: Path | None = typer.Option(None, "--config", help="Override YAML, deep-merged over config/puzzle.yaml"),
    transport: str | None = typer.Option(None, help="http | gh | recorded | record"),
    llm: str | None = typer.Option(None, help="claude-cli | fixture | record | none"),
    offline: bool = typer.Option(False, "--offline", help="Use recorded fixtures only (no network)"),
    no_cache: bool = typer.Option(False, "--no-cache", help="Bypass the HTTP cache"),
):
    _STATE.update(config=config, transport="recorded" if offline else transport, llm=llm, no_cache=no_cache)


def ctx_from_state(tag: str | None = None, llm: str | None = None) -> Context:
    cfg = load_config(_STATE.get("config"))
    return make_context(cfg, transport=_STATE.get("transport"), llm_backend=llm or _STATE.get("llm"),
                        use_cache=not _STATE.get("no_cache"), tag=tag)


def _say(message: str) -> None:
    """Print as is: messages carry repo names and error text, which must not be read as Rich markup."""
    console.print(message, markup=False)


def resolve_run(run: Path | None) -> RunStore:
    if run:
        p = run if run.is_absolute() else Path.cwd() / run
        if not p.exists():
            p = load_config(_STATE.get("config")).path("runs") / run
        return RunStore(p)
    store = latest_run(load_config(_STATE.get("config")).path("runs"))
    if not store:
        console.print("[red]No runs yet. Start with `puzzle run PLAN.md`.[/red]")
        raise typer.Exit(1)
    return store


app.add_typer(exam_app, name="exam")
app.add_typer(marks_app, name="marks")
app.add_typer(prove_app, name="prove")


# ---------------------------------------------------------------------------
# Full pipeline
# ---------------------------------------------------------------------------


@app.command()
def run(
    plan: Path | None = typer.Argument(None, help="Markdown plan"),
    pieces: Path | None = typer.Option(None, help="Hand-written pieces YAML (skips the LLM decompose step)"),
    title: str | None = typer.Option(None, help="Run title (default: plan file name)"),
    strategy: str | None = typer.Option(None, help="Search strategy set (see `puzzle strategies`)"),
    no_llm: bool = typer.Option(False, "--no-llm", help="Rules only: no LLM anywhere (needs --pieces)"),
    resume: Path | None = typer.Option(None, help="Continue an existing run folder"),
    runs_dir: Path | None = typer.Option(None, help="Where to create the run folder (default: Puzzle's runs/)"),
    start_at: str = typer.Option("pieces", help=f"Stage to start from: {', '.join(STAGE_ORDER)}"),
):
    """Run the whole pipeline: decompose, search, score, read, decide, report."""
    from .pipeline import run_all

    if not plan and not pieces and not resume:
        console.print("[red]Give a PLAN, --pieces YAML, or --resume RUN.[/red]")
        raise typer.Exit(2)
    cfg = load_config(_STATE.get("config"))
    if resume:
        store = resolve_run(resume)
    else:
        name = title or (plan or pieces).stem  # type: ignore[union-attr]
        store = RunStore.create(runs_dir.resolve() if runs_dir else cfg.path("runs"), name, plan or pieces)
    ctx = ctx_from_state(tag=store.run_id, llm="none" if no_llm else None)
    try:
        run_all(ctx, store, plan_path=plan, pieces_path=pieces, strategy_set=strategy,
                use_llm=False if no_llm else None, start_at=start_at, log=_say)
    finally:
        ctx.close()
    console.print(f"[green]Done:[/green] {store.dir}")
    console.print(f"  open {store.dir / 'board.html'}")


# ---------------------------------------------------------------------------
# Single stages (rerun any stage from saved output)
# ---------------------------------------------------------------------------


@app.command()
def skills(
    role: str = typer.Argument("", help="The role, as text or a path to a text/markdown file"),
    capabilities: Path | None = typer.Option(None, help="Capabilities YAML instead of the LLM (see examples/roles)"),
    no_llm: bool = typer.Option(False, help="Lexical matching only, template drafts (needs --capabilities)"),
    runs_dir: Path | None = typer.Option(None, help="Where to create the run folder"),
):
    """Role -> capabilities -> published agent skills -> install / adapt / reference / build."""
    from .skills import run_skills

    if role and Path(role).exists():
        role = Path(role).read_text()
    if not role and not capabilities:
        console.print("[red]Give a role (text or file) or --capabilities.[/red]")
        raise typer.Exit(1)
    if no_llm and not capabilities:
        console.print("[red]--no-llm needs --capabilities (the LLM breaks a role into capabilities).[/red]")
        raise typer.Exit(1)
    ctx = ctx_from_state(tag="skills", llm="none" if no_llm else None)
    try:
        store = run_skills(ctx, role, capabilities, use_llm=not no_llm, runs_root=runs_dir,
                           log=_say)
    except (RuntimeError, ValueError) as e:
        console.print(f"[red]{escape(str(e))}[/red]")
        raise typer.Exit(1) from None
    finally:
        ctx.close()
    console.print(f"Done: {store.dir}\n  report: {store.file('SKILLS_REPORT.md')}\n  kit:    {store.file('kit')}")


@app.command()
def decompose(
    plan: Path | None = typer.Argument(None, help="Markdown plan"),
    pieces: Path | None = typer.Option(None, help="Load pieces from YAML instead of the LLM"),
    run: Path | None = typer.Option(None, help="Existing run folder to write into"),
    title: str | None = typer.Option(None),
):
    """Plan -> pieces.json (LLM), or load hand-written pieces YAML."""
    from .pipeline import stage_decompose

    cfg = load_config(_STATE.get("config"))
    store = resolve_run(run) if run else RunStore.create(cfg.path("runs"), title or (plan or pieces).stem, plan or pieces)  # type: ignore[union-attr]
    ctx = ctx_from_state(tag=store.run_id)
    try:
        ps = stage_decompose(ctx, store, plan, pieces)
    except (RuntimeError, ValueError) as e:  # LLMUnavailable, DecomposeError, PiecesFileError
        console.print(f"[red]{escape(str(e))}[/red]")
        raise typer.Exit(1) from None
    finally:
        ctx.close()
    t = Table("id", "size", "short query", "alternates", "title")
    for p in ps.pieces:
        t.add_row(p.id, p.size.value, p.queries.short, ", ".join(p.queries.alternates), p.title)
    console.print(t)
    console.print(f"saved {store.file('pieces.json')}")


def _stage_cmd(name: str):
    def cmd(run: Path | None = typer.Option(None, help="Run folder (default: latest)"),
            strategy: str | None = typer.Option(None, help="search only: strategy set"),
            no_llm: bool = typer.Option(False, "--no-llm")):
        from . import pipeline

        store = resolve_run(run)
        ctx = ctx_from_state(tag=store.run_id, llm="none" if no_llm else None)
        try:
            if name == "search":
                pipeline.stage_search(ctx, store, strategy)
            elif name == "score":
                pipeline.stage_score(ctx, store)
            elif name == "read":
                pipeline.stage_read(ctx, store)
            elif name == "decide":
                pipeline.stage_decide(ctx, store, False if no_llm else None)
            elif name == "verify":
                pipeline.stage_verify(ctx, store)
                pipeline.stage_report(ctx, store)  # the report carries the verify summary
            elif name == "merge":
                r = pipeline.stage_merge(ctx, store)
                pipeline.stage_report(ctx, store)
                console.print(f"{r.dependencies_before} dependencies -> {r.dependencies_after}")
            elif name == "report":
                pipeline.stage_report(ctx, store)
        finally:
            ctx.close()
        for w in pipeline.run_warnings(store):
            _say(f"[puzzle] WARNING {w}")
        console.print(f"[green]{name} done[/green] -> {store.dir}")
    cmd.__doc__ = f"Rerun the {name} stage on a run folder from saved output."
    return cmd


for _name in ("search", "score", "read", "decide", "verify", "merge", "report"):
    app.command(name=_name)(_stage_cmd(_name))


@app.command()
def explain(piece: str = typer.Argument(..., help="Piece id"),
            run: Path | None = typer.Option(None, help="Run folder (default: latest)")):
    """Show why a piece got its decision: candidates, gates, score parts, rule trace."""
    store = resolve_run(run)
    pieces = store.load("pieces")
    p = next((x for x in pieces.pieces if x.id == piece), None)  # type: ignore[attr-defined]
    if not p:
        console.print(f"[red]no piece {piece}[/red]")
        raise typer.Exit(1)
    console.print(f"[bold]{p.id}[/bold] {p.title}  ({p.size.value})")
    if store.has("score"):
        ps = next((x for x in store.load("score").pieces if x.piece_id == piece), None)  # type: ignore[attr-defined]
        if ps:
            t = Table("repo", "total", "eligible", "parts", "gates failed", "flags")
            for s in ps.scores[:10]:
                failed = ", ".join(g.name for g in s.gates if not g.passed)
                parts = " ".join(f"{x.name[:4]}={x.value:.2f}" for x in s.parts)
                t.add_row(s.full_name, f"{s.total:.3f}", "yes" if s.eligible else "no", parts, failed, ", ".join(s.flags))
            console.print(t)
    if store.has("decide"):
        decisions = store.load("decide")
        if store.has("prove") and store.has("read"):
            from .pipeline import shown_decisions

            cfg = load_config(_STATE.get("config"))
            decisions = shown_decisions(cfg, store, pieces, decisions, store.load("read")).decisions  # type: ignore[arg-type]
        d = next((x for x in decisions.decisions if x.piece_id == piece), None)  # type: ignore[attr-defined]
        if d:
            console.print(f"[bold]{d.mode.value.upper()}[/bold] {d.pick or ''} (runner-up {d.runner_up or '-'}) by {d.decided_by}")
            console.print(d.reason)
            console.print(f"[dim]license:[/dim] {d.license_consequence}")
            for step in d.rule_trace:
                console.print(f"  [dim]rule[/dim] {step.rule}: {step.effect}")


@app.command(name="open")
def open_board(run: Path | None = typer.Option(None, help="Run folder (default: latest)")):
    """Open the run's board.html in the browser."""
    store = resolve_run(run)
    subprocess.run(["open", str(store.file("board.html"))], check=False)


@app.command()
def strategies():
    """List named search strategy sets."""
    from .search import STRATEGY_SETS

    for name, parts in STRATEGY_SETS.items():
        console.print(f"[bold]{name}[/bold]: {' + '.join(parts)}")


# ---------------------------------------------------------------------------
# Eval
# ---------------------------------------------------------------------------


@app.command(name="eval")
def eval_cmd(
    sets: str = typer.Option("A,B,C,D,E,DE,DE-scaled,puzzle", help="Comma-separated strategy sets"),
    fixture: Path = typer.Option(PROJECT_ROOT / "tests/fixtures/testset.yaml", help="Test set YAML"),
    plans: str | None = typer.Option(None, help="Only these plan numbers, e.g. 1,2,3"),
    blind: bool = typer.Option(False, "--blind", help="LLM writes the queries from piece text alone"),
    label: str | None = typer.Option(None, help="Label for the saved eval folder"),
):
    """Score search strategies against the test set; saves evals/<timestamp>/."""
    from .evaluate import run_eval

    ctx = ctx_from_state(tag=f"eval-{label or 'run'}")
    try:
        out = run_eval(ctx, fixture, [s.strip() for s in sets.split(",") if s.strip()],
                       plans=plans.split(",") if plans else None, blind=blind, label=label)
    finally:
        ctx.close()
    summary = Path(out) / "SUMMARY.md"
    if summary.exists():
        console.print(summary.read_text())
    console.print(f"[green]saved[/green] {out}")


@app.command(name="eval-run")
def eval_run(run: Path | None = typer.Option(None, help="Run folder (default: latest)"),
             fixture: Path = typer.Option(PROJECT_ROOT / "tests/fixtures/testset.yaml", help="Test set YAML"),
             expect: Path | None = typer.Option(None, help="Expect file (traps to avoid, pieces to build) "
                                                           "instead of the test set; writes EXPECT_CHECK.md")):
    """Check a run's final decisions against the test set; writes TESTSET_CHECK.md into the run."""
    from .runeval import check_expectations, check_run

    store = resolve_run(run)
    ctx = ctx_from_state(tag=f"eval-run-{store.run_id}", llm="none")
    try:
        md, _ = check_expectations(ctx, store.dir, expect) if expect else check_run(ctx, store.dir, fixture)
    finally:
        ctx.close()
    store.write_text("EXPECT_CHECK.md" if expect else "TESTSET_CHECK.md", md)
    console.print(md)


@app.command(name="eval-compare")
def eval_compare(a: Path, b: Path):
    """Compare two saved eval runs."""
    from .evaluate import compare_evals

    console.print(compare_evals(a, b))


# ---------------------------------------------------------------------------
# DB
# ---------------------------------------------------------------------------


@db_app.command("summary")
def db_summary():
    """Row counts and call totals."""
    ctx = ctx_from_state()
    try:
        for k, v in ctx.db.summary().items():
            console.print(f"{k:>14}: {v}")
    finally:
        ctx.close()


@db_app.command("repo")
def db_repo(name: str = typer.Argument(..., help="owner/name (old names work) or numeric id")):
    """Everything known about one repo, with sources and dates."""
    ctx = ctx_from_state()
    try:
        repo = ctx.db.get_repo(int(name)) if name.isdigit() else ctx.db.find_repo(name)
        if not repo:
            console.print("[red]not in the store[/red]")
            raise typer.Exit(1)
        console.print_json(repo.model_dump_json())
        console.print("[bold]names[/bold]", ctx.db.name_history(repo.id))
        for f in ctx.db.facts(repo.id):
            v = f["value"] if len(f["value"]) < 200 else f["value"][:200] + "..."
            console.print(f"[bold]fact[/bold] {f['key']} = {v}  [dim]({f['source']}, {f['fetched_at']})[/dim]")
        for d in ctx.db.documents(repo.id):
            console.print(f"[bold]doc[/bold] {d['kind']} {d['path']} {len(d['content'] or '')} chars  [dim]({d['source']}, {d['fetched_at']})[/dim]")
    finally:
        ctx.close()


@db_app.command("repos")
def db_repos(limit: int = 30, order: str = typer.Option("stars", help="stars | fetched_at | full_name")):
    """List stored repos."""
    if order not in ("stars", "fetched_at", "full_name"):
        raise typer.BadParameter("order")
    ctx = ctx_from_state()
    try:
        rows = ctx.db.query(f"SELECT id, full_name, stars, license_spdx, archived, is_fork, pushed_at FROM repos ORDER BY {order} DESC LIMIT ?", (limit,))
        t = Table("id", "full_name", "stars", "license", "archived", "fork", "pushed")
        for r in rows:
            t.add_row(str(r["id"]), r["full_name"], str(r["stars"]), str(r["license_spdx"]), str(bool(r["archived"])), str(bool(r["is_fork"])), (r["pushed_at"] or "")[:10])
        console.print(t)
    finally:
        ctx.close()


@db_app.command("calls")
def db_calls(tag: str | None = None):
    """API call totals by resource (live vs cached)."""
    ctx = ctx_from_state()
    try:
        where, params = ("WHERE tag=?", (tag,)) if tag else ("", ())
        rows = ctx.db.query(f"SELECT resource, cached, COUNT(*) n, SUM(bytes) b FROM api_calls {where} GROUP BY resource, cached", params)
        t = Table("resource", "cached", "calls", "bytes")
        for r in rows:
            t.add_row(r["resource"], str(bool(r["cached"])), str(r["n"]), str(r["b"]))
        console.print(t)
    finally:
        ctx.close()


@db_app.command("export")
def db_export(table: str, fmt: str = typer.Option("csv", help="csv | json"),
              out: Path | None = typer.Option(None)):
    """Export a table (repos, repo_names, documents, facts, api_calls) to CSV or JSON. Only repos known to be public."""
    ctx = ctx_from_state()
    try:
        out = out or PROJECT_ROOT / "data" / "export" / f"{table}.{fmt}"
        n, left_out = ctx.db.export(table, fmt, out)
        console.print(f"wrote {n} rows to {out}" + (f"; left out {left_out} about repos not known to be public" if left_out else ""))
    finally:
        ctx.close()


@db_app.command("clear-cache")
def db_clear_cache(url_like: str | None = typer.Option(None, help="SQL LIKE pattern on URL")):
    """Clear the HTTP cache (repo facts are kept)."""
    ctx = ctx_from_state()
    try:
        console.print(f"removed {ctx.db.clear_cache(url_like)} cached responses")
    finally:
        ctx.close()


@db_app.command("sql")
def db_sql(sql: str):
    """Run a read-only SQL query and print JSON rows."""
    if not sql.strip().lower().startswith(("select", "with", "pragma")):
        console.print("[red]read-only: SELECT/WITH/PRAGMA only[/red]")
        raise typer.Exit(2)
    ctx = ctx_from_state()
    try:
        console.print_json(json.dumps(ctx.db.query(sql), default=str))
    finally:
        ctx.close()


@app.command()
def check():
    """Check the environment: gh login, rate limits, headless Claude, tree-sitter."""
    import shutil

    ok = True
    tok = subprocess.run(["gh", "auth", "status"], capture_output=True, text=True)
    console.print(("[green]ok[/green]" if tok.returncode == 0 else "[red]missing[/red]") + "  gh login")
    ok &= tok.returncode == 0
    rl = subprocess.run(["gh", "api", "rate_limit", "--jq",
                         ".resources | {search: .search.remaining, code_search: .code_search.remaining, core: .core.remaining}"],
                        capture_output=True, text=True)
    console.print(f"      rate limits remaining: {rl.stdout.strip() or rl.stderr.strip()}")
    from .llm import ClaudeCLI, probe

    if shutil.which("claude") is None:
        console.print("[yellow]none[/yellow]  headless Claude: use --pieces YAML and --no-llm")
    else:
        lcfg = load_config(_STATE.get("config")).get("llm", {})
        for model in dict.fromkeys((lcfg.get("fast_model", "haiku"), lcfg.get("model", "sonnet"))):
            why = probe(ClaudeCLI(model=model, timeout=60))
            console.print(f"[green]ok[/green]  headless Claude (`claude -p`, {model}) answers" if why is None
                          else f"[red]fails[/red]  headless Claude (`claude -p`, {model}): {escape(why)}\n"
                               "      until it works, runs fall back to rules only (or use --no-llm)")
    try:
        import tree_sitter  # noqa: F401
        console.print("[green]ok[/green]  tree-sitter repo maps")
    except ImportError:
        console.print("[yellow]none[/yellow]  tree-sitter: regex repo maps only")
    cfg = load_config(_STATE.get("config"))
    console.print(f"      data: {cfg.path('db')}  runs: {cfg.path('runs')}  sandbox: {cfg.path('sandbox')}")
    console.print(f"      policy: {cfg.get('policy')}")
    if not ok:
        raise typer.Exit(1)


@app.command()
def mcp():
    """Serve find_piece, check_repo and explain_piece to other agents (MCP over stdio; needs the `mcp` extra)."""
    try:
        from .mcp_server import serve
    except ModuleNotFoundError as e:
        if (e.name or "").split(".")[0] not in ("mcp", "mcp_types"):
            raise
        # stderr: stdout belongs to the protocol
        typer.echo("The MCP server needs the optional `mcp` extra. Start it with "
                   "`uv run --project <puzzle folder> --extra mcp puzzle mcp`.", err=True)
        raise typer.Exit(1) from None
    use_llm = bool(load_config(_STATE.get("config")).get_path("mcp.llm", False))
    serve(lambda: ctx_from_state(tag="mcp", llm=None if use_llm else "none"))


def main() -> None:
    app()


if __name__ == "__main__":
    sys.exit(main())
