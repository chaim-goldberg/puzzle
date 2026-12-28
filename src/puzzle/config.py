"""Config loading: config/puzzle.yaml deep-merged with an optional override file."""

from __future__ import annotations

import copy
import os
from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CONFIG = PROJECT_ROOT / "config" / "puzzle.yaml"


def deep_merge(base: dict, override: dict) -> dict:
    out = copy.deepcopy(base)
    for k, v in (override or {}).items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = deep_merge(out[k], v)
        else:
            out[k] = copy.deepcopy(v)
    return out


class Config(dict):
    """A dict with dotted lookup: cfg.get_path("search.star_floor.commodity")."""

    def get_path(self, dotted: str, default: Any = None) -> Any:
        cur: Any = self
        for part in dotted.split("."):
            if not isinstance(cur, dict) or part not in cur:
                return default
            cur = cur[part]
        return cur

    def path(self, key: str) -> Path:
        """Resolve a paths.* entry relative to the project root.

        PUZZLE_DATA_DIR moves the evidence store (and the rate-limit files beside it), so
        several git worktrees share one cache and one request budget.
        """
        p = Path(self["paths"][key])
        if p.is_absolute():
            return p
        shared = os.environ.get("PUZZLE_DATA_DIR")
        if key == "db" and shared:
            return Path(shared).expanduser() / p.name
        return PROJECT_ROOT / p


def rel_path(p: str | Path) -> str:
    """A path for output files: relative to the project root when inside it,
    so run and eval files never record the machine's home directory."""
    p = Path(p)
    try:
        return str(p.resolve().relative_to(PROJECT_ROOT.resolve()))
    except ValueError:
        return str(p)


def load_config(override_path: str | Path | None = None, overrides: dict | None = None) -> Config:
    with open(DEFAULT_CONFIG) as f:
        data = yaml.safe_load(f) or {}
    override_path = override_path or os.environ.get("PUZZLE_CONFIG")
    if override_path:
        with open(override_path) as f:
            data = deep_merge(data, yaml.safe_load(f) or {})
    if overrides:
        data = deep_merge(data, overrides)
    return Config(data)


@lru_cache(maxsize=1)
def default_config() -> Config:
    return load_config()
