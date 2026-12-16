"""Stage 7b: REPORT.md and ASSEMBLY.md. (stub: implemented by the report agent)"""
from __future__ import annotations

from .models import DecisionResult, Ledger, PieceSet, ReadResult, RunMeta, ScoreResult, SearchResult


def report_markdown(pieces: PieceSet, search: SearchResult, scores: ScoreResult, reads: ReadResult,
                    decisions: DecisionResult, ledger: Ledger, meta: RunMeta) -> str:
    raise NotImplementedError


def assembly_markdown(pieces: PieceSet, decisions: DecisionResult, reads: ReadResult,
                      ledger: Ledger) -> str:
    raise NotImplementedError
