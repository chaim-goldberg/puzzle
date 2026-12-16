"""Stage 6: decide per piece. (stub: implemented by the decompose/decide agent)"""
from __future__ import annotations

from .context import Context
from .models import DecisionResult, PieceSet, ReadResult, ScoreResult


def decide(ctx: Context, pieces: PieceSet, scores: ScoreResult, reads: ReadResult,
           use_llm: bool | None = None) -> DecisionResult:
    raise NotImplementedError
