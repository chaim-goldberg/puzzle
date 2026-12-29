"""Anything that changes over time: one append-only table of dated observations.

    observations(subject, metric, at, num, text, source)    primary key (subject, metric, at)

- subject: what was observed, namespaced: `topic:retry-libraries`, `<kind>:<id>`.
- metric:  what about it: `stars`, `license`, `mentions_per_week`.
- at:      when, UTC, to the second. Everything seen in one go shares one `at` (a snapshot).
- value:   a number (num) or a text (text). None is a value too: "looked, and there was none".
           Not having looked, or a lookup that failed, is no row at all, so missing data can
           never read as a change.
- source:  where it came from.

Nothing here knows what a subject is. The table lives in the evidence store's SQLite file and
uses plain SQL, so it moves to another database unchanged. Rows are never updated or deleted.
"""

from __future__ import annotations

import csv
import math
import re
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import UTC, date, datetime
from pathlib import Path

from .db import Database

SCHEMA = """
CREATE TABLE IF NOT EXISTS observations (
    subject TEXT NOT NULL,    -- namespaced: topic:<slug>, <kind>:<id>
    metric TEXT NOT NULL,
    at TEXT NOT NULL,         -- UTC, YYYY-MM-DDTHH:MM:SS+00:00, so text order is time order
    num NUMERIC,              -- the value when it is a number
    text TEXT,                -- the value when it is a text; both NULL: looked, and there was none
    source TEXT NOT NULL,
    PRIMARY KEY (subject, metric, at)
)
"""

# kind is number, text or none. It keeps the text "10" apart from the number 10, and an empty
# text apart from "there was none".
CSV_HEADER = ("subject", "metric", "at", "kind", "value", "source")

Value = int | float | str | None
_SUBJECT = re.compile(r"[a-z0-9_-]+(:[^\s:]+)+")
_METRIC = re.compile(r"[a-z][a-z0-9_]*")
_END = "9999-12-31T23:59:59+00:00"


class Conflict(ValueError):
    """A different value is already stored for this subject, metric and time."""


@dataclass(frozen=True)
class Obs:
    subject: str
    metric: str
    at: str | date
    value: Value
    source: str


@dataclass(frozen=True)
class Change:
    metric: str
    before: Obs
    after: Obs


def utc(when: str | date, end_of_day: bool = False) -> str:
    """Any ISO date or time as UTC to the second. No timezone means UTC. A bare date is its
    first second, or its last with end_of_day (so "up to Dec 16" includes Dec 16)."""
    try:
        if isinstance(when, str):
            when = date.fromisoformat(when) if len(when) == 10 else datetime.fromisoformat(when)
    except ValueError:
        raise ValueError(f"not a date: {when!r} (use YYYY-MM-DD or an ISO time)") from None
    if not isinstance(when, datetime):
        h, m, s = (23, 59, 59) if end_of_day else (0, 0, 0)
        when = datetime(when.year, when.month, when.day, h, m, s, tzinfo=UTC)
    if when.tzinfo is None:
        when = when.replace(tzinfo=UTC)
    return when.astimezone(UTC).replace(microsecond=0).isoformat()


def _checked(o: Obs) -> tuple[str, str, str, int | float | None, str | None, str]:
    where = f"{o.subject} {o.metric}"
    if not _SUBJECT.fullmatch(o.subject):
        raise ValueError(f"subject must look like namespace:name, without spaces: {o.subject!r}")
    if not _METRIC.fullmatch(o.metric):
        raise ValueError(f"metric must be lower_case: {o.metric!r}")
    if not o.source:
        raise ValueError(f"{where}: an observation needs a source")
    num, text = None, None
    if isinstance(o.value, str):
        text = o.value
    elif isinstance(o.value, int | float):
        num = int(o.value) if isinstance(o.value, bool) else o.value
        if not math.isfinite(num) or (isinstance(num, int) and abs(num) >= 2**63):
            raise ValueError(f"{where}: not a storable number: {num}")
    elif o.value is not None:
        raise ValueError(f"{where}: a value is a number, a text or None, not {type(o.value).__name__}")
    return o.subject, o.metric, utc(o.at), num, text, o.source


def _obs(r: dict) -> Obs:
    return Obs(r["subject"], r["metric"], r["at"], r["num"] if r["num"] is not None else r["text"], r["source"])


class Series:
    def __init__(self, db: Database):
        self.db = db
        db.execute(SCHEMA)

    # -- writing ---------------------------------------------------------------

    def record(self, observations: Iterable[Obs]) -> int:
        """Store observations, all or none. Returns how many were new.

        The same value again is ignored, so repeating an import is harmless. A different value for
        a subject, metric and time already stored raises Conflict: history is not rewritten.
        """
        rows = [_checked(o) for o in observations]
        new = 0
        with self.db._lock, self.db.conn as conn:  # one transaction
            for subject, metric, at, num, text, source in rows:
                cur = conn.execute(
                    """INSERT INTO observations (subject, metric, at, num, text, source) VALUES (?,?,?,?,?,?)
                       ON CONFLICT(subject, metric, at) DO NOTHING""", (subject, metric, at, num, text, source))
                if cur.rowcount:
                    new += 1
                    continue
                old = conn.execute("SELECT num, text FROM observations WHERE subject=? AND metric=? AND at=?",
                                   (subject, metric, at)).fetchone()
                if (old["num"], old["text"]) != (num, text):
                    raise Conflict(f"{subject} {metric} at {at} is already stored with another value")
        return new

    # -- reading ---------------------------------------------------------------

    def state(self, subject: str, when: str | date | None = None) -> dict[str, Obs]:
        """The last value of every metric at or before `when` (default: the newest)."""
        rows = self.db.query(
            """SELECT o.* FROM observations o
               JOIN (SELECT metric, MAX(at) AS at FROM observations WHERE subject=? AND at<=? GROUP BY metric) m
                 ON o.metric=m.metric AND o.at=m.at
               WHERE o.subject=? ORDER BY o.metric""",
            (subject, utc(when, end_of_day=True) if when else _END, subject))
        return {r["metric"]: _obs(r) for r in rows}

    def at_or_before(self, subject: str, metric: str, when: str | date) -> Obs | None:
        return self.state(subject, when).get(metric)

    def latest(self, subject: str, metric: str) -> Obs | None:
        return self.state(subject).get(metric)

    def window(self, subject: str, metric: str, start: str | date | None = None,
               end: str | date | None = None) -> list[Obs]:
        """Every value from start to end, both included, oldest first."""
        return [_obs(r) for r in self.db.query(
            "SELECT * FROM observations WHERE subject=? AND metric=? AND at>=? AND at<=? ORDER BY at",
            (subject, metric, utc(start) if start else "", utc(end, end_of_day=True) if end else _END))]

    def baseline(self, subject: str, since: str | date) -> dict[str, Obs]:
        """What to compare with: every metric as it was at `since`, or, for a metric first seen
        later, its first value."""
        first = self.db.query(
            """SELECT o.* FROM observations o
               JOIN (SELECT metric, MIN(at) AS at FROM observations WHERE subject=? GROUP BY metric) m
                 ON o.metric=m.metric AND o.at=m.at
               WHERE o.subject=?""", (subject, subject))
        return {r["metric"]: _obs(r) for r in first} | self.state(subject, since)

    def changes(self, subject: str, since: str | date, until: str | date | None = None) -> list[Change]:
        """Metrics whose value at `until` (default: the newest) differs from the baseline at `since`."""
        before = self.baseline(subject, since)
        return [Change(m, before[m], after) for m, after in self.state(subject, until).items()
                if before[m].at < after.at and before[m].value != after.value]

    def subjects(self, prefix: str = "") -> list[str]:
        """End the prefix with a colon to list a namespace."""
        return [r["subject"] for r in self.db.query(
            "SELECT DISTINCT subject FROM observations WHERE substr(subject, 1, ?)=? ORDER BY subject",
            (len(prefix), prefix))]

    def times(self, prefix: str = "", metric: str | None = None) -> list[str]:
        """Every moment something under this prefix was observed, oldest first."""
        where, params = (" AND metric=?", (metric,)) if metric else ("", ())
        return [r["at"] for r in self.db.query(
            f"SELECT DISTINCT at FROM observations WHERE substr(subject, 1, ?)=?{where} ORDER BY at",
            (len(prefix), prefix, *params))]

    # -- CSV -------------------------------------------------------------------

    def export_csv(self, path: str | Path, prefix: str = "") -> int:
        """Write observations as CSV (columns: CSV_HEADER). Values are written as recorded: text
        from outside may start with `=`, so don't let a spreadsheet run it as a formula."""
        rows = [_obs(r) for r in self.db.query(
            "SELECT * FROM observations WHERE substr(subject, 1, ?)=? ORDER BY subject, metric, at",
            (len(prefix), prefix))]
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(CSV_HEADER)
            for o in rows:
                kind = "none" if o.value is None else "text" if isinstance(o.value, str) else "number"
                w.writerow([o.subject, o.metric, o.at, kind, "" if o.value is None else o.value, o.source])
        return len(rows)

    def import_csv(self, path: str | Path) -> int:
        """Read a CSV in the export format, all or nothing. Returns how many rows were new."""
        out: list[Obs] = []
        with open(path, newline="", encoding="utf-8") as f:
            reader = csv.reader(f)
            if tuple(next(reader, ())) != CSV_HEADER:
                raise ValueError(f"{path}: the header must be {','.join(CSV_HEADER)}")
            for row in reader:
                try:
                    subject, metric, at, kind, raw, source = row
                    o = Obs(subject, metric, at, _parse(kind, raw), source)
                    _checked(o)
                except ValueError as e:
                    raise ValueError(f"{path}, line {reader.line_num}: {e}") from None
                out.append(o)
        return self.record(out)


def _parse(kind: str, raw: str) -> Value:
    if kind == "text":
        return raw
    if kind == "none" and raw == "":
        return None
    if kind == "number":
        return int(raw) if re.fullmatch(r"-?\d+", raw) else float(raw)
    raise ValueError(f"kind must be number, text or none (with an empty value), not {kind!r} with {raw!r}")
