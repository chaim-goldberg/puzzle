"""puzzle watch: what changed in the repos we rely on, in words someone can read in a minute.

A snapshot asks GitHub about every tracked repo and stores the answers as observations
(series.py). The report compares two dates. Three rules keep it honest:

- A call that fails records nothing. "We couldn't look" is never stored, or shown, as a change.
- A repo is its numeric id, so a rename is a rename and not a loss plus a newcomer.
- The report states what GitHub says and what it means for reuse. A star jump is "worth a
  look", not an accusation.

Tracked repos live in the `watched` table: why each one is tracked, and which run and piece
picked it, so a change can name what it affects.
"""

from __future__ import annotations

import json
import math
import re
import statistics
import unicodedata
from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import typer
from rich.console import Console
from rich.markup import escape
from rich.table import Table

from .config import PROJECT_ROOT, main_checkout
from .context import Context
from .db import Database
from .github import API, trim_repo
from .licenses import classify_spdx, license_modes
from .models import Mode, now_iso
from .net import NetError
from .report import code, md, short
from .runstore import RunStore
from .series import Obs, Series, utc

NAMESPACE = "github:repo:"
HISTORY = "github:releases"
_ANSWER = re.compile(re.escape(API) + r"/(?:(?P<search>search/repositories\?.*)|repos/[^/?]+/[^/?]+|repositories/\d+)")
GONE = {404: "GitHub answers 404: deleted, or made private",
        410: "GitHub answers 410: removed",
        451: "GitHub blocks it for legal reasons (451)"}
SCHEMA = """
CREATE TABLE IF NOT EXISTS watched (
    repo_id INTEGER NOT NULL,
    run TEXT NOT NULL,        -- run id, '' when added by name
    piece_id TEXT NOT NULL,   -- '' when added by name
    full_name TEXT NOT NULL,  -- name when added; the current one is an observation
    piece_title TEXT,
    role TEXT,                -- pick | runner-up | ''
    mode TEXT,                -- what the run decided for the piece
    other TEXT,               -- the runner-up of a pick, the pick of a runner-up
    why TEXT,
    added_at TEXT,
    PRIMARY KEY (repo_id, run, piece_id)
)
"""
_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9-]*/(?!\.{1,2}$)[A-Za-z0-9._-]+")


def subject(repo_id: int) -> str:
    return f"{NAMESPACE}{repo_id}"


# ---------------------------------------------------------------------------
# Tracked repos
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Use:
    """Why a repo is tracked: one piece of one run, or a note."""
    run: str = ""
    piece_id: str = ""
    piece_title: str = ""
    role: str = ""
    mode: str = ""
    other: str = ""
    why: str = ""


@dataclass
class Tracked:
    repo_id: int
    name: str
    uses: list[Use] = field(default_factory=list)

    @property
    def picked(self) -> bool:
        return any(u.role == "pick" for u in self.uses)


def tracked(db: Database) -> list[Tracked]:
    """Every tracked repo under its newest known name, in the order they were added."""
    db.execute(SCHEMA)
    series, out = Series(db), {}
    for r in db.query("SELECT * FROM watched ORDER BY rowid"):
        repo = out.get(r["repo_id"])
        if repo is None:
            seen = series.latest(subject(r["repo_id"]), "name")
            repo = out[r["repo_id"]] = Tracked(r["repo_id"], str(seen.value) if seen else r["full_name"])
        repo.uses.append(Use(**{k: r[k] or "" for k in Use.__dataclass_fields__}))
    return list(out.values())


def _known_names(db: Database, repo_id: int) -> list[str]:
    """Every name a repo has had since it was tracked. People still install and clone by the old ones."""
    rows = db.query("""SELECT full_name AS name FROM watched WHERE repo_id=?
                       UNION SELECT text FROM observations WHERE subject=? AND metric='name'""", (repo_id, subject(repo_id)))
    return sorted(r["name"] for r in rows if _NAME.fullmatch(r["name"] or ""))


def _track(db: Database, repo_id: int, name: str, use: Use) -> None:
    db.execute(SCHEMA)
    db.execute(
        """INSERT INTO watched (repo_id, run, piece_id, full_name, piece_title, role, mode, other, why, added_at)
           VALUES (?,?,?,?,?,?,?,?,?,?)
           ON CONFLICT(repo_id, run, piece_id) DO UPDATE SET piece_title=excluded.piece_title,
               role=excluded.role, mode=excluded.mode, other=excluded.other,
               why=COALESCE(NULLIF(excluded.why, ''), why)""",
        (repo_id, use.run, use.piece_id, name, use.piece_title, use.role, use.mode, use.other, use.why, now_iso()))


def add_repos(ctx: Context, names: list[str], why: str = "") -> tuple[list[str], list[tuple[str, str]]]:
    """Track repos by owner/name. Returns (names added, [(name, why not)])."""
    added, failed = [], []
    for given in names:
        name = given.removeprefix("https://github.com/").strip("/")
        if not _NAME.fullmatch(name):
            failed.append((given, "not an owner/name"))
            continue
        _forget(ctx, f"/repos/{name}")  # the name may have changed hands
        try:
            repo = ctx.gh.get_repo(name)
        except (NetError, ValueError):
            repo = None
        if repo is None:
            failed.append((given, "GitHub has no such repo, or didn't answer"))
            continue
        _track(ctx.db, repo.id, repo.full_name, Use(why=why))
        added.append(repo.full_name)
    return added, failed


def _refuse_exam(ctx: Context, run: RunStore) -> None:
    """The held-out exam stays private: its pieces must not reach the shared store or a report."""
    folder, exam = run.dir.resolve(), ctx.cfg.get_path("exam.dir", "private/holdout")
    if any(folder.is_relative_to((root / exam).resolve()) for root in (PROJECT_ROOT, main_checkout(PROJECT_ROOT))) \
            or (folder.parent / "state.json").exists():  # an exam kept elsewhere: exam.py writes this beside its runs
        raise ValueError("that run belongs to a held-out exam, which stays private")


def add_run(ctx: Context, run: RunStore) -> list[str]:
    """Track every pick and runner-up of a run. Adding a run again follows its newest decisions."""
    _refuse_exam(ctx, run)
    titles = {p.id: p.title for p in run.load("pieces").pieces} if run.has("pieces") else {}  # type: ignore[attr-defined]
    decisions = run.load("decide").decisions  # type: ignore[attr-defined]
    ctx.db.execute(SCHEMA)
    ctx.db.execute("DELETE FROM watched WHERE run=?", (run.run_id,))
    names: dict[int, str] = {}
    for d in decisions:
        for role, repo_id, name, other in (("pick", d.pick_repo_id, d.pick, d.runner_up),
                                           ("runner-up", d.runner_up_repo_id, d.runner_up, d.pick)):
            if repo_id and name:
                _track(ctx.db, repo_id, name, Use(run=run.run_id, piece_id=d.piece_id, role=role, mode=d.mode.value,
                                                  piece_title=titles.get(d.piece_id, d.piece_id), other=other or ""))
                names[repo_id] = name
    return list(names.values())


def remove(db: Database, names: list[str]) -> list[str]:
    """Stop tracking, for every run. What was observed stays in the store."""
    wanted, gone = {n.lower() for n in names}, []
    for r in tracked(db):
        if wanted & {str(r.repo_id), *(n.lower() for n in _known_names(db, r.repo_id))}:
            db.execute("DELETE FROM watched WHERE repo_id=?", (r.repo_id,))
            gone.append(r.name)
    return gone


# ---------------------------------------------------------------------------
# Snapshots
# ---------------------------------------------------------------------------


@dataclass
class Snapshot:
    at: str
    read: int = 0
    failures: list[tuple[str, str]] = field(default_factory=list)  # (repo, what we couldn't read and why)


class _NoAnswer(Exception):
    """We learned nothing about the repo. `down`: GitHub isn't serving us at all, so the next repo won't do better."""

    def __init__(self, why: str, down: bool = False):
        super().__init__(why)
        self.down = down


def _ask(ctx: Context, path: str, *final: int) -> tuple[int, Any]:
    """One fresh GitHub call. Returns (status, JSON) for a 200 or a status in `final`; anything
    else is not an answer about the repo and raises."""
    try:
        resp = ctx.fetcher.request(f"{API}{path}", use_cache=False)
    except NetError:
        raise _NoAnswer("no answer", down=True) from None
    if resp.status in final:
        return resp.status, None
    if resp.status != 200:  # a 403 without a rate limit is about this one repo
        down = resp.status in (401, 429) or resp.status >= 500 or "rate limit" in resp.body.lower()
        raise _NoAnswer("no answer" if resp.status == 599 else f"HTTP {resp.status}", down)
    try:
        return 200, resp.json()
    except ValueError:
        raise _NoAnswer("an answer that isn't JSON", down=True) from None


def _is_date(x: Any) -> bool:
    try:
        return isinstance(x, str) and bool(utc(x))
    except ValueError:
        return False


# GitHub's field -> (metric, accepted type). A field that is missing or of another type is not recorded.
_FIELDS = {"full_name": ("name", str), "stargazers_count": ("stars", int), "forks_count": ("forks", int),
           "open_issues_count": ("open_issues", int), "archived": ("archived", bool), "disabled": ("disabled", bool),
           "default_branch": ("default_branch", str)}


def _facts(data: dict) -> dict[str, Any]:
    """What one GitHub answer says about a repo."""
    facts = {metric: data[k] for k, (metric, kind) in _FIELDS.items() if isinstance(data.get(k), kind)}
    if _is_date(data.get("pushed_at")):
        facts["pushed_at"] = data["pushed_at"]
    lic = data.get("license", "")
    if lic is None or isinstance(lic, dict):  # null: GitHub found no license file. NOASSERTION: one it can't identify.
        facts["license"] = None if lic is None else str(lic.get("spdx_id") or "NOASSERTION")
    return facts


def _repo_facts(ctx: Context, repo: Tracked) -> dict[str, Any]:
    status, data = _ask(ctx, f"/repositories/{repo.repo_id}", *GONE)
    if status in GONE:
        return {"status": status}
    if not isinstance(data, dict) or data.get("id") != repo.repo_id:
        raise _NoAnswer("an answer about another repo")
    facts = _facts(data)
    if facts.keys() >= {"name", "stars", "license", "archived"}:
        try:
            ctx.db.upsert_repo(trim_repo(data, "github:repo"))
        except (AttributeError, TypeError, ValueError):
            raise _NoAnswer("an answer we can't read") from None
    return {"status": 200} | facts


def _names_taken(ctx: Context, repo: Tracked, current: str | None) -> dict[str, Any]:
    """The names this repo no longer answers to that lead to another repo now; None when none does.
    Costs a call per such name, so nothing for a repo that is still there under its first name."""
    old = [n for n in _known_names(ctx.db, repo.repo_id) if n.lower() != (current or "").lower()]
    answers = [(n, _ask(ctx, f"/repos/{n}", *GONE)[1]) for n in old]
    taken = [n for n, d in answers if isinstance(d, dict) and d.get("id") not in (None, repo.repo_id)]
    return {"names_taken": " ".join(taken) or None} if old else {}


def _release_facts(ctx: Context, repo: Tracked) -> dict[str, Any]:
    """The latest full release (GitHub leaves out drafts and prereleases); None when there is none."""
    status, data = _ask(ctx, f"/repositories/{repo.repo_id}/releases/latest", 404)
    if status == 404:
        return {"release_tag": None, "release_at": None}
    tag, day = (data.get("tag_name"), data.get("published_at")) if isinstance(data, dict) else (None, None)
    if not isinstance(tag, str) or not _is_date(day):
        raise _NoAnswer("an answer without a tag and a date")
    return {"release_tag": tag, "release_at": day}


def _release_history(ctx: Context, repo: Tracked, n: int) -> list[Obs]:
    """The repo's last n full releases, each dated when it was published.

    Asked once per repo. A version number alone can't say whether v4.0.552 is a new major; the
    release before it can.
    """
    _, data = _ask(ctx, f"/repositories/{repo.repo_id}/releases?per_page={n}")
    by_time: dict[str, str] = {}
    for r in data if isinstance(data, list) else []:
        if isinstance(r, dict) and not r.get("draft") and not r.get("prerelease") and \
                isinstance(r.get("tag_name"), str) and _is_date(r.get("published_at")):
            by_time.setdefault(utc(r["published_at"]), r["tag_name"])  # packages of one repo can share a second
    return [Obs(subject(repo.repo_id), m, at, v, HISTORY)
            for at, tag in by_time.items() for m, v in (("release_tag", tag), ("release_at", at))]


def _forget(ctx: Context, *paths: str) -> None:
    """Drop GitHub's cached answers, so that nobody puts older facts back over what we just read."""
    for path in paths:
        ctx.db.clear_cache(f"{API}{path}")


def snapshot(ctx: Context, at: str | None = None) -> Snapshot:
    """Read every tracked repo from GitHub (two calls each, past the cache) and store the answers.
    A repo's first snapshot takes a third call, for the releases before it, and so does every old name.

    Each repo is stored as soon as it is read, so an interrupted snapshot keeps what it has. Any question that
    GitHub fails to answer for `watch.stop_after_failures` repos in a row isn't asked again.
    """
    series, repos = Series(ctx.db), tracked(ctx.db)
    stamp = utc(at or now_iso())
    taken = set(series.times(NAMESPACE))
    while stamp in taken:  # two snapshots in one second stay two snapshots
        stamp = utc(datetime.fromisoformat(stamp) + timedelta(seconds=1))
    res, missed = Snapshot(at=stamp), Counter[str]()
    limit, n_releases = (int(ctx.cfg["watch"][k]) for k in ("stop_after_failures", "release_history"))

    def ask(repo: Tracked, what: str, call: Callable, *args: Any) -> Any:
        """The answer to one question about one repo, or None with the failure noted."""
        why = "not asked: GitHub had stopped answering"
        if missed[what] < limit:
            try:
                out = call(ctx, repo, *args)
                missed[what] = 0
                return out
            except _NoAnswer as e:
                why, missed[what] = str(e), missed[what] + 1 if e.down else 0
        res.failures.append((repo.name, f"{what}: {why}" if what else why))
        return None

    for repo in repos:
        if (facts := ask(repo, "", _repo_facts)) is None:
            continue
        history: list[Obs] = []
        if facts["status"] == 200:
            facts |= ask(repo, "latest release", _release_facts) or {}
            known = series.window(subject(repo.repo_id), "release_tag")
            if facts.get("release_tag") and n_releases and not any(o.source == HISTORY for o in known):
                history = ask(repo, "earlier releases", _release_history, n_releases) or []
        facts |= ask(repo, "who has its old name", _names_taken, facts.get("name")) or {}
        series.record([*history, *(Obs(subject(repo.repo_id), m, stamp, v, "github:repo") for m, v in facts.items())])
        _forget(ctx, f"/repositories/{repo.repo_id}", *(f"/repos/{n}" for n in _known_names(ctx.db, repo.repo_id)))
        res.read += 1
    return res


@dataclass
class Backfill:
    repos: int = 0
    new: int = 0
    skipped: list[str] = field(default_factory=list)


def backfill(ctx: Context, run: RunStore) -> Backfill:
    """Record what GitHub said earlier about every repo a run scored, from the answers the evidence store still holds.

    Each fact is dated when its answer was fetched. The run's own files can't be used for that: they hold facts
    reused from earlier runs without saying how old they are. A repo with no stored answer gets no history.
    """
    _refuse_exam(ctx, run)
    names = {s.repo_id: s.full_name for p in run.load("score").pieces for s in p.scores}  # type: ignore[attr-defined]
    answers: dict[tuple[int, str], tuple[str, dict]] = {}
    for r in ctx.db.query("SELECT key, url, fetched_at FROM http_cache WHERE status=200 ORDER BY fetched_at, key"):
        if not (m := _ANSWER.fullmatch(r["url"])):
            continue
        at = utc(datetime.fromtimestamp(r["fetched_at"], UTC))
        try:
            data = json.loads(ctx.db.query("SELECT body FROM http_cache WHERE key=?", (r["key"],))[0]["body"])
        except ValueError:
            continue
        for item in data.get("items", [data]) if isinstance(data, dict) else []:
            if isinstance(item, dict) and item.get("id") in names:
                answers.setdefault((item["id"], at), ("github:search" if m["search"] else "github:repo", item))
    new = Series(ctx.db).record(Obs(subject(i), m, at, v, source) for (i, at), (source, item) in answers.items()
                                for m, v in _facts(item).items())
    found = {i for i, _ in answers}
    return Backfill(len(found), new, [n for i, n in names.items() if i not in found])


# ---------------------------------------------------------------------------
# Report
# ---------------------------------------------------------------------------

# most important first
KINDS = {"gone": "Gone", "archived": "Archived", "license": "License changed", "renamed": "Renamed or moved",
         "quiet": "Went quiet", "major": "New major release", "stars": "Unusual star change", "back": "Back"}
_VERSION = re.compile(r"(?P<package>.*?)[vV]?(?P<major>\d+)\.(?P<minor>\d+)(?:\.(?P<patch>\d+))?(?P<rest>.*)", re.S)
# whole markers only: `-rc.1` and `b2`, but not the rc in `-source`
_PRERELEASE = re.compile(r"(?<![a-z])(alpha|beta|rc|dev|pre|preview|prerelease|canary|nightly|next|snapshot|[abm](?=\d+(?![a-z\d])))"
                         r"(?![a-z])", re.I)


def parse_version(tag: str | None) -> tuple[str, int, int, int] | None:
    """(package prefix, major, minor, patch) of a release tag, None if it isn't a finished version."""
    tag = (tag or "")[:200]
    if m := re.fullmatch(r"[vV]?(\d+)", tag):
        return "", int(m[1]), 0, 0
    m = _VERSION.fullmatch(tag)
    if not m or _PRERELEASE.search(m["rest"]):
        return None
    return m["package"], int(m["major"]), int(m["minor"]), int(m["patch"] or 0)


def _clean(text: Any) -> str:
    """Drop control and invisible formatting characters: a tag must not steer a terminal or a page."""
    return "".join(" " if c in "\n\r\t" else c for c in str(text or "")
                   if c in "\n\r\t" or not unicodedata.category(c).startswith("C"))


def _code(text: Any) -> str:
    """Repo-supplied text always goes in a code span: no HTML, links or @mentions in there."""
    return code(_clean(text))


def _link(name: str) -> str:
    return f"[`{name}`](https://github.com/{name})" if _NAME.fullmatch(name) else _code(name)


def _names(names: list[str]) -> str:
    return ", ".join(_code(n) for n in names)


def _title(text: str, width: int) -> str:
    return md(short(_clean(text), width))


def _count(n: int, one: str, many: str | None = None) -> str:
    return f"{n:,} {one if n == 1 else many or one + 's'}"


def _days(start: str, end: str) -> float:
    return (datetime.fromisoformat(utc(end)) - datetime.fromisoformat(utc(start))).total_seconds() / 86400


def _plan(run: str) -> str:
    return re.sub(r"^\d{8}-\d{6}-", "", run) + " plan"


@dataclass
class _View:
    """One tracked repo at both ends of the report's period."""
    repo: Tracked
    since: str
    before: dict[str, Obs]  # as it was at `since`, or the first value after it
    now: dict[str, Obs]

    def was(self, metric: str) -> Any:
        """The value already known when the period began, None if we first looked later."""
        return self.before[metric].value if metric in self.before and str(self.before[metric].at) <= self.since else None

    def val(self, metric: str) -> Any:
        return self.now[metric].value if metric in self.now else None

    def changed(self, metric: str) -> tuple[Any, Any] | None:
        """(before, after) if both are known and differ."""
        b, n = self.before.get(metric), self.now.get(metric)
        return (b.value, n.value) if b and n and b.at < n.at and b.value != n.value else None

    @property
    def link(self) -> str:
        return _link(self.repo.name)

    @property
    def gained(self) -> int | None:
        """Stars since the count before, None without two counts."""
        b, n = self.before.get("stars"), self.now.get("stars")
        return n.value - b.value if b and n and b.at < n.at else None  # type: ignore[operator]

    @property
    def star_days(self) -> float:
        return _days(str(self.before["stars"].at), str(self.now["stars"].at)) if self.gained is not None else 0.0

    @property
    def star_pct(self) -> float:
        """Growth in percent; endless when it began at 0."""
        if not self.gained:
            return 0.0
        return 100 * self.gained / b if (b := self.before["stars"].value) else math.inf  # type: ignore[operator]

    @property
    def asked(self) -> str:
        """When we last knew the latest release before this period. Later than that, any release is news."""
        return min([self.since, *(str(self.before[m].at) for m in ("name", "release_tag") if m in self.before)])

    @property
    def newer_release(self) -> bool:
        return bool(self.val("release_tag")) and _days(self.asked, self.val("release_at")) > 0

    @property
    def new_taken(self) -> set[str]:
        """Old names that another repo got in this period."""
        return set((self.val("names_taken") or "").split()) - set((self.was("names_taken") or "").split())


class _Report:
    def __init__(self, ctx: Context, since: str, last: str, repos: list[Tracked]):
        self.ctx, self.since, self.last = ctx, since, last
        self.cfg = ctx.cfg["watch"]
        self.policy = ctx.cfg.get("policy", {})
        self.series = Series(ctx.db)
        self.total = len(repos)
        views = [self._view(r) for r in repos]
        self.unread = [v for v in views if self._behind(v, "status")]
        self.unread_release = [v for v in views if v.val("status") == 200 and v not in self.unread
                               and self._behind(v, "release_tag")]
        self.views = [v for v in views if "name" in v.now or "status" in v.now]
        # a repo seen at one moment only has nothing to be compared with, but it was there when it was tracked
        self.new = [v for v in self.views if v not in self.unread and v.val("status") not in GONE
                    and len({s[m].at for s in (v.before, v.now) for m in ("name", "status") if m in s}) == 1]
        self.old = [v for v in self.views if v not in self.new]

    def _view(self, r: Tracked) -> _View:
        s = subject(r.repo_id)
        before, now = self.series.baseline(s, self.since), self.series.state(s, self.last)
        # the history says what came out and when, not which release GitHub called the latest: only our own answers do
        if asked := [o for o in self.series.window(s, "release_tag", None, self.last) if o.source != HISTORY]:
            before["release_tag"] = next((o for o in reversed(asked) if str(o.at) <= self.since), asked[0])
        return _View(r, self.since, before, now)

    def _behind(self, v: _View, metric: str) -> bool:
        return metric not in v.now or str(v.now[metric].at) < self.last

    # -- findings, one method per kind; each returns a sentence or None ----------

    def gone(self, v: _View) -> str | None:
        status = v.val("status")
        if status not in GONE:
            return f"{v.link} is now marked disabled by GitHub, so its code may not be reachable." \
                if v.changed("disabled") == (0, 1) else None
        if v.was("status") in GONE:
            return f"{_code(v.repo.name)} is still gone.{self.taken(v.new_taken)}" if v.new_taken else None
        first = next(o for o in self.series.window(subject(v.repo.repo_id), "status", v.before["status"].at, self.last)
                     if o.value in GONE)
        return (f"{_code(v.repo.name)}: {GONE[status]}. First seen missing on {str(first.at)[:10]}."
                f"{self.taken(v.new_taken)}")

    @staticmethod
    def taken(names: set[str]) -> str:
        return f" A different repo now has the name {_names(sorted(names))}: don't install or clone by that name " \
               "before checking who owns it." if names else ""

    def archived(self, v: _View) -> str | None:
        if v.changed("archived") == (0, 1):
            return f"{v.link} is now read-only: expect no more fixes or releases."
        return None

    def license(self, v: _View) -> str | None:
        change = v.changed("license")
        if not change:
            return None
        (old_modes, _), (modes, why) = (license_modes(classify_spdx(x), self.policy) for x in change)
        old, new = (("no license" if x is None else "a license GitHub can't identify" if x == "NOASSERTION"
                     else _code(x)) for x in change)
        # a run reads the license files itself, so it may have chosen more than GitHub's old label allows
        broken = [u for u in v.repo.uses if u.role == "pick" and u.mode in {m.value for m in Mode} - {"build"}
                  and u.mode not in {m.value for m in modes}]
        text = f"{v.link} went from {old} to {new}. "
        text += "The reuse rules stay the same." if modes == old_modes and not broken else md(why)
        if change[0] and (broken or set(old_modes) - set(modes)):
            text += " Versions released under the old license normally stay under it."
        for u in broken:
            text += f" The {md(_clean(_plan(u.run)))} chose {u.mode}, " + (
                "so read its license file first." if change[1] in (None, "NOASSERTION") else "which our policy no longer allows.")
        return text

    def renamed(self, v: _View) -> str | None:
        old, new = v.changed("name") or ("", "")
        if old.lower() == new.lower():
            return f"{v.link} had another name before.{self.taken(v.new_taken)}" if v.new_taken else None
        same = old.split("/")[0].lower() == new.split("/")[0].lower()
        text = f"{_code(old)} is now {_link(new)}: " + (
            "same owner, new name." if same else
            "a new owner. Check who publishes its releases before the next upgrade.")
        return text + (self.taken(v.new_taken) or (" Old links redirect until someone takes the old name." if same else ""))

    def quiet_since(self, v: _View, at: str) -> bool:
        pushed = v.val("pushed_at")
        return bool(pushed) and _days(pushed, at) >= float(self.cfg["quiet_months"]) * 30.44

    def quiet(self, v: _View) -> str | None:
        if v.val("archived") or not self.quiet_since(v, str(v.now["pushed_at"].at)) or \
                self.quiet_since(v, str(v.before["pushed_at"].at)):
            return None
        return (f"{v.link} has had no push for {self.cfg['quiet_months']} months "
                f"(last one {str(v.val('pushed_at'))[:10]}). It may be finished, or left behind.")

    def major(self, v: _View) -> str | None:
        if not v.val("release_tag") or not (v.newer_release or v.changed("release_tag")):
            return None
        tag, day = str(v.val("release_tag")), str(v.val("release_at"))[:10]
        new = parse_version(tag)
        if new is None:
            return None
        # the highest version of the same package that was out when we last asked
        earlier = [(p, o.value) for o in self.series.window(subject(v.repo.repo_id), "release_tag", None, v.asked)
                   if o.value and (p := parse_version(str(o.value))) and p[0] == new[0]]
        if not earlier or new[1] <= (last := max(earlier))[0][1]:
            return None
        year = int(day[:4])  # 2026.1 is a date, and so is v26.1 when it follows v25
        if new[1] == year or (new[1] == year % 100 and last[0][1] == new[1] - 1):
            return None
        return (f"{v.link} released {_code(tag)} on {day} (was {_code(last[1])}). Read its notes before "
                "upgrading: expect breaking changes.")

    def stars(self, v: _View) -> str | None:
        """Growth has to beat both the repo's own pace and the tracked group; a loss only the group."""
        c = self.cfg["stars"]
        if not v.gained or v.star_days < c["min_days"]:
            return None
        rates = [o.star_pct / o.star_days for o in self.old
                 if o is not v and o.star_days >= c["min_days"] and o.before["stars"].value]
        group = statistics.median(rates) if len(rates) >= c["min_group"] else None
        rate, pace = v.star_pct / v.star_days, v.gained / v.star_days
        moved = f"{v.link}: {v.gained:+,} stars ({_pct(v.star_pct) if v.before['stars'].value else 'from 0'}) " \
                f"in {_count(round(v.star_days), 'day')}"
        if -v.gained >= c["min_loss"] and -v.star_pct >= c["loss_pct"]:
            if group is not None and rate > min(group, 0) * c["group_ratio"]:
                return None
            return f"{moved}. A loss this size is worth a look."
        own, known = self._own_pace(v)
        if v.gained < c["min_gain"] or (own is None and group is None):
            return None
        if (own is not None and pace < own * c["own_ratio"]) or \
                (group is not None and rate < max(group, 0) * c["group_ratio"]):
            return None
        text = f"{moved}, {_times(pace, own)} its pace before that." if known and own is not None else \
            f"{moved}. We have under {c['min_history_days']} days of earlier counts, too few to say what is usual for it."
        if group is not None:
            text += f" The typical tracked repo {'lost' if group < 0 else 'grew'} {_pct(group * v.star_days)} in that time."
        if v.val("release_tag"):
            text += f" Its latest release is {_code(v.val('release_tag'))}, from {str(v.val('release_at'))[:10]}."
        return text + " Could be a launch or campaign: worth a look before trusting the count."

    def _own_pace(self, v: _View) -> tuple[float | None, bool]:
        """Stars a day before the period, and whether recorded counts say so. Without enough of them it is the
        average since the repo was created: good enough to leave a steady grower out, not to quote."""
        first, start = self.series.window(subject(v.repo.repo_id), "stars")[0], v.before["stars"]
        if (days := _days(str(first.at), str(start.at))) >= self.cfg["stars"]["min_history_days"]:
            return max(0.0, (start.value - first.value) / days), True  # type: ignore[operator]
        repo = self.ctx.db.get_repo(v.repo.repo_id)
        if repo and repo.created_at and (days := _days(repo.created_at, str(start.at))) > 1:
            return start.value / days, False  # type: ignore[operator]
        return None, False

    def back(self, v: _View) -> str | None:
        if v.val("status") == 200:
            away = [o for o in self.series.window(subject(v.repo.repo_id), "status", v.before["status"].at, self.last)
                    if o.value in GONE]
            if away:
                return f"{v.link} is back. It was missing on {str(away[-1].at)[:10]}: check that it is still the same project."
        if v.changed("archived") == (1, 0):
            return f"{v.link} was unarchived: it takes changes again."
        return None

    # -- layout ------------------------------------------------------------------

    def uses(self, v: _View, kind: str) -> list[str]:
        """What a finding touches: one line per piece, picks first."""
        how = {"depend": "as a dependency", "copy": "to copy code from", "adapt": "to adapt",
               "reference": "to learn from, not to install"}
        out = []
        for u in sorted(v.repo.uses, key=lambda u: u.role != "pick"):
            piece = f"for “{_title(u.piece_title, 90)}” in the {md(_clean(_plan(u.run)))}"
            if u.role == "pick":
                other = kind in ("gone", "archived", "license", "quiet") and u.other
                out.append(f"Picked {how.get(u.mode, u.mode)} {piece}." + (f" The runner-up was {_code(u.other)}." if other else ""))
            elif u.role:
                out.append(f"Runner-up {piece}.")
            elif u.why:
                out.append(f"Tracked because: {md(_clean(u.why))}")
        return out

    def small_change(self, v: _View) -> bool:
        return v.newer_release or bool(v.changed("release_tag") or v.changed("default_branch")) or \
            v.gained is None or abs(v.star_pct) >= float(self.cfg["table_min_star_pct"])

    def row(self, v: _View) -> str:
        release = ""
        if v.newer_release:
            release = f"{_code(v.val('release_tag'))} on {str(v.val('release_at'))[:10]}"
        elif c := v.changed("release_tag"):  # pulled, promoted, or another one marked as the latest
            release = "latest release {} → {}".format(*(_code(x) if x else "none" for x in c))
        note = "default branch {} → {}".format(*map(_code, c)) if (c := v.changed("default_branch")) else ""
        used = "; ".join(dict.fromkeys(f"{_title(u.piece_title, 60)} ({u.role})" for u in v.repo.uses if u.role))
        stars = f"{v.val('stars'):,}" if v.val("stars") is not None else "?"
        change = "?" if v.gained is None else f"{v.gained:+,}"
        if v.gained is not None and (day := str(v.before["stars"].at)[:10]) != self.since[:10]:
            change += f" since {day}"  # not counted on the day the title starts
        return f"| {v.link} | {stars} | {change} | {'; '.join(x for x in (release, note) if x)} | {used} |"

    def standing(self, views: list[_View]) -> list[str]:
        """Things that are still true, so no news, but easy to forget."""
        out = []
        gone = [v for v in views if v.val("status") in GONE]
        archived = [v for v in views if v not in gone and v.val("archived")]
        quiet = [v for v in views if v not in gone + archived and "pushed_at" in v.now
                 and self.quiet_since(v, str(v.now["pushed_at"].at))]
        for text, some in (("gone from GitHub", gone), ("archived", archived),
                           (f"no push in over {self.cfg['quiet_months']} months", quiet)):
            by_role = [(_names([v.repo.name for v in some if v.repo.picked]), " (picks)"),
                       (_names([v.repo.name for v in some if not v.repo.picked]), " (the rest)")]
            if some:
                out.append(f"{text}: " + ", ".join(n + (role if by_role[0][0] else "") for n, role in by_role if n))
        return out

    def table(self, views: list[_View]) -> list[str]:
        rows = sorted(views, key=lambda v: (not v.repo.picked, -abs(v.star_pct)))
        return ["| Repo | Stars | Change | New since then | Used for |", "|---|--:|--:|---|---|", *map(self.row, rows)]

    def render(self) -> str:
        found: dict[str, list[tuple[_View, str]]] = {k: [] for k in KINDS}
        for v in self.old:
            for kind in KINDS:
                if v.val("status") in GONE and kind != "gone":
                    break
                needs = {"gone": "status", "back": "name", "quiet": "pushed_at", "major": "release_tag"}.get(kind, "name")
                if needs in v.now and (text := getattr(self, kind)(v)):
                    found[kind].append((v, text))
        hit = {v.repo.repo_id for some in found.values() for v, _ in some}
        rest = [v for v in self.old if v.repo.repo_id not in hit]
        small = [v for v in rest if v.val("status") not in GONE and self.small_change(v)
                 and not (v in self.unread and v.gained is None)]
        start, end = self.since[:10], self.last[:10]
        same = [v for v in rest if v not in small and v not in self.unread]
        late = [v for v in same if "stars" in v.before and str(v.before["stars"].at)[:10] > start]
        same = [v for v in same if v not in late]
        counts = [f"**{len(hit)} need{'s' if len(hit) == 1 else ''} a look**" if hit else "nothing needs a look"]
        unread = [v for v in self.unread if v not in small and v.repo.repo_id not in hit]
        counts += [f"{n} {what}" for n, what in ((len(small), "had small changes"), (len(same), "barely changed"),
                                                 (len(late), "counted for only part of that time"),
                                                 (len(self.new), "seen for the first time"), (len(unread), "not read")) if n]
        out = [f"# What changed in the repos we track, {start} to {end}", "",
               f"{_count(self.total, 'repo')} over {_count(round(_days(self.since, self.last)), 'day')}: " + ", ".join(counts) + ".", ""]
        for kind, title in KINDS.items():
            if not found[kind]:
                continue
            out += [f"## {title}", ""]
            for v, text in sorted(found[kind], key=lambda x: not x[0].repo.picked):
                out += [f"- {text}", *(f"  - {line}" for line in self.uses(v, kind))]
            out.append("")
        out += ["## Everything else", ""]
        if small:
            out += [*self.table(small), ""]
        tail = []
        if same:
            tail.append(f"**No change worth a row** ({len(same)}): {_names([v.repo.name for v in same])}.")
        if late:
            tail.append("**Counted for only part of that time**, with no change worth a row since: "
                        + ", ".join(f"{_code(v.repo.name)} (from {str(v.before['stars'].at)[:10]})" for v in late) + ".")
        if self.new:
            tail.append(f"**Seen for the first time**, so nothing to compare yet: {_names([v.repo.name for v in self.new])}.")
        if standing := self.standing([v for v in self.old if v.repo.repo_id not in hit] + self.new):
            tail.append("**Still true from before**: " + "; ".join(standing) + ".")
        tail += self.unread_lines()
        out += [x for line in tail for x in (line, "")]
        return "\n".join(out + self.notes()).rstrip() + "\n"

    def unread_lines(self) -> list[str]:
        missing = [_code(v.repo.name) for v in self.unread] + [f"{_code(v.repo.name)} (latest release)" for v in self.unread_release]
        return [f"**Not read in the snapshot of {self.last[:10]}** (no answer, or added since), so changes may be missing: "
                f"{', '.join(missing)}."] if missing else []

    def notes(self) -> list[str]:
        roles = "A pick is the repo a saved Puzzle run chose for one piece of a plan; the runner-up was its second choice. "
        return ["---", "", (roles if any(u.role for v in self.views for u in v.repo.uses) else "") + "Dates are UTC."]


def _pct(x: float) -> str:
    """The size of a change in percent: 0.034%, 4.7%, 150%."""
    x = abs(x)
    return "under 0.01%" if 0 < x < 0.01 else f"{x:,.0f}%" if x >= 10 else f"{x:.2g}%"


def _times(a: float, b: float) -> str:
    if b <= 0:
        return "well over"
    return f"{a / b:,.0f}×" if a / b >= 10 else f"{a / b:.1f}×"


def report(ctx: Context, since: str | None = None) -> str:
    """What changed between `since` and the last snapshot, as markdown.

    Without `since` it compares with the newest observations at least `watch.baseline_min_days` older
    than the last snapshot, so running `snapshot` twice in a day doesn't hide the week before.
    """
    title = "# What changed in the repos we track\n\n"
    start = utc(since, end_of_day=True) if since else ""
    repos, series = tracked(ctx.db), Series(ctx.db)
    if not repos:
        return title + "No repos are tracked yet. Start with `puzzle watch add owner/name` or `puzzle watch add --run RUN`.\n"
    subjects = {subject(r.repo_id) for r in repos}
    live = sorted({str(o.at) for s in subjects for o in series.window(s, "status")})
    if not live:
        return title + (f"{_count(len(repos), 'repo is', 'repos are')} tracked, but no snapshot has been taken yet. "
                        "Run `puzzle watch snapshot`.\n")
    last = live[-1]
    seen = sorted({*live, *(str(o.at) for s in subjects for o in series.window(s, "name"))})
    if start >= last:
        raise ValueError(f"the last snapshot is from {last[:10]}: --since needs an earlier date")
    limit = start or utc(datetime.fromisoformat(last) - timedelta(days=float(ctx.cfg["watch"]["baseline_min_days"])))
    start = max((t for t in seen if t <= limit), default=seen[0] if since else last)  # the date the numbers are really from
    r = _Report(ctx, start, last, repos)
    if start >= last:
        have = f"Only one snapshot so far ({last[:10]})" if len(live) == 1 else "The snapshots so far are too close together"
        lines = [f"{have}, so there is nothing to compare. Take another in a week or so.", "",
                 "## Where things stand", "", f"Tracked: {_names([v.repo.name for v in r.views])}.", ""]
        if standing := r.standing(r.views):
            lines += ["Worth knowing already: " + "; ".join(standing) + ".", ""]
        return title + "\n".join(lines + r.unread_lines()).rstrip() + "\n"
    return r.render()


# ---------------------------------------------------------------------------
# puzzle watch ...
# ---------------------------------------------------------------------------

app = typer.Typer(no_args_is_help=True, help="Track repos over time and report what changed.")
console = Console()


def _context() -> Context:
    from .cli import ctx_from_state  # cli imports this module

    return ctx_from_state(tag="watch", llm="none")


def _run(path: Path) -> RunStore:
    from .cli import resolve_run

    return resolve_run(path)


def _fail(message: str) -> typer.Exit:
    console.print(f"[red]{escape(message)}[/red]")
    return typer.Exit(1)


@app.command("add")
def add_cmd(names: list[str] | None = typer.Argument(None, help="owner/name ..."),
            run: Path | None = typer.Option(None, help="Track every pick and runner-up of this run"),
            why: str = typer.Option("", help="Why these repos matter (shown in the report)")):
    """Track repos by name, or everything a run recommended."""
    if not names and not run:
        raise _fail("Give owner/name, or --run RUN.")
    ctx = _context()
    try:
        added, failed = add_repos(ctx, names or [], why)
        if run:
            added += add_run(ctx, _run(run))
    except FileNotFoundError as e:
        raise _fail(f"no decisions to read in that run: {e.filename}") from None
    except ValueError as e:
        raise _fail(str(e)) from None
    finally:
        ctx.close()
    console.print(escape(f"Tracking {_count(len(added), 'repo')}: {', '.join(added)}"))
    if run:
        console.print(escape(f"Its history can start before today: puzzle watch backfill --run {run}"), soft_wrap=True)
    if failed:
        raise _fail("\n".join(f"{n}: {w}" for n, w in failed))


@app.command("remove")
def remove_cmd(names: list[str] = typer.Argument(..., help="owner/name (an old name works) or id")):
    """Stop tracking repos. What was recorded stays."""
    ctx = _context()
    try:
        gone = remove(ctx.db, names)
    finally:
        ctx.close()
    if not gone:
        raise _fail("None of these are tracked.")
    console.print(escape(f"No longer tracking {', '.join(gone)}"))


@app.command("list")
def list_cmd():
    """Tracked repos, why, and when they were last read."""
    ctx = _context()
    try:
        series, t = Series(ctx.db), Table("repo", "tracked for", "last read")
        for r in tracked(ctx.db):
            uses = "\n".join(f"{u.piece_title} ({u.role}, {_plan(u.run)})" if u.role else u.why or "added by name" for u in r.uses)
            seen = series.latest(subject(r.repo_id), "status")
            t.add_row(escape(_clean(r.name)), escape(uses), str(seen.at)[:10] if seen else "never")
        console.print(t)
    finally:
        ctx.close()


@app.command("snapshot")
def snapshot_cmd():
    """Read every tracked repo from GitHub now and store what it says."""
    ctx = _context()
    try:
        n = len(tracked(ctx.db))
        if not n:
            raise _fail("No repos are tracked yet: puzzle watch add owner/name")
        console.print(f"Reading {_count(n, 'repo')} from GitHub, two or three calls each...")
        res = snapshot(ctx)
    finally:
        ctx.close()
    console.print(f"Read {res.read} of {n} at {res.at}")
    for name, why in res.failures:
        console.print(f"[yellow]not read[/yellow] {escape(_clean(name))}: {escape(why)}")
    if not res.read:
        raise typer.Exit(1)


@app.command("backfill")
def backfill_cmd(run: Path = typer.Option(..., help="A saved run folder")):
    """Record what GitHub said earlier about a run's repos, so history starts before today."""
    ctx = _context()
    try:
        res = backfill(ctx, _run(run))
    except FileNotFoundError as e:
        raise _fail(f"no scores to read in that run: {e.filename}") from None
    except ValueError as e:
        raise _fail(str(e)) from None
    finally:
        ctx.close()
    console.print(f"Recorded {_count(res.new, 'new observation')} about {_count(res.repos, 'repo')}")
    if res.skipped:
        console.print(escape(f"No dated answer left in the store for: {', '.join(res.skipped)}"))


@app.command("report")
def report_cmd(since: str | None = typer.Option(None, help="Compare with this date, YYYY-MM-DD (default: the snapshot before)"),
               out: Path | None = typer.Option(None, help="Write the markdown here instead of printing it")):
    """What changed since the snapshot before, most important first (markdown)."""
    ctx = _context()
    try:
        text = report(ctx, since)
    except ValueError as e:
        raise _fail(str(e)) from None
    finally:
        ctx.close()
    if not out:
        typer.echo(text)
        return
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8")
    console.print(escape(f"wrote {out}"))
