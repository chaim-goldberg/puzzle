"""Marks: a spreadsheet of Puzzle's decisions for a person to grade.

`puzzle marks export` writes one row per decision with three empty columns: mark (right / wrong /
unsure), better_repo and note. Exporting again refreshes Puzzle's columns and keeps what was typed,
also in columns the person added, and for runs that aren't exported this time. `puzzle marks summary` counts the marks.

Marks are private opinions about possibly private plans, so the file must be one git ignores.
"""

from __future__ import annotations

import csv
import re
from collections import Counter
from pathlib import Path

import typer

from .exam import git_ignores
from .runstore import RunStore

PUZZLE_COLUMNS = ["run", "piece", "need", "puzzle_says", "repo", "url", "why", "runner_up"]
MARK_COLUMNS = ["mark", "better_repo", "note"]
COLUMNS = PUZZLE_COLUMNS + MARK_COLUMNS
MARKS = ("right", "wrong", "unsure")
WHY_CHARS = 160


class MarksError(RuntimeError):
    pass


def _formula(cell: str) -> bool:
    return cell.lstrip()[:1] in ("=", "+", "-", "@") and bool(cell.strip())


def guard(cell: str) -> str:
    """Spreadsheets run a cell that starts with = + - @ as a formula. A leading apostrophe makes it text."""
    return "'" + cell if _formula(cell) else cell


def unguard(cell: str) -> str:
    return cell[1:] if cell.startswith("'") and _formula(cell[1:]) else cell


def first_sentence(text: str) -> str:
    text = " ".join(text.split())
    sentence = re.split(r"(?<=[.!?])\s", text, maxsplit=1)[0]
    return sentence if len(sentence) <= WHY_CHARS else sentence[:WHY_CHARS - 1].rstrip() + "…"


def decision_rows(store: RunStore) -> list[dict[str, str]]:
    if not store.has("decide") or not store.has("pieces"):
        raise MarksError(f"no decisions in {store.run_id}: run it through decide first")
    need = {p.id: p.title for p in store.load("pieces").pieces}  # type: ignore[attr-defined]
    folder = store.dir.resolve()  # a plan's folder in an exam run is called the same in every run
    run = folder.name if folder.parent.name == "runs" else f"{folder.parent.name}/{folder.name}"
    return [{"run": run, "piece": d.piece_id, "need": " ".join(need.get(d.piece_id, "").split()),
             "puzzle_says": d.mode.value, "repo": d.pick or "", "url": f"https://github.com/{d.pick}" if d.pick else "",
             "why": first_sentence(d.reason), "runner_up": d.runner_up or "", "mark": "", "better_repo": "", "note": ""}
            for d in store.load("decide").decisions]  # type: ignore[attr-defined]


def read_marks(path: Path) -> list[dict[str, str]]:
    """Rows by column name, with any column the person added. Rows without a word in them are left out."""
    try:
        with open(path, newline="", encoding="utf-8-sig") as f:  # -sig: Excel saves CSV with a BOM
            reader = csv.reader(f)
            header = [unguard(h) for h in next(reader, [])]
            if not set(COLUMNS) <= set(header):
                raise MarksError(f"{path.name} is not a marks sheet: columns are missing")
            own = [i for i, h in enumerate(header) if h.strip() and h not in header[:i]]  # those with a name to keep them by
            rows = []
            for cells in reader:
                if any(c.strip() and i not in own for i, c in enumerate(cells)):
                    raise MarksError(f"{path.name}, line {reader.line_num}: something is typed in a column without a name "
                                     "of its own, and an export would lose it. Name that column first.")
                if any(c.strip() for c in cells):
                    rows.append({header[i]: unguard(cells[i]) if i < len(cells) else "" for i in own})
            return rows
    except FileNotFoundError:
        raise MarksError(f"no such file: {path}") from None
    except (UnicodeDecodeError, csv.Error) as e:
        raise MarksError(f"{path.name} is not a marks sheet: {e}") from None


def merge(old: list[dict[str, str]], new: list[dict[str, str]]) -> list[dict[str, str]]:
    """New rows take over what was typed on the same run and piece; other old rows stay as they are.

    A mark on an answer that has changed since moves into the note: it says nothing about the new answer.
    """
    rows = {(r["run"], r["piece"]): r for r in old}
    for r in new:
        key = (r["run"], r["piece"])
        if was := rows.get(key):
            before = f"{was['puzzle_says']} {was['repo']}".strip()
            changed = before != f"{r['puzzle_says']} {r['repo']}".strip()
            r = {**was, **{c: r[c] for c in PUZZLE_COLUMNS}}
            if changed and (mark := was["mark"].strip()):
                r |= {"mark": "", "note": f"{was['note']} [was marked {mark} when Puzzle said: {before}]".strip()}
        rows[key] = r
    return list(rows.values())


def export_marks(stores: list[RunStore], out: Path) -> tuple[int, int]:
    """Write or refresh the sheet. Returns (decisions exported, rows in the sheet)."""
    out = out.resolve()
    if not git_ignores(out):
        raise MarksError(f"git does not ignore {out.name} there, so it could be published. Use a path under private/.")
    new = [r for s in stores for r in decision_rows(s)]
    rows = merge(read_marks(out) if out.exists() else [], new)
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_name(out.name + ".tmp")  # someone's typing is in the old file: never leave it half-written
    with open(tmp, "w", newline="", encoding="utf-8") as f:
        columns = list(dict.fromkeys([*COLUMNS, *(c for r in rows for c in r)]))  # the person's own come last
        w = csv.writer(f)
        w.writerows([guard(c) for c in line] for line in (columns, *([r.get(c, "") for c in columns] for r in rows)))
    tmp.replace(out)
    return len(new), len(rows)


def summarize_marks(rows: list[dict[str, str]]) -> list[str]:
    def kind(r: dict[str, str]) -> str:
        mark = r["mark"].strip().lower()
        return mark if mark in MARKS else "not understood" if mark else "not marked"

    def line(part: list[dict[str, str]]) -> str:
        n = Counter(map(kind, part))
        return ", ".join(f"{n[k]} {k}" for k in (*MARKS, "not marked", "not understood") if n[k] or k in MARKS[:2])

    out = [f"{len(rows)} decisions: {line(rows)}, {sum(bool(r['better_repo'].strip()) for r in rows)} with a better repo"]
    for says in sorted({r["puzzle_says"] for r in rows}):
        out.append(f"  {says}: {line([r for r in rows if r['puzzle_says'] == says])}")
    return out


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

marks_app = typer.Typer(no_args_is_help=True, help="Grade Puzzle's decisions by hand in a spreadsheet.")


@marks_app.command("export")
def export_cmd(run: list[Path] = typer.Option(..., "--run", help="Run folder; repeat for more runs"),
               out: Path = typer.Option(Path("private/marks.csv"), help="CSV to write or refresh; git must ignore it")):
    """One row per decision, with empty columns for your mark. Marks already typed are kept."""
    from .cli import console, resolve_run

    try:
        n, total = export_marks([resolve_run(r) for r in run], out)
    except MarksError as e:
        console.print(str(e), style="red", markup=False)
        raise typer.Exit(1) from None
    console.print(f"{n} decisions exported, {total} rows in {out}", markup=False)


@marks_app.command("summary")
def summary_cmd(file: Path = typer.Option(Path("private/marks.csv"), "--file", help="The marks CSV")):
    """Count the marks."""
    from .cli import console

    try:
        lines = summarize_marks(read_marks(file))
    except MarksError as e:
        console.print(str(e), style="red", markup=False)
        raise typer.Exit(1) from None
    for text in lines:
        console.print(text, markup=False)
