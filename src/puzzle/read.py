"""Stage 5: read candidates cheapest-first. (stub: implemented by the read agent)"""
from __future__ import annotations

from .context import Context
from .models import PieceSet, ReadResult, ScoreResult


def read(ctx: Context, pieces: PieceSet, scores: ScoreResult, top_n: int | None = None,
         deep_top_n: int | None = None) -> ReadResult:
    raise NotImplementedError
