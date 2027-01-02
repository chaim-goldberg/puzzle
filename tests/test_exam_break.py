"""Attempts to break the held-out exam runner: leaks, wrong scores, lost services, seals, reruns.

Uses the made-up exam and the fake GitHub of test_exam.py. The real exam is never opened. A test marked
xfail(strict) documents a bug that is still in the source: when it is fixed, the test turns red until the
mark goes away. None is left now.
"""

import http.client
import io
import json
import logging
import os
import re
import sqlite3
import subprocess
import sys
import threading

import pytest
import yaml
from test_exam import EXPECTED, ROOT, Lab, _result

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
GH = "api.github.com/repos/[^/]+/[^/]+/"
CALLS = {
    "repo": "api.github.com/repos/[^/]+/[^/?]+$", "search": "api.github.com/search/repositories",
    "readme": f"{GH}readme", "license": f"{GH}license", "contents": f"{GH}contents/", "tree": f"{GH}git/trees/",
    "commit": f"{GH}commits/", "contributors": f"{GH}contributors", "releases": f"{GH}releases", "issues": f"{GH}issues",
    "stargazers": f"{GH}stargazers", "events": f"{GH}events",
    "npm search": "registry.npmjs.org/-/v1/search", "PyPI": "pypi.org/pypi/",
    "deps.dev project": "api.deps.dev/v3/projects/", "deps.dev package": "api.deps.dev/v3/systems/", "OSV": "api.osv.dev",
    **{f"LLM {x}": f"^{x}-" for x in ("exam", "blind", "fit", "decide")},
    "git clone": "^clone ",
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
    kinds = {what: [k for k, pattern in CALLS.items() if re.search(pattern, what)] for what in outside.asked}
    assert not [what for what, found in kinds.items() if len(found) != 1], "add it to CALLS: the next test makes it fail"
    assert {k for found in kinds.values() for k in found} == set(CALLS), "never asked: the next test would test nothing"


@pytest.mark.parametrize("url", [
    "https://api.github.com/repos/{}", "https://api.github.com/repos/{}/readme", "https://api.github.com/repos/{}/releases?per_page=1",
    "https://api.github.com/repositories/770019001", "https://api.github.com/users/glimmerknit",
    "https://api.github.com/search/repositories?q=chartweaver&per_page=10", "https://api.github.com/search/code?q=chartweaver",
    "https://registry.npmjs.org/-/v1/search?text=chartweaver&size=10", "https://registry.npmjs.org/chartweaver/latest",
    "https://pypi.org/pypi/chartweaver/json", "https://crates.io/api/v1/crates/chartweaver", "https://api.osv.dev/v1/query",
    "https://api.deps.dev/v3/projects/github.com%2Fglimmerknit%2Fchartweaver",
    "https://api.deps.dev/v3/projects/github.com%2Fglimmerknit%2Fchartweaver:packageversions",
    "https://api.deps.dev/v3/systems/pypi/packages/chartweaver",
    "https://api.deps.dev/v3/systems/pypi/packages/chartweaver/versions/2.0.1:dependencies",
    "https://api.deps.dev/v3alpha/systems/npm/packages/chartweaver/versions/2.0.1:dependents"])
def test_an_outage_check_asks_the_same_kind_of_question_about_something_else(url):
    from puzzle.exam_guard import SERVICES, neutral_question
    from puzzle.net import classify

    url = url.format("glimmerknit/chartweaver")
    neutral = neutral_question(SERVICES[classify(url)], url)
    assert not re.search("chartweaver|glimmerknit|770019001", neutral)
    assert classify(neutral) == classify(url)
    if "osv.dev" not in url:  # its calls are POSTs
        # the same endpoint: same path but for the names, and the same ending
        assert len(neutral.split("?")[0].split("/")) == len(url.split("?")[0].split("/"))
        assert neutral.split("?")[0].split(":")[2:] == url.split("?")[0].split(":")[2:]


def test_a_failed_call_leaves_no_made_up_evidence(lab):
    """Scoring stores "no releases" for a repo when that call fails, and reuses it for days."""
    down = [True]

    def answer(url):
        if "/releases" in url:
            return Response(500, {}, "", url) if down else Response(200, {}, '[{"tag_name": "v9"}]', url)

    intercept(lab, answer)
    lab.seal()
    lab.run("a", code=75)
    db = sqlite3.connect(lab.dir / "store" / "puzzle.sqlite")
    stored = "SELECT value FROM facts WHERE key = 'latest_release'"
    assert db.execute(stored).fetchall() == []
    down.clear()
    lab.run("a", "--resume")
    assert {json.loads(v)["tag"] for v, in db.execute(stored)} == {"v9"}


def test_more_than_a_few_unanswered_pieces_are_no_score(lab):
    """The service works, but every other question goes unanswered: resume asks those again."""
    def never():
        raise LLMUnavailable("claude-cli failed: timeout")

    lab.seal()
    for pid in ("zq-chart", "zq-moon", "zq-dye", "zq-harbour"):
        lab.llm.broken[f"decide-{pid}"] = never
    assert "4 pieces got no answer" in flat(lab.run("patchy", code=75))
    assert not list(lab.published.glob("*-patchy.*"))
    del lab.llm.broken["decide-zq-chart"], lab.llm.broken["decide-zq-moon"]
    lab.run("patchy", "--resume")
    assert lab.outcomes("patchy") == {**EXPECTED, "zq-dye": "unanswered", "zq-harbour": "unanswered"}
    s = lab.public("patchy")["summary"]
    assert (s["unanswered"], s["errors"], s["correct"]["n"]) == (2, 0, 9)


@pytest.mark.parametrize("call, how", [(c, how) for c, pattern in CALLS.items() for how in ("raises", "refuses")
                                       if how == "raises" or pattern[0] != "^"])
def test_no_failing_call_prints_exam_text_or_gives_a_score(lab, outside, call, how):
    """Each kind of outside call fails in turn. Lab.cli looks for exam text in all output and in every file git
    tracks, after every command."""
    text = f"about {sorted(lab.secrets())}"
    failed = []

    def fail(what):
        if re.search(CALLS[call], what):
            failed.append(what)
            if how == "refuses":
                return Response(500, {}, text, what)
            raise RuntimeError(text)

    if call == "repo":  # the seal's own call: a run finds these answers in the store
        outside.hook = fail
        assert "GitHub" in lab.seal(code=75)
        assert not lab.published.exists() and failed
        return
    lab.seal()
    outside.hook = fail
    lab.run("failing", code=1 if call == "LLM exam" else 75)
    assert failed and not list(lab.published.glob("*-failing.*"))
    outside.hook = None
    lab.run("failing", "--resume")
    assert lab.outcomes("failing") == EXPECTED


def test_calls_that_talk_print_nothing(lab, outside):
    """A library that answers, and quotes the question on every channel there is."""
    text = f"about {sorted(lab.secrets())}"

    def talk(what):
        print(text)
        print(text, file=sys.stderr)
        os.write(1, text.encode())
        os.write(2, text.encode())
        subprocess.run(["echo", text], check=True)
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
        import logging, os, sys, warnings
        from pathlib import Path
        from puzzle.exam_quiet import hushed
        with hushed(Path(sys.argv[1])) as console:
            print("secret"); os.write(1, b"secret"); os.system("echo secret; echo secret >&2")
            logging.getLogger("x").warning("secret"); warnings.warn("a secret")
            console.print("shown")
        print("after"); logging.getLogger("x").warning("after")
        """
    p = subprocess.run([sys.executable, "-c", code, lab.dir / "log.txt"], capture_output=True, text=True, check=True)
    assert (p.stdout, p.stderr) == ("shown\nafter\n", "after\n")
    assert (lab.dir / "log.txt").read_text().count("secret") >= 6


def test_a_log_that_was_set_up_before_gets_nothing(tmp_path, monkeypatch):
    from puzzle.exam_quiet import hushed

    elsewhere = io.StringIO()
    monkeypatch.setattr(logging.getLogger(), "handlers", [logging.StreamHandler(elsewhere)])
    with hushed(tmp_path / "log.txt"):
        logging.getLogger("puzzle").warning("secret")
    logging.getLogger("puzzle").warning("after")
    assert elsewhere.getvalue() == "after\n" and "secret" in (tmp_path / "log.txt").read_text()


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


@pytest.mark.parametrize("exposed", ["exam-v1.yaml", "runs/", "results/", "store/", "sandbox/", "log.txt", "seal-problems.txt"])
def test_one_path_git_would_publish_is_enough_to_refuse(lab, exposed):
    (lab.root / ".gitignore").write_text(f"data/\nprivate/holdout/*\n!private/holdout/{exposed}\n")
    assert "git does not ignore" in flat(lab.seal(code=1))


def test_no_log_where_git_would_publish_it(lab, monkeypatch):
    """The refusal of an exam git doesn't ignore comes with no file beside it."""
    (lab.root / ".gitignore").write_text("data/\nprivate/holdout/*.yaml\n")
    lab.seal(code=1)
    assert [p.name for p in lab.dir.iterdir()] == [lab.exam.name]


def test_masked_counts_cannot_be_read_off_another_table():
    from puzzle.exam_report import summarize
    from puzzle.models import CallStats

    def rows(n, outcome, trap=False):
        return [{"piece": f"{outcome}{trap}{i}", "kind": "known answer", "size": "commodity", "label": "objective", "trap": trap,
                 "outcome": outcome, "correct": outcome == "pick", "mode": "depend", "first_rank": 1} for i in range(n)]

    state = {"mode": "full", "cost": CallStats().model_dump(), "llm_cached": 0, "failed": {}}
    s = summarize(rows(20, "pick") + rows(6, "pick", True) + rows(2, "trap", True) + rows(9, "not-found"), state, 5)
    assert (s["traps"]["k"], s["traps"]["n"]) == (6, 8) and "trap" not in s["lost"], "said once, not once more as <5"
    s = summarize(rows(20, "pick") + rows(2, "trap", True) + rows(9, "not-found"), state, 5)
    assert s["traps"] is None and s["lost"]["trap"] == "<5", "too few traps for a table of their own"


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
    assert lab.outcomes("unusable") == {**EXPECTED, "zq-chart": "unanswered"}
    assert lab.public("unusable")["summary"]["unanswered"] == 1


def test_an_unusable_decision_is_not_graded_as_the_llms(lab):
    lab.seal()
    lab.llm.broken["decide-zq-chart"] = ["depend"]
    lab.run("unusable")
    assert lab.outcomes("unusable") == {**EXPECTED, "zq-chart": "unanswered"}


def test_a_rating_pass_that_never_comes_is_an_error_too(lab):
    """Puzzle would go on with the other passes. That is a different judge from the one other pieces get."""
    def never():
        raise LLMUnavailable("claude-cli failed: timeout")

    lab.seal()
    lab.llm.broken["fit-zq-chart-s2"] = never
    lab.run("two-of-three")
    assert lab.outcomes("two-of-three") == {**EXPECTED, "zq-chart": "unanswered"}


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


def test_a_second_try_starts_from_the_first_search(lab):
    """Without its ratings a piece can look weak, so Puzzle searches wider and saves that. The second try has the
    ratings and needs no wider search: it must not be left with the first try's."""
    llm, failed = lab.llm.complete_json, []

    def once(prompt, schema, *, tag=None, **kw):
        if tag == "fit-zq-dye" and not failed:
            failed.append(tag)
            raise LLMUnavailable("claude-cli failed: timeout")
        return llm(prompt, schema, tag=tag, **kw)

    def strategies(label):
        found = json.loads(next((lab.dir / "runs").glob(f"*-{label}/zplan-loom/search.json")).read_text())
        return {p["piece_id"]: p["strategies"] for p in found["pieces"]}

    lab.edit(lambda d: d.update(pieces=[p for p in d["pieces"] if p["id"] in ("zq-dye", "zq-moon")]))  # one per plan
    lab.set_config(escalate={"fit_below": 0.97})  # by its words zq-dye is a 0.96, with its ratings a 1
    lab.seal()
    lab.run("healthy")
    lab.llm.complete_json = once
    lab.cli("--no-cache", "exam", "run", "--exam", lab.exam, "--label", "retried")
    assert failed and strategies("retried") == strategies("healthy")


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
    db = sqlite3.connect(lab.dir / "store" / "puzzle.sqlite")
    assert db.execute("SELECT count(*) FROM http_cache WHERE url LIKE '%/search/repositories%'").fetchone() == (0,)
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
    assert lab.public("one-query-down")["summary"]["unanswered"] == 1
    rows = [next(r for r in lab.private(x)["rows"] if r["piece"] == "zq-chart") for x in ("healthy", "one-query-down")]
    assert rows[0]["correct"] and rows[0]["first_rank"] == 1
    assert rows[1]["outcome"] == "unanswered"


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
    assert lab.outcomes("one-package") == {**EXPECTED, "zq-chart": "unanswered"}
    s = lab.public("one-package")["summary"]
    assert s["unanswered"] == 1 and s["github_requests_failed"] == 0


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
    assert lab.outcomes("clone") == (EXPECTED if why == "once" else {**EXPECTED, "zq-chart": "unanswered"})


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
    assert "Not published" in lab.run("one") and lab.outcomes("one") == {"zq-chart": "pick"}
    s = lab.private("one")["summary"]
    assert s["pieces"] == 1 and s["by_kind"] == s["by_size"] == s["by_label"] == {}
    assert s["search"] is s["found"] is s["lost"] is s["build"] is s["traps"] is None
    assert "Not published" in lab.run("one-search", "--search-only")
    assert lab.private("one-search")["summary"]["search"] is None and not list(lab.published.glob("*one*"))


def test_an_exam_of_build_pieces_only(lab):
    lab.edit(lambda d: d.update(pieces=[p for p in d["pieces"] if p.get("build")]))
    lab.seal()
    lab.run("builds")
    assert lab.outcomes("builds") == {k: v for k, v in EXPECTED.items() if v in ("right-build", "forced-pick")}
    s = lab.public("builds")["summary"]
    assert (s["correct"]["k"], s["correct"]["n"]) == (4, 5) and s["search"] is None and s["lost"] is None
    assert "Not published" in lab.run("builds-search", "--search-only"), "a search has nothing to grade there"
    assert lab.private("builds-search")["summary"]["correct"] is None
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


def test_a_key_written_twice_is_refused(lab):
    """YAML keeps the last one, so the first `answers` would be dropped and a correct pick marked wrong."""
    text = lab.exam.read_text()
    once = "    answers: [glimmerknit/chartweaver]\n"
    assert text.count(once) == 1
    lab.exam.write_text(text.replace(once, once + "    answers: [oakgauge/rulerette]\n"))
    lab.seal(code=1)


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


def test_seal_does_not_skip_a_dev_set_check_github_did_not_answer(lab):
    """A seal is for good, so an overlap check that failed must not count as passed."""
    repo(lab, "glimmerknit/chartweaver")["old_names"] = ["tqdm/tqdm"]  # a dev-set repo, renamed since
    assert "also in the dev set" in flat(lab.seal(code=1))
    for f in (lab.dir / "store").glob("answers.sqlite*"):
        f.unlink()
    lab.github.outage = lambda url: url.endswith("/repos/tqdm/tqdm")
    assert "GitHub gave no answer" in flat(lab.seal(code=75))
    assert not (lab.published / "SEAL.json").exists()
    lab.github.outage = None
    assert "also in the dev set" in flat(lab.seal(code=1))


@pytest.mark.parametrize("name, where", [
    ("tqdm/tqdm", "testset.yaml"), ("bee-queue/bee-queue", "testset.yaml"),  # an answer; only ever `acceptable`
    ("Marak/colors.js", "traps.expect.yaml"), ("uuidjs/uuid", "traps.expect.yaml")])  # a trap; only in a remark
@pytest.mark.parametrize("field, kind", [
    ("answers", "answer"), ("acceptable", "acceptable repo"), ("avoid", "repo to avoid")])
def test_no_repo_puzzle_was_tried_on_can_be_in_the_exam(lab, name, where, field, kind):
    lab.world["repos"].append({"id": 9200, "name": name, "stars": 1, "language": "Python", "topics": [], "description": "x"})
    lab.edit(lambda d: d["pieces"][0].update({field: [name]}))
    out = flat(lab.seal(code=1))
    assert f"1 x {kind} also in the dev set" in out and name.lower() not in out.lower() and where not in out
    problems = (lab.dir / "seal-problems.txt").read_text()
    assert name in problems and where in problems
    assert not lab.published.exists() and not (lab.dir / "SEAL.json").exists()


def test_every_committed_expectation_is_in_a_file_the_seal_checks():
    """An expectation file added anywhere else must move, or DEV_FILES must learn about it."""
    from puzzle.exam import MADE_UP, dev_repos

    names = subprocess.run(["git", "ls-files", "*.y*ml", "*.json", "*.csv", "*.toml"], cwd=ROOT, check=True,
                           capture_output=True, text=True).stdout.split()
    # prover/: `expected` is what a function returns there, not a repo to pick
    names = [n for n in names if not n.startswith(("tests/fixtures/http/", "runs/", "prover/", MADE_UP))]
    field = re.compile(r"""^[\s{-]*["']?(answers?|acceptable|avoid|references?|expect(ed)?)["']?\s*:.*""", re.M)
    checked = set(dev_repos().values())
    for name in names:
        text = (ROOT / name).read_text()
        if name.startswith("evals/exam/"):  # the seal and the totals: no repo is named there at all
            assert not re.search(r"[\w.-]+/[\w.-]+", text), name
        elif name.startswith("evals/") and name.endswith(".json"):  # its answers are those of its fixture
            assert json.loads(text)["fixture"] in checked
        elif field.search(text):
            assert name in checked, name
    assert {"tests/fixtures/testset.yaml", "examples/pieces/traps.expect.yaml"} <= checked


def test_a_dev_file_in_any_layout_is_read(tmp_path):
    from puzzle.exam import dev_repos

    for path, text in {"examples/new/a.json": '{"reference": "https://github.com/one/a.b/tree/main", "x": "text/plain;q"}',
                       "examples/b.md": "See two/b, or git@github.com:three/c.git (not docs/d/e.py or @scope/pkg).",
                       "tests/fixtures/more/f.yml": "Four/F: {why: moved to five/g.}  # was six/h",
                       "tests/fixtures/exam/exam.yaml": "answers: [made/up]", "tests/other.yaml": "answers: [not/here]"}.items():
        (tmp_path / path).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / path).write_text(text)
    only_looks_like_one = {"text/plain"}
    assert set(dev_repos(tmp_path)) == {"one/a.b", "two/b", "three/c", "Four/F", "five/g", "six/h"} | only_looks_like_one


def test_another_checkout_cannot_seal_a_changed_exam(lab):
    lab.seal()
    here, copy = lab.published / "SEAL.json", lab.dir / "SEAL.json"
    seal = here.read_text()
    assert copy.read_text() == seal
    here.unlink()  # as in a checkout made before the seal
    assert "in this checkout" in flat(lab.run("early", code=1))
    exam = lab.exam.read_text()
    lab.exam.write_text(exam.replace("size: big_unusual", "size: commodity"))
    assert "already sealed" in flat(lab.seal(code=1)) and not here.exists()
    lab.exam.write_text(exam)
    lab.seal()
    assert here.read_text() == copy.read_text() == seal, "the same seal, not a new one"
    copy.unlink()
    assert "beside the exam" in flat(lab.run("early", code=1))
    lab.seal()
    assert copy.read_text() == seal


@pytest.mark.parametrize("which", ["published", "dir"])
def test_two_seals_that_differ_stop_everything(lab, which):
    lab.seal()
    f = getattr(lab, which) / "SEAL.json"
    f.write_text(json.dumps({**json.loads(f.read_text()), "pieces": 12}))
    assert "differ" in flat(lab.seal(code=1)) and "differ" in flat(lab.run("base", code=1))


@pytest.mark.parametrize("words", [
    "package registries", "Known answer: lost at", "95% interval", "with uncommitted changes", "not graded", "rules only",
    "in the top 5", "search only", "Puzzle broke on", "Counts under 5", "forced-pick", "decided-away", "Avoided |", "seconds."])
@pytest.mark.parametrize("field", ["title", "evidence"])
def test_words_every_report_uses_are_found_at_seal_time(lab, words, field):
    """They could never be published: better to know before a run than after it."""
    lab.edit(lambda d: d["pieces"][0].update({field: words}))
    out = flat(lab.seal(code=1))
    assert "1 x words every report uses" in out
    assert words in (lab.dir / "seal-problems.txt").read_text() and not lab.published.exists()


def test_what_a_real_report_says_is_in_the_made_up_ones(lab, monkeypatch):
    """Word for word, numbers aside: a sentence added to the report later has to be in the check at seal time too."""
    from puzzle.exam_report import own_words
    from puzzle.search import engine

    def words(text):
        return {re.sub(r"[\d,.%]+", "#", line) for line in re.split(r"[\n|]|(?<=\.) ", text) if re.search("[a-z]{3}", line)}

    real = engine.search_piece_full
    monkeypatch.setattr(engine, "search_piece_full",
                        lambda ctx, p, *a, **k: 1 / 0 if p.id == "zq-dye" else real(ctx, p, *a, **k))
    lab.llm.broken["decide-zq-ruler"] = lambda: (_ for _ in ()).throw(LLMUnavailable("no"))
    lab.set_config(exam={"min_cell": 1})
    lab.seal()
    known = words(own_words(1))
    for label, flags in (("full", ()), ("search", ("--search-only",)), ("rules", ("--no-llm",))):
        lab.run(label, *flags)
        said = words(next(lab.published.glob(f"*-{label}.md")).read_text())
        said = {w for w in said if not re.search(f"Held-out exam: {label}|commit `|LLM \\(|Models that answered", w)}
        assert said <= known, said - known


@pytest.mark.parametrize("flags", [(), ("--search-only",), ("--no-llm",)])
def test_a_run_with_too_few_graded_pieces_is_not_published(lab, flags):
    """"1 of 1" says how that piece went, and so do its cost, the models that were asked and how long it took."""
    lab.set_config(exam={"min_cell": 50})
    lab.seal()
    for resume in ((), ("--resume",)):
        out = flat(lab.run("few", *flags, *resume))
        assert "Not published: fewer than 50 pieces were graded" in out and "published /" not in out and "evals" not in out
        assert not re.search(r"correct|broke|request|token|\bof (?!2 plans)\d|%", out.lower()), out
    assert not list(lab.published.glob("*few*")), "no file at all"
    assert len(lab.private("few")["rows"]) == 11 and lab.private("few")["summary"]["cost"], "all of it is with the private results"
    if not flags:
        assert lab.outcomes("few") == EXPECTED


@pytest.mark.parametrize("known", [4, 1])
def test_a_broken_build_piece_does_not_make_a_search_only_run_publishable(lab, monkeypatch, known):
    """--search-only grades the known answers and nothing else, also when a build piece ends in an error."""
    from puzzle.search import engine

    def few(d):
        d["pieces"] = [p for p in d["pieces"] if not p.get("build")][:known] + [p for p in d["pieces"] if p.get("build")][:1]
        d["plans"] = {k: v for k, v in d["plans"].items() if any(p["plan"] == k for p in d["pieces"])}
        broken.extend(p["id"] for p in d["pieces"] if p.get("build"))

    broken: list[str] = []
    lab.edit(few)
    real = engine.search_piece_full
    monkeypatch.setattr(engine, "search_piece_full", lambda ctx, p, *a, **k: 1 / 0 if p.id in broken else real(ctx, p, *a, **k))
    lab.set_config(exam={"min_cell": known + 1})
    lab.seal()
    out = lab.run("few", "--search-only")
    assert lab.outcomes("few")[broken[0]] == "error" and len(lab.outcomes("few")) == known + 1, "enough, if the broken one counted"
    assert "Not published" in out and "broke" not in out and not list(lab.published.glob("*few*"))
    lab.set_config(exam={"min_cell": known})
    assert "Not published" not in lab.run("few", "--search-only", "--resume")


def test_only_graded_pieces_count_when_a_run_is_too_few_to_publish(lab):
    lab.llm.broken["decide-zq-ruler"] = lambda: (_ for _ in ()).throw(LLMUnavailable("no"))
    lab.set_config(exam={"min_cell": 11})
    lab.seal()
    assert "Not published" in lab.run("ten") and lab.outcomes("ten")["zq-ruler"] == "unanswered"
    lab.set_config(exam={"min_cell": 10})
    lab.run("ten", "--resume")
    assert lab.public("ten")["summary"]["correct"]["n"] == 10


@pytest.mark.parametrize("answer", [[], "ok", {}, {"ok": "yes"}])
def test_a_model_that_answers_but_not_json_starts_no_run(lab, answer):
    lab.seal()
    lab.llm.broken["exam-ping"] = answer
    out = flat(lab.run("odd", code=1))
    assert "not started" in out and "not the JSON" in out and not list(lab.published.glob("*odd*"))


def test_a_changed_data_file_is_a_different_setup(tmp_path, monkeypatch):
    """The license templates and the language list decide as much as the code does."""
    import shutil

    from puzzle import exam

    copy = tmp_path / "puzzle"
    shutil.copytree(exam.SRC, copy)
    monkeypatch.setattr(exam, "SRC", copy)

    def fingerprint():
        return exam.setup_facts(load_config(None), "0" * 64, search_only=False, no_llm=True, backend="x")["code_sha256"]

    seen = [fingerprint()]
    for f in ("license_texts/MIT.txt", "languages.txt", "exam.py"):
        (copy / f).write_text((copy / f).read_text() + "\n")
        seen.append(fingerprint())
    (copy / "license_texts" / "New-1.0.txt").write_text("x")
    seen.append(fingerprint())
    assert len(set(seen)) == 5
    (copy / "__pycache__").mkdir(exist_ok=True)
    (copy / "__pycache__" / "exam.cpython-312.pyc").write_bytes(b"\xff\x00")
    (copy / ".DS_Store").write_bytes(b"\xff\x00")
    assert fingerprint() == seen[-1], "what Python and Finder leave behind is no change"


def test_a_label_that_names_a_piece_is_refused_before_the_run(lab):
    lab.seal()
    r = lab.dir / "runs"
    assert not lab.leaks("") and "label is published" in _run_label(lab, "fix-zq-chart")
    assert not list(r.glob("*zq-chart*"))


def _run_label(lab, label):
    from puzzle.exam import run_exam
    from puzzle.exam_guard import ExamError

    with pytest.raises(ExamError) as e:
        run_exam(load_config(lab.config), lab.exam, label, transport="recorded")
    return str(e.value)


def test_a_summary_with_words_from_the_exam_is_not_published(lab, monkeypatch):
    from puzzle import exam

    real = exam.summarize
    monkeypatch.setattr(exam, "summarize", lambda *a: {**real(*a), "note": "Compute MOON phases for any calendar date"})
    lab.seal()
    assert "not published" in flat(lab.run("base", code=1))
    assert [f.name for f in lab.published.iterdir()] == ["SEAL.json"]


@pytest.mark.parametrize("status, dirty", [("", False), (" M src/puzzle/score.py", True)])
def test_uncommitted_changes_are_published_and_stick(lab, monkeypatch, status, dirty):
    seen = {"rev-parse": "c" * 40, "status": status}
    monkeypatch.setattr("puzzle.exam._git", lambda *a: seen[a[0]])
    lab.seal()
    lab.llm.quota = 14
    lab.run("cut", code=75)
    lab.llm.quota, seen["status"] = None, ""  # cleaned up before the second half
    lab.run("cut", "--resume")
    assert lab.public("cut")["dirty"] is dirty
    assert ("with uncommitted changes" in next(lab.published.glob("*-cut.md")).read_text()) is dirty


# ---------------------------------------------------------------------------
# Broken in the same way, again and again
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("flags", [("--search-only",), ()], ids=["search-only", "full"])
def test_a_few_crashes_with_one_cause_are_no_score(lab, monkeypatch, flags):
    from puzzle.search import engine

    real = engine.search_piece_full

    def locked(ctx, piece, *a, **k):
        raise sqlite3.OperationalError("database is locked")

    lab.seal()
    with monkeypatch.context() as m:
        m.setattr(engine, "search_piece_full", locked)
        out = flat(lab.run("cut", *flags, code=75))
    assert "Puzzle broke on 3 pieces in the same way (OperationalError in the search stage)" in out
    assert not list(lab.published.glob("*-cut.*"))
    assert engine.search_piece_full is real
    lab.run("cut", *flags, "--resume")
    lab.run("whole", *flags)
    assert lab.outcomes("cut") == lab.outcomes("whole") and lab.public("cut")["summary"]["errors"] == 0


def test_crashes_with_different_causes_still_count(lab, monkeypatch):
    """Three pieces, three bugs: that is Puzzle, and it is graded."""
    from puzzle.search import engine

    real = engine.search_piece_full
    bugs = {"zq-chart": ValueError, "zq-dye": KeyError, "zq-moon": IndexError}

    def search(ctx, piece, *a, **k):
        if piece.id in bugs:
            raise bugs[piece.id](piece.id)
        return real(ctx, piece, *a, **k)

    monkeypatch.setattr(engine, "search_piece_full", search)
    lab.seal()
    lab.run("base")
    assert lab.outcomes("base") == {**EXPECTED, **dict.fromkeys(bugs, "error")}
    lab.set_config(exam={"stop_after_crashes": 1})
    lab.run("strict", code=75)


def test_queries_that_break_are_done_again_after_a_stop(lab):
    """The plan went on without these pieces. A resumed run must start it over, not just the last stage, and not
    from the plan's first search, which another piece's escalation had put aside: these pieces are not in it."""
    lab.world["queries"]["zq-chart"] = {"short": "tapestry", "long": "tapestry", "topics": [],
                                        "alternates": ["needle", "stitches", "yarn grid", "knitting charts"]}
    lab.llm.broken |= {f"blind-{p}": lambda: {"short": "x", "long": "x", "alternates": [5], "topics": [], "language_strict": False}
                       for p in ("zq-dye", "zq-winder", "zq-moon")}
    lab.seal()
    lab.cli("--no-cache", "exam", "run", "--exam", lab.exam, "--label", "cut", code=75)
    assert list(lab.dir.glob("runs/*-cut/zplan-loom/search.first.json"))
    lab.llm.broken.clear()
    lab.cli("--no-cache", "exam", "run", "--exam", lab.exam, "--label", "cut", "--resume")
    assert lab.outcomes("cut") == EXPECTED


@pytest.mark.parametrize("table", ["repos", "http_cache", "facts"])
def test_a_store_that_is_locked_or_full_is_not_a_search_that_found_nothing(lab, table):
    """The search strategies catch the error, find nothing and go on. SQLite itself refuses the writes here."""
    lab.seal()
    lab.run("whole", "--no-llm")
    store = sqlite3.connect(lab.dir / "store" / "puzzle.sqlite")
    for t in (table, "api_calls"):
        store.execute(f"CREATE TRIGGER full_{t} BEFORE INSERT ON {t} BEGIN SELECT RAISE(FAIL, 'database or disk is full'); END")
    store.execute("DELETE FROM http_cache")
    store.execute("DELETE FROM facts")
    store.commit()
    out = flat(lab.run("cut", "--no-llm", code=75))
    assert "the evidence store does not work: database or disk is full" in out
    assert not list(lab.published.glob("*-cut.*"))
    for t in (table, "api_calls"):
        store.execute(f"DROP TRIGGER full_{t}")
    store.commit()
    lab.run("cut", "--no-llm", "--resume")
    assert lab.outcomes("cut") == lab.outcomes("whole") and lab.public("cut")["summary"]["store_errors"] > 0


@pytest.mark.parametrize("pid, outcome", [("zq-winder", "outranked"), ("zq-ruler", "reference-only")])
def test_a_repo_to_avoid_may_be_read_but_not_used(lab, pid, outcome):
    """As a reference it is no trap; as anything else it is."""
    bad = "spindleton/bobbinparse" if pid == "zq-winder" else "oakgauge/rulerette"
    lab.edit(lambda d: next(p for p in d["pieces"] if p["id"] == pid).update(avoid=[bad]))
    lab.seal()
    for mode, want in (("reference", outcome), ("depend", "trap")):
        lab.llm.broken[f"decide-{pid}"] = {"mode": mode, "pick": bad, "runner_up": None, "reason": "x", "risks": [], "confidence": 0.5}
        lab.cli("--no-cache", "exam", "run", "--exam", lab.exam, "--label", mode)
        row = next(r for r in lab.private(mode)["rows"] if r["piece"] == pid)
        assert (row["mode"], row["outcome"]) == (mode, want), row


def test_a_changed_exam_cannot_continue_an_old_run(lab):
    lab.seal()
    lab.llm.quota = 14
    lab.run("cut", code=75)
    lab.llm.quota = None
    lab.exam.write_text(lab.exam.read_text() + "\n# touched\n")
    assert "differs from the sealed exam" in flat(lab.run("cut", "--resume", code=1))
    (lab.published / "SEAL.json").unlink()
    assert "already sealed" in flat(lab.seal(code=1)), "the copy beside the exam still knows"
    (lab.dir / "SEAL.json").unlink()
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


def test_a_finished_run_is_republished_where_its_report_is_missing(lab):
    """Run in one worktree, resumed in another: the private side is shared, the published files aren't."""
    lab.seal()
    lab.run("base")
    before = {f: f.read_text() for f in lab.published.glob("*-base.*")}
    for f in before:
        f.unlink()
    lab.run("base", "--resume")
    assert len(before) == 2 and {f: f.read_text() for f in lab.published.glob("*-base.*")} == before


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
    assert len(second) == 2 and "still going" in second[1]
    assert lab.outcomes("base") == EXPECTED and len(list(lab.published.glob("*-base.md"))) == 1


# ---------------------------------------------------------------------------
# compare
# ---------------------------------------------------------------------------


def _rows(path, label, outcomes):
    f = _result(path, label, [o == "pick" for o in outcomes])
    data = json.loads(f.read_text())
    for r, o in zip(data["rows"], outcomes, strict=True):
        r["outcome"] = o
    f.write_text(json.dumps(data))


def test_unanswered_pieces_do_not_make_a_run_better(lab):
    """GitHub never answered A about 8 pieces. Where both have an answer they agree on every piece."""
    d = lab.dir / "results"
    _rows(d, "a", ["unanswered"] * 8 + ["pick"] * 30 + ["outranked"] * 22)
    _rows(d, "b", ["pick"] * 38 + ["outranked"] * 22)
    for args in (("a", "b"), ("b", "a")):
        out = flat(lab.cli("exam", "compare", *args))
        assert "a: left out: 8 pieces nobody answered about" in out and "won 0, lost 0, unchanged 52" in out
        assert "no verdict" in out and not re.search("better|worse|noise|p =", out)


def test_crashes_count_in_compare_as_they_do_in_the_score(lab):
    """B wins 6 and breaks on 3 that A got right. Leaving those out would call it better, p = 0.03."""
    d = lab.dir / "results"
    _rows(d, "a", ["outranked"] * 6 + ["pick"] * 23)
    _rows(d, "b", ["pick"] * 6 + ["error"] * 3 + ["pick"] * 20)
    out = flat(lab.cli("exam", "compare", "a", "b"))
    assert "won 6, lost 3, unchanged 20" in out and "b: Puzzle broke on 3 pieces" in out and "p = 0.5078: noise" in out


def test_a_few_unanswered_or_missing_pieces_are_left_out_of_the_verdict(lab):
    d = lab.dir / "results"
    _rows(d, "a", ["unanswered", "unanswered"] + ["outranked"] * 6 + ["pick"] * 20)
    _rows(d, "b", ["pick"] * 27)
    out = flat(lab.cli("exam", "compare", "a", "b"))
    assert "won 6, lost 0, unchanged 19" in out and "p = 0.0312: better" in out
    assert "a: left out: 2 pieces nobody" in out and "b: left out: 1 pieces that are not in this result at all" in out
    lab.set_config(exam={"max_ungraded": 2})
    assert "no verdict: more than 2 pieces" in flat(lab.cli("exam", "compare", "a", "b"))


def test_a_build_piece_is_no_part_of_a_search_only_comparison(lab, monkeypatch):
    """Not graded in one run, broken in the other: neither missing nor lost."""
    from puzzle.search import engine

    lab.seal()
    lab.run("base", "--search-only")
    real = engine.search_piece_full
    monkeypatch.setattr(engine, "search_piece_full",
                        lambda ctx, p, *a, **k: 1 / 0 if p.id == "zq-odd" else real(ctx, p, *a, **k))
    lab.run("odd", "--search-only")
    out = flat(lab.cli("exam", "compare", "base", "odd"))
    assert "won 0, lost 0, unchanged 6" in out and "missing" not in out and "not in this result" not in out


def test_compare_takes_the_latest_run_of_a_label(lab):
    d = lab.dir / "results"
    _rows(d, "a", ["outranked"] * 9)
    _rows(d, "b", ["outranked"] * 9)
    (d / "20270101-000000-b.json").rename(d / "20260101-000000-b.json")
    _rows(d, "b", ["pick"] * 9)
    assert "won 9" in lab.cli("exam", "compare", "a", "b")


# ---------------------------------------------------------------------------
# Which models answered
# ---------------------------------------------------------------------------


def test_the_exact_models_are_in_both_results_for_each_kind_of_call(lab):
    lab.seal()
    lab.run("base")
    models = lab.private("base")["models"]
    assert models == lab.public("base")["models"] and set(models) == {"queries", "ratings", "decisions"}
    fast = load_config(lab.config).get_path("score.llm_fit_model") or load_config(lab.config).get_path("llm.fast_model")
    assert set(models["queries"]) == set(models["decisions"]) == {"claude-sonnet-1-0"}
    assert set(models["ratings"]) == {lab.llm.versions[fast]} and models["queries"]["claude-sonnet-1-0"] == 11
    md = next(lab.published.glob("*-base.md")).read_text()
    assert "queries claude-sonnet-1-0" in md
    lab.run("rules", "--no-llm")
    assert lab.public("rules")["models"] == {}


def test_a_new_model_behind_the_same_name_means_no_verdict(lab):
    lab.seal()
    lab.run("base")
    lab.run("cached")
    assert lab.private("cached")["models"] == lab.private("base")["models"], "a cached answer keeps its model's name"
    assert "unchanged 11 sign test" in flat(lab.cli("exam", "compare", "base", "cached"))
    lab.llm.versions["sonnet"] = "claude-sonnet-2-0"
    lab.cli("--no-cache", "exam", "run", "--exam", lab.exam, "--label", "later")
    out = flat(lab.cli("exam", "compare", "base", "later"))
    assert "not the same model: queries: claude-sonnet-1-0 in base, claude-sonnet-2-0 in later" in out
    assert "no verdict: the models differ" in out and not re.search("better|worse|noise|p =", out)


@pytest.mark.parametrize("a, b, verdict", [
    ({"queries": {"m-1": 3}}, {"queries": {"m-1": 9}}, "better"),
    ({"queries": {"m-1": 3}}, {"queries": {"m-1": 2, "m-2": 1}}, "no verdict"),
    ({"queries": {"unknown": 3}}, {"queries": {"unknown": 3}}, "no verdict"),
    ({"queries": {"m-1": 3}}, {"queries": {"m-1": 3}, "ratings": {"m-1": 1}}, "no verdict"),
    ({}, {}, "no verdict"), (None, None, "no verdict"), (None, "rules", "better")])
def test_models_that_differ_or_are_not_known_give_no_verdict(a, b, verdict):
    from puzzle.exam_report import compare_results

    def result(label, models, outcome):
        return {"label": label, "exam_sha256": "s", "mode": "full", "llm": None if models == "rules" else {"model": "m"},
                "models": models, "rows": [{"piece": str(i), "outcome": outcome, "correct": outcome == "pick"} for i in range(9)]}

    r = compare_results(result("a", a, "outranked"), result("b", b, "pick"))
    assert r["verdict"] == verdict and (r["p"] is None) == (verdict == "no verdict") and r["won"] == 9


def test_claudes_reply_names_the_model(tmp_path, monkeypatch):
    """The shape of a real reply of Dec 2026, cut to what is read."""
    from puzzle.db import Database
    from puzzle.llm import CachedLLM, ClaudeCLI

    reply = {"is_error": False, "structured_output": {"ok": True}, "usage": {"input_tokens": 2},
             "modelUsage": {"claude-haiku-5-5": {"inputTokens": 2, "canonicalModel": "claude-haiku-5-5"}}}
    monkeypatch.setattr("puzzle.llm.subprocess.run",
                        lambda *a, **k: subprocess.CompletedProcess(a, 0, stdout=json.dumps(reply), stderr=""))
    db = Database(tmp_path / "x.sqlite")
    for _ in range(2):  # asked, then from the cache of a new process
        llm = CachedLLM(ClaudeCLI(), db)
        assert llm.complete_json("q", {}) == {"ok": True} and llm.latest.models == ("claude-haiku-5-5",)
    assert llm.stats.cached_calls == 1
    del reply["modelUsage"]
    assert llm.complete_json("another", {}) == {"ok": True} and llm.latest.models == ()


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


def test_published_numbers_add_up_with_errors(lab, monkeypatch):
    """What Puzzle broke on stays in every denominator, in every table; what nobody answered is in none."""
    from puzzle.search import engine

    real = engine.search_piece_full
    monkeypatch.setattr(engine, "search_piece_full",
                        lambda ctx, piece, *a, **k: 1 / 0 if piece.id == "zq-chart" else real(ctx, piece, *a, **k))
    lab.llm.broken["decide-zq-ruler"] = lambda: (_ for _ in ()).throw(LLMUnavailable("no"))
    lab.seal()
    lab.run("bad")
    s, rows = lab.public("bad")["summary"], lab.private("bad")["rows"]
    assert (s["errors"], s["unanswered"]) == (1, 1) and lab.outcomes("bad")["zq-chart"] == "error"
    assert s["correct"]["n"] == 10 and s["correct"]["k"] == sum(bool(r["correct"]) for r in rows)
    for table in ("by_kind", "by_size", "by_label"):
        assert not s[table] or sum(r["n"] for r in s[table].values()) == 10
        assert not s[table] or sum(r["k"] for r in s[table].values()) == s["correct"]["k"]
    md = next(lab.published.glob("*-bad.md")).read_text()
    assert "Puzzle broke on 1 of 11 pieces" in md and "1 of 11 pieces are not graded" in md


def test_the_exam_fixture_is_the_made_up_one(lab):
    assert "MADE-UP" in lab.exam.read_text() and yaml.safe_load(lab.exam.read_text())["version"] == 1
