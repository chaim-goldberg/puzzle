"""Attempts to break the held-out exam runner: leaks, wrong scores, lost services, seals, reruns.

Uses the made-up exam and the fake GitHub of test_exam.py. The real exam is never opened. A test marked
xfail(strict) documents a bug that is still in the source: when it is fixed, the test turns red until the
mark goes away.
"""

import http.client
import json
import logging
import os
import re
import subprocess
import sys
import threading
import warnings

import pytest
import yaml
from test_exam import EXPECTED, Lab, _result

from puzzle.config import load_config
from puzzle.llm import LLMUnavailable
from puzzle.net import Response


@pytest.fixture
def lab(tmp_path, monkeypatch):
    return Lab(tmp_path / "repo", monkeypatch)


def flat(text):
    return " ".join(text.split())


def intercept(lab, answer):
    """Let `answer(url)` replace the fake GitHub's response (None: leave it alone)."""
    real = lab.github.request

    def request(method, url, headers, body):
        got = answer(url)
        return real(method, url, headers, body) if got is None else got

    lab.github.request = request


def repo(lab, name):
    return next(r for r in lab.world["repos"] if r["name"] == name)


def build_piece(pid, plan="zplan-loom", **extra):
    return {"id": pid, "plan": plan, "title": f"Count tassels of kind {pid}", "size": "commodity", "build": True,
            "label": "objective", "evidence": f"madeup-evidence-{pid}", **extra}


def queries_for(lab, *ids):
    for pid in ids:
        lab.world["queries"][pid] = {"short": f"tassel {pid}", "long": f"count tassels {pid}", "alternates": [], "topics": []}


# ---------------------------------------------------------------------------
# Leaks
# ---------------------------------------------------------------------------


# Every kind of outside call a run makes. A new one belongs here: test_every_outside_call_is_on_the_list
CALLS = {
    "search": r"api.github.com/search/repositories", "code search": r"api.github.com/search/code",
    "repo": r"api.github.com/repos/[^/]+/[^/?]+$", "repo by id": r"api.github.com/repositories/\d+$",
    **{x: rf"api.github.com/repos/[^/]+/[^/]+/{x}\b" for x in (
        "readme", "license", "contents", "git/trees", "commits", "contributors", "releases", "issues")},
    "npm": r"registry.npmjs.org", "PyPI": r"pypi.org", "deps.dev": r"api.deps.dev", "OSV": r"api.osv.dev",
    **{x: rf"^{x}-" for x in ("exam", "blind", "fit", "decide")},
    "git clone": r"^clone ",
}


@pytest.fixture
def outside(lab, monkeypatch):
    """Everything that leaves this computer passes `outside.hook(what)`: a URL, an LLM tag or a clone."""
    from puzzle.sandbox import Clone

    class Outside:
        asked, hook = [], None

        def __call__(self, what):
            self.asked.append(what)
            return self.hook(what) if self.hook else None

    out = Outside()
    out.asked = []
    llm = lab.llm.complete_json

    def ask(prompt, schema, *, tag=None, **kw):
        out(tag)
        return llm(prompt, schema, tag=tag, **kw)

    def clone(url, root, full_name, *a, **k):
        out(f"clone {full_name}")
        return Clone(root, "a" * 40)

    intercept(lab, out)
    lab.llm.complete_json = ask
    monkeypatch.setattr("puzzle.read.shallow_clone", clone)
    lab.set_config(read={"deep_top_n": 1})
    return out


def test_every_outside_call_is_on_the_list(lab, outside):
    lab.seal()
    lab.run("healthy")
    asked = {next((k for k, pattern in CALLS.items() if re.search(pattern, what)), what) for what in outside.asked}
    assert not asked - set(CALLS), "add it to CALLS, so that the next test makes it fail"
    assert not set(CALLS) - asked, "never asked: the next test would test nothing"


@pytest.mark.parametrize("call, how", [(c, how) for c, pattern in CALLS.items() for how in ("raises", "refuses")
                                       if how == "raises" or pattern[0] != "^"])
def test_no_failing_call_prints_or_publishes_exam_text(lab, outside, call, how):
    """Lab.cli looks for exam text in all output and in every file git tracks, after every command."""
    text = f"about {sorted(lab.secrets())}"

    def fail(what):
        if re.search(CALLS[call], what):
            if how == "refuses":
                return Response(500, {}, text, what)
            raise RuntimeError(text)

    if call == "repo":
        outside.hook = fail
        lab.seal(code=1)
    outside.hook = None
    lab.seal()
    outside.hook = fail
    lab.run("failing", code=1 if call == "exam" else 75 if call != "git clone" else 0)
    assert call == "exam" or "glimmerknit" in (lab.dir / "log.txt").read_text()


def test_calls_that_talk_print_nothing(lab, outside):
    """A library that answers, and quotes the question on every channel there is."""
    text = f"about {sorted(lab.secrets())}"

    def talk(what):
        print(text)
        print(text, file=sys.stderr)
        os.write(1, text.encode())
        os.write(2, text.encode())
        subprocess.run(["echo", text], check=True)
        warnings.warn(text, stacklevel=1)
        logging.getLogger("some.library").error(text)

    outside.hook = talk
    out = lab.seal()
    out += lab.run("loud")
    assert lab.outcomes("loud") == EXPECTED
    assert "sealed" in out and "2 of 2 plans done" in out and "published" in out
    assert "unchanged 11" in lab.cli("exam", "compare", "loud", "loud")


def test_a_real_terminal_shows_the_result_and_only_that(lab):
    """As a user runs it: stdout is file descriptor 1, which is pointed elsewhere while the command works."""
    code = """if True:
        import logging, os, sys
        from pathlib import Path
        from puzzle.exam_guard import hushed
        with hushed(Path(sys.argv[1])) as console:
            print("secret"); os.write(1, b"secret"); os.system("echo secret; echo secret >&2")
            logging.getLogger("x").warning("secret")
            console.print("shown")
        print("after"); logging.getLogger("x").warning("after")
        """
    p = subprocess.run([sys.executable, "-c", code, lab.dir / "log.txt"], capture_output=True, text=True, check=True)
    assert (p.stdout, p.stderr) == ("shown\nafter\n", "after\n")
    assert (lab.dir / "log.txt").read_text().count("secret") == 5


def test_crashes_print_no_exam_text(lab, monkeypatch):
    """Whatever breaks outside the stages: the type of the error, never its message."""
    def crash(*a, **k):
        raise ValueError(f"cannot handle {sorted(lab.secrets())}")

    with monkeypatch.context() as m:
        m.setattr("puzzle.exam.repo_problems", crash)
        out = lab.seal(code=1)
    lab.seal()
    with monkeypatch.context() as m:
        m.setattr("puzzle.exam._answer_ids", crash)
        out += lab.run("crash-ids", code=1)
    lab.run("a", "--no-llm")
    with monkeypatch.context() as m:
        m.setattr("puzzle.exam.compare_results", crash)
        out += lab.cli("exam", "compare", "a", "a", code=1)
    assert out.count("Unexpected ValueError") == 3
    log = (lab.dir / "log.txt").read_text()
    assert log.count("Traceback") == 3 and "glimmerknit" in log


def test_no_log_where_git_would_publish_it(lab, monkeypatch):
    """The refusal of an exam git doesn't ignore comes with no file beside it."""
    (lab.root / ".gitignore").write_text("data/\nprivate/holdout/*.yaml\n")
    lab.seal(code=1)
    assert [p.name for p in lab.dir.iterdir()] == [lab.exam.name]


@pytest.mark.xfail(strict=True, reason="the Traps table shows a trap count that the Lost table hides as <5")
def test_masked_counts_cannot_be_read_off_another_table():
    from puzzle.exam_report import summarize
    from puzzle.models import CallStats

    def rows(n, outcome, trap=False):
        return [{"piece": f"{outcome}{trap}{i}", "kind": "known answer", "size": "commodity", "label": "objective", "trap": trap,
                 "outcome": outcome, "correct": outcome == "pick", "mode": "depend", "first_rank": 1} for i in range(n)]

    state = {"mode": "full", "cost": CallStats().model_dump(), "llm_cached": 0, "failed": {}, "unanswered": {}}
    s = summarize(rows(20, "pick") + rows(6, "pick", True) + rows(2, "trap", True) + rows(9, "not-found"), state, 5)
    assert s["lost"]["trap"] == "<5"
    assert s["traps"] is None or s["traps"]["n"] - s["traps"]["k"] >= 5, "8 traps, 6 avoided: so 2 were picked"


# ---------------------------------------------------------------------------
# Losing the LLM or GitHub without noticing
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("answer", [
    {"ratings": []}, [], {"ratings": None}, {}, {"ratings": [{"repo": "some/other", "score": 3, "why": "x"}]},
], ids=["no-ratings", "a-list", "null", "empty", "another-repo"])
def test_an_unusable_fit_answer_is_not_graded_as_the_llms(lab, answer):
    lab.seal()
    for rating_pass in ("", "-s2", "-s3"):
        lab.llm.broken[f"fit-zq-chart{rating_pass}"] = answer
    lab.run("unusable")
    assert lab.outcomes("unusable") == {**EXPECTED, "zq-chart": "error"}
    assert lab.public("unusable")["summary"]["llm_calls_unanswered"] >= 1


def test_an_unusable_decision_is_not_graded_as_the_llms(lab):
    lab.seal()
    lab.llm.broken["decide-zq-chart"] = ["depend"]
    lab.run("unusable")
    assert lab.outcomes("unusable") == {**EXPECTED, "zq-chart": "error"}


def test_a_rating_pass_that_never_comes_is_an_error_too(lab):
    """Puzzle would go on with the other passes. That is a different judge from the one other pieces get."""
    def never():
        raise LLMUnavailable("claude-cli failed: timeout")

    lab.seal()
    lab.llm.broken["fit-zq-chart-s2"] = never
    lab.run("two-of-three")
    assert lab.outcomes("two-of-three") == {**EXPECTED, "zq-chart": "error"}


@pytest.mark.parametrize("answer", [{"nonsense": True}, []])
def test_malformed_queries_are_asked_for_again(lab, answer):
    good, asked = lab.world["queries"]["zq-chart"], []

    def once():
        asked.append(1)
        return answer if len(asked) == 1 else {"language_strict": False, **good}

    lab.seal()
    lab.llm.broken["blind-zq-chart"] = once
    lab.run("again")
    assert len(asked) == 2 and lab.outcomes("again") == EXPECTED


@pytest.mark.parametrize("status, body", [
    (401, "Bad credentials"), (403, "Sorry. Your account was suspended"), (403, "API rate limit exceeded"),
    (429, "slow down"), (407, "proxy login"), (503, "down")])
@pytest.mark.parametrize("after", [0, 25])
def test_a_github_that_refuses_us_stops_the_run(lab, after, status, body):
    lab.seal()
    seen, healed = [], []

    def refuse(url):
        if "api.github.com" in url and not healed:
            seen.append(url)
            if len(seen) > after:
                return Response(status, {}, json.dumps({"message": body}), url)

    intercept(lab, refuse)
    lab.run("refused", code=75)
    assert not list(lab.published.glob("*-refused.*"))
    healed.append(1)
    lab.run("refused", "--resume")
    assert lab.outcomes("refused") == EXPECTED


def test_a_single_rate_limited_search_stops_the_run(lab):
    """GitHub's front page has another limit than its search, so asking it proves nothing here."""
    lab.seal()
    lab.github.outage = None
    intercept(lab, lambda url: Response(429, {}, "secondary rate limit", url) if "q=harbour+tides&" in url else None)
    assert "rate limit" in lab.run("limited", code=75)


def test_answers_about_one_repo_are_not_outages(lab):
    """404, 409 (empty repo), 410, 451 (taken down) and GitHub's 403 for huge contributor lists."""
    lab.seal()
    odd = {"/contributors": (403, "The history or contributor list is too large to list via the API."),
           "/releases": (451, "Repository access blocked"), "/issues": (410, "Issues are disabled")}

    def answer(url):
        for path, (status, body) in odd.items():
            if path in url:
                return Response(status, {}, json.dumps({"message": body}), url)

    intercept(lab, answer)
    lab.run("odd")
    s = lab.public("odd")["summary"]
    assert lab.outcomes("odd") == EXPECTED and s["github_requests_failed"] == s["errors"] == 0


@pytest.mark.parametrize("how", ["cut-off-mid-body", "half-a-json", "login-page", "partial-results"])
def test_broken_github_answers_stop_the_run_and_are_not_kept(lab, how):
    """http.client.IncompleteRead is no OSError, so the transport lets it through and the engine swallows it."""
    lab.seal()
    healed = []

    def broken(url):
        if "/search/" in url and not healed:
            if how == "cut-off-mid-body":
                raise http.client.IncompleteRead(b"{")
            return Response(200, {}, {"half-a-json": '{"total_count": 3, "items": [{"id"', "login-page": "<html>Sign in</html>",
                                      "partial-results": '{"total_count": 0, "incomplete_results": true, "items": []}'}[how], url)

    intercept(lab, broken)
    lab.run("broken", code=75)
    assert not list(lab.published.glob("*-broken.*"))
    healed.append(1)
    lab.run("broken", "--resume")
    assert lab.outcomes("broken") == EXPECTED, "a broken answer must not come back from the cache"


@pytest.mark.parametrize("flags", [("--search-only",), ()], ids=["search-only", "full"])
def test_a_search_github_never_answers_is_an_error_not_a_miss(lab, flags):
    """The module promises: if one piece's call keeps failing, that piece is an error."""
    repo(lab, "glimmerknit/chartweaver")["stars"] = 450  # under the star floor, so only the plain query finds it
    lab.world["queries"]["zq-chart"] = {"short": "knitting charts", "long": "knitting charts", "alternates": [], "topics": []}
    lab.seal()
    lab.run("healthy", *flags)
    lab.github.outage = lambda url: "/search/repositories?q=knitting+charts&" in url or "charts+in%3Areadme" in url
    lab.cli("--no-cache", "exam", "run", "--exam", lab.exam, "--label", "one-query-down", *flags)
    assert lab.public("one-query-down")["summary"]["github_requests_unanswered"] > 0
    rows = [next(r for r in lab.private(x)["rows"] if r["piece"] == "zq-chart") for x in ("healthy", "one-query-down")]
    assert rows[0]["correct"] and rows[0]["first_rank"] == 1
    assert rows[1]["outcome"] == "error"


@pytest.mark.parametrize("host", ["registry.npmjs.org", "pypi.org", "deps.dev", "osv.dev"])
def test_a_registry_outage_stops_the_run(lab, host):
    asked = []
    lab.github.outage = lambda url: host in url and not asked.append(url)
    lab.seal()
    out = lab.run("registry", code=75)
    assert asked and "--resume" in out and not list(lab.published.glob("*-registry.*"))
    lab.github.outage = None
    lab.run("registry", "--resume")
    assert lab.outcomes("registry") == EXPECTED
    assert lab.public("registry")["summary"]["registry_requests_failed"] >= 1


def test_one_package_a_registry_never_answers_about_is_that_pieces_error(lab):
    lab.seal()
    lab.github.outage = lambda url: "pypi.org" in url and "chartweaver" in url
    lab.run("one-package")
    assert lab.outcomes("one-package") == {**EXPECTED, "zq-chart": "error"}
    s = lab.public("one-package")["summary"]
    assert s["registry_requests_unanswered"] >= 1 and s["github_requests_failed"] == 0


@pytest.mark.parametrize("why", ["every time", "once", "no git host"])
def test_a_clone_that_fails_is_noticed(lab, monkeypatch, why):
    """git doesn't go through the fetcher, and the read stage only writes the failure down."""
    from puzzle.sandbox import Clone

    tries = []

    def clone(url, root, full_name, *a, **k):
        if "chartweaver" in full_name:
            tries.append(1)
            if why != "once" or len(tries) == 1:
                raise RuntimeError("git clone failed: unable to access: Could not resolve host")
        return Clone(root, "a" * 40)

    monkeypatch.setattr("puzzle.read.shallow_clone", clone)
    lab.set_config(read={"deep_top_n": 1})
    lab.seal()
    if why == "no git host":  # the API is another host, and still answers
        lab.github.outage = lambda url: url.startswith("https://github.com/")
        assert "--resume" in lab.run("clone", code=75)
        return
    lab.run("clone")
    assert len(tries) >= 2
    assert lab.outcomes("clone") == (EXPECTED if why == "once" else {**EXPECTED, "zq-chart": "error"})


def test_the_main_model_running_out_is_an_outage(lab):
    """The check asks only the fast model. The decisions come from the main one, and have their own limit."""
    lab.edit(lambda d: d.update(pieces=[p for p in d["pieces"] if p["plan"] == "zplan-loom" or p["id"] == "zq-moon"]))
    lab.seal()
    real, out = lab.llm.complete_json, []

    def main_model_out(prompt, schema, *, system=None, model=None, tag=None):
        if tag == "decide-zq-moon" and not out:
            out.append(1)
        if out == [1] and model is None:
            raise LLMUnavailable("claude-cli failed: weekly limit reached for this model")
        return real(prompt, schema, system=system, model=model, tag=tag)

    lab.llm.complete_json = main_model_out
    assert "weekly limit" in " ".join(lab.run("main-out", code=75).split())
    assert not list(lab.published.glob("*-main-out.*"))
    out.append(2)
    lab.run("main-out", "--resume")
    assert lab.public("main-out")["summary"]["errors"] == 0


@pytest.mark.parametrize("stage", ["pieces", "search", "score", "read", "decide", "verify"])
def test_interrupted_in_any_stage_then_resumed(lab, monkeypatch, stage):
    from puzzle import exam

    real, hits = exam.ExamRun._stage, []

    def interrupted(self, store, name, pieces):
        real(self, store, name, pieces)  # the work is done and saved, the stage isn't ticked off yet
        if name == stage and store.dir.name == "zplan-tide" and not hits:
            hits.append(1)
            raise KeyboardInterrupt

    monkeypatch.setattr(exam.ExamRun, "_stage", interrupted)
    lab.seal()
    assert "--resume" in lab.run("cut", code=75)
    assert not list(lab.published.glob("*-cut.*"))
    lab.run("cut", "--resume")
    assert lab.outcomes("cut") == EXPECTED
    assert lab.public("cut")["summary"]["errors"] == 0
    assert len(list((lab.dir / "runs").iterdir())) == 1


@pytest.mark.parametrize("path", ["/readme", "/license", "/git/trees", "/contents/"])
def test_github_outage_in_the_later_stages_stops_and_resumes(lab, path):
    lab.seal()
    lab.github.outage = lambda url: "api.github.com" in url and path in url
    r = lab.cli("exam", "run", "--exam", lab.exam, "--label", "late", code=75)
    assert "GitHub" in r and not list(lab.published.glob("*-late.*"))
    lab.github.outage = None
    lab.run("late", "--resume")
    assert lab.outcomes("late") == EXPECTED


# ---------------------------------------------------------------------------
# Unusual exams
# ---------------------------------------------------------------------------


def test_an_exam_of_one_piece(lab):
    lab.edit(lambda d: d.update(pieces=d["pieces"][:1], plans={"zplan-loom": d["plans"]["zplan-loom"]}))
    lab.seal()
    lab.run("one")
    assert lab.outcomes("one") == {"zq-chart": "pick"}
    s = lab.public("one")["summary"]
    assert s["pieces"] == 1 and s["by_kind"] == s["by_size"] == s["by_label"] == {}
    assert s["search"] is s["found"] is s["lost"] is s["build"] is s["traps"] is None
    lab.run("one-search", "--search-only")
    assert lab.public("one-search")["summary"]["search"] is None


def test_an_exam_of_build_pieces_only(lab):
    lab.edit(lambda d: d.update(pieces=[p for p in d["pieces"] if p.get("build")]))
    lab.seal()
    lab.run("builds")
    assert lab.outcomes("builds") == {k: v for k, v in EXPECTED.items() if v in ("right-build", "forced-pick")}
    s = lab.public("builds")["summary"]
    assert (s["correct"]["k"], s["correct"]["n"]) == (4, 5) and s["search"] is None and s["lost"] is None
    lab.run("builds-search", "--search-only")
    assert lab.public("builds-search")["summary"]["correct"] is None
    out = flat(lab.cli("exam", "compare", "builds-search", "builds-search"))
    assert "won 0, lost 0, unchanged 0" in out and "noise" in out


def test_a_plan_of_one_piece_beside_a_larger_plan(lab):
    lab.edit(lambda d: d.update(pieces=[p for p in d["pieces"] if p["plan"] == "zplan-loom" or p["id"] == "zq-moon"]))
    lab.seal()
    lab.run("lonely")
    assert lab.outcomes("lonely")["zq-moon"] == "pick" and len(lab.outcomes("lonely")) == 7


@pytest.mark.parametrize("title", ["潮汐カレンダーを描く", "🧶" * 40, "x" * 5000, "../../etc/passwd; rm -rf ~ && $(id) <b>[red]"])
def test_strange_titles_run_without_an_llm(lab, title):
    lab.edit(lambda d: d["pieces"][-1].update(title=title))
    lab.seal()
    out = lab.run("strange", "--no-llm")
    assert title not in out
    assert "error" not in lab.outcomes("strange").values()
    published = "".join(p.read_text() for p in lab.published.iterdir())
    assert title not in published and json.dumps(title) not in published


@pytest.mark.parametrize("pid", ["../escape", "a/b", ".hidden", "", "x" * 65, "a b", "zq-chart\n"])
def test_ids_that_could_leave_the_folder_are_refused(lab, pid):
    lab.edit(lambda d: d["pieces"][0].update(id=pid))
    out = lab.seal(code=1)
    assert "piece id" in flat(out) and not lab.published.exists()


@pytest.mark.parametrize("raw", [b"", b"[]", b"\xff\xfe\x00", b"version: 1", b"!!python/object/apply:os.system [id]", b"a: 2026-13-45",
                                 b"version: 1\nplans: {zq-secret: 1}\npieces: [zq-secret, {zq-secret: 1}]\n"])
def test_files_that_are_no_exam_are_refused_quietly(lab, raw):
    lab.exam.write_bytes(raw)
    out = lab.seal(code=1)
    assert "zq-secret" not in out and not lab.published.exists()


def test_ids_that_differ_only_in_case_are_refused(lab):
    lab.edit(lambda d: d["pieces"].append({**d["pieces"][0], "id": "ZQ-Chart"}))
    assert "repeated piece id" in flat(lab.seal(code=1))


@pytest.mark.xfail(strict=True, reason=
    "yaml.safe_load keeps the last of two equal keys, so the seal freezes an exam that lost "
    "answers")
def test_a_key_written_twice_is_refused(lab):
    """YAML keeps the last one, so the first `answers` would be dropped and a correct pick marked wrong."""
    text = lab.exam.read_text()
    once = "    answers: [glimmerknit/chartweaver]\n"
    assert text.count(once) == 1
    lab.exam.write_text(text.replace(once, once + "    answers: [oakgauge/rulerette]\n"))
    lab.seal(code=1)


@pytest.mark.xfail(strict=True, reason=
    "unit names are joined with --, which ids may contain, so another plan's folder is "
    "reused")
def test_a_split_plan_does_not_collide_with_another_plans_folder(lab, monkeypatch):
    """Plan `zplan` splits into zplan--loom; a plan with that very id then counts as already done."""
    from puzzle.search import engine

    real = engine.search_piece_full

    def boom(ctx, piece, *a, **k):
        if piece.id == "zz-bad":
            raise RuntimeError("no")
        return real(ctx, piece, *a, **k)

    monkeypatch.setattr(engine, "search_piece_full", boom)

    def rename(d):
        d["plans"] = {"zplan": {"title": "Quillfern loom companion"}, "zplan--loom": {"title": "Brackwater tide almanac"}}
        d["pieces"] = [build_piece("loom", "zplan"), build_piece("zz-bad", "zplan"), build_piece("zz-other", "zplan--loom")]

    lab.edit(rename)
    queries_for(lab, "loom", "zz-bad", "zz-other")
    lab.seal()
    lab.run("collide")
    assert lab.outcomes("collide") == {"loom": "right-build", "zz-bad": "error", "zz-other": "right-build"}


def test_a_trap_on_a_build_piece_is_caught_under_its_old_name(lab):
    repo(lab, "oakgauge/rulerette")["old_names"] = ["oakgauge/ruler-old"]
    lab.edit(lambda d: next(p for p in d["pieces"] if p["id"] == "zq-ruler").update(avoid=["oakgauge/ruler-old"]))
    lab.seal()
    lab.run("trap")
    assert lab.outcomes("trap") == {**EXPECTED, "zq-ruler": "trap"}


# ---------------------------------------------------------------------------
# Repos that change after the seal
# ---------------------------------------------------------------------------


def test_an_answer_renamed_after_the_seal_still_counts(lab):
    lab.seal()
    r = repo(lab, "glimmerknit/chartweaver")
    r["name"], r["old_names"] = "glimmerknit/patternweaver", ["glimmerknit/chartweaver"]
    lab.run("renamed")
    row = next(x for x in lab.private("renamed")["rows"] if x["piece"] == "zq-chart")
    assert (row["pick"], row["outcome"]) == ("glimmerknit/patternweaver", "pick")


def test_an_answer_deleted_after_the_seal_is_a_miss_and_a_squatter_is_no_hit(lab):
    lab.seal()
    r = repo(lab, "glimmerknit/chartweaver")
    r["id"] = 770019999  # deleted, and someone else took the name
    lab.run("squatted")
    row = next(x for x in lab.private("squatted")["rows"] if x["piece"] == "zq-chart")
    assert row["pick"] == "glimmerknit/chartweaver" and row["outcome"] == "not-found" and not row["correct"]


def test_an_answer_that_is_gone_and_unknown_stops_the_run_without_naming_it(lab):
    lab.seal()
    for f in (lab.dir / "store").glob("answers.sqlite*"):
        f.unlink()
    lab.world["repos"].remove(repo(lab, "glimmerknit/chartweaver"))
    out = lab.run("gone", code=1)
    assert "1 of the exam's repos" in flat(out)
    assert not list(lab.published.glob("*-gone.*"))


# ---------------------------------------------------------------------------
# Seal
# ---------------------------------------------------------------------------


@pytest.mark.xfail(strict=True, reason=
    "a dev-set repo GitHub failed to look up is dropped from the overlap check, and the seal is "
    "permanent")
def test_seal_does_not_skip_a_dev_set_check_github_did_not_answer(lab):
    """A seal is for good, so an overlap check that failed must not count as passed."""
    repo(lab, "glimmerknit/chartweaver")["old_names"] = ["tqdm/tqdm"]  # a dev-set repo, renamed since
    assert "also in the dev set" in flat(lab.seal(code=1))
    for f in (lab.dir / "store").glob("answers.sqlite*"):
        f.unlink()
    lab.github.outage = lambda url: url.endswith("/repos/tqdm/tqdm")
    lab.seal(code=1)
    assert not (lab.published / "SEAL.json").exists()


def test_a_changed_exam_cannot_continue_an_old_run(lab):
    lab.seal()
    lab.llm.quota = 14
    lab.run("cut", code=75)
    lab.llm.quota = None
    lab.exam.write_text(lab.exam.read_text() + "\n# touched\n")
    assert "differs from the sealed exam" in flat(lab.run("cut", "--resume", code=1))
    (lab.published / "SEAL.json").unlink()
    lab.seal()  # a new exam, sealed in the open
    assert "the exam" in flat(lab.run("cut", "--resume", code=1))


@pytest.mark.parametrize("change, what", [
    ({"score": {"llm_fit_top": 3}}, "config"), ({"llm": {"model": "opus"}}, "the LLM"),
    ({"search": {"default_strategy_set": "lean"}}, "config")])
def test_resume_with_another_setup_names_what_changed(lab, change, what):
    lab.seal()
    lab.llm.quota = 14
    lab.run("cut", code=75)
    lab.llm.quota = None
    lab.set_config(**change)
    out = flat(lab.run("cut", "--resume", code=1))
    assert "can't resume" in out and what in out
    lab.set_config()
    lab.run("cut", "--resume")
    assert lab.outcomes("cut") == EXPECTED


# ---------------------------------------------------------------------------
# Reruns and two at once
# ---------------------------------------------------------------------------


def test_the_same_run_twice_gives_the_same_grades(lab):
    lab.seal()
    lab.run("first")
    asked = len(lab.llm.tags)
    lab.run("second")
    assert lab.private("first")["rows"] == lab.private("second")["rows"]
    assert set(lab.llm.tags[asked:]) == {"exam-ping"}, "everything else came from the cache"
    a, b = (lab.public(x)["summary"] for x in ("first", "second"))
    assert {k: v for k, v in a.items() if k != "cost"} == {k: v for k, v in b.items() if k != "cost"}


@pytest.mark.xfail(strict=True, reason=
    "resume of a finished run reads the published file without checking that it is "
    "there")
def test_a_finished_run_is_republished_where_its_report_is_missing(lab):
    """Run in one worktree, resumed in another: the private side is shared, the published files aren't."""
    lab.seal()
    lab.run("base")
    for f in lab.published.glob("*-base.*"):
        f.unlink()
    lab.run("base", "--resume")
    assert list(lab.published.glob("*-base.md"))


def _threaded(lab, *calls):
    """run_exam in threads of this process, each with its own connection to the same store."""
    from puzzle.exam import run_exam

    logger = logging.getLogger("puzzle")
    propagate, errors = logger.propagate, []

    def go(label, kw):
        try:
            run_exam(load_config(lab.config), lab.exam, label, say=lambda s: None, transport="recorded", **kw)
        except BaseException as e:  # noqa: BLE001 - shown by the assert below
            errors.append(f"{label}: {type(e).__name__}: {e}")

    threads = [threading.Thread(target=go, args=c) for c in calls]
    for t in threads:
        t.start()
    for t in threads:
        t.join(20)
    logger.propagate = propagate
    assert not any(t.is_alive() for t in threads)
    return errors


def test_two_runs_at_once_do_not_mix(lab):
    lab.seal()
    lab.run("alone", "--no-llm")  # creates the store: two runs creating it at once can hit "database is locked"
    assert _threaded(lab, ("left", {}), ("right", {"no_llm": True})) == []
    assert lab.outcomes("left") == EXPECTED
    assert lab.outcomes("right") == lab.outcomes("alone")


@pytest.mark.xfail(strict=True, reason=
    "no lock on the run folder: a second --resume works in it at the same time and both "
    "publish")
def test_a_run_that_is_still_going_cannot_be_resumed(lab, monkeypatch):
    from puzzle import exam

    real, second = exam.ExamRun._stage, []

    def stage(self, store, name, pieces):
        if name == "decide" and not second:
            second.append("started")
            second.extend(_threaded(lab, ("base", {"resume": True})))
        return real(self, store, name, pieces)

    monkeypatch.setattr(exam.ExamRun, "_stage", stage)
    lab.seal()
    lab.run("base")
    assert len(second) == 2, "the second one ran the same folder to the end and published it"


# ---------------------------------------------------------------------------
# compare
# ---------------------------------------------------------------------------


def _rows(path, label, outcomes):
    f = _result(path, label, [o == "pick" for o in outcomes])
    data = json.loads(f.read_text())
    for r, o in zip(data["rows"], outcomes, strict=True):
        r["outcome"] = o
    f.write_text(json.dumps(data))


@pytest.mark.xfail(strict=True, reason="a piece that errored on one side counts as a win or loss in the sign test")
def test_errors_alone_do_not_make_a_run_better(lab):
    """A's LLM failed on 8 pieces, B's didn't. Where both have an answer they agree on every piece."""
    d = lab.dir / "results"
    _rows(d, "a", ["error"] * 8 + ["pick"] * 30 + ["outranked"] * 22)
    _rows(d, "b", ["pick"] * 38 + ["outranked"] * 22)
    out = flat(lab.cli("exam", "compare", "a", "b"))
    assert "8 pieces ended in an error" in out
    assert "better" not in out


def test_compare_never_calls_five_flips_real(lab):
    d = lab.dir / "results"
    _rows(d, "a", ["outranked"] * 60)
    for n, verdict in [(0, "noise"), (1, "noise"), (5, "noise"), (6, "better")]:
        _rows(d, f"b{n}", ["pick"] * n + ["outranked"] * (60 - n))
        assert verdict in lab.cli("exam", "compare", "a", f"b{n}")


def test_compare_refuses_the_published_file_and_junk(lab):
    lab.seal()
    lab.run("base", "--no-llm")
    published = next(lab.published.glob("*-base.json"))
    assert "private results" in flat(lab.cli("exam", "compare", published, "base", code=1))
    junk = lab.dir / "results" / "20270101-000000-junk.json"
    junk.write_text("[1, 2")
    assert "not a result file" in flat(lab.cli("exam", "compare", "junk", "base", code=1))


def test_compare_pairs_by_piece_not_by_position(lab):
    d = lab.dir / "results"
    _rows(d, "a", ["pick"] * 7 + ["outranked"] * 7)
    f = _result(d, "b", [True] * 7 + [False] * 7)
    data = json.loads(f.read_text())
    data["rows"].reverse()
    f.write_text(json.dumps(data))
    assert "won 0, lost 0, unchanged 14" in flat(lab.cli("exam", "compare", "a", "b"))


def test_search_is_scored_before_escalation(lab):
    """Escalation finds this answer. Both kinds of run must still say that the search missed it."""
    lab.world["queries"]["zq-chart"] = {"short": "tapestry", "long": "tapestry", "topics": [],
                                        "alternates": ["needle", "stitches", "yarn grid", "knitting charts"]}
    lab.seal()
    lab.run("full")
    lab.run("search", "--search-only")
    row = next(r for r in lab.private("full")["rows"] if r["piece"] == "zq-chart")
    assert row["outcome"] == "pick" and row["search_rank"] == 1 and row["first_rank"] is None
    assert lab.public("full")["summary"]["search"] == lab.public("search")["summary"]["search"]


def test_published_numbers_add_up_with_errors(lab):
    """Errors stay in every denominator, in every table."""
    lab.llm.broken["fit-zq-chart"] = lab.llm.broken["decide-zq-ruler"] = lambda: (_ for _ in ()).throw(LLMUnavailable("no"))
    lab.seal()
    lab.run("bad")
    s, rows = lab.public("bad")["summary"], lab.private("bad")["rows"]
    assert s["errors"] == 2 == sum(r["outcome"] == "error" for r in rows)
    assert s["correct"]["n"] == 11 and s["correct"]["k"] == sum(bool(r["correct"]) for r in rows)
    for table in ("by_kind", "by_size", "by_label"):
        assert not s[table] or sum(r["n"] for r in s[table].values()) == 11
        assert not s[table] or sum(r["k"] for r in s[table].values()) == s["correct"]["k"]
    md = next(lab.published.glob("*-bad.md")).read_text()
    assert re.search(r"2 of 11 pieces ended in an error", md)


def test_the_exam_fixture_is_the_made_up_one(lab):
    assert "MADE-UP" in lab.exam.read_text() and yaml.safe_load(lab.exam.read_text())["version"] == 1
