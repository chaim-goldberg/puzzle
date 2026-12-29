"""A run that asked for the LLM and didn't get it must say so (issue #12)."""

import json
import subprocess
from pathlib import Path

import pytest
from typer.testing import CliRunner

from puzzle import cli
from puzzle import skills as sk
from puzzle.config import load_config
from puzzle.context import make_context
from puzzle.llm import ClaudeCLI, FixtureLLM, LLMUnavailable, NoLLM, clean_error, probe
from puzzle.models import CallStats
from puzzle.pipeline import llm_warnings, run_all, stage_decide, stage_report, stage_score
from puzzle.runstore import RunStore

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
            keys = [ln[2:].split(":")[0].split(" ")[0] for ln in prompt.splitlines() if ln.startswith("- ")]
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
    notes = json.loads((store.dir / "run.json").read_text())["notes"]
    assert any("score" in n and AUTH_ERROR in n for n in notes) and any("decide" in n for n in notes)
    head = (store.dir / "REPORT.md").read_text()[:900]
    assert "rules only" in head.lower() and AUTH_ERROR in head
    board = (store.dir / "board.html").read_text()
    assert AUTH_ERROR in board and 'id="notice"' in board


def test_the_warning_counts_calls_and_names_the_pieces(tmp_path):
    ids = [p.id for p in _run(tmp_path, dead())[1].load("pieces").pieces]
    first = next(iter(ids))
    _, store, _ = _run(tmp_path, StubLLM(lambda tag: tag == f"fit-{first}"))
    (note,) = llm_warnings(store)
    assert "1 of " in note and first in note and not any(i in note for i in ids if i != first)


def test_a_lost_extra_pass_is_not_called_rules_only(tmp_path):
    """Score asks three times; a failed later pass keeps the ratings already given."""
    _, store, said = _run(tmp_path, StubLLM(lambda tag: tag.startswith("fit-") and tag.endswith("-s3")))
    (note,) = llm_warnings(store)
    assert "every piece still got an LLM answer" in note and "rules decided" not in note
    assert "WARNING" in said and "rules only" not in (store.dir / "REPORT.md").read_text()[:900].lower()


def test_a_piece_that_works_on_a_second_try_is_not_listed(tmp_path):
    ctx = _ctx(tmp_path, StubLLM())
    ctx.llm_log.fall_back("a", "down")
    ctx.llm_log.fall_back("b", "down")
    ctx.llm_log.recovered("a")
    ctx.close()
    assert "for 1 piece(s): b." in ctx.llm_log.summary()


def test_any_error_counts_not_only_llm_unavailable(tmp_path):
    _, store, _ = _run(tmp_path, dead(TimeoutError("took too long")))
    assert len(llm_warnings(store)) == 2 and all("took too long" in w for w in llm_warnings(store))


def test_missing_fixtures_are_reported_too(tmp_path):
    _, store, _ = _run(tmp_path, FixtureLLM(tmp_path / "none"))
    assert llm_warnings(store) and "no LLM fixture" in llm_warnings(store)[0]


def test_an_answer_that_cannot_be_used_counts_as_a_failure(tmp_path):
    llm = StubLLM()
    llm.complete_json = lambda *a, **k: ["not", "an", "object"]
    _, store, _ = _run(tmp_path, llm)
    assert any("score" in w and "rules decided" in w and " 0 of" not in w for w in llm_warnings(store))


def test_choosing_no_llm_stays_quiet(tmp_path):
    _, store, said = _run(tmp_path, NoLLM(), use_llm=False)
    assert "LLM" not in said and not store.meta().notes
    assert "rules only" not in (store.dir / "REPORT.md").read_text()[:900].lower()
    assert AUTH_ERROR not in (store.dir / "board.html").read_text()


# --- rerunning ---------------------------------------------------------------


def test_a_working_rerun_clears_the_warning(tmp_path):
    _, store, _ = _run(tmp_path, dead())
    _stages(tmp_path, store, StubLLM(), stage_score, stage_decide, stage_report)
    assert not llm_warnings(store)
    assert AUTH_ERROR not in (store.dir / "REPORT.md").read_text() + (store.dir / "board.html").read_text()


def test_fixing_score_alone_keeps_a_warning_about_the_decisions(tmp_path):
    _, store, _ = _run(tmp_path, StubLLM(lambda tag: tag.startswith("fit-")))
    _stages(tmp_path, store, StubLLM(), stage_score, stage_report)
    (note,) = llm_warnings(store)
    assert f"--resume {store.dir.name} --start-at score" in note
    assert "rules only" in (store.dir / "REPORT.md").read_text()[:900].lower()
    _stages(tmp_path, store, StubLLM(), stage_decide)
    assert not llm_warnings(store)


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
    assert any(AUTH_ERROR in n for n in store.meta().notes)


def test_skills_stays_quiet_when_it_works_or_was_not_asked(tmp_path, monkeypatch):
    for llm, kw in ((StubLLM(), {}), (NoLLM(), {"use_llm": False})):
        store, said, report = _skills(tmp_path, llm, monkeypatch, **kw)
        assert "WARNING" not in said and "rules only" not in report.lower() and not store.meta().notes


# --- what an error may say ---------------------------------------------------


def test_errors_are_cleaned_before_anything_is_saved(tmp_path):
    """runs/ is committed to a public repo, and a failing CLI can print paths, logins and tokens."""
    _, store, said = _run(tmp_path, dead(LLMUnavailable(LEAKY)))
    saved = said + "".join(p.read_text() for p in store.dir.rglob("*") if p.is_file())
    assert "spawn failed" in saved
    for secret in ("qzuser", "hunter2", "a.person@", "sk-ant", "abc123DEF456"):
        assert secret not in saved, secret


def test_clean_error():
    assert clean_error("  a\n\n b  ") == "a b"
    assert clean_error("open /Users/jo/x and /home/jo/y and C:\\Users\\jo\\z") == "open ~/x and ~/y and ~\\z"
    assert clean_error("key ghp_ABCdef0123456789ABCdef0123456789") == "key <hidden>"
    assert clean_error("no such model: claude-sonnet-5-6-20261101") == "no such model: claude-sonnet-5-6-20261101"
    assert len(clean_error("word " * 500)) <= 240
    assert clean_error("") == "no reason given" == clean_error(None)
    assert clean_error(clean_error(LEAKY)) == clean_error(LEAKY)


def test_claude_cli_raises_a_clean_reason(monkeypatch):
    monkeypatch.setattr(subprocess, "run", lambda *a, **k: subprocess.CompletedProcess(a, 1, "", LEAKY))
    with pytest.raises(LLMUnavailable) as e:
        ClaudeCLI().complete_json("x", {})
    assert "spawn failed" in str(e.value) and "qzuser" not in str(e.value) and "hunter2" not in str(e.value)


def test_probe_tells_working_from_broken(monkeypatch):
    assert probe(dead()) == AUTH_ERROR
    ok = json.dumps({"structured_output": {"ok": True}, "usage": {}})
    monkeypatch.setattr(subprocess, "run", lambda *a, **k: subprocess.CompletedProcess(a, 0, ok, ""))
    assert probe(ClaudeCLI()) is None
    monkeypatch.setattr(subprocess, "run", lambda *a, **k: (_ for _ in ()).throw(FileNotFoundError("claude")))
    assert "claude" in probe(ClaudeCLI()), "a missing binary is a failure with a reason, not a crash"
