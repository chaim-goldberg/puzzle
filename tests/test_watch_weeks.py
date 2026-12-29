"""puzzle watch over many weeks: every real change is news in exactly one report, whatever goes wrong in between.

A made-up GitHub changes at random while snapshots fail, come twice, or are cut off, and reports are asked for
again, late or looking back. `World` keeps its own record of what GitHub told us and when. Each report has to say
exactly what is different in that record since the report before, no more and no less.
"""

import json
import os
import random
import re
from collections import Counter
from datetime import datetime, timedelta

import pytest
from test_watch import make_run, section

from puzzle.models import Mode
from puzzle.net import Response
from puzzle.series import utc
from puzzle.watch import add_run, report, snapshot

START, WEEKS, REPOS = datetime.fromisoformat("2026-01-05T09:00:00+00:00"), 16, 7
QUIET = timedelta(days=12 * 30.44)
SEEDS = range(*map(int, os.environ.get("WATCH_SEEDS", "0:40").split(":")))  # more for a longer hunt: WATCH_SEEDS=0:1000


class Cut(BaseException):
    """The power goes out."""


class World:
    def __init__(self, rng):
        self.rng, self.n = rng, 0
        self.repos = {i: {
            "id": i, "full_name": f"own{i}/r{i}", "stargazers_count": 1000 * i, "license": {"spdx_id": f"L-{i}"}, "archived": False,
            "disabled": False, "default_branch": "main", "created_at": "2020-01-01T00:00:00Z",
            "pushed_at": utc(START - QUIET + timedelta(days=rng.uniform(-20, 7 * WEEKS)))} for i in range(1, REPOS + 1)}
        self.gone, self.squatted = set(), set()
        self.releases = {i: [("v1.0.0", utc(START - timedelta(days=90)))] for i in self.repos}
        self.owner_of = {r["full_name"]: i for i, r in self.repos.items()}  # every name a repo ever had
        self.told = {i: {"name": [("", r["full_name"])]} for i, r in self.repos.items()}  # metric -> [(when, value)]; the run's word
        self.failing, self.calls_left, self.at, self.said = 0.0, None, "", {}

    # -- GitHub's side ---------------------------------------------------------

    def change(self, now):
        i, self.n = self.rng.choice(list(self.repos)), self.n + 1
        r, new = self.repos[i], self.n
        what = self.rng.choice(["rename", "move", "squat", "squat", "license", "archive", "disable", "vanish", "return", "major", "minor",
                                "pull", "branch", "stars", "stars"])
        if what in ("rename", "move"):
            r["full_name"] = f"{r['full_name'].split('/')[0] if what == 'rename' else f'corp{new}'}/n{new}"
            self.owner_of[r["full_name"]] = i
        elif what == "squat":
            free = [n for n, rid in self.owner_of.items() if rid in self.gone or n != self.repos[rid]["full_name"]]
            self.squatted |= set(self.rng.sample(sorted(free), min(1, len(free))))
        elif what == "vanish":
            self.gone.add(i)
        elif what == "return" and r["full_name"] not in self.squatted:
            self.gone.discard(i)
        elif what in ("major", "minor"):
            self.releases[i].append((f"v{new + 1}.0.0" if what == "major" else f"v1.{new}.0", utc(now)))
        elif what == "pull" and self.releases[i]:
            self.releases[i].pop()
        elif what in ("archive", "disable"):
            r[f"{what}d"] = not r[f"{what}d"]
        elif what == "license":
            r["license"] = {"spdx_id": f"L-new{new}"}
        elif what == "branch":
            r["default_branch"] = f"branch{new}"
        elif what == "stars":
            r["stargazers_count"] = max(1, int(r["stargazers_count"] * self.rng.choice([0.9, 0.999, 1.004, 1.03, 1.4])))

    def answer(self, path):
        """(repo asked about, what about it, status, body)"""
        if m := re.fullmatch(r"/repositories/(\d+)(/releases.*)?", path):
            i = int(m[1])
            if i in self.gone:
                return i, "repo", 404, {"message": "Not Found"}
            if not m[2]:
                return i, "repo", 200, self.repos[i]
            listed = [{"tag_name": t, "published_at": d} for t, d in self.releases[i][::-1]]
            if "latest" not in path:
                return i, "history", 200, listed
            return (i, "release", 200, listed[0]) if listed else (i, "release", 404, {})
        name = path.removeprefix("/repos/")
        i = self.owner_of[name]
        if name in self.squatted:
            return i, name, 200, {"id": 9000 + i, "full_name": name}
        return (i, name, 404, {}) if i in self.gone else (i, name, 200, self.repos[i])

    def request(self, method, url, headers, body):
        i, what, status, data = self.answer(url.removeprefix("https://api.github.com"))
        if self.calls_left is not None:
            self.calls_left -= 1
            if self.calls_left < 0:
                self.said.pop(i, None)  # nothing about this repo gets stored
                raise Cut
        if self.rng.random() < self.failing:
            status, data = self.rng.choice([(599, {}), (403, {"message": "blocked"}), (502, {})])
        self.said.setdefault(i, {})[what] = (status, json.loads(json.dumps(data)))
        return Response(status, {}, json.dumps(data), url)

    # -- our side ----------------------------------------------------------------

    def learn(self):
        """Write down what the last snapshot was told."""
        for i in self.said:
            said, told = self.said[i], self.told[i]
            status, r = said["repo"]
            if status not in (200, 404):
                continue
            facts = {"status": status}
            if status == 200:
                facts |= {"name": r["full_name"], "stars": r["stargazers_count"], "license": r["license"]["spdx_id"],
                          "archived": r["archived"], "disabled": r["disabled"], "branch": r["default_branch"], "pushed": r["pushed_at"]}
                status, latest = said.get("release", (0, {}))
                if status in (200, 404):
                    facts["release"] = (latest["tag_name"], latest["published_at"]) if status == 200 else (None, None)
            names = {n: s for n, s in said.items() if "/" in n}
            if names and all(status in (200, 404) for status, _ in names.values()):
                facts["taken"] = {n for n, (status, d) in names.items() if status == 200 and d["id"] != i}
            for metric, value in facts.items():
                told.setdefault(metric, []).append((self.at, value))
        self.said = {}

    def news(self, i, since, until):
        """What a report over this period has to say about one repo, and its star change."""
        def ends(metric):
            seen = [x for x in self.told[i].get(metric, []) if x[0] <= until]
            return ([x for x in seen if x[0] <= since] or seen[:1])[-1:] + seen[-1:] or [(None, None)] * 2

        out, looked = set(), [at for at, _ in self.told[i].get("status", []) if at <= until]
        if not looked:
            return out, None
        for metric in ("name", "license", "branch"):
            (_, a), (_, b) = ends(metric)
            if a != b:
                out.add((metric, b))
        for metric, on, off in (("archived", "archived", "unarchived"), ("disabled", "disabled", "enabled")):
            (_, a), (_, b) = ends(metric)
            if a != b:
                out.add(on if b else off)
        (seen, before), (_, now) = ends("status")
        if now == 404 and (before == 200 or seen > since):
            out.add("gone")
        if now == 200 and any(s == 404 and seen <= at <= until for at, s in self.told[i]["status"]):
            out.add("back")
        taken = [(at, names) for at, names in self.told[i].get("taken", []) if at <= until]
        if taken:
            out |= {("taken", n) for n in taken[-1][1] - next((names for at, names in taken[::-1] if at <= since), set())}
        (at, a), (_, b) = ends("release")
        if at and (a != b or (at > since and at > looked[0] and b[0] and b[1] > looked[0])):  # else: old when we first looked
            out.add(("release", b[0]))
        (at, _), (now, pushed) = ends("pushed")
        if at and not ends("archived")[1][1]:
            a, b, pushed = (datetime.fromisoformat(x) for x in (at, now, pushed))
            if a - pushed < QUIET <= b - pushed:
                out.add("quiet")
        (at, a), (now, b) = ends("stars")
        gained = b - a if at and at < now else None
        if gained and abs(100 * gained / a) >= 1:
            out.add(("stars", gained))
        return out, gained


def shown(world, md):
    """What a report says, per repo: (news, star change, a release it names without calling it new)."""
    news, stars, named = {i: set() for i in world.repos}, {}, {}

    def lines(title):
        for line in section(md, title).splitlines():
            if line.startswith("- "):
                yield world.owner_of[re.search(r"`([^`]+)`", line)[1]], line

    for title, kind in (("Gone", "gone"), ("Disabled", "disabled"), ("Archived", "archived"), ("Went quiet", "quiet")):
        for i, line in lines(title):
            news[i] |= {kind} if "still gone" not in line else set()
    for says, kind in (("is back", "back"), ("was unarchived", "unarchived"), ("no longer marked disabled", "enabled")):
        for i, line in lines("Back"):
            news[i] |= {kind} if says in line else set()
    for title, pattern, kind in (("License changed", r" to `([^`]+)`", "license"), ("Renamed or moved", r"is now \[?`([^`]+)`", "name"),
                                 ("New major release", r"released `([^`]+)`", "release")):
        for i, line in lines(title):
            news[i] |= {(kind, token) for token in re.findall(pattern, line)}
    for title in ("Gone", "Renamed or moved"):
        for i, line in lines(title):
            for names in re.findall(r"now has the name (.+?): don't", line):
                news[i] |= {("taken", n) for n in re.findall(r"`([^`]+)`", names)}
    for i, line in lines("Unusual star change"):
        stars[i] = [int(re.search(r": ([+-][\d,]+) stars", line)[1].replace(",", ""))]
        named[i] = re.search(r"latest release is `([^`]+)`", line)
    for row in re.findall(r"^\| \[?`.*$", md, re.M):
        cells = [c.strip() for c in row.strip("|").split("|")]
        i = world.owner_of[re.search(r"`([^`]+)`", cells[0])[1]]
        stars.setdefault(i, []).append(None if cells[2] == "?" else int(cells[2].split()[0].replace(",", "")))
        for note in filter(None, cells[3].split("; ")):
            kind = "branch" if note.startswith("default branch") else "release"
            token = re.search(r"→ `?([^`]+)|^`([^`]+)` on ", note)
            news[i].add((kind, None if token[1] == "none" else token[1] or token[2]))
    return news, stars, {i: m[1] for i, m in named.items() if m}


@pytest.mark.parametrize("seed", SEEDS)
def test_every_change_is_news_in_exactly_one_report(synth_ctx, tmp_path, seed):
    ctx, rng = synth_ctx, random.Random(seed)
    world, told = World(rng), Counter()
    ctx.fetcher.transport, ctx.fetcher.retries = world, 0
    first_names = {i: r["full_name"] for i, r in world.repos.items()}
    tracked, ended = 0, None

    def check(since, until):
        nonlocal ended
        md = report(ctx)
        news, stars, named = shown(world, md)
        for i in range(1, tracked + 1):
            want, gained = world.news(i, since or "", until)
            loose = {("release", named[i])} & want if i in named else set()
            for n in stars.get(i, []):
                assert n == gained, (i, md)
            got = news[i] | loose | ({("stars", gained)} if stars.get(i) and ("stars", gained) in want else set())
            assert got == want, (f"repo {i}, {since} to {until}", md)
            told.update((i, x) for x in got if x[0] in ("name", "license", "branch", "taken"))
        counts = re.search(r"^\d+ repos?.*$", md, re.M)[0].split(": ", 1)[1]
        assert sum(int(n) for n in re.findall(r"(?<![\d-])(\d+) (?=needs? a|had|barely|counted|seen|not read)", counts)) == tracked, md
        ended = until
        while rng.random() < 0.4:
            assert report(ctx) == md  # asking again changes nothing
        return md

    now, last = START, None
    for week in range(WEEKS + 1):
        final = week == WEEKS  # a quiet last week, when everything can be read
        if tracked < REPOS and (week % 2 == 0 or final):  # the run is decided again, with the names it knew at the start
            tracked = REPOS if final else min(REPOS, tracked + 2)
            add_run(ctx, make_run(ctx, tmp_path, [(f"p{i}", "A piece", Mode.DEPEND, (i, first_names[i]), None) for i in range(1, tracked + 1)]))
        for day in sorted({0, *(rng.randrange(1, 7) for _ in range(rng.choice([0, 0, 1, 2])))}) if not final else [0]:
            at = now + timedelta(days=day)
            for _ in range(0 if final else rng.randrange(4)):
                world.change(at + timedelta(seconds=rng.choice([-7200, 20])))  # before the snapshot, or just as it starts
            world.at = utc(at)
            world.failing = 0.0 if final else rng.choice([0, 0, 0.1, 0.3, 1.0])
            cut = not final and rng.random() < 0.1
            world.calls_left = rng.randrange(1, 3 * tracked) if cut else None
            try:
                snapshot(ctx, at=world.at)
                cut = False  # it was done before the power went out
            except Cut:
                ctx.db.execute("DELETE FROM observations WHERE subject='watch:snapshot' AND at=?", (world.at,))
            world.calls_left = None
            world.learn()
            last = last if cut else world.at
            if last and (day == 0 or rng.random() < 0.3) and rng.random() < (1.1 if final else 0.8) and last != ended:
                check(ended, last)
            if last and rng.random() < 0.3 and utc(START)[:10] < last[:10]:
                report(ctx, since=utc(START)[:10])  # looking back is not the weekly report
        now += timedelta(days=7)

    assert not told or max(told.values()) == 1  # no news twice ...
    for i, r in world.repos.items():  # ... and what is true at the end, and wasn't at the start, was told once
        if i not in world.gone:
            assert told[i, ("name", r["full_name"])] == (r["full_name"] != first_names[i])
        for name in {n for _, n in world.told[i]["name"]} & world.squatted:
            assert told[i, ("taken", name)] == 1
