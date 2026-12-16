"""Stage 7c: self-contained HTML board. (stub: implemented by the report agent)"""
from __future__ import annotations

from .models import DecisionResult, PieceSet, ReadResult, RunMeta, ScoreResult, SearchResult


def board_html(pieces: PieceSet, search: SearchResult, scores: ScoreResult, reads: ReadResult,
               decisions: DecisionResult, meta: RunMeta) -> str:
    raise NotImplementedError
