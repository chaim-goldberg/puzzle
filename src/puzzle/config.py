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


def main_checkout(root: Path) -> Path:
    """The main checkout behind a linked git worktree, or `root` itself.

    In a worktree `.git` is a file: `gitdir: <main>/.git/worktrees/<name>`.
    """
    try:
        gitdir = (root / (root / ".git").read_text().removeprefix("gitdir:").strip()).resolve()
    except OSError:  # a directory (main checkout) or missing (not a checkout)
        return root
    if gitdir.parent.name == "worktrees" and gitdir.parents[1].name == ".git" and gitdir.parents[1].is_dir():
        return gitdir.parents[2]
    return root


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

        The evidence store (and the rate-limit files beside it) is shared: a linked git
        worktree uses the main checkout's, so parallel work has one cache and one request
        budget. PUZZLE_DATA_DIR points it somewhere else.
        """
        p = Path(self["paths"][key])
        if p.is_absolute():
            return p
        if key == "db":
            override = os.environ.get("PUZZLE_DATA_DIR")
            return Path(override).expanduser() / p.name if override else main_checkout(PROJECT_ROOT) / p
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
