"""Stage 1: plan -> pieces. (stub: implemented by the decompose/decide agent)"""
from __future__ import annotations

from pathlib import Path

from .context import Context
from .models import PieceSet


def decompose(ctx: Context, plan_text: str, plan_title: str | None = None,
              plan_path: str | None = None) -> PieceSet:
    raise NotImplementedError


def load_pieces(path: str | Path) -> PieceSet:
    """Read hand-written pieces from YAML (or a saved pieces.json)."""
    raise NotImplementedError
