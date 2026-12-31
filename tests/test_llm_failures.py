"""A run that asked for the LLM and didn't get it must say so (issue #12)."""

import hashlib
import json
import subprocess
from pathlib import Path

import pytest
from typer.testing import CliRunner

from puzzle import cli
from puzzle import skills as sk
from puzzle.config import load_config
from puzzle.context import make_context
from puzzle.db import Database
from puzzle.llm import CachedLLM, ClaudeCLI, FixtureLLM, LLMUnavailable, NoLLM, clean_error, llm_warnings, probe
from puzzle.models import CallStats
from puzzle.pipeline import run_all, stage_decide, stage_report, stage_score
from puzzle.runstore import RunStore, latest_run

FIX = Path(__file__).parent / "fixtures"
AUTH_ERROR = "Failed to authenticate: this login reached its time limit"
LEAKY = ("Error: spawn failed\n    at Object.<anonymous> (/Users/qzuser/.nvm/cli.js:3:1) https://bob:hunter2@proxy.corp:80 "
         "a.person@example.com Authorization: Bearer sk-ant-abc123DEF456ghi789JKL")


class StubLLM:
    """Rates everything 3 and lets the rules' answer stand; `fails(tag)` decides which calls raise."""

    name = "claude-cli"

    def __init__(self, fails=lambda tag: False, error=None):
        self.stats, self.fails, self.error = CallStats(), fails, error or LLMUnavailable(AUTH_ERROR)

    def complete_json(self, prompt, schema, *, tag=None, **kw):
        if self.fails(tag):
            raise self.error
        if "ratings" in schema.get("properties", {}):
            keys = [ln[2:].split(": ")[0].split(" ")[0] for ln in prompt.splitlines() if ln.startswith("- ")]
            return {"ratings": [{"repo": k, "skill": k, "score": 3, "why": "fits"} for k in keys]}
        return {"mode": "build", "pick": None, "reason": "stub", "confidence": 0.5}


def dead(error=None):
    """What an expired login looks like: every call raises."""
    return StubLLM(lambda tag: True, error)


def _ctx(tmp_path, llm):
    cfg = load_config(overrides={"paths": {"runs": str(tmp_path / "runs"), "sandbox": str(tmp_path / "sandbox")},
                                 "read": {"deep_top_n": 0}})
    ctx = make_context(cfg, transport="recorded", llm_backend="none", db_path=tmp_path / "t.sqlite",
                       fixture_dir=FIX / "http", rate_limit=False)
    ctx.llm = llm
    return ctx


def _run(tmp_path, llm, **kw):
    ctx = _ctx(tmp_path, llm)
    pieces = FIX / "pipeline" / "pieces.yaml"
    store, said = RunStore.create(tmp_path / "runs", "dead", pieces), []
    try:
        run_all(ctx, store, pieces_path=pieces, log=said.append, **kw)
        return ctx, store, "\n".join(said)
    finally:
        ctx.close()


def _stages(tmp_path, store, llm, *stages):
    ctx = _ctx(tmp_path, llm)
    for stage in stages:
        stage(ctx, store)
    ctx.close()


# --- a run -------------------------------------------------------------------


def test_a_dead_llm_is_reported_everywhere(tmp_path):
    _, store, said = _run(tmp_path, dead())
    assert "LLM" in said and AUTH_ERROR in said
    ids = sorted(p.id for p in store.load("pieces").pieces)
    use = json.loads((store.dir / "run.json").read_text())["llm"]
    for stage in ("score", "decide"):
        assert use[stage]["failed"] == use[stage]["asked"] > 0 and use[stage]["reason"] == AUTH_ERROR
        assert use[stage]["rules_only"] and set(use[stage]["rules_only"]) <= set(ids)
    head = (store.dir / "REPORT.md").read_text()[:900]
    assert "rules only" in head.lower() and AUTH_ERROR in head
    board = (store.dir / "board.html").read_text()
    assert AUTH_ERROR in board and 'id="notice"' in board


def test_the_warning_counts_calls_and_names_the_pieces(tmp_path):
    ids = [p.id for p in _run(tmp_path, dead())[1].load("pieces").pieces]
    first = next(iter(ids))
    _, store, _ = _run(tmp_path, StubLLM(lambda tag: tag == f"fit-{first}"))
    (note,) = llm_warnings(store.meta(), "RUN")
    assert "1 of " in note and first in note and not any(i in note for i in ids if i != first)


def test_a_lost_extra_pass_is_not_called_rules_only(tmp_path):
    """Score asks three times; a failed later pass keeps the ratings already given."""
    _, store, said = _run(tmp_path, StubLLM(lambda tag: tag.startswith("fit-") and tag.endswith("-s3")))
    (note,) = llm_warnings(store.meta(), "RUN")
    assert "nothing was left to the rules" in note and "decided instead" not in note
    assert "WARNING" in said and "rules only" not in (store.dir / "REPORT.md").read_text()[:900].lower()


def _escalation(monkeypatch, keep):
    """Escalation scores a piece twice and keeps either result."""
    from puzzle.score import score

    def fake(ctx, pieces, sr, first):
        second = score(ctx, pieces, sr)
        return sr, {"first": first, "second": second}[keep], {}
    monkeypatch.setattr("puzzle.escalate.escalate", fake)


class Nth(StubLLM):
    """Fails the given asks (1 = the first) of every fit prompt."""

    def __init__(self, *bad):
        seen = {}

        def fails(tag):
            seen[tag] = seen.get(tag, 0) + 1
            return tag.startswith("fit-") and seen[tag] in bad
        super().__init__(fails)


@pytest.mark.parametrize("bad,keep,rules_only", [
    (1, "first", True),    # the second try worked, but the scores kept are the rules-only ones
    (1, "second", False),
    (2, "first", False),   # the first try worked and was kept
    (2, "second", True),
])
def test_what_counts_is_the_scores_that_were_kept(tmp_path, monkeypatch, bad, keep, rules_only):
    _escalation(monkeypatch, keep)
    _, store, _ = _run(tmp_path, Nth(bad))
    (note,) = llm_warnings(store.meta(), "RUN")
    assert ("rules decided instead" in note) == rules_only
    assert ("rules only" in (store.dir / "REPORT.md").read_text()[:900].lower()) == rules_only


def test_an_answer_without_ratings_is_not_a_success(tmp_path):
    llm = StubLLM()
    ask = llm.complete_json
    llm.complete_json = lambda prompt, schema, **k: (
        {"ratings": []} if "ratings" in schema.get("properties", {}) else ask(prompt, schema, **k))
    _, store, _ = _run(tmp_path, llm)
    (note,) = llm_warnings(store.meta(), "RUN")
    assert "score" in note and "rules decided instead" in note and "no usable" in note


def test_any_error_counts_not_only_llm_unavailable(tmp_path):
    _, store, _ = _run(tmp_path, dead(TimeoutError("took too long")))
    assert len(llm_warnings(store.meta(), "RUN")) == 2 and all("took too long" in w for w in llm_warnings(store.meta(), "RUN"))


def test_missing_fixtures_are_reported_too(tmp_path):
    _, store, _ = _run(tmp_path, FixtureLLM(tmp_path / "none"))
    assert llm_warnings(store.meta(), "RUN") and "no LLM fixture" in llm_warnings(store.meta(), "RUN")[0]


@pytest.mark.parametrize("answer", [["not", "an", "object"], None, "text"])
def test_an_answer_that_is_not_an_object_is_a_failure(tmp_path, answer):
    llm = StubLLM()
    llm.complete_json = lambda *a, **k: answer
    _, store, _ = _run(tmp_path, llm)
    use = store.meta().llm
    assert all(use[s].failed == use[s].asked > 0 and use[s].rules_only for s in ("score", "decide"))


def test_choosing_no_llm_stays_quiet(tmp_path):
    _, store, said = _run(tmp_path, NoLLM(), use_llm=False)
    assert "LLM" not in said and not store.meta().notes and not llm_warnings(store.meta(), "RUN")
    assert "rules only" not in (store.dir / "REPORT.md").read_text()[:900].lower()
    assert AUTH_ERROR not in (store.dir / "board.html").read_text()


# --- rerunning ---------------------------------------------------------------


def test_a_working_rerun_clears_the_warning(tmp_path):
    _, store, _ = _run(tmp_path, dead())
    _stages(tmp_path, store, StubLLM(), stage_score, stage_decide, stage_report)
    assert not llm_warnings(store.meta(), "RUN")
    assert AUTH_ERROR not in (store.dir / "REPORT.md").read_text() + (store.dir / "board.html").read_text()


def test_fixing_score_alone_keeps_a_warning_about_the_decisions(tmp_path):
    _, store, _ = _run(tmp_path, StubLLM(lambda tag: tag.startswith("fit-")))
    _stages(tmp_path, store, StubLLM(), stage_score, stage_report)
    (note,) = llm_warnings(store.meta(), str(store.dir))
    assert f"--resume {store.dir} --start-at score" in note and "redone since" in note
    assert "rules only" in (store.dir / "REPORT.md").read_text()[:900].lower()
    _stages(tmp_path, store, StubLLM(), stage_decide)
    assert not llm_warnings(store.meta(), "RUN")


def test_a_rerun_that_loses_one_extra_pass_still_keeps_that_warning(tmp_path):
    _, store, _ = _run(tmp_path, StubLLM(lambda tag: tag.startswith("fit-")))
    _stages(tmp_path, store, StubLLM(lambda tag: tag.endswith("-s3")), stage_score, stage_report)
    assert any("--start-at score" in w for w in llm_warnings(store.meta(), "RUN"))
    assert "rules only" in (store.dir / "REPORT.md").read_text()[:900].lower()


def test_no_claim_about_decisions_that_never_rested_on_rules_only_scores(tmp_path):
    _, store, _ = _run(tmp_path, StubLLM(lambda tag: tag.endswith("-s3")))
    _stages(tmp_path, store, StubLLM(), stage_score)
    assert not llm_warnings(store.meta(), "RUN")


def test_the_rerun_command_finds_the_run_wherever_it_is(tmp_path, monkeypatch):
    _, store, _ = _run(tmp_path, dead())
    monkeypatch.chdir(tmp_path)  # `puzzle run --runs-dir runs` in some other project
    assert store.shown_path() == f"runs/{store.dir.name}"
    assert cli.resolve_run(Path(store.shown_path())).dir.samefile(store.dir)
    _stages(tmp_path, store, dead(), stage_report)
    assert f"--resume runs/{store.dir.name} --start-at score" in (store.dir / "REPORT.md").read_text()


def test_the_rerun_command_never_shows_the_username(tmp_path, monkeypatch):
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    assert RunStore(tmp_path / "x" / "run 1").shown_path() == "~/'x/run 1'"
    assert RunStore(load_config().path("runs") / "abc").shown_path() == "abc", "found by name in Puzzle's own runs"


def _as_an_old_run(store):
    """Runs saved before Puzzle recorded LLM use only have the failure text."""
    meta = json.loads((store.dir / "run.json").read_text())
    del meta["llm"]
    (store.dir / "run.json").write_text(json.dumps(meta))


def test_an_old_run_gets_its_warnings_back(tmp_path):
    _, store, _ = _run(tmp_path, dead())
    want = {k: v.rules_only for k, v in store.meta().llm.items()}
    _as_an_old_run(store)
    _stages(tmp_path, store, StubLLM(), stage_report)
    assert {k: v.rules_only for k, v in store.meta().llm.items()} == want
    assert AUTH_ERROR in (store.dir / "REPORT.md").read_text()[:900]
    _as_an_old_run(store)
    _stages(tmp_path, store, StubLLM(), stage_score)
    assert any("--start-at score" in w for w in llm_warnings(store.meta(), "RUN")), "the decisions are still the old ones"
    _as_an_old_run(store)
    _stages(tmp_path, store, StubLLM(), stage_score, stage_decide, stage_report)
    assert not llm_warnings(store.meta(), "RUN")


def test_an_old_healthy_run_stays_quiet(tmp_path):
    _, store, _ = _run(tmp_path, StubLLM())
    _as_an_old_run(store)
    _stages(tmp_path, store, StubLLM(), stage_report)
    assert not store.meta().llm and "rules only" not in (store.dir / "REPORT.md").read_text()[:900].lower()


def test_the_latest_run_is_never_the_committed_sample(tmp_path):
    for name in ("20260101-000000-a", "20260102-000000-b", "_sample"):
        RunStore(tmp_path / name).save_meta(RunStore(tmp_path / name).meta())
    assert latest_run(tmp_path).dir.name == "20260102-000000-b"


# --- the commands ------------------------------------------------------------


@pytest.fixture
def cli_run(tmp_path, monkeypatch):
    """`puzzle ...` against a saved run whose LLM is whatever the test sets."""
    _, store, _ = _run(tmp_path, StubLLM())
    llm = {"it": dead()}
    monkeypatch.setattr(cli, "ctx_from_state", lambda tag=None, llm_=None, **kw: _ctx(
        tmp_path, NoLLM() if kw.get("llm") == "none" else llm["it"]))

    def go(*args):
        r = CliRunner().invoke(cli.app, [str(a) for a in args], env={"COLUMNS": "400"})
        assert r.exit_code == 0, r.output
        return r.output
    return go, store, llm


def test_single_stage_commands_warn(cli_run):
    go, store, _ = cli_run
    for stage in ("score", "decide", "report", "verify"):
        out = go(stage, "--run", store.dir)
        assert "WARNING" in out and AUTH_ERROR in out, stage


def test_run_warns_and_error_text_is_not_markup(cli_run):
    go, store, llm = cli_run
    llm["it"] = dead(LLMUnavailable("bad [/path] and [word]"))
    out = go("run", "--resume", store.dir, "--start-at", "score")
    assert "WARNING" in out and "bad [/path] and [word]" in out


def test_stages_with_no_llm_do_not_warn(cli_run):
    go, store, _ = cli_run
    assert "WARNING" not in go("score", "--run", store.dir, "--no-llm") + go("decide", "--run", store.dir, "--no-llm")


def test_error_text_from_role_and_plan_commands_is_not_markup(cli_run, tmp_path):
    _, _, llm = cli_run
    llm["it"] = dead(LLMUnavailable("bad [/path]"))
    (tmp_path / "plan.md").write_text("# Plan\n\n- one thing\n")
    for args in (["skills", "a marketer"], ["decompose", str(tmp_path / "plan.md"), "--run", str(tmp_path / "new")]):
        r = CliRunner().invoke(cli.app, args, env={"COLUMNS": "400"})
        assert r.exit_code == 1 and "bad [/path]" in r.output, (args, r.output, r.exception)


def test_check_asks_every_model_a_run_uses(monkeypatch):
    asked = []

    def fake(cmd, **kw):
        if cmd[0] != "claude":
            return subprocess.CompletedProcess(cmd, 0, "{}", "")
        asked.append(cmd[cmd.index("--model") + 1])
        out = {"structured_output": {"ok": True}} if len(asked) == 1 else {"is_error": True, "result": "no such model"}
        return subprocess.CompletedProcess(cmd, 0, json.dumps(out), "")

    monkeypatch.setattr(subprocess, "run", fake)
    monkeypatch.setattr("shutil.which", lambda name: name)
    out = CliRunner().invoke(cli.app, ["check"], env={"COLUMNS": "400"}).output
    cfg = load_config()
    assert list(dict.fromkeys(asked)) == [cfg.get_path("llm.fast_model"), cfg.get_path("llm.model")]
    assert "no such model" in out and "fails" in out


# --- puzzle skills -----------------------------------------------------------


def _skills(tmp_path, llm, monkeypatch, **kw):
    caps = tmp_path / "caps.yaml"
    caps.write_text("role: product marketer\ncapabilities:\n  - id: launch-notes\n    title: Write launch notes\n"
                    "  - id: zebra-taming\n    title: Tame zebras\n")
    index = sk.SkillIndex(entries=[sk.SkillEntry(key="o/r:launch", name="launch notes", repo="o/r", path="launch",
                                                 description="Write launch notes for a product", sources=["list"])],
                          counts={"list": 1})
    monkeypatch.setattr(sk, "build_index", lambda ctx, caps: index)
    monkeypatch.setattr(sk, "inspect", lambda ctx, matches, index: [])
    said = []
    store = sk.run_skills(_ctx(tmp_path, llm), "", caps, log=said.append, **kw)
    return store, "\n".join(said), (store.dir / "SKILLS_REPORT.md").read_text()


def test_skills_reports_a_dead_llm(tmp_path, monkeypatch):
    store, said, report = _skills(tmp_path, dead(), monkeypatch)
    assert "WARNING" in said and AUTH_ERROR in said
    assert AUTH_ERROR in report[:900] and "rules only" in report[:900].lower()
    assert store.meta().llm["skills"].rules_only == ["draft of launch-notes", "draft of zebra-taming", "launch-notes"]


def test_skills_stays_quiet_when_it_works_or_was_not_asked(tmp_path, monkeypatch):
    for llm, kw in ((StubLLM(), {}), (NoLLM(), {"use_llm": False})):
        store, said, report = _skills(tmp_path, llm, monkeypatch, **kw)
        assert "WARNING" not in said and "rules only" not in report.lower() and not llm_warnings(store.meta(), "RUN")


# --- what an error may say ---------------------------------------------------


def test_errors_are_cleaned_before_anything_is_saved(tmp_path):
    """runs/ is committed to a public repo, and a failing CLI can print paths, logins and tokens."""
    _, store, said = _run(tmp_path, dead(LLMUnavailable(LEAKY)))
    saved = said + "".join(p.read_text() for p in store.dir.rglob("*") if p.is_file())
    assert "spawn failed" in saved
    for secret in ("qzuser", "hunter2", "a.person@", "sk-ant", "abc123DEF456"):
        assert secret not in saved, secret


SECRET = "abc123DEF456ghi"


@pytest.mark.parametrize("text", [
    f"ANTHROPIC_AUTH_TOKEN={SECRET}", f'{{"api_key": "{SECRET}", "x": 1}}', f"token: Bearer {SECRET}",
    f"Authorization: Bearer {SECRET}", f"authorization: Basic {SECRET}", f"bearer {SECRET}", f"password = '{SECRET}'",
    f"https://x.y/z?access_token={SECRET}&b=1", f"https://bob:{SECRET}@proxy:80/x", f"key ghp_{SECRET}", f"sk-ant-{SECRET}",
    f"client-secret: {SECRET}", f"x-api-key: {SECRET}",
])
def test_clean_error_hides_secrets(text):
    assert SECRET not in clean_error(text), clean_error(text)
    assert clean_error(clean_error(text)) == clean_error(text)


@pytest.mark.parametrize("text", [
    "OAuth token has expired", "no such model: claude-sonnet-5-6-20261101", "Invalid API key · Please run /login",
    "Failed to authenticate: this login reached its time limit", "Credit balance is too low", "timeout",
])
def test_clean_error_keeps_ordinary_messages(text):
    assert clean_error(text) == text


def test_clean_error_hides_who_ran_it(monkeypatch):
    monkeypatch.setattr(Path, "home", lambda: Path("/Users/qzuser"))
    text = clean_error("at /Users/qzuser/.nvm/x and /home/other/y and ~/.claude/projects/-Users-qzuser-puzzle/1 by qzuser "
                       "C:\\Users\\qzuser\\z a.person@example.com")
    assert not any(s in text for s in ("qzuser", "other", "a.person"))
    monkeypatch.setattr(Path, "home", lambda: Path("/root"))
    assert clean_error("the root cause") == "the root cause"


def test_clean_error_is_one_short_line():
    assert clean_error("  a\n\n b  ") == "a b"
    assert len(clean_error("word " * 500)) <= 240
    assert clean_error("") == "no reason given" == clean_error(None)


def test_output_that_is_json_but_not_an_answer(monkeypatch):
    for out in ("[]", '"hi"', "3", "null"):
        monkeypatch.setattr(subprocess, "run", lambda *a, _o=out, **k: subprocess.CompletedProcess(a, 0, _o, ""))
        assert probe(ClaudeCLI())


def test_claude_cli_raises_a_clean_reason(monkeypatch):
    monkeypatch.setattr(subprocess, "run", lambda *a, **k: subprocess.CompletedProcess(a, 1, "", LEAKY))
    with pytest.raises(LLMUnavailable) as e:
        ClaudeCLI().complete_json("x", {})
    assert "spawn failed" in str(e.value) and "qzuser" not in str(e.value) and "hunter2" not in str(e.value)


def test_claude_cli_leaves_personal_notes_at_home(tmp_path):
    """Without this, `claude -p` puts the user's CLAUDE.md and memory into every prompt, and answers end up in public files."""
    fake = tmp_path / "claude"
    fake.write_text("#!/bin/sh\nprintf '{\"structured_output\": {\"safe\": \"%s\", \"home\": \"%s\"}}' \"$CLAUDE_CODE_SAFE_MODE\" \"${HOME:+kept}\"\n")
    fake.chmod(0o755)
    assert ClaudeCLI(binary=str(fake)).complete_json("x", {}) == {"safe": "1", "home": "kept"}  # it still has to find its login


def test_an_answer_given_with_personal_notes_is_not_reused(tmp_path):
    """The key of an answer cached before `claude -p` ran without them: model, system, schema, prompt."""
    db = Database(tmp_path / "s.sqlite")
    inner, answers = StubLLM(), iter([{"a": "new"}, {"a": "newer"}])
    inner.complete_json = lambda *a, **kw: next(answers)
    llm = CachedLLM(inner, db, model="sonnet")
    old = hashlib.sha256(json.dumps(["sonnet", None, {}, "x"], sort_keys=True).encode()).hexdigest()
    db.cache_put(f"llm:{old}", "llm://claude-cli/", 200, {}, json.dumps({"a": "old"}), 720)
    assert llm.complete_json("x", {}) == {"a": "new"} == llm.complete_json("x", {}), "asked once, then cached"
    llm.forget("x", {})
    assert llm.complete_json("x", {}) == {"a": "newer"}, "and forget() finds the same key"


def test_probe_tells_working_from_broken(monkeypatch):
    assert probe(dead()) == AUTH_ERROR
    ok = json.dumps({"structured_output": {"ok": True}, "usage": {}})
    monkeypatch.setattr(subprocess, "run", lambda *a, **k: subprocess.CompletedProcess(a, 0, ok, ""))
    assert probe(ClaudeCLI()) is None
    for wrong in ([], [True], "ok", 1, True, {}, {"ok": "yes"}, {"answer": True}):  # the stages would turn these down too
        out = json.dumps({"structured_output": wrong, "usage": {}})
        monkeypatch.setattr(subprocess, "run", lambda *a, _out=out, **k: subprocess.CompletedProcess(a, 0, _out, ""))
        assert "not the JSON" in (probe(ClaudeCLI()) or "it says the LLM works"), wrong
    monkeypatch.setattr(subprocess, "run", lambda *a, **k: (_ for _ in ()).throw(FileNotFoundError("claude")))
    assert "claude" in probe(ClaudeCLI()), "a missing binary is a failure with a reason, not a crash"
