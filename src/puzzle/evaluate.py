"""Stage 8: eval harness. (stub: implemented by the search/eval agent)"""
from __future__ import annotations

from pathlib import Path

from .context import Context


def run_eval(ctx: Context, fixture: str | Path, strategy_sets: list[str], plans: list[str] | None = None,
             blind: bool = False, label: str | None = None) -> Path:
    """Run the test set for each strategy set; write evals/<timestamp>-<label>/; return that dir."""
    raise NotImplementedError


def compare_evals(a: str | Path, b: str | Path) -> str:
    """Markdown diff of two saved eval runs."""
    raise NotImplementedError
