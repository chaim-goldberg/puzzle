"""Stage 7a: provenance ledger + notices. (stub: implemented by the report agent)"""
from __future__ import annotations

from .context import Context
from .models import DecisionResult, Ledger, PieceSet, ReadResult


def build_ledger(ctx: Context, pieces: PieceSet, decisions: DecisionResult, reads: ReadResult,
                 project: str) -> Ledger:
    raise NotImplementedError


def notices_markdown(ctx: Context, ledger: Ledger, reads: ReadResult) -> str:
    raise NotImplementedError
