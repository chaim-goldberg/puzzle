"""A run that asked for the LLM and didn't get it must say so (issue #12)."""

import json
import subprocess
from pathlib import Path

import pytest

from puzzle.config import load_config
from puzzle.context import make_context
from puzzle.llm import CachedLLM, ClaudeCLI, LLMUnavailable, NoLLM, probe
from puzzle.models import CallStats
from puzzle.pipeline import run_all
from puzzle.runstore import RunStore

FIX = Path(__file__).parent / "fixtures"
AUTH_ERROR = "Failed to authenticate: this login reached its time limit"


class DeadLLM:
    """What an expired login looks like: every call raises."""

    name = "claude-cli"

    def __init__(self):
        self.stats, self.failures = CallStats(), []

    def complete_json(self, prompt, schema, **kw):
        self.failures.append(AUTH_ERROR)
        raise LLMUnavailable(AUTH_ERROR)


def _run(tmp_path, llm, **kw):
    cfg = load_config(overrides={"paths": {"runs": str(tmp_path / "runs"), "sandbox": str(tmp_path / "sandbox")},
                                 "read": {"deep_top_n": 0}})
    ctx = make_context(cfg, transport="recorded", llm_backend="none", db_path=tmp_path / "t.sqlite",
                       fixture_dir=FIX / "http", rate_limit=False)
    ctx.llm = llm
    pieces = FIX / "pipeline" / "pieces.yaml"
    store, said = RunStore.create(tmp_path / "runs", "dead", pieces), []
    try:
        run_all(ctx, store, pieces_path=pieces, log=said.append, **kw)
        return ctx, store, "\n".join(said)
    finally:
        ctx.close()


def test_a_dead_llm_is_reported_everywhere(tmp_path):
    _, store, said = _run(tmp_path, DeadLLM())
    assert "LLM" in said and AUTH_ERROR in said
    notes = json.loads((store.dir / "run.json").read_text())["notes"]
    assert any("score" in n and AUTH_ERROR in n for n in notes) and any("decide" in n for n in notes)
    head = (store.dir / "REPORT.md").read_text()[:900]
    assert "rules only" in head.lower() and AUTH_ERROR in head


def test_a_working_rerun_clears_the_warning(tmp_path):
    from puzzle.pipeline import stage_decide, stage_report, stage_score

    ctx, store, _ = _run(tmp_path, DeadLLM())
    ctx = make_context(ctx.cfg, transport="recorded", llm_backend="none", db_path=tmp_path / "t.sqlite",
                       fixture_dir=FIX / "http", rate_limit=False)
    for stage in (stage_score, stage_decide, stage_report):
        stage(ctx, store)
    ctx.close()
    assert not [n for n in store.meta().notes if "LLM" in n]
    assert AUTH_ERROR not in (store.dir / "REPORT.md").read_text()


def test_choosing_no_llm_stays_quiet(tmp_path):
    _, store, said = _run(tmp_path, NoLLM(), use_llm=False)
    assert "LLM" not in said and not store.meta().notes
    assert "rules only" not in (store.dir / "REPORT.md").read_text()[:900].lower()


def test_claude_cli_records_failures_and_the_cache_wrapper_shows_them(monkeypatch, tmp_path):
    out = json.dumps({"is_error": True, "result": AUTH_ERROR})
    monkeypatch.setattr(subprocess, "run", lambda *a, **k: subprocess.CompletedProcess(a, 0, out, ""))
    llm = ClaudeCLI()
    with pytest.raises(LLMUnavailable):
        llm.complete_json("x", {})
    assert len(llm.failures) == 1 and AUTH_ERROR in llm.failures[0], "one failure per call, not per retry"
    assert CachedLLM(llm, db=None).failures is llm.failures


def test_probe_tells_working_from_broken(monkeypatch):
    assert probe(DeadLLM()) == AUTH_ERROR
    ok = json.dumps({"structured_output": {"ok": True}, "usage": {}})
    monkeypatch.setattr(subprocess, "run", lambda *a, **k: subprocess.CompletedProcess(a, 0, ok, ""))
    assert probe(ClaudeCLI()) is None
    monkeypatch.setattr(subprocess, "run", lambda *a, **k: (_ for _ in ()).throw(FileNotFoundError("claude")))
    assert "claude" in probe(ClaudeCLI()), "a missing binary is a failure with a reason, not a crash"
