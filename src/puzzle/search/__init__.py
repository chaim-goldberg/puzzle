"""Stage 2: search.

Per piece, run a named set of strategies (strategies.py), each returning ranked
repos per query, then fuse them by reciprocal rank (fusion.py) with forks
replaced by their parents. Named sets let the eval compare strategies side by
side; `search.default_strategy_set` in config picks the pipeline default.
"""
from __future__ import annotations

from .engine import resolve_set, search, search_piece, search_piece_full
from .fusion import fuse
from .strategies import STRATEGIES, STRATEGY_SETS, QueryRun

__all__ = ["STRATEGY_SETS", "STRATEGIES", "QueryRun", "search", "search_piece", "search_piece_full",
           "fuse", "resolve_set"]
