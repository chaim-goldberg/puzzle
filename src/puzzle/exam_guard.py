"""What can stop an exam: a refusal, or a service that no longer answers.

Puzzle's stages carry on without an answer: a failed search is an empty search, a failed rating is a rule's.
That is right for a user's run and wrong for a measurement, so the guard sits under every outside call and
counts what never got an answer. When in doubt, there is no score.
"""

from __future__ import annotations

import json
import logging
import re
import sqlite3
import threading
from collections import Counter
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from typing import Any

from .context import Context
from .exam_quiet import STOPPING
from .llm import CachedLLM, LatestAnswer, LLMUnavailable, available, clean_error, not_ok
from .models import CallStats
from .net import Response, classify

LLM, GITHUB, STORE = "LLM", "GitHub", "the evidence store"
# classify() -> a name that is safe to print. Never the host itself: it can be a repo's own site
SERVICES = {"search": GITHUB, "code_search": GITHUB, "core": GITHUB, "raw": GITHUB, "npm": "npm", "pypi": "PyPI",
            "crates": "crates.io", "deps_dev": "deps.dev", "osv": "OSV"}


class ExamError(RuntimeError):
    """A refusal. Its message is printed, so it never names a piece, a repo or a plan."""


class ExamStopped(BaseException):
    """A service stopped answering. Not an Exception on purpose: the stages catch those and fall back.
    Its message is printed too."""

    def __init__(self, who: str, message: str):
        super().__init__(message)
        self.who = who


@dataclass(frozen=True)
class Failure:
    who: str  # LLM, STORE or a name from SERVICES
    what: str  # tag or URL: private
    limited: bool = False  # by a rate limit: about us, not about what was asked


# ---------------------------------------------------------------------------
# What counts as an answer
# ---------------------------------------------------------------------------


def _limited(resp: Response) -> bool:
    return resp.status == 429 or resp.status == 403 and any(x in resp.body.lower() for x in ("rate limit", "abuse"))


def no_answer(resp: Response) -> str:
    """Why this response says nothing about what was asked, or "". A 404 is an answer, and so are the other
    codes about one repo (409 empty, 410 switched off, 451 taken down) or a bad question (400, 422)."""
    if resp.status >= 500 or resp.status in (401, 407, 408) or _limited(resp):
        return f"HTTP {resp.status}"
    if resp.status == 403 and not ("api.github.com/repos/" in resp.url and
                                   any(x in resp.body.lower() for x in ("too large", "blocked"))):
        return "HTTP 403"
    return ""


def _unreadable(resp: Response, accept: str) -> str:
    """Why a 200 can't be used: a login page, half a body, or a search GitHub gave up on halfway."""
    if not resp.ok or not resp.body or accept and "json" not in accept:
        return ""
    try:
        data = json.loads(resp.body)
    except ValueError:
        return "not JSON"
    return "partial results" if isinstance(data, dict) and data.get("incomplete_results") else ""


# What `git clone` asks first. Clones don't go through the fetcher, so their failures come from the read report
CLONE = "https://github.com/octocat/Hello-World.git/info/refs?service=git-upload-pack"


# (a kind of question, the same question about something everybody knows), by URL. A new kind of call belongs here;
# until then its service is asked for something else, see _KNOWN
_NEUTRAL: list[tuple[str, str | Callable[[re.Match], str]]] = [
    (r"(?<=api.github.com/repos/)[^/?]+/[^/?]+", "octocat/Hello-World"),
    (r"(?<=api.github.com/repositories/)\d+", "1296269"),  # the same repo
    (r"(?<=api.github.com/search/)(\w+)\?.*", r"\1?q=octocat&per_page=1"),
    (r"(?<=api.github.com/users/)[^/?]+", "octocat"),
    (r"(?<=registry.npmjs.org/-/v1/search\?).*", "text=left-pad&size=1"),
    (r"(?<=registry.npmjs.org/)(?!-/).*", "left-pad/latest"),
    (r"(?<=pypi.org/pypi/)[^/]+", "pip"),
    (r"(?<=crates.io/api/v1/crates/)[^/?]+", "serde"),
    (r"(?<=api.deps.dev/v3/projects/)[^/:]+", "github.com%2Fstevemao%2Fleft-pad"),
    (r"(/systems/)\w+/packages/[^/:]+(/versions/[^/:]+)?",
     lambda m: f"{m[1]}npm/packages/left-pad{'/versions/1.3.0' if m[2] else ''}"),
]
_KNOWN = {GITHUB: "https://api.github.com/", "npm": "https://registry.npmjs.org/left-pad/latest",
          "PyPI": "https://pypi.org/pypi/pip/json", "crates.io": "https://crates.io/api/v1/crates/serde",
          "deps.dev": "https://api.deps.dev/v3/systems/npm/packages/left-pad",
          "OSV": "https://api.osv.dev/v1/vulns/GHSA-29mw-wpgm-hmr9"}  # its own calls are POSTs


def neutral_question(who: str, url: str) -> str:
    """The front page is no test: GitHub's can load while its search, or every readme, is down."""
    if url == CLONE:
        return CLONE
    if who != "OSV":
        for pattern, to in _NEUTRAL:
            neutral, n = re.subn(pattern, to, url, count=1)
            if n:
                return neutral
    return _KNOWN.get(who, _KNOWN[GITHUB])


def _says_nothing(answer: Any, schema: dict) -> bool:
    """Not an object, a required field missing or of another type, or nothing in any of them."""
    kinds = {"array": list, "object": dict, "string": str}
    need, props = schema.get("required", []), schema.get("properties", {})

    def fits(key: str) -> bool:
        kind = props.get(key, {}).get("type")
        return key in answer and isinstance(answer[key], kinds.get(kind, object) if isinstance(kind, str) else object)

    return not isinstance(answer, dict) or not all(map(fits, need)) or \
        bool(need) and all(answer[k] in ("", [], {}, None) for k in need)


# ---------------------------------------------------------------------------
# The guard
# ---------------------------------------------------------------------------

# the first part of a call's tag -> what the call is for, as published
KINDS = {"blind": "queries", "fit": "ratings", "decide": "decisions"}
PING_SCHEMA = {"type": "object", "properties": {"ok": {"type": "boolean"}}, "required": ["ok"]}


class Guard:
    """Watches a context's LLM and web calls, and its store: remembers what got no answer. After `limit` failures
    of one service in a row it checks whether the service still answers at all, and raises ExamStopped if not.

    The store counts as a service: when it is locked or the disk is full, a search finds nothing and says so.

    Cached answers don't count as signs of life: a resumed run mixes them with fresh calls.
    """

    def __init__(self, ctx: Context, limit: int, secrets: Iterable[str] = ()):
        """`secrets`: what no message may quote, not even an error text that comes from outside."""
        self.limit = max(1, limit)
        self.secrets = [s.lower() for s in secrets]
        self.failures: list[Failure] = []
        self.losing = False  # did a call fail since the runner last cleared this?
        self._streak: Counter[str] = Counter()
        self._lock = threading.Lock()
        self._log = logging.getLogger("puzzle.exam")
        self._db, self._conn = ctx.db, ctx.db.conn
        ctx.db.conn = _WatchedStore(ctx.db.conn, self)  # type: ignore[assignment]
        self.models: dict[str, Counter[str]] = {}  # kind of call -> exact model -> answers, cached ones too
        # None is the backend's own default: the main model, which writes the queries and the decisions
        fast, main = ctx.cfg.get_path("llm.fast_model"), ctx.cfg.get_path("llm.model")
        self._models = [None] if fast in (None, main) else [fast, None]
        self._request = ctx.fetcher.request
        ctx.fetcher.request = self.request  # type: ignore[method-assign]
        self._put_fact = ctx.db.put_fact
        ctx.db.put_fact = self.put_fact  # type: ignore[method-assign]
        self._llm: Any = None  # the backend itself, under any cache
        if available(ctx.llm):
            if isinstance(ctx.llm, CachedLLM):
                self._llm = ctx.llm.inner
                ctx.llm.inner = _WatchedLLM(self._llm, self)
            else:
                self._llm = ctx.llm
                ctx.llm = _WatchedLLM(self._llm, self)
            self._llm_ctx, self._ask = ctx.llm, ctx.llm.complete_json
            ctx.llm.complete_json = self.ask  # type: ignore[method-assign]

    def note(self, who: str, what: str, why: str = "", limited: bool = False) -> None:
        """`why` is empty for an answer."""
        self.halt()
        with self._lock:
            if not why:
                self._streak[who] = 0
                return
            self._log.warning("%s gave no answer: %s %s", who, what, why)
            failure = Failure(who, what, limited)
            self.failures.append(failure)
            self.losing = True
            self._streak[who] += 1
            if self._streak[who] < self.limit:
                return
            self._streak[who] = 0
        self.check([failure])  # still here? Then it is about what was asked, and the run sorts that out

    @staticmethod
    def halt() -> None:
        """After Ctrl-C: ask nothing more, and don't count what it cut off as failed."""
        if STOPPING.is_set():
            raise ExamStopped("you", "interrupted")

    def ask(self, prompt: str, schema: dict, *, tag: str | None = None, **kw: Any) -> dict:
        """Above the answer cache: an answer from last month may be another model's."""
        out = self._ask(prompt, schema, tag=tag, **kw)
        kind = (tag or "").split("-")[0]
        with self._lock:
            self.models.setdefault(KINDS.get(kind, kind), Counter()).update(self._llm_ctx.latest.models or ["unknown"])
        return out

    def put_fact(self, *a: Any) -> None:
        """Scoring stores what it derived, and reuses it for days. After a failed call that can be "no releases"
        when GitHub never said so, and the second try would find it and see nothing wrong."""
        if not self.losing:
            self._put_fact(*a)

    def request(self, url: str, **kw: Any) -> Response:
        self.halt()
        who = SERVICES.get(classify(url), "another site")
        try:
            resp = self._request(url, **kw)
        except sqlite3.Error:
            raise  # ours, and noted
        except Exception as e:  # a connection cut in the middle of a body
            self.note(who, url, f"{type(e).__name__}: {e}")
            raise
        if resp.cached:
            return resp
        why = no_answer(resp)
        if not why and (why := _unreadable(resp, (kw.get("headers") or {}).get("Accept", ""))):
            self._db.execute("DELETE FROM http_cache WHERE url=?", (url,))  # the fetcher keeps every 200
        self.note(who, url, why, _limited(resp))
        return resp

    def check(self, failures: list[Failure]) -> None:
        """Raise ExamStopped if a service that failed doesn't answer other questions of that kind either."""
        for f in {(f.who, f.limited, neutral_question(f.who, f.what)): f for f in failures}.values():
            if why := self._outage(f):
                raise ExamStopped(f.who, why)

    def _outage(self, failure: Failure) -> str | None:
        """Why the service is gone, or None. Safe to print: nothing about the exam was asked."""
        who = failure.who
        if failure.limited:
            return f"{who} rate limit reached"
        if who == LLM:
            return self.llm_outage()
        if who == STORE:
            return self._store_outage()
        url = neutral_question(who, failure.what)
        try:
            resp = self._request(url, use_cache=False)
        except Exception as e:  # noqa: BLE001
            return f"{who} does not answer: {type(e).__name__}"
        why = no_answer(resp) or _unreadable(resp, "*/*" if url == CLONE else "")
        return f"{who} does not answer: {why}" if why else None

    def _store_outage(self) -> str | None:
        try:
            with self._db._lock:
                self._conn.execute("INSERT INTO api_calls (resource) VALUES ('exam-check')")
                self._conn.commit()
        except sqlite3.Error as e:  # locked, disk full, damaged: SQLite's own words, nothing of ours
            return f"{STORE} does not work: {e}"
        return None

    def llm_outage(self) -> str | None:
        """Ask each model for something tiny: they have separate usage limits."""
        for model in self._models if self._llm is not None else []:
            try:
                out = self._llm.complete_json('Answer {"ok": true}.', PING_SCHEMA, model=model, tag="exam-ping")
            except Exception as e:  # noqa: BLE001 - an expired login, a usage limit, no `claude` binary
                self._log.warning("the LLM does not answer: %s: %s", type(e).__name__, e)
                why = clean_error(f"{type(e).__name__}: {e}")
                quotes = any(s in str(e).lower() for s in self.secrets)
                return f"the LLM does not answer: {type(e).__name__ if quotes else why}"
            if why := not_ok(out):
                return f"the LLM does not work: {why}"
        return None


class _WatchedStore:
    """The store's connection. Stages catch what a search or a check raises, this too."""

    def __init__(self, conn: sqlite3.Connection, guard: Guard):
        self._conn, self._guard = conn, guard

    def __getattr__(self, name: str) -> Any:
        return getattr(self._conn, name)

    def _watched(self, do: Callable, *a: Any) -> Any:
        try:
            return do(*a)
        except sqlite3.Error as e:
            self._guard.note(STORE, str(a[0])[:60] if a else "", f"{type(e).__name__}: {e}")
            raise

    def execute(self, *a: Any) -> sqlite3.Cursor:
        return self._watched(self._conn.execute, *a)

    def commit(self) -> None:
        self._watched(self._conn.commit)


class _WatchedLLM:
    """Sits under the answer cache, so an answer it refuses is not kept."""

    def __init__(self, inner: Any, guard: Guard):
        self.inner, self.guard, self.name = inner, guard, inner.name

    @property
    def stats(self) -> CallStats:
        return self.inner.stats

    @property
    def latest(self) -> LatestAnswer:
        return getattr(self.inner, "latest", None) or LatestAnswer()

    def complete_json(self, prompt: str, schema: dict, *, tag: str | None = None, **kw: Any) -> dict:
        self.guard.halt()
        try:
            out = self.inner.complete_json(prompt, schema, tag=tag, **kw)
            if _says_nothing(out, schema):
                raise LLMUnavailable("the answer can't be used")
        except Exception as e:
            self.guard.note(LLM, tag or "", f"{type(e).__name__}: {e}")
            raise
        self.guard.note(LLM, tag or "")
        return out
