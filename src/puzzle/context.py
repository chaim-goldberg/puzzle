"""One object that carries config + data layer + network + LLM to every stage.

Stages take a Context and plain models, and return plain models. Tests build a
Context with an in-memory/temp DB, the recorded transport and the fixture LLM.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from .config import PROJECT_ROOT, Config, load_config
from .db import Database
from .github import GitHub
from .llm import LLM, CachedLLM, make_llm
from .net import Fetcher, RateLimiter, make_transport


@dataclass
class Context:
    cfg: Config
    db: Database
    fetcher: Fetcher
    gh: GitHub
    llm: LLM
    root: Path = field(default=PROJECT_ROOT)

    def close(self) -> None:
        self.db.close()


def make_context(cfg: Config | None = None, *, transport: str | None = None,
                 llm_backend: str | None = None, db_path: str | Path | None = None,
                 fixture_dir: str | Path | None = None, use_cache: bool = True,
                 rate_limit: bool = True, tag: str | None = None,
                 limiter_dir: str | Path | None = None) -> Context:
    """`limiter_dir`: where the rate-limit files live, when that isn't beside the store. A run with
    its own store must still share the one request budget GitHub gives this login."""
    cfg = cfg or load_config()
    db = Database(db_path or cfg.path("db"))
    gcfg = cfg["github"]
    tname = transport or gcfg.get("transport", "http")
    t = make_transport(tname, fixture_dir)
    limiter = None
    if rate_limit and tname not in ("recorded",):
        limiter = RateLimiter(Path(limiter_dir or Path(db.path).parent), gcfg.get("rate_limits", {}))
    fetcher = Fetcher(db, t, limiter, ttl_hours=gcfg.get("cache_ttl_hours"),
                      retries=gcfg.get("retries", 4), backoff=gcfg.get("backoff_seconds", 5),
                      use_cache=use_cache, tag=tag)
    gh = GitHub(fetcher, db, per_page=gcfg.get("per_page", 10))
    llm = make_llm(cfg, llm_backend)
    if use_cache and llm.name == "claude-cli" and cfg.get("llm", {}).get("cache", True):
        llm = CachedLLM(llm, db, float(cfg["llm"].get("cache_hours", 720)), cfg["llm"].get("model"))
    return Context(cfg=cfg, db=db, fetcher=fetcher, gh=gh, llm=llm)
