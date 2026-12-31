"""Network layer: transports, cache, cross-process rate limiting, retries, call accounting.

Every outside request (GitHub, deps.dev, OSV, npm) goes through `Fetcher.request`,
which:
  1. checks the SQLite HTTP cache (reruns cost nothing),
  2. waits on a per-resource rate limiter shared across processes (file lock),
  3. retries on secondary rate limits and 5xx with backoff,
  4. logs the call and adds it to every active CallStats tracker.

Transports are swappable: `http` (urllib + token from `gh auth token`),
`gh` (shells out to `gh api`), and `recorded` (JSON fixtures, for tests; can
also record live responses).
"""

from __future__ import annotations

import contextlib
import fcntl
import hashlib
import json
import os
import re
import subprocess
import threading
import time
import urllib.error
import urllib.request
from collections.abc import Iterator
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Protocol

from .db import Database
from .models import CallStats

USER_AGENT = "puzzle-prototype/0.1 (+local research tool)"


@dataclass
class Response:
    status: int
    headers: dict[str, str]
    body: str
    url: str
    cached: bool = False
    raw_bytes: int = 0
    fetched_at: float = field(default_factory=time.time)  # when the service said it, also for a cached reply

    def json(self) -> Any:
        return json.loads(self.body) if self.body else None

    @property
    def ok(self) -> bool:
        return 200 <= self.status < 300


class NetError(RuntimeError):
    pass


class OfflineMiss(NetError):
    """Raised by the recorded transport when a request has no fixture."""


# ---------------------------------------------------------------------------
# Transports
# ---------------------------------------------------------------------------


class Transport(Protocol):
    def request(self, method: str, url: str, headers: dict[str, str],
                body: bytes | None) -> Response: ...


_TOKEN_LOCK = threading.Lock()
_TOKEN: str | None = None


def gh_token() -> str | None:
    """Token from the user's existing `gh` login. Never printed or logged."""
    global _TOKEN
    with _TOKEN_LOCK:
        if _TOKEN is None:
            env = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
            if env:
                _TOKEN = env
            else:
                try:
                    _TOKEN = subprocess.run(
                        ["gh", "auth", "token"], capture_output=True, text=True, timeout=20, check=True
                    ).stdout.strip()
                except Exception:
                    _TOKEN = ""
        return _TOKEN or None


class HttpTransport:
    def request(self, method: str, url: str, headers: dict[str, str],
                body: bytes | None) -> Response:
        h = {"User-Agent": USER_AGENT, **headers}
        if "api.github.com" in url:
            tok = gh_token()
            if tok:
                h["Authorization"] = f"Bearer {tok}"
            h.setdefault("X-GitHub-Api-Version", "2022-11-28")
        req = urllib.request.Request(url, data=body, method=method, headers=h)
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                raw = r.read()
                return Response(r.status, {k.lower(): v for k, v in r.headers.items()},
                                raw.decode("utf-8", "replace"), r.geturl(), raw_bytes=len(raw))
        except urllib.error.HTTPError as e:
            raw = e.read() if hasattr(e, "read") else b""
            return Response(e.code, {k.lower(): v for k, v in (e.headers or {}).items()},
                            raw.decode("utf-8", "replace"), url, raw_bytes=len(raw))
        except (urllib.error.URLError, TimeoutError, ConnectionError, OSError) as e:
            # network-level failure: report as 599 so Fetcher retries it like a 5xx
            return Response(599, {}, f"network error: {type(e).__name__}: {e}"[:300], url)


class GhCliTransport:
    """Shells out to `gh api -i`. Slower; useful if direct HTTP is blocked."""

    def request(self, method: str, url: str, headers: dict[str, str],
                body: bytes | None) -> Response:
        if "api.github.com" not in url:
            return HttpTransport().request(method, url, headers, body)
        path = url.split("api.github.com", 1)[1]
        cmd = ["gh", "api", "-i", "-X", method, path]
        for k, v in headers.items():
            cmd += ["-H", f"{k}: {v}"]
        if body:
            cmd += ["--input", "-"]
        p = subprocess.run(cmd, input=body, capture_output=True, timeout=90)
        out = p.stdout.decode("utf-8", "replace")
        head, _, payload = out.replace("\r\n", "\n").partition("\n\n")
        lines = head.split("\n")
        status = int(lines[0].split()[1]) if lines and lines[0].startswith("HTTP") else (200 if p.returncode == 0 else 500)
        hdrs = {}
        for line in lines[1:]:
            if ":" in line:
                k, v = line.split(":", 1)
                hdrs[k.strip().lower()] = v.strip()
        return Response(status, hdrs, payload, url, raw_bytes=len(p.stdout))


def fixture_key(method: str, url: str, headers: dict[str, str], body: bytes | None) -> str:
    accept = headers.get("Accept", "")
    h = hashlib.sha1(body).hexdigest()[:10] if body else ""
    return f"{method} {url} {accept} {h}".strip()


def fixture_name(key: str) -> str:
    return hashlib.sha1(key.encode()).hexdigest()[:20] + ".json"


# Fixtures are committed to a public repo, and package registries list maintainers' addresses.
_REGISTRY = re.compile(r"^https?://(registry\.npmjs\.org|pypi\.org|crates\.io)/")
_EMAIL = re.compile(r"(?!git@)\b[\w.+-]+@[\w-]+(?:\.[\w-]+)*\.[A-Za-z]{2,}")


class RecordedTransport:
    """Replays JSON fixtures from a directory. With `inner` set, records misses."""

    def __init__(self, directory: str | Path, inner: Transport | None = None):
        self.dir = Path(directory)
        self.inner = inner

    def request(self, method: str, url: str, headers: dict[str, str],
                body: bytes | None) -> Response:
        key = fixture_key(method, url, headers, body)
        path = self.dir / fixture_name(key)
        if path.exists():
            d = json.loads(path.read_text())
            return Response(d["status"], d.get("headers", {}), d["body"], url,
                            raw_bytes=len(d["body"].encode()))
        if self.inner is None:
            raise OfflineMiss(f"no fixture for {key}")
        resp = self.inner.request(method, url, headers, body)
        self.dir.mkdir(parents=True, exist_ok=True)
        keep = {k: v for k, v in resp.headers.items() if k in ("link", "content-type", "location")}
        body = _EMAIL.sub("hidden@example.com", resp.body) if _REGISTRY.search(url) else resp.body
        path.write_text(json.dumps({"key": key, "status": resp.status, "headers": keep,
                                    "body": body}, indent=1))
        return resp


def make_transport(name: str, fixture_dir: str | Path | None = None) -> Transport:
    if name == "http":
        return HttpTransport()
    if name == "gh":
        return GhCliTransport()
    if name == "recorded":
        return RecordedTransport(fixture_dir or "tests/fixtures/http")
    if name == "record":
        return RecordedTransport(fixture_dir or "tests/fixtures/http", inner=HttpTransport())
    raise ValueError(f"unknown transport {name}")


# ---------------------------------------------------------------------------
# Rate limiting (shared across processes via a lock file)
# ---------------------------------------------------------------------------


class RateLimiter:
    def __init__(self, state_dir: Path, per_minute: dict[str, float]):
        self.state_dir = Path(state_dir)
        self.state_dir.mkdir(parents=True, exist_ok=True)
        self.per_minute = per_minute
        self._local = threading.Lock()

    def wait(self, resource: str) -> float:
        rpm = self.per_minute.get(resource)
        if not rpm:
            return 0.0
        interval = 60.0 / rpm
        path = self.state_dir / f"ratelimit-{resource}"
        with self._local, open(path, "a+") as f:
            fcntl.flock(f, fcntl.LOCK_EX)
            try:
                f.seek(0)
                txt = f.read().strip()
                last = float(txt) if txt else 0.0
                now = time.time()
                waited = max(0.0, last + interval - now)
                if waited:
                    time.sleep(waited)
                f.seek(0)
                f.truncate()
                f.write(str(time.time()))
                f.flush()
            finally:
                fcntl.flock(f, fcntl.LOCK_UN)
        return waited


# ---------------------------------------------------------------------------
# Fetcher
# ---------------------------------------------------------------------------


def classify(url: str) -> str:
    if "api.github.com/search/code" in url:
        return "code_search"
    if "api.github.com/search/" in url:
        return "search"
    if "api.github.com" in url:
        return "core"
    if "raw.githubusercontent.com" in url:
        return "raw"
    if "deps.dev" in url:
        return "deps_dev"
    if "osv.dev" in url:
        return "osv"
    if "npmjs.org" in url:
        return "npm"
    if "pypi.org" in url:
        return "pypi"
    if "crates.io" in url:
        return "crates"
    return "other"


# Hosts that answer an API call in JSON or not at all (GitHub also serves plain text when Accept asks for it).
_JSON_API = re.compile(r"^https?://(?:api\.github\.com/|registry\.npmjs\.org/|pypi\.org/pypi/|crates\.io/api/|api\.deps\.dev/|api\.osv\.dev/)")


def _checked(url: str, headers: dict[str, str], resp: Response) -> Response:
    """A 200 that should be JSON and isn't (a hotel login page, a proxy's notice, half a body, nothing) is no answer:
    report it like a network failure, so nothing reads it as "nothing found" and it is never cached."""
    accept = headers.get("Accept", "json")
    if resp.status != 200 or "json" not in accept or not _JSON_API.match(url):
        return resp
    try:
        json.loads(resp.body)
    except ValueError:
        return Response(599, {}, "network error: the answer is not JSON", url, raw_bytes=resp.raw_bytes)
    return resp


_CUT_SHORT = re.compile(r'"incomplete_results"\s*:\s*true')


def cut_short(resp: Response) -> bool:
    """GitHub's search ran out of time and says so: what it did not list may still exist."""
    return resp.ok and classify(resp.url) in ("search", "code_search") and bool(_CUT_SHORT.search(resp.body[:300]))


_PRIVATE = re.compile(r'"private"\s*:\s*true')
_ONE_REPO = re.compile(r"^https://api\.github\.com/(repos|repositories)/.*")


def _tells_of_a_private_repo(url: str, resp: Response) -> bool:
    """The user's login can open private repos. A reply that describes one is used, not kept."""
    return "api.github.com/" in url and bool(_PRIVATE.search(resp.body))


_STAT_FIELD = {"search": "search_calls", "code_search": "code_search_calls", "core": "core_calls"}


@dataclass
class _Trackers(threading.local):
    stack: list[CallStats] = field(default_factory=list)


class Fetcher:
    def __init__(self, db: Database, transport: Transport, limiter: RateLimiter | None,
                 ttl_hours: dict[str, float] | None = None, retries: int = 4,
                 backoff: float = 5.0, use_cache: bool = True, tag: str | None = None):
        self.db = db
        self.transport = transport
        self.limiter = limiter
        self.ttl = ttl_hours or {}
        self.retries = retries
        self.backoff = backoff
        self.use_cache = use_cache
        self.tag = tag
        self._trackers = _Trackers()
        self.total = CallStats()
        self._total_lock = threading.Lock()

    # -- accounting ----------------------------------------------------------

    @contextlib.contextmanager
    def track(self) -> Iterator[CallStats]:
        """Collect stats for calls made by this thread inside the block (nests)."""
        stats = CallStats()
        self._trackers.stack.append(stats)
        t0 = time.time()
        try:
            yield stats
        finally:
            stats.seconds += time.time() - t0
            self._trackers.stack.pop()  # blocks nest, so ours is last; .remove() would compare by value

    def _account(self, resource: str, cached: bool, raw_bytes: int) -> None:
        targets = list(self._trackers.stack)
        with self._total_lock:
            targets.append(self.total)
            for s in targets:
                if cached:
                    s.cached_calls += 1
                    continue
                f = _STAT_FIELD.get(resource)
                if f:
                    setattr(s, f, getattr(s, f) + 1)
                elif resource != "raw":
                    s.other_calls += 1
                else:
                    s.core_calls += 0  # raw.githubusercontent is not API-metered
                s.raw_bytes += raw_bytes

    def add_trimmed(self, nbytes: int) -> None:
        targets = list(self._trackers.stack)
        with self._total_lock:
            for s in targets + [self.total]:
                s.trimmed_bytes += nbytes

    # -- requests ------------------------------------------------------------

    def ttl_for(self, kind: str) -> float:
        return float(self.ttl.get(kind, self.ttl.get("other", 168)))

    def request(self, url: str, *, method: str = "GET", headers: dict[str, str] | None = None,
                json_body: Any = None, cache_kind: str = "other", use_cache: bool | None = None) -> Response:
        headers = dict(headers or {})
        body = json.dumps(json_body).encode() if json_body is not None else None
        if body is not None:
            headers.setdefault("Content-Type", "application/json")
        resource = classify(url)
        key = fixture_key(method, url, headers, body)
        cache_on = self.use_cache if use_cache is None else use_cache

        if cache_on:
            hit = self.db.cache_get(key)
            if hit is not None:
                resp = Response(hit["status"], hit["headers"], hit["body"] or "", url, cached=True, fetched_at=hit["fetched_at"])
                if self._usable(url, resp):
                    self._account(resource, True, 0)
                    self.db.log_call(resource, url, True, hit["status"], hit["bytes"] or 0, 0, self.tag)
                    return resp

        attempt = 0
        while True:
            attempt += 1
            if self.limiter:
                self.limiter.wait(resource)
            t0 = time.time()
            try:
                resp = _checked(url, headers, self.transport.request(method, url, headers, body))
            except NetError:
                self._search_failed(resource)
                raise
            ms = int((time.time() - t0) * 1000)
            self._account(resource, False, resp.raw_bytes)
            private = _tells_of_a_private_repo(url, resp)
            self.db.log_call(resource, _ONE_REPO.sub(r"https://api.github.com/\1/(private)", url) if private else url, False,
                             resp.status, resp.raw_bytes, ms, self.tag)

            retry_after = self._retry_delay(resp, attempt)
            if retry_after is None:
                break
            time.sleep(retry_after)

        if not resp.ok or cut_short(resp):
            self._search_failed(resource)
        if cache_on and (resp.ok or resp.status == 404) and not cut_short(resp) and not private and self._usable(url, resp):
            keep = {k: v for k, v in resp.headers.items() if k in ("link", "content-type", "location")}
            self.db.cache_put(key, url, resp.status, keep, resp.body, self.ttl_for(cache_kind))
        return resp

    def _usable(self, url: str, resp: Response) -> bool:
        """May this reply be kept, or taken from the cache? lookup.py is stricter."""
        return True

    def _search_failed(self, resource: str) -> None:
        if resource in ("search", "code_search"):
            with self._total_lock:
                for s in [*self._trackers.stack, self.total]:
                    s.failed_searches += 1

    def _retry_delay(self, resp: Response, attempt: int) -> float | None:
        if attempt > self.retries:
            return None
        if cut_short(resp):
            return self.backoff if attempt == 1 else None  # one more try, then take what it found
        if resp.status in (403, 429):
            body = resp.body.lower()
            if "rate limit" not in body and "abuse" not in body and resp.status == 403:
                return None  # a real permission error
            if resp.headers.get("retry-after"):
                return min(float(resp.headers["retry-after"]) + 1, 300)
            reset = resp.headers.get("x-ratelimit-reset")
            if resp.headers.get("x-ratelimit-remaining") == "0" and reset:
                return min(max(float(reset) - time.time() + 2, 1), 900)
            return self.backoff * (2 ** (attempt - 1))
        if resp.status >= 500:
            return self.backoff * (2 ** (attempt - 1))
        return None

    def get_json(self, url: str, **kw) -> Any:
        resp = self.request(url, **kw)
        if not resp.ok:
            return None
        return resp.json()
