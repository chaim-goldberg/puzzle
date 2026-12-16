"""Stage 2: search. (stub: implemented by the search/eval agent)"""
from __future__ import annotations

from ..context import Context
from ..models import Piece, PieceSearch, PieceSet, SearchResult

STRATEGY_SETS: dict[str, list[str]] = {}


def search(ctx: Context, pieces: PieceSet, strategy_set: str | None = None,
           only: list[str] | None = None) -> SearchResult:
    raise NotImplementedError


def search_piece(ctx: Context, piece: Piece, strategy_set: str) -> PieceSearch:
    raise NotImplementedError
