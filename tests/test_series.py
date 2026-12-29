"""The generic time-series store: append-only observations of anything, by subject and metric."""

import ast
from datetime import UTC, date, datetime
from pathlib import Path

import pytest

import puzzle.series as series_module
from puzzle.db import Database
from puzzle.series import CSV_HEADER, Conflict, Obs, Series, utc

T1, T2, T3 = "2026-12-01T10:00:00+00:00", "2026-12-08T10:00:00+00:00", "2026-12-15T10:00:00+00:00"


@pytest.fixture
def s(tmp_path):
    db = Database(tmp_path / "s.sqlite")
    yield Series(db)
    db.close()


def obs(subject, metric, at, value, source="test"):
    return Obs(subject, metric, at, value, source)


def test_the_store_knows_nothing_about_github():
    tree = ast.parse(Path(series_module.__file__).read_text())
    names = [a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names]
    names += [f"{n.module}.{a.name}" for n in ast.walk(tree) if isinstance(n, ast.ImportFrom) for a in n.names]
    assert names and not [n for n in names if "github" in n.lower() or "watch" in n.lower() or "net" in n.split(".")]


def test_any_subject_works_not_only_repos(s):
    s.record([obs("topic:retry-libraries", "mentions_per_week", T1, 4),
              obs("topic:retry-libraries", "mentions_per_week", T2, 9.5)])
    assert s.latest("topic:retry-libraries", "mentions_per_week").value == 9.5
    assert [o.value for o in s.window("topic:retry-libraries", "mentions_per_week")] == [4, 9.5]


@pytest.mark.parametrize(("given", "stored"), [
    ("2026-12-01T10:00:00Z", T1), ("2026-12-01T12:00:00+02:00", T1), ("2026-12-01T10:00:00.750+00:00", T1),
    ("2026-12-01T10:00:00", T1), (datetime(2026, 12, 1, 10, tzinfo=UTC), T1),
    ("2026-12-01", "2026-12-01T00:00:00+00:00"), (date(2026, 12, 1), "2026-12-01T00:00:00+00:00"),
])
def test_times_are_stored_as_utc_to_the_second(given, stored):
    assert utc(given) == stored


def test_a_bare_date_covers_its_whole_day_when_it_ends_a_range(s):
    s.record([obs("x:1", "n", T1, 1)])
    assert s.at_or_before("x:1", "n", "2026-12-01").value == 1
    assert s.at_or_before("x:1", "n", "2026-11-30") is None
    assert [o.value for o in s.window("x:1", "n", "2026-12-01", "2026-12-01")] == [1]
    with pytest.raises(ValueError, match="not a date"):
        s.at_or_before("x:1", "n", "last tuesday")


def test_numbers_and_text_stay_what_they_were(s):
    s.record([obs("x:1", "count", T1, 10), obs("x:1", "ratio", T1, 0.1), obs("x:1", "version", T1, "10"),
              obs("x:1", "blank", T1, ""), obs("x:1", "license", T1, None)])
    got = {m: o.value for m, o in s.state("x:1").items()}
    assert got == {"count": 10, "ratio": 0.1, "version": "10", "blank": "", "license": None}
    assert isinstance(got["count"], int) and isinstance(got["version"], str)


def test_none_means_looked_and_found_none_while_no_row_means_unknown(s):
    s.record([obs("x:1", "license", T1, None)])
    assert s.latest("x:1", "license") is not None and s.latest("x:1", "license").value is None
    assert s.latest("x:1", "stars") is None


def test_append_only_same_again_is_a_no_op_and_a_different_value_is_refused(s):
    assert s.record([obs("x:1", "n", T1, 1), obs("x:1", "n", T2, 2)]) == 2
    assert s.record([obs("x:1", "n", T1, 1, source="another source")]) == 0
    with pytest.raises(Conflict, match="x:1 n"):
        s.record([obs("x:1", "n", T3, 3), obs("x:1", "n", T1, 99)])
    assert [o.value for o in s.window("x:1", "n")] == [1, 2]  # the refused batch left nothing behind
    assert s.latest("x:1", "n").source == "test"


@pytest.mark.parametrize("bad", [
    obs("no-namespace", "n", T1, 1), obs("x:has space", "n", T1, 1), obs("x:", "n", T1, 1),
    obs("x:1", "", T1, 1), obs("x:1", "Bad Metric", T1, 1), obs("x:1", "n", T1, float("nan")),
    obs("x:1", "n", T1, float("inf")), obs("x:1", "n", T1, 2**64), obs("x:1", "n", T1, ["list"]),
    obs("x:1", "n", "yesterday", 1), obs("x:1", "n", T1, 1, source=""),
])
def test_bad_observations_are_refused(s, bad):
    with pytest.raises(ValueError):
        s.record([obs("x:ok", "n", T1, 1), bad])
    assert s.subjects() == []


def test_changes_compare_the_state_at_two_dates(s):
    s.record([obs("x:1", "stars", T1, 5), obs("x:1", "stars", T2, 7), obs("x:1", "stars", T3, 9),
              obs("x:1", "license", T1, "MIT"), obs("x:1", "license", T3, None),
              obs("x:1", "name", T1, "a/b"), obs("x:1", "name", T3, "a/b")])
    got = {c.metric: (c.before.value, c.after.value) for c in s.changes("x:1", T1, T3)}
    assert got == {"stars": (5, 9), "license": ("MIT", None)}
    assert {c.metric for c in s.changes("x:1", T1, T2)} == {"stars"}


def test_a_metric_first_seen_after_since_is_compared_with_its_first_value(s):
    s.record([obs("x:1", "stars", T1, 5), obs("x:1", "forks", T2, 1), obs("x:1", "forks", T3, 4),
              obs("x:1", "issues", T3, 8)])
    assert [(c.metric, c.before.at, c.after.value) for c in s.changes("x:1", T1, T3)] == [("forks", T2, 4)]


def test_subjects_and_times_by_prefix(s):
    s.record([obs("topic:a_b", "n", T1, 1), obs("topic:axb", "n", T2, 1), obs("repo:1", "n", T3, 1),
              obs("repo:1", "status", T1, 200)])
    assert s.subjects("topic:") == ["topic:a_b", "topic:axb"]
    assert s.subjects("topic:a_") == ["topic:a_b"]  # not a wildcard
    assert s.times("topic:") == [T1, T2]
    assert s.times() == [T1, T2, T3]
    assert s.times("repo:", "status") == [T1]


def test_csv_round_trip(s, tmp_path):
    rows = [obs("x:1", "count", T1, 10), obs("x:1", "ratio", T1, 0.1 + 0.2), obs("x:1", "version", T1, "10"),
            obs("x:1", "blank", T1, ""), obs("x:1", "license", T1, None), obs("x:1", "neg", T1, -3),
            obs("x:2", "note", T2, 'a "quoted", multi\nline | text, é', source="a, b")]
    s.record(rows)
    out = tmp_path / "out" / "all.csv"
    assert s.export_csv(out) == 7
    assert out.read_text().splitlines()[0] == ",".join(CSV_HEADER) == "subject,metric,at,kind,value,source"
    db = Database(tmp_path / "other.sqlite")
    other = Series(db)
    assert other.import_csv(out) == 7
    for subject in ("x:1", "x:2"):
        assert other.state(subject) == s.state(subject)
    assert other.import_csv(out) == 0  # importing twice adds nothing
    db.close()
    assert s.export_csv(tmp_path / "one.csv", "x:2") == 1


@pytest.mark.parametrize(("text", "why"), [
    ("subject,metric,value\nx:1,n,1\n", "header"),
    ("subject,metric,at,kind,value,source\nx:1,n,2026-12-01,number,1,s\nx:1,n,2026-12-02,number,many,s\n", "line 3"),
    ("subject,metric,at,kind,value,source\nx:1,n,2026-12-01,maybe,1,s\n", "line 2"),
    ("subject,metric,at,kind,value,source\nx:1,n,2026-12-01,none,1,s\n", "line 2"),
    ("subject,metric,at,kind,value,source\nx:1,n\n", "line 2"),
])
def test_a_bad_csv_imports_nothing(s, tmp_path, text, why):
    f = tmp_path / "bad.csv"
    f.write_text(text)
    with pytest.raises(ValueError, match=why):
        s.import_csv(f)
    assert s.subjects() == []
