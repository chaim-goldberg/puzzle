"""What can stop an exam: a refusal, or a service that no longer answers."""

from __future__ import annotations

import logging
import threading
from collections import Counter
from typing import Any

from .context import Context
from .llm import CachedLLM, available
from .models import CallStats
from .net import Response, classify

LLM, GITHUB = "LLM", "GitHub"


class ExamError(RuntimeError):
    """A refusal. Its message is printed, so it never names a piece, a repo or a plan."""


class ExamStopped(BaseException):
    """The LLM or GitHub stopped answering. Not an Exception on purpose: the stages catch those and
    fall back, which is right for a user's run and wrong for a measurement."""

    def __init__(self, who: str, message: str):
        super().__init__(message)
        self.who = who


PING_SCHEMA = {"type": "object", "properties": {"ok": {"type": "boolean"}}, "required": ["ok"]}


class Guard:
    """Watches a context's LLM and GitHub calls: remembers what failed for good, and raises ExamStopped
    after `limit` failures in a row.

    Cached answers don't count as signs of life: a resumed run mixes them with fresh calls.
    """

    def __init__(self, ctx: Context, limit: int):
        self.limit = max(1, limit)
        self.failures: list[tuple[str, str]] = []  # (LLM | GITHUB, tag or URL)
        self._streak: Counter[str] = Counter()
        self._lock = threading.Lock()
        self._log = logging.getLogger("puzzle.exam")
        self._fast_model = ctx.cfg.get_path("llm.fast_model")
        self._request = ctx.fetcher.request
        ctx.fetcher.request = self.request  # type: ignore[method-assign]
        self._llm: Any = None  # the backend itself, under any cache
        if available(ctx.llm):
            if isinstance(ctx.llm, CachedLLM):
                self._llm = ctx.llm.inner
                ctx.llm.inner = _WatchedLLM(self._llm, self)
            else:
                self._llm = ctx.llm
                ctx.llm = _WatchedLLM(self._llm, self)

    def note(self, who: str, what: str, ok: bool, why: str = "") -> None:
        with self._lock:
            if ok:
                self._streak[who] = 0
                return
            self._log.warning("%s call failed: %s %s", who, what, why)
            self.failures.append((who, what))
            self._streak[who] += 1
            if self._streak[who] >= self.limit:
                raise ExamStopped(who, f"{self._streak[who]} {who} calls failed in a row")

    def request(self, url: str, **kw: Any) -> Response:
        resp = self._request(url, **kw)
        if not resp.cached and classify(url) in ("search", "code_search", "core"):
            self.note(GITHUB, url, not _is_down(resp), f"HTTP {resp.status}")
        return resp

    def outage(self, who: str) -> str | None:
        """Ask for something tiny. None: it answers. Else why not; safe to print, no exam text was sent."""
        if who == LLM and self._llm is not None:
            try:
                self._llm.complete_json('Answer {"ok": true}.', PING_SCHEMA, model=self._fast_model, tag="exam-ping")
            except Exception as e:  # noqa: BLE001 - an expired login, a usage limit, no `claude` binary
                return f"the LLM does not answer: {type(e).__name__}: {e}"[:400]
        if who == GITHUB:
            resp = self._request("https://api.github.com/rate_limit", use_cache=False)
            if _is_down(resp):
                return f"GitHub does not answer: HTTP {resp.status}"
        return None


def _is_down(resp: Response) -> bool:
    return resp.status >= 500 or resp.status == 429 or (
        resp.status == 403 and any(x in resp.body.lower() for x in ("rate limit", "abuse")))


class _WatchedLLM:
    def __init__(self, inner: Any, guard: Guard):
        self.inner, self.guard, self.name = inner, guard, inner.name

    @property
    def stats(self) -> CallStats:
        return self.inner.stats

    def complete_json(self, *a: Any, tag: str | None = None, **kw: Any) -> dict:
        try:
            out = self.inner.complete_json(*a, tag=tag, **kw)
        except Exception as e:
            self.guard.note(LLM, tag or "", False, f"{type(e).__name__}: {e}")
            raise
        self.guard.note(LLM, tag or "", True)
        return out
