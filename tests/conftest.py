"""Shared test fixtures. Tests never touch the network: GitHub responses are
recorded JSON files under tests/fixtures/http (see net.RecordedTransport) and
LLM answers are JSON files under tests/fixtures/llm (see llm.FixtureLLM).

To record new HTTP fixtures, build a context with transport="record"; it
replays existing files and saves any live response it had to fetch.
Live tests are opt-in: `PUZZLE_LIVE=1 uv run pytest -m live`.
"""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from puzzle.config import load_config
from puzzle.context import make_context

FIXTURES = Path(__file__).parent / "fixtures"


def pytest_configure(config):
    config.addinivalue_line("markers", "live: hits the real GitHub API (opt-in with PUZZLE_LIVE=1)")


def pytest_collection_modifyitems(config, items):
    if os.environ.get("PUZZLE_LIVE") == "1":
        return
    skip = pytest.mark.skip(reason="live test; set PUZZLE_LIVE=1")
    for item in items:
        if "live" in item.keywords:
            item.add_marker(skip)


@pytest.fixture
def ctx(tmp_path):
    """Offline context: temp DB, recorded HTTP fixtures, fixture LLM, no rate limiting."""
    cfg = load_config(overrides={"llm": {"backend": "fixture", "fixture_dir": str(FIXTURES / "llm")},
                                 "paths": {"sandbox": str(tmp_path / "sandbox"),
                                           "runs": str(tmp_path / "runs"),
                                           "evals": str(tmp_path / "evals")}})
    c = make_context(cfg, transport="recorded", llm_backend="fixture", db_path=tmp_path / "t.sqlite",
                     fixture_dir=FIXTURES / "http", rate_limit=False)
    yield c
    c.close()


@pytest.fixture
def live_ctx(tmp_path):
    cfg = load_config()
    c = make_context(cfg, transport="http", llm_backend="none", db_path=tmp_path / "live.sqlite")
    yield c
    c.close()
