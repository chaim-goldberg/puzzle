"""Marks sheets after a person had them open in a spreadsheet: reordered, extended, quoted, resaved."""

import csv
import io

import pytest
from test_marks import D, desk  # noqa: F401 - desk is a fixture

from puzzle.models import Mode


def _save(desk, rows, header=None, **fmt):  # noqa: F811
    buf = io.StringIO()
    w = csv.DictWriter(buf, header or list(rows[0]), **fmt)
    w.writeheader()
    w.writerows(rows)
    desk.out.write_bytes(buf.getvalue().encode("utf-8"))


@pytest.fixture
def sheet(desk):  # noqa: F811
    desk.run_folder("r1", [D("a", Mode.DEPEND, "o/lib"), D("b", Mode.BUILD), D("c", Mode.ADAPT, "o/other")])
    desk.export("r1")
    return desk


def test_reordered_rows_and_columns_keep_their_marks(sheet):
    rows = sheet.rows()
    for r, m in zip(rows, ["right", "wrong", "unsure"], strict=True):
        r["mark"] = m
    _save(sheet, rows[::-1], header=list(rows[0])[::-1])
    sheet.export("r1")
    assert {r["piece"]: r["mark"] for r in sheet.rows()} == {"a": "right", "b": "wrong", "c": "unsure"}
    assert len(sheet.rows()) == 3


def test_everything_quoted_with_a_bom_and_windows_line_ends(sheet):
    rows = sheet.rows()
    rows[0] |= {"mark": "WRONG ", "better_repo": "x/y", "note": 'He said "no",\nthen left; ünïcödé 🧩'}
    _save(sheet, rows, quoting=csv.QUOTE_ALL, lineterminator="\r\n")
    sheet.out.write_bytes(b"\xef\xbb\xbf" + sheet.out.read_bytes())
    sheet.export("r1")
    sheet.export("r1")
    row = sheet.rows()[0]
    assert row["note"] == 'He said "no",\nthen left; ünïcödé 🧩' and row["better_repo"] == "x/y"
    assert "1 wrong" in sheet.cli("summary", "--file", sheet.out)


def test_typed_formulas_are_defused_and_do_not_pile_up(sheet):
    rows = sheet.rows()
    rows[0] |= {"mark": "=1+1", "better_repo": "@x/y", "note": "=HYPERLINK(\"http://x\")"}
    _save(sheet, rows)
    for _ in range(3):
        sheet.export("r1")
    row = sheet.rows()[0]
    assert (row["mark"], row["better_repo"], row["note"]) == ("'=1+1", "'@x/y", "'=HYPERLINK(\"http://x\")")
    assert "1 not understood" in sheet.cli("summary", "--file", sheet.out)


def test_a_column_the_person_added_survives_an_export(sheet):
    rows = [{**r, "my rating": str(i)} for i, r in enumerate(sheet.rows())]
    _save(sheet, rows)
    sheet.export("r1")
    sheet.run_folder("r2", [D("a", Mode.BUILD)])
    sheet.export("r2")
    assert [r.get("my rating") for r in sheet.rows()] == ["0", "1", "2", ""]
    assert "4 decisions" in sheet.cli("summary", "--file", sheet.out)


def test_an_added_column_cannot_become_a_formula_either(sheet):
    _save(sheet, [{**r, "=sum": "=1+1"} for r in sheet.rows()])
    sheet.export("r1")
    sheet.export("r1")
    assert [r["'=sum"] for r in sheet.rows()] == ["'=1+1"] * 3


@pytest.mark.parametrize("header", ["", "note", " "])
def test_typing_in_a_column_without_a_name_of_its_own_is_not_lost(sheet, header):
    lines = sheet.out.read_text().splitlines()
    text = "\n".join([f"{lines[0]},{header}", f"{lines[1]},really?", *lines[2:]])
    sheet.out.write_text(text)
    assert "line 2" in sheet.export("r1", code=1)
    assert sheet.out.read_text() == text
    sheet.out.write_text(text.replace("really?", ""))  # an empty one is what spreadsheets leave behind
    sheet.export("r1")
    assert len(sheet.rows()) == 3


def test_a_cell_beyond_the_last_column_is_not_lost(sheet):
    text = sheet.out.read_text().rstrip("\n") + ",stray\n"
    sheet.out.write_text(text)
    assert "line 4" in sheet.export("r1", code=1) and sheet.out.read_text() == text


def test_empty_rows_a_spreadsheet_leaves_behind_are_not_decisions(sheet):
    with open(sheet.out, "a") as f:
        f.write("," * 10 + "\n" + "," * 10 + "\n")
    assert "3 decisions" in sheet.cli("summary", "--file", sheet.out)


def test_a_mark_on_an_old_answer_is_not_counted_for_the_new_one(sheet):
    rows = sheet.rows()
    rows[0]["mark"] = "right"  # depend o/lib
    _save(sheet, rows)
    sheet.run_folder("r1", [D("a", Mode.BUILD), D("b", Mode.BUILD), D("c", Mode.ADAPT, "o/other")])
    sheet.export("r1")
    out = sheet.cli("summary", "--file", sheet.out)
    assert "0 right" in out and "3 not marked" in out


def test_runs_with_the_same_folder_name_are_kept_apart(desk):  # noqa: F811
    """Exam runs are filed as <run>/<plan>, so every run of the same exam has the same folder names."""
    desk.run_folder("base/plan-one", [D("a", Mode.DEPEND, "o/lib")])
    desk.run_folder("change/plan-one", [D("a", Mode.BUILD)])
    desk.export("base/plan-one", "change/plan-one")
    assert {r["run"]: r["puzzle_says"] for r in desk.rows()} == {"base/plan-one": "depend", "change/plan-one": "build"}


def test_a_semicolon_file_is_refused_and_left_alone(sheet):
    rows = sheet.rows()
    rows[0]["mark"] = "right"
    _save(sheet, rows, delimiter=";")
    before = sheet.out.read_bytes()
    assert "not a marks sheet" in sheet.export("r1", code=1)
    assert sheet.out.read_bytes() == before


def test_a_file_saved_in_an_old_encoding_is_refused_and_left_alone(sheet):
    rows = sheet.rows()
    rows[0]["note"] = "café"
    _save(sheet, rows)
    sheet.out.write_bytes(sheet.out.read_bytes().decode().encode("cp1252"))
    before = sheet.out.read_bytes()
    assert "not a marks sheet" in sheet.export("r1", code=1)
    assert sheet.out.read_bytes() == before
