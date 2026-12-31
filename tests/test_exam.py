"""Held-out exam runner: seal, run, compare, and above all: nothing about the exam leaks.

Everything here uses a made-up exam (tests/fixtures/exam) over a fake GitHub. The real exam lives in
the git-ignored private/holdout/ and no test may open it.
"""

import base64
import functools
import hashlib
import json
import logging
import os
import re
import sqlite3
import subprocess
import threading
import urllib.parse
from pathlib import Path

import pytest
import yaml
from typer.testing import CliRunner

from puzzle.cli import app
from puzzle.config import deep_merge, load_config
from puzzle.context import make_context
from puzzle.db import Database
from puzzle.exam import _git
from puzzle.llm import LatestAnswer, LLMUnavailable, NoLLM
from puzzle.models import CallStats, Candidate, CandidateScore, Decision, Mode, PieceScores, PieceSearch, now_iso
from puzzle.net import RecordedTransport, Response

ROOT = Path(__file__).resolve().parents[1]
FIX = Path(__file__).parent / "fixtures"


# ---------------------------------------------------------------------------
# Shared grading (runeval) and the shared rate limiter (context)
# ---------------------------------------------------------------------------


def test_check_run_output_is_unchanged_by_the_shared_grader():
    """The committed check of a real run, reproduced offline from the run's own candidate ids."""
    from puzzle.runeval import check_run

    run = ROOT / "runs" / "20261216-004548-music-mapper"
    ids = {c["full_name"].lower(): c["repo_id"] for f in ("search.json", "search.first.json")
           for p in json.loads((run / f).read_text())["pieces"] for c in p["candidates"]}

    class Ctx:
        class gh:
            @staticmethod
            def resolve_id(name):
                return ids.get(name.lower())

    md, rows = check_run(Ctx, run, FIX / "testset.yaml")
    line = "Distinct dependencies: 11.\n\n"  # added since that check was saved
    assert line in md and md.replace(line, "") == (run / "TESTSET_CHECK.md").read_text()
    assert len(rows) == 17


def _search(*cands):
    return PieceSearch(piece_id="x", strategies=["D"], candidates=[
        Candidate(repo_id=i, full_name=f"o/r{i}", rank=0 if dropped else n, dropped=dropped)
        for n, (i, dropped) in enumerate(cands, 1)])


def _scores(*cands):
    return PieceScores(piece_id="x", scores=[CandidateScore(piece_id="x", repo_id=i, full_name=f"o/r{i}", eligible=e)
                                             for i, e in cands])


def _decision(mode, repo_id=None):
    return Decision(piece_id="x", mode=mode, pick=f"o/r{repo_id}" if repo_id else None, pick_repo_id=repo_id,
                    reason="", license_consequence="")


def test_grade_piece_names_the_stage_that_lost_the_answer():
    from puzzle.runeval import grade_piece

    def outcome(search, scores, decision, good=frozenset({7}), ok=frozenset({8})):
        return grade_piece(search, scores, decision, set(good), set(ok))["outcome"]

    both = _search((1, None), (7, None))
    assert outcome(both, _scores((7, True), (1, True)), _decision(Mode.DEPEND, 7)) == "pick"
    assert outcome(both, _scores((7, True)), _decision(Mode.REFERENCE, 7)) == "pick"
    assert outcome(both, _scores((7, True)), _decision(Mode.DEPEND, 8)) == "acceptable"
    assert outcome(_search((1, None)), _scores((1, True)), _decision(Mode.DEPEND, 1)) == "not-found"
    assert outcome(_search((1, None), (7, "fork of o/r1")), _scores((1, True)), _decision(Mode.DEPEND, 1)) == "gated"
    assert outcome(both, _scores((1, True), (7, False)), _decision(Mode.DEPEND, 1)) == "gated"
    assert outcome(both, _scores((1, True), (7, True)), _decision(Mode.DEPEND, 1)) == "outranked"
    assert outcome(both, _scores((7, True), (1, True)), _decision(Mode.BUILD)) == "decided-away"
    assert outcome(None, None, None) == "not-found"


def test_limiter_dir_is_separate_from_the_store(tmp_path):
    cfg = load_config()
    c = make_context(cfg, transport="http", llm_backend="none", db_path=tmp_path / "exam" / "e.sqlite",
                     limiter_dir=tmp_path / "shared")
    d = make_context(cfg, transport="http", llm_backend="none", db_path=tmp_path / "plain" / "p.sqlite")
    try:
        assert c.fetcher.limiter.state_dir == tmp_path / "shared"
        assert d.fetcher.limiter.state_dir == tmp_path / "plain", "default: beside the store, as before"
    finally:
        c.close()
        d.close()


# ---------------------------------------------------------------------------
# Arithmetic: known values
# ---------------------------------------------------------------------------


def test_sign_test_known_values():
    from puzzle.exam_report import sign_test

    assert sign_test(5, 0) == pytest.approx(0.0625)
    assert sign_test(9, 1) == pytest.approx(0.021484375)
    assert sign_test(1, 9) == sign_test(9, 1), "two-sided"
    assert sign_test(8, 2) == pytest.approx(0.109375)
    assert sign_test(6, 0) == pytest.approx(0.03125)
    assert sign_test(0, 0) == 1.0 and sign_test(3, 3) == 1.0


def test_wilson_interval_known_values():
    from puzzle.exam_report import wilson

    # Newcombe 1998, table I, method 3 (score, no continuity correction)
    for k, n, low, high in [(81, 263, 0.2553, 0.3662), (15, 148, 0.0624, 0.1605), (0, 20, 0.0, 0.1611),
                            (1, 29, 0.0061, 0.1718)]:
        assert wilson(k, n) == pytest.approx((low, high), abs=1e-4)
    assert wilson(10, 10)[1] == pytest.approx(1.0)
    assert wilson(0, 0) == (0.0, 1.0), "no pieces, no knowledge"


def test_small_groups_are_pooled_until_nobody_can_subtract_them_out():
    from puzzle.exam_report import pool

    def groups(**sizes):
        return {k: len(v) for k, v in pool([{"g": k} for k, n in sizes.items() for _ in range(n)], "g", 5).items()}

    assert groups(a=9, b=7) == {"a": 9, "b": 7}
    assert groups(a=9, b=3, c=2) == {"a": 9, "b + c": 5}
    assert groups(a=9, b=6, c=2) == {"a": 9, "b + c": 8}, "one small group alone would follow from the total"
    assert groups(a=2, b=2) == {}, "nothing safe to show"


def test_small_counts_are_masked():
    from puzzle.exam_report import mask

    assert mask({"a": 9, "b": 7}, 5) == {"a": 9, "b": 7}
    assert mask({"a": 9, "b": 2, "c": 0}, 5) == {"a": 9, "b": "<5", "c": "<5"}
    assert mask({"a": 9, "b": 7, "c": 2}, 5) == {"a": 9, "b": "5+", "c": "<5"}, "9 and the total would give c away"


def test_mechanical_queries_come_from_the_title_alone():
    from puzzle.exam import mechanical_queries

    q = mechanical_queries("Parse bobbin winder logs from the mill", "python", None)
    assert q.short == "bobbin winder" and q.alternates[:2] == ["winder logs", "logs mill"]
    assert q.topics == ["bobbin-winder"] and q.language == "python" and not q.language_strict
    assert mechanical_queries("Tooltips", None, None).short == "tooltips"
    assert mechanical_queries("Show it", None, None).short == "show it", "never an empty query"
    assert mechanical_queries("C++ JSON parser", "c++", True).language_strict


# ---------------------------------------------------------------------------
# The lab: a throwaway git repo, a fake GitHub, a stub LLM, the real CLI
# ---------------------------------------------------------------------------


class FakeGitHub(RecordedTransport):
    """Answers any search over a small table of repos. Unknown URLs are 404, as on GitHub."""

    def __init__(self, repos):
        super().__init__("no-fixtures")
        self.repos = repos
        self.searches = 0
        self.outage = None  # url -> True: that host is down

    def _item(self, r):
        return {"id": r["id"], "full_name": r["name"], "description": r["description"], "stargazers_count": r["stars"],
                "forks_count": r["stars"] // 10, "license": {"spdx_id": "MIT"}, "topics": r["topics"],
                "language": r["language"], "default_branch": "main", "pushed_at": now_iso(),
                "created_at": "2020-01-01T00:00:00Z", "html_url": f"https://github.com/{r['name']}"}

    def _find(self, name):
        return next((r for r in self.repos if name.lower() in
                     [n.lower() for n in [r["name"], str(r["id"]), *r.get("old_names", [])]]), None)

    def request(self, method, url, headers, body):
        def ok(obj):
            text = obj if isinstance(obj, str) else json.dumps(obj)
            return Response(200, {}, text, url, raw_bytes=len(text))

        def b64(text, path):
            return ok({"content": base64.b64encode(text.encode()).decode(), "path": path,
                       "license": {"spdx_id": "MIT"}})

        if self.outage and self.outage(url):
            return Response(503, {}, "down", url)
        u = urllib.parse.urlparse(url)
        if u.path == "/search/repositories":
            self.searches += 1
            args = dict(urllib.parse.parse_qsl(u.query))
            hits = []
            for r in self.repos:
                text = f"{r['name']} {r['description']} {' '.join(r['topics'])}".lower()
                ok_ = all((t[6:] in r["topics"]) if t.startswith("topic:")
                          else (t[9:] == r["language"].lower()) if t.startswith("language:")
                          else (r["stars"] >= int(t[8:])) if t.startswith("stars:>=")
                          else True if ":" in t else t in text
                          for t in args["q"].lower().split())
                if ok_:
                    hits.append(r)
            if args.get("sort") == "stars":
                hits.sort(key=lambda r: -r["stars"])
            return ok({"total_count": len(hits), "items": [self._item(r) for r in hits]})
        m = re.fullmatch(r"/(?:repos/([^/]+/[^/]+)|repositories/(\d+))(/.*)?", u.path)
        r = self._find(m[1] or m[2]) if m and u.netloc == "api.github.com" else None
        if u.netloc == "pypi.org":  # every package is published
            return ok({"info": {"name": "x", "version": "1.0"}})
        if r:
            rest = m[3] or ""
            if not rest:
                return ok(self._item(r))
            if rest == "/readme":
                return b64(f"# {r['name']}\n\n{r['description']}\n", "README.md")
            if rest == "/license":
                return b64("MIT License\n\nCopyright (c) 2020 Nobody\n", "LICENSE")
            if rest.startswith("/commits/"):
                return ok("a" * 40)
            if rest.startswith("/git/trees/"):
                paths = ["README.md", "LICENSE", "src/main.py"] + ["pyproject.toml"] * r.get("package", True)
                return ok({"tree": [{"path": p, "type": "blob", "size": 90000} for p in paths]})
            if rest == "/contents/pyproject.toml":
                return b64(f'[project]\nname = "{r["name"].split("/")[1]}"\nversion = "1.0"\n', "pyproject.toml")
        return Response(404, {}, '{"message": "Not Found"}', url)


class StubLLM:
    """Writes the fixture's queries, rates every candidate 3, agrees with the rules' decision.

    Named claude-cli so the answer cache wraps it as in a real run. `quota`: calls before it starts
    failing the way a usage limit does. `broken`: tag -> answer to give instead.
    """

    name = "claude-cli"

    def __init__(self, queries):
        self.queries, self.stats, self.tags = queries, CallStats(), []
        self.quota, self.broken, self.lock = None, {}, threading.Lock()
        self.latest, self.versions = LatestAnswer(), {"sonnet": "claude-sonnet-1-0", "haiku": "claude-haiku-1-0"}

    def complete_json(self, prompt, schema, *, system=None, model=None, tag=None):
        with self.lock:
            if self.quota is not None:
                if self.quota <= 0:
                    raise LLMUnavailable(f"claude-cli failed: usage limit reached ({tag})")
                self.quota -= 1
            self.tags.append(tag)
            self.stats.llm_calls += 1
            self.stats.llm_input_tokens += 100
            self.latest.models = (self.versions[model or "sonnet"],)
            if tag in self.broken:
                ans = self.broken[tag]
                return ans() if callable(ans) else ans
        kind, _, pid = tag.partition("-")
        if kind == "exam":
            return {"ok": True}
        if kind == "blind":
            assert "madeup-evidence" not in prompt and "/" not in prompt.split("Piece:")[1].split("\n")[0]
            return {"language_strict": False, **self.queries[pid]}
        if kind == "fit":
            return {"ratings": [{"repo": n, "score": 3, "why": "does it"} for n in re.findall(r"^- (\S+/\S+) \(", prompt, re.M)]}
        rules = json.loads(prompt[prompt.index("{"):])["rules_answer"]
        return {"mode": rules["mode"], "pick": rules["pick"], "runner_up": None, "reason": "Fits.", "risks": [],
                "confidence": 0.8}


@functools.cache
def this_checkout(*args):
    return _git(*args)


class UnsyncedDatabase(Database):
    def __init__(self, path):
        super().__init__(path)
        self.conn.execute("PRAGMA synchronous=OFF")


class Lab:
    def __init__(self, root, monkeypatch):
        self.root = root
        self.dir = root / "private" / "holdout"
        self.exam = self.dir / "exam-v1.yaml"
        self.published = root / "evals" / "exam"
        self.console = ""
        self.world = yaml.safe_load((FIX / "exam" / "world.yaml").read_text())
        self.github = FakeGitHub(self.world["repos"])
        self.llm = StubLLM(self.world["queries"])
        self.dir.mkdir(parents=True)
        self.exam.write_text((FIX / "exam" / "exam.yaml").read_text())
        subprocess.run(["git", "init", "-q", "--template=", str(root)], check=True)
        (root / ".gitignore").write_text("private/\ndata/\n")
        # three things that take most of the time and change no result: YAML parsed in Python, git asked again and
        # again about this checkout, and every commit to a throwaway store forced to disk
        monkeypatch.setattr(yaml, "SafeLoader", getattr(yaml, "CSafeLoader", yaml.SafeLoader))
        monkeypatch.setattr("puzzle.exam._git", this_checkout)
        monkeypatch.setattr("puzzle.context.Database", UnsyncedDatabase)
        self.config = root / "lab.yaml"
        self.set_config()
        monkeypatch.setattr("puzzle.context.make_transport", lambda *a, **k: self.github)
        monkeypatch.setattr("puzzle.context.make_llm",
                            lambda cfg, backend=None: NoLLM() if backend == "none" else self.llm)

    def set_config(self, **extra):
        self.config.write_text(yaml.safe_dump(deep_merge({
            "paths": {"db": str(self.root / "data" / "puzzle.sqlite"), "evals": str(self.root / "evals"),
                      "runs": str(self.root / "runs"), "sandbox": str(self.root / "sandbox")},
            "github": {"retries": 0, "backoff_seconds": 0},
            "read": {"deep_top_n": 0},  # no git clone in tests
            "exam": {"dir": str(self.dir)}}, extra)))

    def cli(self, *args, code=0):
        """Run a command. Every exam command must also keep the exam to itself: see _leaks."""
        logger, terminal = logging.getLogger(), self.root.parent / "terminal.txt"
        handlers, logger.handlers = logger.handlers, []  # without pytest's, a warning goes to stderr as in real life
        saved = [os.dup(1), os.dup(2)]
        try:
            with terminal.open("wb") as f:  # what bypasses sys.stdout: child processes, C code
                os.dup2(f.fileno(), 1)
                os.dup2(f.fileno(), 2)
                r = CliRunner().invoke(app, ["--config", str(self.config), "--offline", *map(str, args)])
        finally:
            for fd, old in enumerate(saved, 1):
                os.dup2(old, fd)
                os.close(old)
            logger.handlers = handlers
        self.console += r.output + terminal.read_text(errors="replace")
        leaks = self.leaks(r.output + terminal.read_text(errors="replace")) if "exam" in args else {}
        assert not leaks, f"{args} leaks {leaks}"
        assert r.exit_code == code, f"exit {r.exit_code}: {r.output} {r.exception!r}"
        return r.output

    def leaks(self, printed):
        """Where something about the exam can be read: in what was printed, or in a file git would add."""
        files = subprocess.run(["git", "-C", str(self.root), "ls-files", "-co", "--exclude-standard"], check=True,
                               capture_output=True, text=True).stdout.splitlines()
        files = [f for f in files if self.root / f != self.exam]  # a test may expose it, to be refused
        texts = {"the terminal": printed, **{f: f + (self.root / f).read_text(errors="replace") for f in files}}
        return {k: found for k, text in texts.items() if (found := [s for s in self.secrets() if s in text.lower()])}

    def seal(self, code=0):
        return self.cli("exam", "seal", "--exam", self.exam, code=code)

    def run(self, label, *flags, code=0):
        return self.cli("exam", "run", "--exam", self.exam, "--label", label, *flags, code=code)

    def edit(self, fn):
        data = yaml.safe_load(self.exam.read_text())
        fn(data)
        self.exam.write_text(yaml.safe_dump(data))

    def private(self, label):
        return json.loads(sorted((self.dir / "results").glob(f"*-{label}.json"))[-1].read_text())

    def public(self, label):
        return json.loads(sorted(self.published.glob(f"*-{label}.json"))[-1].read_text())

    def outcomes(self, label):
        return {r["piece"]: r["outcome"] for r in self.private(label)["rows"]}

    @functools.cache  # noqa: B019 - of two fixture files
    def secrets(self):
        """Every string that identifies something in the exam or in what Puzzle found for it."""
        ex = yaml.safe_load((FIX / "exam" / "exam.yaml").read_text())
        out = set(ex["plans"]) | {p["title"] for p in ex["plans"].values()}
        for p in ex["pieces"]:
            out |= {p["id"], p["title"], p["evidence"], *p.get("answers", []), *p.get("acceptable", []), *p.get("avoid", [])}
        for r in yaml.safe_load((FIX / "exam" / "world.yaml").read_text())["repos"]:
            out |= {r["name"], *r["name"].split("/"), r["description"], str(r["id"])}
        out |= {q["short"] for q in yaml.safe_load((FIX / "exam" / "world.yaml").read_text())["queries"].values()}
        return {s.lower() for s in out}


@pytest.fixture
def lab(tmp_path, monkeypatch):
    return Lab(tmp_path / "repo", monkeypatch)


# ---------------------------------------------------------------------------
# seal
# ---------------------------------------------------------------------------


def test_seal_writes_the_hash_and_counts_only(lab):
    lab.seal()
    seal = json.loads((lab.published / "SEAL.json").read_text())
    assert seal["sha256"] == hashlib.sha256(lab.exam.read_bytes()).hexdigest()
    assert seal["pieces"] == 11 and seal["plans"] == 2 and seal["build"] == 5 and seal["traps"] == 1
    assert seal["by_size"] == {"big_standard": 1, "big_unusual": 1, "small_focused": 7, "commodity": 2}
    assert seal["by_label"] == {"project-fact": 1, "objective": 4, "ai-pick": 5, "person": 1}
    assert set(seal) == {"version", "sha256", "sealed_at", "pieces", "plans", "by_size", "by_label", "build", "traps"}


def test_seal_again_is_a_no_op_but_never_replaces_another_seal(lab):
    lab.seal()
    before = (lab.published / "SEAL.json").read_text()
    lab.seal()
    assert (lab.published / "SEAL.json").read_text() == before
    lab.exam.write_text(lab.exam.read_text() + "# one more comment\n")
    out = lab.seal(code=1)
    assert "already sealed" in out and (lab.published / "SEAL.json").read_text() == before


def test_seal_refuses_a_file_git_would_publish(lab):
    (lab.root / ".gitignore").write_text("data/\n")
    assert "git" in lab.seal(code=1)
    assert not lab.published.exists()
    # the exam itself is ignored, the folders its details go to are not
    (lab.root / ".gitignore").write_text("private/holdout/exam-v1.yaml\n")
    assert "git" in lab.seal(code=1)


@pytest.mark.parametrize("change, kind", [
    (lambda d: d["pieces"][1].update(id=d["pieces"][0]["id"]), "repeated piece id"),
    (lambda d: d["pieces"][0].update(size="medium"), "piece size"),
    (lambda d: d["pieces"][0].update(label="vibes"), "piece label"),
    (lambda d: d["pieces"][0].update(build=True), "both answers and build"),
    (lambda d: d["pieces"][0].pop("answers"), "neither answers nor build"),
    (lambda d: d["pieces"][6].update(acceptable=["glimmerknit/chartweaver"]), "acceptable on a build piece"),
    (lambda d: d["pieces"][5].update(avoid=["spindleton/winderlog"]), "answer is also on the avoid list"),
    (lambda d: d["pieces"][2].update(avoid=["madderroot/dyematch"]), "answer is also on the avoid list"),
    (lambda d: d["pieces"][0].update(answers=["glimmerknit/gone"]), "repo not found"),
    (lambda d: d["pieces"][0].update(answers=["not a repo"]), "piece answers"),
    (lambda d: d["pieces"][0].update(plan="zplan-nowhere"), "unknown plan"),
    (lambda d: d["pieces"][0].update(queries={"short": "charts"}), "unknown field"),
    (lambda d: d["pieces"][0].update(title="  \t "), "piece title"),
    (lambda d: d["plans"]["zplan-tide"].update(title=" "), "plan title"),
    (lambda d: d["pieces"][0].update(language="pyhton"), "unknown language"),
    (lambda d: d["plans"].update({"zplan-none": {"title": "Nothing in it"}}), "plan without pieces"),
    (lambda d: d.update(version=2), "version"),
])
def test_seal_names_the_kind_of_problem_but_not_the_piece(lab, change, kind):
    lab.edit(change)
    out = " ".join(lab.seal(code=1).split())
    assert kind in out
    assert not [s for s in lab.secrets() if s in out.lower()]
    assert not lab.published.exists()
    details = (lab.dir / "seal-problems.txt").read_text()
    assert kind in details


def test_broken_yaml_is_reported_without_quoting_it(lab):
    lab.exam.write_text("version: 1\nplans: {zplan-loom: [Quillfern loom companion\n")
    out = lab.seal(code=1)
    assert "YAML" in out and "Quillfern" not in out


# ---------------------------------------------------------------------------
# run
# ---------------------------------------------------------------------------

EXPECTED = {
    "zq-chart": "pick", "zq-moon": "pick", "zq-dye": "pick", "zq-harbour": "acceptable", "zq-serial": "built",
    "zq-winder": "trap", "zq-odd": "right-build", "zq-greeting": "right-build", "zq-fathom": "right-build",
    "zq-ruler": "forced-pick", "zq-tassel": "right-build",
}


def test_run_needs_a_matching_seal(lab):
    assert "seal" in lab.run("early", code=1)
    lab.seal()
    lab.exam.write_text(lab.exam.read_text().replace("commodity", "small_focused", 1))
    out = lab.run("changed", code=1)
    assert "differs from the sealed exam" in " ".join(out.split())
    assert not (lab.dir / "results").exists() and not lab.llm.tags


def test_full_run_grades_every_piece_and_keeps_details_with_the_exam(lab):
    lab.seal()
    lab.run("base")
    assert lab.outcomes("base") == EXPECTED
    rows = {r["piece"]: r for r in lab.private("base")["rows"]}
    assert rows["zq-serial"]["lost_at"] == "not-found"
    assert rows["zq-winder"]["trap"] and rows["zq-dye"]["search_rank"] == 1
    assert rows["zq-moon"]["mode"] == "reference", "still counts as finding the right repo"

    pub = lab.public("base")
    s = pub["summary"]
    assert s["pieces"] == 11 and s["errors"] == s["unanswered"] == 0
    assert (s["correct"]["k"], s["correct"]["n"]) == (8, 11)
    assert (s["correct"]["low"], s["correct"]["high"]) == pytest.approx((0.4344, 0.9025), abs=1e-3)
    assert {g: (r["k"], r["n"]) for g, r in s["by_kind"].items()} == {"known answer": (4, 6), "build": (4, 5)}
    assert s["by_size"] == {} or all(r["n"] >= 5 for r in s["by_size"].values())
    assert s["traps"] is None, "one trap piece: its result would be public"
    assert (s["search"]["top5"]["k"], s["search"]["top5"]["n"]) == (4, 6)
    assert s["cost"]["llm_calls"] > 11 and s["cost"]["requests"] > 0 and s["cost"]["seconds"] >= 0
    assert pub["graded_by"] == "llm" and s["llm_calls_failed"] == 0
    for key in ("commit", "dirty", "config_sha256", "code_sha256", "exam_sha256"):
        assert key in pub
    assert (lab.dir / "store" / "puzzle.sqlite").exists()
    assert not (lab.root / "runs").exists() and not (lab.root / "data" / "puzzle.sqlite").exists()


def test_the_pipelines_store_never_looked_up_the_answers(lab):
    lab.seal()
    lab.run("base")
    con = sqlite3.connect(lab.dir / "store" / "puzzle.sqlite")
    names = {n.lower() for (n,) in con.execute("SELECT full_name FROM repo_names")}
    con.close()
    assert "saltmarsh/ebbflow" in names, "found by search"
    assert "heddleworks/shuttlepilot" not in names and "madderroot/dyematch-classic" not in names


def test_no_llm_run_asks_no_llm(lab):
    lab.seal()
    lab.llm.quota = 0  # an expired login doesn't matter here
    lab.run("rules", "--no-llm")
    assert not lab.llm.tags
    got = lab.outcomes("rules")
    assert set(got) == set(EXPECTED) and "error" not in got.values()
    assert got["zq-chart"] == "pick"
    pub = lab.public("rules")
    assert pub["llm"] is None and pub["graded_by"] == "rules" and pub["summary"]["cost"]["llm_calls"] == 0


def test_search_only_stops_after_search(lab):
    lab.seal()
    lab.run("search", "--search-only")
    assert {t.split("-")[0] for t in lab.llm.tags} == {"exam", "blind"}
    pub = lab.public("search")
    s = pub["summary"]
    assert pub["mode"] == "search-only" and s["correct"] is None
    assert (s["search"]["top1"]["k"], s["search"]["top10"]["k"], s["search"]["top10"]["n"]) == (3, 4, 6)
    lab.run("search-rules", "--search-only", "--no-llm")
    assert lab.public("search-rules")["summary"]["search"]["top5"]["n"] == 6


def test_a_piece_that_errors_is_counted_and_sinks_nobody_else(lab, monkeypatch):
    from puzzle.search import engine

    real = engine.search_piece_full

    def boom(ctx, piece, *a, **k):
        if piece.id == "zq-chart":
            raise RuntimeError(f"cannot search {piece.id}: {piece.title}")
        return real(ctx, piece, *a, **k)

    monkeypatch.setattr(engine, "search_piece_full", boom)
    lab.llm.broken["blind-zq-tassel"] = {"nonsense": True}  # and one whose queries never get written: not Puzzle's fault
    lab.seal()
    lab.run("bumpy")
    assert lab.outcomes("bumpy") == {**EXPECTED, "zq-chart": "error", "zq-tassel": "unanswered"}
    s = lab.public("bumpy")["summary"]
    assert (s["errors"], s["unanswered"], s["pieces"]) == (1, 1, 11)
    assert (s["correct"]["k"], s["correct"]["n"]) == (6, 10), "a crash is a miss, a question nobody answered is not"
    assert "cannot search" in {r["piece"]: r for r in lab.private("bumpy")["rows"]}["zq-chart"]["error"]
    # search-only counts the crash as a miss too
    lab.run("bumpy-search", "--search-only")
    assert lab.public("bumpy-search")["summary"]["search"]["top10"] ["k"] == 3


# ---------------------------------------------------------------------------
# Cut off and resumed
# ---------------------------------------------------------------------------


def test_usage_limit_stops_the_run_and_resume_finishes_it(lab, monkeypatch):
    from puzzle import pipeline

    stages = []
    for name in ("search", "score", "read", "decide", "verify"):
        real = getattr(pipeline, f"stage_{name}")
        monkeypatch.setattr(pipeline, f"stage_{name}",
                            lambda ctx, store, *a, _n=name, _r=real, **k: (_r(ctx, store, *a, **k),
                                                                           stages.append((store.dir.name, _n)))[0])
    lab.set_config(llm={"max_parallel": 1})  # a fixed order of calls, so that the numbers below are exact
    lab.seal()
    lab.llm.quota = 14  # enough for the first plan's queries and part of its fit ratings
    out = lab.run("cut", code=75)
    assert "--resume" in out and "usage limit" in out and not list(lab.published.glob("*-cut.*"))
    lab.run("cut", "--resume", code=1)  # still no LLM: refused, nothing lost
    assert not (lab.dir / "results").exists()
    state = json.loads(next((lab.dir / "runs").glob("*-cut/state.json")).read_text())
    done = {(name, s) for name, u in state["units"].items() for s in u["stages"]} - {("zplan-loom", "pieces")}
    assert done == {("zplan-loom", "search")}, "score was cut off, so it doesn't count"
    stages.clear()
    lab.llm.quota = None
    lab.run("cut", "--resume")
    assert lab.outcomes("cut") == EXPECTED, "a cut run is never graded on the rules' fallback"
    assert len(stages) == 9 and not done & set(stages), "the other 9 of 10 stages, once each"
    assert len(list((lab.dir / "runs").iterdir())) == 1, "resume continues the same run folder"
    s = lab.public("cut")["summary"]
    assert s["llm_calls_failed"] == 2, "the one rating left to ask, on both tries"
    assert s["unanswered"] == 0
    assert "already finished" in lab.run("cut", "--resume")


def test_resume_refuses_a_different_setup(lab):
    lab.seal()
    lab.llm.quota = 3
    lab.run("cut", code=75)
    lab.llm.quota = None
    assert "--no-llm" in lab.run("cut", "--resume", "--no-llm", code=1)
    lab.set_config(decide={"min_fit_to_reuse": 0.9})
    assert "config" in lab.run("cut", "--resume", code=1)


def test_one_failed_llm_call_is_asked_again(lab):
    lab.seal()
    calls = []

    def flaky():
        calls.append(1)
        if len(calls) == 1:
            raise LLMUnavailable("claude-cli failed: timeout")
        return {"mode": "build", "pick": None, "runner_up": None, "reason": "x", "risks": [], "confidence": 0.5}

    lab.llm.broken["decide-zq-chart"] = flaky
    lab.run("flaky")
    assert len(calls) == 2 and lab.outcomes("flaky")["zq-chart"] == "built"
    s = lab.public("flaky")["summary"]
    assert (s["llm_calls_failed"], s["unanswered"], s["errors"]) == (1, 0, 0)


@pytest.mark.parametrize("tag", ["blind-zq-chart", "fit-zq-chart", "decide-zq-chart"])
def test_a_piece_the_llm_never_answers_is_neither_a_rules_result_nor_a_miss(lab, tag):
    def always():
        raise LLMUnavailable("claude-cli failed: no structured output")

    lab.llm.broken[tag] = always
    lab.seal()
    lab.run("stubborn")
    assert lab.outcomes("stubborn") == {**EXPECTED, "zq-chart": "unanswered"}
    s = lab.public("stubborn")["summary"]
    # asked twice with its plan and twice more on its own
    assert (s["llm_calls_failed"], s["unanswered"], s["errors"]) == (4, 1, 0) and s["correct"]["n"] == 10


@pytest.mark.parametrize("flags", [(), ("--search-only",)])
def test_run_refuses_to_start_without_a_working_llm(lab, flags):
    lab.seal()
    lab.llm.quota = 0
    out = " ".join(lab.run("nope", *flags, code=1).split())
    assert "not started" in out and "usage limit reached" in out and "--no-llm" in out
    assert not list((lab.dir / "runs").glob("*")) and not lab.published.joinpath("nope").exists()


@pytest.mark.parametrize("quota", [*range(2, 36, 3), 36])
def test_wherever_the_llm_dies_the_result_is_the_llms(lab, quota):
    """Halfway through any stage, even on its last call: stop, never publish the rules' decisions."""
    lab.seal()
    lab.llm.quota = quota
    lab.run("dies", code=75)  # a clean run makes 37 calls: if that changes, so must the quotas above
    assert not list(lab.published.glob("*-dies.*"))
    lab.llm.quota = None
    lab.run("dies", "--resume")
    assert lab.outcomes("dies") == EXPECTED
    decided = [r for r in lab.private("dies")["rows"] if r["mode"] != "build"]
    assert decided and all(r["decided_by"].startswith("rules+llm") for r in decided)


def test_github_outage_is_not_graded_as_not_found(lab):
    lab.seal()
    lab.github.outage = lambda url: "/search/" in url
    assert "GitHub" in lab.run("outage", code=75)
    lab.github.outage = None
    lab.run("outage", "--resume")
    assert lab.outcomes("outage") == EXPECTED


# ---------------------------------------------------------------------------
# compare
# ---------------------------------------------------------------------------


def _result(path, label, correct, sha="s", mode="full"):
    path.mkdir(parents=True, exist_ok=True)
    f = path / f"20270101-000000-{label}.json"
    f.write_text(json.dumps({"label": label, "exam_sha256": sha, "mode": mode, "rows": [
        {"piece": f"zq-{i}", "correct": c, "outcome": "pick" if c else "outranked"} for i, c in enumerate(correct)]}))
    return f


def test_compare_counts_flips_and_tests_them(lab):
    d = lab.dir / "results"
    _result(d, "a", [False] * 9 + [True] * 5)
    _result(d, "b", [True] * 9 + [False] + [True] * 4)
    out = " ".join(lab.cli("exam", "compare", "a", "b").split())
    assert "won 9" in out and "lost 1" in out and "unchanged 4" in out and "p = 0.0215" in out and "better" in out
    assert "worse" in lab.cli("exam", "compare", "b", "a")
    c = _result(d, "c", [True] * 5 + [False] * 4 + [True] * 5)
    out = " ".join(lab.cli("exam", "compare", "a", c).split())
    assert "p = 0.0625" in out and "noise" in out


def test_compare_refuses_apples_and_oranges(lab):
    d = lab.dir / "results"
    _result(d, "a", [True])
    _result(d, "other-exam", [True], sha="t")
    _result(d, "search", [True], mode="search-only")
    assert "different exams" in lab.cli("exam", "compare", "a", "other-exam", code=1)
    assert "search-only" in lab.cli("exam", "compare", "a", "search", code=1)
    assert "no result" in lab.cli("exam", "compare", "a", "nope", code=1)


# ---------------------------------------------------------------------------
# The leak test
# ---------------------------------------------------------------------------


def test_nothing_about_the_exam_leaves_its_folder(lab, monkeypatch):
    """The whole flow, errors and all, then grep every published file and everything printed."""
    from puzzle.search import engine

    lab.seal()
    lab.run("base")
    lab.run("rules", "--no-llm")
    lab.run("search", "--search-only")
    lab.cli("exam", "compare", "base", "rules")
    lab.llm.quota = 0
    lab.run("no-login", code=1)
    lab.llm.quota = 20
    lab.cli("--no-cache", "exam", "run", "--exam", lab.exam, "--label", "cut", code=75)
    lab.llm.quota = None

    def warn_then_raise(ctx, piece, *a, **k):
        logging.getLogger("puzzle.search.engine").warning("strategy D failed for piece %s: %s", piece.id, piece.title)
        raise RuntimeError(f"{piece.id} {piece.title}")

    real = engine.search_piece_full
    lab.llm.broken["blind-zq-moon"] = lambda: {}[lab.world["repos"][1]["name"]]
    with monkeypatch.context() as m:
        m.setattr(engine, "search_piece_full",
                  lambda ctx, p, *a, **k: (warn_then_raise if p.id in ("zq-chart", "zq-dye") else real)(ctx, p, *a, **k))
        lab.run("broken")
        m.setattr(engine, "search_piece_full", warn_then_raise)
        lab.run("all-broken", code=75)
    lab.seal()

    def crash(rows, *a, **k):
        raise ValueError(f"cannot sum {rows}")

    monkeypatch.setattr("puzzle.exam.summarize", crash)
    lab.run("crash", code=1)

    inside = [p for p in lab.dir.rglob("*") if p.is_file()]
    outside = [p for p in lab.root.rglob("*") if p.is_file() and p not in inside and ".git" not in p.parts]
    published = [p for p in lab.published.iterdir()]
    assert len(published) == 1 + 2 * 4, "the seal, and .json + .md of the four finished runs"
    secrets = lab.secrets()
    assert len(secrets) > 60
    for where, text in [("console", lab.console)] + [(p.name, p.read_text(errors="replace")) for p in outside]:
        found = [s for s in secrets if s in f"{where}\n{text}".lower()]
        assert not found, f"{where} leaks {found}"
    # the check itself works: the same strings are all over the private side
    private = " ".join(p.read_text(errors="replace") for p in inside if p.suffix == ".json").lower()
    assert all(s in private for s in ("zq-chart", "glimmerknit/chartweaver", "quillfern loom companion"))


def test_exam_context_shares_the_request_budget(lab):
    from puzzle.exam import open_context

    cfg = load_config(lab.config)
    c = open_context(cfg, lab.dir, transport="http", llm_backend="none")
    try:
        assert Path(c.db.path) == lab.dir / "store" / "puzzle.sqlite"
        assert c.fetcher.limiter.state_dir == lab.root / "data", "beside the normal store"
        assert c.cfg.path("sandbox") == lab.dir / "sandbox", "clones are named after candidates"
    finally:
        c.close()
