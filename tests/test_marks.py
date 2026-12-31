"""Marks: a sheet of Puzzle's decisions for a person to grade, that never loses what they typed."""

import csv
import subprocess

import pytest
import yaml
from typer.testing import CliRunner

from puzzle.cli import app
from puzzle.models import Decision, DecisionResult, Mode, Piece, PieceSet, QuerySet, SizeClass
from puzzle.runstore import RunStore


def D(pid, mode, pick=None, reason="It fits. More detail follows.", runner=None):
    return Decision(piece_id=pid, mode=mode, pick=pick, runner_up=runner, reason=reason, license_consequence="")


@pytest.fixture
def desk(tmp_path):
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    (tmp_path / ".gitignore").write_text("private/\n")
    (tmp_path / "cfg.yaml").write_text(yaml.safe_dump({"paths": {"runs": str(tmp_path / "runs")}}))

    class Desk:
        root, out = tmp_path, tmp_path / "private" / "marks.csv"

        def run_folder(self, name, decisions, titles=None):
            store = RunStore(tmp_path / "runs" / name)
            store.dir.mkdir(parents=True, exist_ok=True)
            store.save("pieces", PieceSet(plan_title="t", pieces=[
                Piece(id=d.piece_id, title=(titles or {}).get(d.piece_id, f"Need {d.piece_id}"),
                      size=SizeClass.SMALL_FOCUSED, queries=QuerySet(short="x")) for d in decisions]))
            store.save("decide", DecisionResult(decisions=decisions))

        def cli(self, *args, code=0):
            r = CliRunner().invoke(app, ["--config", str(tmp_path / "cfg.yaml"), "marks", *map(str, args)])
            assert r.exit_code == code, f"{r.output} {r.exception!r}"
            return " ".join(r.output.split())

        def export(self, *runs, out=None, code=0):
            return self.cli("export", *[x for r in runs for x in ("--run", r)], "--out", out or self.out, code=code)

        def rows(self):
            with open(self.out, newline="", encoding="utf-8") as f:
                return list(csv.DictReader(f))

        def write(self, rows):
            with open(self.out, "w", newline="", encoding="utf-8") as f:
                w = csv.DictWriter(f, rows[0].keys())
                w.writeheader()
                w.writerows(rows)

    return Desk()


def test_export_writes_one_row_per_decision(desk):
    desk.run_folder("r1", [D("a", Mode.DEPEND, "o/lib", runner="o/other"), D("b", Mode.BUILD, reason="Nothing fits")])
    desk.run_folder("r2", [D("a", Mode.REFERENCE, "o/lib")])
    out = desk.export("r1", "r2")
    assert "3 decisions" in out
    rows = desk.rows()
    assert list(rows[0]) == ["run", "piece", "need", "puzzle_says", "repo", "url", "why", "runner_up", "mark",
                             "better_repo", "note"]
    assert list(rows[0].values()) == ["r1", "a", "Need a", "depend", "o/lib", "https://github.com/o/lib", "It fits.",
                                      "o/other", "", "", ""]
    assert (rows[1]["puzzle_says"], rows[1]["repo"], rows[1]["url"], rows[1]["why"]) == ("build", "", "", "Nothing fits")
    assert [r["run"] for r in rows] == ["r1", "r1", "r2"]


def test_why_is_one_short_sentence(desk):
    long = "word " * 80
    desk.run_folder("r1", [D("a", Mode.BUILD, reason="Uses v1.2 of a.b/c.\nThen more. "), D("b", Mode.BUILD, reason=long)])
    desk.export("r1")
    rows = desk.rows()
    assert rows[0]["why"] == "Uses v1.2 of a.b/c."
    assert len(rows[1]["why"]) <= 160 and rows[1]["why"].endswith("…")


def test_exporting_again_keeps_the_marks(desk):
    desk.run_folder("r1", [D("a", Mode.DEPEND, "o/lib"), D("b", Mode.BUILD)])
    desk.export("r1")
    rows = desk.rows()
    rows[0] |= {"mark": "wrong", "better_repo": "x/y", "note": "-1 for licence, \"really\""}
    desk.write(rows)
    desk.run_folder("r2", [D("a", Mode.DEPEND, "o/lib")])
    desk.export("r2")  # r1 isn't exported this time: its marked rows stay
    desk.export("r1", "r2")
    rows = desk.rows()
    assert [(r["run"], r["piece"]) for r in rows] == [("r1", "a"), ("r1", "b"), ("r2", "a")]
    assert (rows[0]["mark"], rows[0]["better_repo"]) == ("wrong", "x/y")
    assert rows[0]["note"] == "'-1 for licence, \"really\"", "guarded once, not once per export"
    assert rows[2]["mark"] == ""


def test_a_mark_on_an_answer_that_changed_says_so(desk):
    desk.run_folder("r1", [D("a", Mode.DEPEND, "o/lib")])
    desk.export("r1")
    rows = desk.rows()
    rows[0]["mark"] = "right"
    desk.write(rows)
    desk.run_folder("r1", [D("a", Mode.ADAPT, "o/new")])
    desk.export("r1")
    desk.export("r1")
    row = desk.rows()[0]
    assert (row["repo"], row["mark"]) == ("o/new", "")
    assert row["note"] == "[was marked right when Puzzle said: depend o/lib]", "once, not once per export"


@pytest.mark.parametrize("text", ["=HYPERLINK(\"http://x\")", "+1+1", "-2", "@SUM(A1)", "\t=1+1", " =1+1"])
def test_cells_cannot_become_formulas(desk, text):
    desk.run_folder("r1", [D("a", Mode.DEPEND, "o/lib", reason=text)], titles={"a": text})
    desk.export("r1")
    row = desk.rows()[0]
    assert row["need"].startswith("'") and row["why"].startswith("'")


def test_refuses_a_path_git_would_publish(desk):
    desk.run_folder("r1", [D("a", Mode.BUILD)])
    assert "git" in desk.export("r1", out=desk.root / "marks.csv", code=1)
    assert not (desk.root / "marks.csv").exists()
    # a tracked file is not ignored, whatever the pattern says; a link to one doesn't help
    desk.out.parent.mkdir()
    desk.out.symlink_to(desk.root / "tracked.csv")
    assert "git" in desk.export("r1", code=1)


def test_refuses_to_overwrite_a_file_that_is_not_a_marks_sheet(desk):
    desk.run_folder("r1", [D("a", Mode.BUILD)])
    desk.out.parent.mkdir()
    desk.out.write_text("name,phone\nx,1\n")
    assert "not a marks sheet" in desk.export("r1", code=1)
    assert desk.out.read_text().startswith("name,phone")


def test_a_run_without_decisions_is_refused(desk):
    assert "no decisions" in desk.export("nope", code=1)


def test_summary_counts(desk):
    desk.run_folder("r1", [D(p, Mode.DEPEND, "o/lib") for p in "abcd"] + [D("e", Mode.BUILD), D("f", Mode.BUILD)])
    desk.export("r1")
    rows = desk.rows()
    for r, mark in zip(rows, ["right", " Right ", "wrong", "", "unsure", "maybe?"], strict=True):
        r["mark"] = mark
    rows[2]["better_repo"] = "x/y"
    desk.write(rows)
    out = desk.cli("summary", "--file", desk.out)
    assert "6 decisions" in out and "2 right" in out and "1 wrong" in out and "1 unsure" in out
    assert "1 not marked" in out and "1 not understood" in out and "1 with a better repo" in out
    assert "depend: 2 right, 1 wrong" in out
    assert "no such file" in desk.cli("summary", "--file", desk.root / "private" / "none.csv", code=1)
