"""Stage 4: filter + score. (stub: implemented by the score agent)"""
from __future__ import annotations

from .context import Context
from .models import PieceSet, ScoreResult, SearchResult


def score(ctx: Context, pieces: PieceSet, search: SearchResult) -> ScoreResult:
    raise NotImplementedError
