"""Offline end-to-end: pieces YAML -> search -> score -> read -> decide -> report.

Runs on recorded GitHub/deps.dev/OSV responses (tests/fixtures/http). To re-record after
changing what the pipeline fetches: PUZZLE_RECORD=1 uv run pytest tests/test_pipeline.py
(replays existing fixtures, fetches and saves only what's missing).
"""

import json
import os
from pathlib import Path

from puzzle.config import load_config
from puzzle.context import make_context
from puzzle.pipeline import run_all
from puzzle.runstore import RunStore

FIX = Path(__file__).parent / "fixtures"


def test_pipeline_end_to_end_offline(tmp_path):
    cfg = load_config(overrides={
        "paths": {"runs": str(tmp_path / "runs"), "sandbox": str(tmp_path / "sandbox")},
        "read": {"deep_top_n": 0},          # no git clone in tests
        "score": {"llm_fit": False},
        "decide": {"llm": False},
    })
    transport = "record" if os.environ.get("PUZZLE_RECORD") == "1" else "recorded"
    ctx = make_context(cfg, transport=transport, llm_backend="none", db_path=tmp_path / "t.sqlite",
                       fixture_dir=FIX / "http", rate_limit=transport == "record")
    pieces = FIX / "pipeline" / "pieces.yaml"
    store = RunStore.create(tmp_path / "runs", "smoke", pieces)
    try:
        run_all(ctx, store, pieces_path=pieces, use_llm=False, log=lambda *_: None)
    finally:
        ctx.close()

    for name in ("pieces.json", "search.json", "scores.json", "reads.json", "decisions.json",
                 "puzzle-ledger.json", "REPORT.md", "ASSEMBLY.md", "THIRD_PARTY_NOTICES.md", "board.html"):
        assert (store.dir / name).exists(), name
    decisions = {d["piece_id"]: d for d in json.loads((store.dir / "decisions.json").read_text())["decisions"]}
    assert decisions["2e"]["pick"] == "rapidfuzz/RapidFuzz"
    assert decisions["2e"]["mode"] == "depend" and decisions["2e"]["install_hint"] == "uv add RapidFuzz"
    assert decisions["2e"]["install_note"] is None  # PyPI links back to the repo: confirmed
    assert decisions["3d"]["pick"] == "sindresorhus/KeyboardShortcuts"
    assert all(d["decided_by"] == "rules" for d in decisions.values())
    ledger = json.loads((store.dir / "puzzle-ledger.json").read_text())
    rf = next(e for e in ledger["entries"] if e["piece_id"] == "2e")
    assert rf["spdx_root"] == "MIT" and rf["commit_sha"]
    assert "rapidfuzz/RapidFuzz" in (store.dir / "REPORT.md").read_text()
