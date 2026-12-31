"""One-piece lookup: "is there something for this piece?", answered in seconds.

Plain functions over the pipeline's own stages, for callers that are in the middle of
something else (mcp_server.py serves them to agents):

  find_piece     search -> score -> read -> decide for one piece, without a run folder
  check_repo     is this one repo safe to depend on or copy from
  explain_piece  why a saved run decided what it did

Three rules shape the answers:

- The caller is an LLM and knows its project, so it writes the search words and judges fit.
  Puzzle returns evidence plus what its rules would do. No LLM is called unless `mcp.llm`.
- An answer always comes back within the time budget. What is missing is said in `notes`, and an
  answer Puzzle didn't get is never an answer. Only what finished, in the shape asked for (`_SHAPES`)
  and at most `mcp.max_age_hours` old counts; every other ending, whatever caused it, lands in
  `BudgetFetcher.problems`, and `_Call.judge` turns a yes or no that hinges on it into "unknown".
- Text written by a repo's owner is hostile input. It appears only under `repo_says`, trimmed
  and without control characters; every other string is Puzzle's own words or a validated name.
"""

from __future__ import annotations

import contextlib
import dataclasses
import difflib
import functools
import logging
import re
import sqlite3
import time
import unicodedata
from collections.abc import Callable, Iterator
from datetime import UTC, datetime
from pathlib import Path
from queue import Empty, SimpleQueue
from threading import Thread
from typing import Any

from .config import Config, deep_merge
from .context import Context
from .db import Database
from .decide import (
    allowed_modes_for,
    decide,
    fit_of,
    flagged,
    license_class_of,
    risks_for,
    score_restrictions,
    size_preferences,
)
from .github import GitHub
from .identity import (
    ECOSYSTEMS,
    install_command,
    install_target,
    not_vouched_for,
    primary,
    printable,
    status_note,
    why_no_package,
)
from .licenses import classify_spdx, is_known_name, license_modes, obligations
from .llm import LLMLog, available
from .manifests import valid_full_name
from .models import (
    Candidate,
    CandidateScore,
    Decision,
    LicenseClass,
    LicenseFinding,
    Mode,
    PackageStatus,
    Piece,
    PieceSearch,
    PieceSet,
    QuerySet,
    ReadReport,
    ReadResult,
    Repo,
    ScoreResult,
    SearchResult,
    SizeClass,
    now_iso,
)
from .net import Fetcher, NetError, Response, classify, cut_short
from .prose import plan_text
from .read import read_repo
from .runstore import RunStore
from .score import score
from .search import search
from .signals import days_since, parse_dt, superseded

log = logging.getLogger(__name__)

PIECE_ID = "lookup"


class BadRequest(ValueError):
    """The caller's arguments can't be used. The message is written for the caller to read."""


# ---------------------------------------------------------------------------
# Time budget and failures
# ---------------------------------------------------------------------------


class BudgetExceeded(NetError):
    pass


class Budget:
    GRACE = 1.0  # seconds a cached answer may still take after the deadline

    def __init__(self, seconds: float):
        self.seconds = seconds
        self.deadline = time.monotonic() + seconds

    def left(self) -> float:
        return self.deadline - time.monotonic()

    def run(self, fn: Callable[[], Any]) -> Any:
        """fn() on its own thread, abandoned at the deadline, so nothing it waits on (a lock held by
        another process, a stuck socket) can hold the caller. An abandoned request ends on its
        own; its result is lost if the caller has closed the store by then."""
        box: SimpleQueue = SimpleQueue()

        def body() -> None:
            try:
                box.put((True, fn()))
            except BaseException as e:  # noqa: BLE001 - handed to the waiting caller
                box.put((False, e))

        Thread(target=body, daemon=True, name="puzzle-lookup").start()
        try:
            ok, value = box.get(timeout=max(self.left(), self.GRACE))
        except Empty:
            raise BudgetExceeded("time budget used up") from None
        if ok:
            return value
        raise value


class _Gate:
    """The shared rate limiter, closed after the deadline: cached answers pass, new requests don't."""

    def __init__(self, limiter, budget: Budget):
        self.limiter, self.budget = limiter, budget

    def wait(self, resource: str) -> float:
        if self.budget.left() <= 0:
            raise BudgetExceeded("time budget used up")
        return self.limiter.wait(resource) if self.limiter else 0.0


# -- what counts as an answer ------------------------------------------------


def _is(kind: type | tuple, *names: str) -> Callable[[dict], bool]:
    """Every one of these fields is there and of this kind."""
    return lambda d: all(isinstance(d.get(n), kind) for n in names)


def _may(kind: type | tuple, *names: str) -> Callable[[dict], bool]:
    """Each of these fields is of this kind, or not there."""
    return lambda d: all(isinstance(d.get(n), (kind, type(None))) for n in names)


def _obj(*checks: Callable[[dict], bool]) -> Callable[[Any], bool]:
    return lambda x: isinstance(x, dict) and all(c(x) for c in checks)


def _list_of(item: Callable[[Any], bool], name: str = "") -> Callable[[Any], bool]:
    def check(x: Any) -> bool:
        found = (x.get(name) if isinstance(x, dict) else None) if name else x
        return isinstance(found, list) and all(item(i) for i in found)
    return check


def _maybe(name: str, item: Callable[[Any], bool]) -> Callable[[dict], bool]:
    return lambda d: d.get(name) is None or item(d[name])


_ORIGIN = _obj(_is(int, "id"), _is(str, "full_name"))
_FOUND = _obj(_is(int, "id"), _is(str, "full_name"), _is(bool, "private", "archived", "fork"), _may(dict, "license"), _may(list, "topics"))
_REPO_REPLY = _obj(_FOUND, _maybe("parent", _ORIGIN), _maybe("source", _ORIGIN))
_LINKED = _obj(_is(dict, "versionKey"))
_VERSION = _obj(_LINKED, *(_maybe(n, _list_of(_obj())) for n in ("attestations", "slsaProvenances", "relatedProjects")))
_NPM_FOUND = _obj(lambda d: _obj(_is(str, "name"), _maybe("links", _obj(_may(str, "repository"))))(d.get("package")))
_NPM = _obj(_is(str, "name", "version"), _may((str, bool), "deprecated"))
_PYPI = _obj(lambda d: _obj(_is(str, "version"), _may(dict, "project_urls"), _may(list, "classifiers"))(d.get("info")))
_CRATE = _obj(lambda d: _obj(_may(str, "max_stable_version", "newest_version", "repository", "homepage"),
                             lambda c: bool(c.get("max_stable_version") or c.get("newest_version")))(d.get("crate")))
_FILE = _obj(lambda d: isinstance(d.get("content"), str) or d.get("type") in ("dir", "submodule", "symlink"))


def _osv(x: Any) -> bool:
    """`{}` means "none known", so anything else in the reply (an error, a next page) must not pass for it."""
    return isinstance(x, dict) and set(x) <= {"vulns"} and _maybe("vulns", _list_of(_obj(_is(str, "id"), _maybe("affected", _list_of(_obj())))))(x)


_GH = r"https://api\.github\.com"
_REPO_URL = _GH + r"/repos/[^/]+/[^/]+"
_DEV = r"https://api\.deps\.dev/v3(?:alpha)?"
SEARCH, FACT, PINNED, FIGURES = "search", "fact", "pinned", "figures"
# Every address a lookup may ask, what a real answer looks like, and what it is good for: a FACT decides yes or no and so
# must be fresh, like a SEARCH; a file PINNED to a commit never changes; health FIGURES may be older.
# An address that isn't here has no answer.
_SHAPES: list[tuple[re.Pattern, str, Callable[[Any], bool]]] = [(re.compile(url), use, shape) for url, use, shape in (
    (_GH + r"/search/repositories", SEARCH, _list_of(_FOUND, "items")),
    (r"https://registry\.npmjs\.org/-/v1/search", SEARCH, _list_of(_NPM_FOUND, "objects")),
    (_REPO_URL, FACT, _REPO_REPLY),
    (_GH + r"/repositories/\d+", FACT, _REPO_REPLY),
    (_REPO_URL + r"/commits/.+", FACT, lambda x: isinstance(x, str) and bool(re.fullmatch(r"[0-9a-f]{40}", x))),
    (_REPO_URL + r"/readme", FACT, _FILE),
    (_REPO_URL + r"/license", FACT, _obj(_is(str, "content"), _may(dict, "license"))),
    (_REPO_URL + r"/git/trees/.+", PINNED, _list_of(_obj(_is(str, "path", "type")), "tree")),
    (_REPO_URL + r"/contents/.+", PINNED, lambda x: _FILE(x) or _list_of(_obj())(x)),
    (_REPO_URL + r"/(?:contributors|releases|issues|events|stargazers)", FIGURES, _list_of(_obj())),
    (_GH + r"/users/[^/]+", FIGURES, _obj(_is(str, "login"))),
    (_DEV + r"/projects/[^/:]+", FIGURES, _obj(_is(dict, "projectKey"))),
    (_DEV + r"/projects/[^/:]+:packageversions", FIGURES, _list_of(_LINKED, "versions")),
    (_DEV + r"/systems/[a-z]+/packages/[^/]+", FIGURES, _list_of(_LINKED, "versions")),
    (_DEV + r"/systems/[A-Z]+/packages/[^/]+", FACT, _list_of(_LINKED, "versions")),
    (_DEV + r"/systems/[A-Z]+/packages/[^/]+/versions/[^/:]+", FACT, _VERSION),
    (_DEV + r"/systems/[a-z]+/packages/[^/]+/versions/[^/:]+:dependents", FIGURES, _obj(_is(int, "dependentCount"))),
    (r"https://api\.osv\.dev/v1/query", FACT, _osv),
    (r"https://registry\.npmjs\.org/(?:@[^/]+/)?[^/]+/latest", FACT, _NPM),
    (r"https://pypi\.org/pypi/[^/]+/json", FACT, _PYPI),
    (r"https://crates\.io/api/v1/crates/[^/]+", FACT, _CRATE),
)]


def _asked_for(url: str) -> tuple[str | None, Callable[[Any], bool]]:
    """(what the reply is good for, does it look like one)"""
    address, _, query = url.partition("?")
    use, shape = next(((use, shape) for rx, use, shape in _SHAPES if rx.fullmatch(address)), (None, lambda x: False))
    if use == PINNED and not re.search(r"/trees/[0-9a-f]{40}$|\?ref=[0-9a-f]{40}$", f"{address}?{query}".removesuffix("?recursive=1")):
        use = FACT  # the file or list as it is today
    return use, shape


def _as_asked(url: str, resp: Response) -> bool:
    _, shape = _asked_for(url)
    try:
        return shape(resp.body.strip() if "/commits/" in url else resp.json())
    except (ValueError, TypeError):
        return False


def _failure(url: str, resp: Response) -> str | None:
    """Why this is no answer, or None. The one place that decides it, for every service: a success that holds what was
    asked for is an answer, and so is "there is none". Whatever else comes back is not, whatever its status."""
    figures = _asked_for(url)[0] == FIGURES
    if resp.status == 204 and figures:  # an empty list
        return None
    if resp.ok:
        return None if _as_asked(url, resp) else "network"
    body = resp.body[:2000].lower()
    if _asked_for(url)[0] not in (SEARCH, None):  # a search that finds nothing says so with an empty list
        if resp.status in (404, 410) or (resp.status == 403 and figures and "too large to list" in body):  # contributors of linux
            return None
        if resp.status == 409 and classify(url) == "core":  # a repo without a commit
            return None
    if resp.status == 429 or (resp.status == 403 and ("rate limit" in body or "abuse" in body
                                                      or resp.headers.get("x-ratelimit-remaining") == "0")):
        return "limit"
    if resp.status == 401:
        return "login"
    return "refused" if resp.status in (403, 422, 451) else "network"


class _Store:
    """The evidence store during one call. It never fails in silence, and after its first failure it isn't waited for again."""

    def __init__(self, db: Database, problems: list[tuple[str, str, str]]):
        self._db, self._problems, self._broken = db, problems, False

    def __getattr__(self, name: str) -> Any:
        found = getattr(self._db, name)
        if not callable(found):
            return found

        def go(*a: Any, **kw: Any) -> Any:
            if self._broken:
                raise sqlite3.OperationalError("the store failed earlier in this call")
            try:
                return found(*a, **kw)
            except sqlite3.Error as e:
                log.warning("store: %s", e)
                self._broken = True
                self._problems.append(("store", "store", name))
                raise
        return go


class BudgetFetcher(Fetcher):
    """The shared fetcher (same cache, same rate limits) for one call with a deadline.

    A request that got no answer raises instead of returning an empty result, and is counted in
    `problems`: the stages carry on without it, and the caller is told.
    """

    def __init__(self, base: Fetcher, budget: Budget, gcfg: dict, max_age_hours: float):
        self.problems: list[tuple[str, str, str]] = []  # (why, resource, url) of each question without an answer
        super().__init__(_Store(base.db, self.problems), base.transport, _Gate(base.limiter, budget), base.ttl,  # type: ignore[arg-type]
                         int(gcfg.get("retries", 1)), float(gcfg.get("backoff_seconds", 2)), base.use_cache, base.tag)
        self.budget = budget
        self.max_age = max_age_hours * 3600
        self.oldest: float | None = None  # when the oldest answer that decides anything was given

    def _retry_delay(self, resp: Response, attempt: int) -> float | None:
        delay = super()._retry_delay(resp, attempt)
        return None if delay is None or delay >= self.budget.left() else delay

    def _usable(self, url: str, resp: Response) -> bool:
        fresh = _asked_for(url)[0] in (PINNED, FIGURES) or time.time() - resp.fetched_at <= self.max_age
        return fresh and _failure(url, resp) is None

    def request(self, url: str, **kw: Any) -> Response:  # type: ignore[override]
        stack = list(self._trackers.stack)

        def go() -> Response:
            self._trackers.stack = stack  # call counts go to the calling thread's trackers
            return super(BudgetFetcher, self).request(url, **kw)

        try:
            resp = self.budget.run(go)
            why = _failure(url, resp)
        except BudgetExceeded:
            self.problems.append(("time", classify(url), url))
            raise
        except sqlite3.Error:  # the store has told
            raise NetError("no answer (store)") from None
        except Exception as e:  # noqa: BLE001 - whatever stopped it, there is no answer
            log.log(logging.DEBUG if isinstance(e, NetError) else logging.WARNING, "%s: %s", type(e).__name__, e)
            why = "network"
        if why:
            self.problems.append((why, classify(url), url))
            raise NetError(f"no answer ({why})")
        if cut_short(resp):  # what it did find counts, what it didn't is no answer
            self.problems.append(("cut", classify(url), url))
        if _asked_for(url)[0] in (SEARCH, FACT):
            self.dated(resp.fetched_at)
        return resp

    def dated(self, when: float) -> None:
        self.oldest = when if self.oldest is None else min(self.oldest, when)


class _BudgetLLM:
    """Puzzle's judge under the same deadline (only with mcp.llm)."""

    def __init__(self, inner, budget: Budget):
        self.inner, self.budget = inner, budget
        self.name, self.stats = inner.name, inner.stats

    def complete_json(self, *a: Any, **kw: Any) -> dict:
        return self.budget.run(lambda: self.inner.complete_json(*a, **kw))


_SERVICE = {"package": "Puzzle", "store": "the store", "deps_dev": "deps.dev", "osv": "OSV", "npm": "npm", "pypi": "PyPI", "crates": "crates.io"}


def _services(problems: list[tuple[str, str, str]]) -> str:
    return " and ".join(dict.fromkeys(_SERVICE.get(resource, "GitHub") for _, resource, _ in problems))


# ---------------------------------------------------------------------------
# Hostile text
# ---------------------------------------------------------------------------

_SELECTORS = re.compile("[\ufe00-\ufe0f\U000e0100-\U000e01ef]")  # invisible, usable to smuggle text


def clean(text: str | None, limit: int | None = None) -> str:
    """One line without control, invisible or direction-changing characters, cut to `limit`."""
    t = " ".join(_SELECTORS.sub("", text or "").split())
    t = "".join(c for c in t if unicodedata.category(c)[0] != "C").strip()
    return t[:limit].rstrip() + "…" if limit and len(t) > limit else t


def _clean_all(obj: Any) -> Any:
    if isinstance(obj, dict):
        return {k: _clean_all(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_clean_all(v) for v in obj]
    return clean(obj) if isinstance(obj, str) else obj


def _spdx(spdx: str | None, github: str | None) -> str | None:
    """A license expression with only the names we or GitHub know. A manifest may claim any `LicenseRef-<text>`."""
    if spdx is None or spdx == github or spdx in ("NOASSERTION", "OTHER"):
        return spdx
    if classify_spdx(spdx) == LicenseClass.UNKNOWN or len(spdx) > 80:
        return "NOASSERTION"
    return re.sub(r"[^\s()]+", lambda m: m[0] if is_known_name(m[0]) else "LicenseRef-other", spdx)


def quarantine(rep: ReadReport, repo: Repo | None) -> tuple[ReadReport, dict[str, str]]:
    """Split a read into facts (ids, numbers, validated names) and the owner's own words, so
    nothing computed from the facts can quote the owner."""
    rep = rep.model_copy(deep=True)
    said: dict[str, str] = {}
    for key, value in rep.registry.items():
        status, _, message = value.partition(": ")
        rep.registry[key] = status
        if key.startswith("npm:") and message and status != "malware":  # that one is OSV's word, not the owner's
            said["registry_notice"] = message
    for f in [*rep.licenses, *([rep.license] if rep.license else [])]:
        f.spdx, f.notes = _spdx(f.spdx, repo.license_spdx if repo else None), ""
    rep.vulns = [_advisory(v) for v in rep.vulns]
    for m in rep.manifests:
        if not re.fullmatch(r"[\w./@-]{1,120}", m.path):
            m.path = "(unusual path)"
    return rep, said


def _advisory(line: str) -> str:
    """'pypi:x GHSA-1 / CVE-2: summary [affects 1.2]' -> ids only; the summary is outside text."""
    head = line.split(": ", 1)[0]
    ids = re.findall(r"\b[A-Z][A-Za-z]{1,9}-[A-Za-z0-9-]{3,40}", head.split(" ", 1)[-1])
    if older := re.search(r": \+(\d+) older advisories$", line):
        return f"+{older[1]} older advisories"
    affects = re.search(r" \[affects [^\]\s]+\]$", line)
    return (" / ".join(ids) or "1 advisory without a known id") + (" (affects the current version)" if affects else "")


# ---------------------------------------------------------------------------
# Arguments
# ---------------------------------------------------------------------------

_REPO = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,38}/[A-Za-z0-9._-]{1,100}")
_RUN_ID = re.compile(r"[A-Za-z0-9_][A-Za-z0-9._-]{0,119}")


def _words(text: str, limit: int) -> tuple[str, bool]:
    """Plain lowercase words only: qualifiers such as `user:` or `is:private` are dropped."""
    found = [w.rstrip(".-")[:40] for part in (text or "").lower().split() if ":" not in part
             for w in re.findall(r"\w[\w.+#-]*", part)]
    return " ".join(found[:limit]), len(found) > limit


@functools.cache
def _languages() -> dict[str, str]:
    """Every name GitHub's search knows a language by -> the language's main name, lower case."""
    out: dict[str, str] = {}
    for line in (Path(__file__).parent / "languages.txt").read_text().splitlines():
        if line and not line.startswith("#"):
            name, _, others = line.partition(": ")
            out |= dict.fromkeys([name, name.replace(" ", "-"), *filter(None, others.lower().split(", "))], name)
    return out


def _language(text: str | None) -> str | None:
    """GitHub ignores a language it doesn't know and searches them all, so a typo is refused here."""
    want, names = clean(text, 60).lower(), _languages()
    if not want or want in names:
        return names.get(want)
    near = difflib.get_close_matches(want, names, n=1)
    raise BadRequest(f'GitHub knows no language "{want[:40]}". ' + (f"Did you mean {names[near[0]]}? If not, " if near else "")
                     + "leave it out to search them all")


def _repo_name(text: str) -> str:
    name = text.removeprefix("https://github.com/").removesuffix("/").removesuffix(".git")
    if not _REPO.fullmatch(name) or not valid_full_name(name) or name.split("/")[1] == ".":
        raise BadRequest("repo must be a GitHub owner/name, for example pallets/click")
    return name


def _policy(cfg: Config, project_license: str | None, distribution: str | None) -> tuple[dict, str]:
    policy = dict(cfg.get("policy") or {})
    if project_license:
        if not re.fullmatch(r"[A-Za-z0-9.+() -]{1,60}", project_license):
            raise BadRequest("project_license must be a license id such as MIT, GPL-3.0-only or proprietary")
        policy["project_license"] = project_license
        lc = classify_spdx(project_license)
        if lc in (LicenseClass.STRONG_COPYLEFT, LicenseClass.NETWORK_COPYLEFT):
            policy["allow_gpl_dependencies"] = True  # a GPL project can use GPL code
        if lc == LicenseClass.NETWORK_COPYLEFT:
            policy["allow_agpl"] = True
    if distribution:
        if distribution not in ("public", "private"):
            raise BadRequest("distribution must be public or private")
        policy["distribution"] = distribution
    return policy, f"{policy.get('project_license', 'unlicensed')} project, {policy.get('distribution', 'public')}"


_CLOSED = {"proprietary", "unlicensed", "commercial", "closed", "none", ""}  # said plainly, though not license ids


# ---------------------------------------------------------------------------
# One call
# ---------------------------------------------------------------------------


@dataclasses.dataclass
class Verdict:
    """What may be done with one repo in this project."""

    modes: list[Mode]
    why: str
    unknown: str | None = None  # what got no answer, when only that keeps "depend" from being a yes or a no
    elsewhere: bool = False  # it can only be answered outside Puzzle: asking again won't help


_UNREAD = LicenseFinding(spdx="NOASSERTION", license_class=LicenseClass.UNKNOWN, source="none", confidence=0)


class _FreshGitHub(GitHub):
    def resolve_id(self, full_name: str) -> int | None:
        """By asking, not from the store: a name can have a new owner since."""
        repo = self.get_repo(full_name)
        return repo.id if repo else None


class _Call:
    """The stages' Context for one lookup, with its budget, its policy, what it read and what went wrong."""

    def __init__(self, ctx: Context, part: str, policy: dict):
        mcfg = ctx.cfg.get("mcp") or {}
        self.use_llm = bool(mcfg.get("llm", False))
        self.budget = Budget(float(mcfg.get("time_budget_seconds", 45)))
        self.store_wait = float(mcfg.get("store_wait_seconds", 2))
        self.text_chars = int(mcfg.get("repo_text_chars", 160))
        cfg = deep_merge(ctx.cfg, mcfg.get(part) or {})
        cfg = Config(deep_merge(cfg, {"policy": policy, "score": {"llm_fit": self.use_llm}}))
        self.fetcher = BudgetFetcher(ctx.fetcher, self.budget, cfg.get("github") or {}, float(mcfg.get("max_age_hours", 24)))
        self.ctx = dataclasses.replace(ctx, cfg=cfg, db=self.fetcher.db, fetcher=self.fetcher, llm=_BudgetLLM(ctx.llm, self.budget),
                                       gh=_FreshGitHub(self.fetcher, self.fetcher.db, ctx.gh.per_page), llm_log=LLMLog())
        self.policy = policy
        self.started = now_iso()
        self.notes: list[str] = []
        ours = str(policy.get("project_license") or "")
        if classify_spdx(ours) == LicenseClass.UNKNOWN and ours.lower() not in _CLOSED:
            self.notes.append(f"Puzzle doesn't know the project license {ours}: only what suits any published project counts as allowed.")
        self.reads: dict[int, ReadReport] = {}  # repos whose files were read
        self.said: dict[int, dict[str, str]] = {}  # their owners' own words
        self.gaps: dict[int, str] = {}  # repo id -> what got no answer when it was read

    @contextlib.contextmanager
    def running(self) -> Iterator[None]:
        """Another process that is writing may not hold this answer for long."""
        db = self.ctx.db._db  # type: ignore[attr-defined]
        with contextlib.suppress(sqlite3.Error):
            db.wait_at_most(self.store_wait)
        try:
            yield
        finally:
            with contextlib.suppress(sqlite3.Error):
                db.wait_at_most(30)

    @property
    def complete(self) -> bool:
        return not self.fetcher.problems

    def failed(self, what: str, resource: str = "core") -> None:
        """A step that ended without an answer, for a reason no request has told yet."""
        self.fetcher.problems.append(("broke", resource, what))

    def crashed(self, tool: str, e: Exception) -> None:
        if self.complete or not isinstance(e, (NetError, sqlite3.Error)):
            log.error("%s", tool, exc_info=e)
            self.failed(tool)

    def ending(self, unknown: bool = False) -> dict[str, Any]:
        """How every answer closes: when its oldest fact was true, and is anything missing. `unknown`: the answer itself
        says so, for a question Puzzle has nobody to ask about."""
        oldest = self.fetcher.oldest
        return {"as_of": datetime.fromtimestamp(oldest, UTC).strftime("%Y-%m-%d") if oldest else None,
                "complete": self.complete and not unknown, "notes": self.all_notes()}

    def all_notes(self) -> list[str]:
        """Every failure as one plain sentence. Never the error itself: it can hold paths or headers."""
        out = list(self.notes)
        if self.use_llm and (self.ctx.llm_log.failed or not available(self.ctx.llm)):
            out.append("Puzzle's own judge (mcp.llm) gave no answer, so this is the answer of fixed rules.")
        for why in dict.fromkeys(p[0] for p in self.fetcher.problems):
            mine = [p for p in self.fetcher.problems if p[0] == why]
            n, where = len({url for _, _, url in mine}), _services(mine)
            out.append({
                "time": f"Stopped at the {self.budget.seconds:g}s time budget with {n} request(s) to {where} unanswered. "
                        "What was fetched is cached, so asking again gets further.",
                "limit": f"{where} rate limit reached: {n} request(s) went unanswered. Try again in a minute.",
                "login": f"{where} refused the login ({n} request(s)). The user can run `gh auth login`.",
                "refused": f"{where} refused {n} request(s): a login without access, a proxy or a takedown can cause that.",
                "cut": f"{where} cut {n} search(es) short, so more may exist than was found.",
                "store": "Puzzle's evidence store can't be used right now: locked by another process, read-only or damaged.",
                "broke": f"{n} step(s) inside Puzzle failed, so what they check is not known. The server's log says why.",
            }.get(why, f"{n} request(s) to {where} failed."))
        return out

    def repo(self, name: str) -> Repo | None:
        """The repo as GitHub shows it to everyone today, or None when there is no such one. NetError: GitHub didn't say."""
        repo = self.ctx.gh.get_repo(name)
        if repo is None and (known := self.ctx.db.find_repo(name)):
            self.ctx.db.hide_repo(known.id)  # deleted, or private now
        return repo

    def read(self, piece: Piece, s: CandidateScore) -> tuple[ReadReport, ReadReport]:
        """Read one repo and remember what got no answer. -> (the report, the report without its owner's words)"""
        before = len(self.fetcher.problems)
        raw = ReadReport(repo_id=s.repo_id, full_name=s.full_name, errors=["read failed"], license=_UNREAD)
        try:
            now = self.repo(s.full_name)  # its status today: search results lag behind
            if now is None or now.id != s.repo_id:
                self.gaps[s.repo_id] = "GitHub no longer has it under this name"
                return raw, raw
            raw = read_repo(self.ctx, s.full_name, repo_id=s.repo_id)
            raw.license = raw.license or _UNREAD
        except Exception as e:  # noqa: BLE001 - as in the read stage: one repo never ends the call
            log.warning("reading %s: %s: %s", s.full_name, type(e).__name__, e)
        rep, self.said[s.repo_id] = quarantine(raw, _quietly(self.ctx.db.get_repo, s.repo_id))
        about_package = ("package identity", "osv", "registry")
        if len(self.fetcher.problems) == before:  # a step can also fail after its request was answered
            for e in raw.errors:
                self.failed(f"{s.full_name}: {e}", "package" if e.startswith(about_package) else "core")
            if any(i.status == PackageStatus.UNKNOWN for i in raw.identities or []):
                self.failed(f"{s.full_name}: package identity", "package")
        lost = self.fetcher.problems[before:]
        if any(resource in ("core", "store") for _, resource, _ in lost):  # any file may hold other license terms
            self.gaps[s.repo_id] = "some of its files could not be read"
        else:
            self.reads[s.repo_id] = rep
            if lost:  # what an install would fetch may be a stranger's, deprecated or malware
                who = _services([p for p in lost if p[1] != "package"])
                self.gaps[s.repo_id] = "its package could not be checked" + (f" ({who} gave no answer)" if who else "")
        return raw, rep

    def judge(self, piece: Piece, s: CandidateScore) -> Verdict:
        """The decide stage's rules for one candidate, except that a question without an answer is neither a yes nor a no."""
        rep = self.reads.get(s.repo_id)
        gap = self.gaps.get(s.repo_id) or (None if rep else "it was not read")
        language = piece.language or (_quietly(self.ctx.db.get_repo, s.repo_id) or Repo(id=0, full_name="")).language
        open_question = gap or not_vouched_for(language, s.full_name, rep)  # type: ignore[arg-type]
        floor_ratio = float(self.ctx.cfg.get_path("score.floor_mode_ratio", 0.25))
        modes, why = allowed_modes_for(
            s, rep, self.policy, piece=piece, floor_ratio=floor_ratio,
            min_license_confidence=float(self.ctx.cfg.get_path("decide.min_license_confidence", 0.6)))
        # the scoring stage takes modes away without a word in `why`: say it here
        limits = score_restrictions(s, floor_ratio)
        if "other-language" in s.flags:
            limits[Mode.COPY] = "it is written in another language, so port it (adapt) or study it"
        why += "".join(f" {m.value.capitalize()} is off: {reason}." for m, reason in limits.items()
                       if m not in modes and reason not in why)
        blocked = [g.name for g in s.gates if g.hard and not g.passed] + _held(piece, s, rep)
        if (blocked or open_question) and Mode.DEPEND in modes:
            modes.remove(Mode.DEPEND)
        off = f" Depend is off: {', '.join(_BLOCK_WORDS.get(b, b) for b in blocked)}." if blocked else ""
        lic = rep.license if rep else None
        licensed, _ = license_modes(license_class_of(s, rep), self.policy, lic.spdx if lic else None)
        unknown = open_question if Mode.DEPEND in licensed and Mode.DEPEND not in limits and not blocked else None
        if rep is None:  # GitHub's license label alone allows nothing
            return Verdict([Mode.REFERENCE], f"Nothing is proven: {gap}; check_repo reads it.{off}", unknown)
        if unknown:
            why = why.replace(f" Depend is off: {why_no_package(piece.language, rep)}.", "") + f" Depend is unknown: {unknown}."
        return Verdict(modes, why + off, unknown, elsewhere=not gap)

    def clears_the_bar(self, s: CandidateScore) -> bool:
        cfg = self.ctx.cfg
        return (fit_of(s) >= float(cfg.get_path("decide.min_fit_to_reuse", 0.35))
                and s.total >= float(cfg.get_path("decide.min_total_to_reuse", 0.25)))

    def decide(self, piece: Piece, pieces: PieceSet, scores: ScoreResult) -> Decision:
        """The decide stage's answer, for repos that were read. It may pick one that wasn't (it ranks lower, but the ones
        above it are copyleft): that one is read first. One that can't be vouched for is left out."""
        ranked = scores.pieces[0].scores
        for left in range(int(self.ctx.cfg.get_path("read.top_n", 3)), -1, -1):
            tried = self.reads.keys() | self.gaps.keys()
            out = {s.repo_id for s in ranked if (s.repo_id in tried or not left) and self.judge(piece, s).unknown}
            kept = [ps.model_copy(update={"scores": [s for s in ps.scores if s.repo_id not in out]}) for ps in scores.pieces]
            d = decide(self.ctx, pieces, scores.model_copy(update={"pieces": kept}), ReadResult(reports=list(self.reads.values())),
                       self.use_llm).decisions[0]
            if d.pick_repo_id is None or d.pick_repo_id in tried:
                break
            self.read(piece, next(s for s in ranked if s.repo_id == d.pick_repo_id))
        return d


def _quietly(fn: Callable, *a: Any) -> Any:
    """fn(), or None when the store fails: `_Store` has told by then."""
    try:
        return fn(*a)
    except sqlite3.Error:
        return None


_BLOCK_WORDS = {"archived": "the repo is archived", "fork": "it is a fork, use the original",
                "template": "it is a template, not a library", "is_software": "it looks like a list, tutorial or mirror",
                "deprecated": "deprecated in its package registry",
                "inactive": "marked inactive in its package registry",
                "malware": "the version an install fetches now is listed as malicious"}


def _held(piece: Piece, s: CandidateScore, rep: ReadReport | None) -> list[str]:
    """What the registries hold against the package this would install: "deprecated", "inactive" or "malware"."""
    return sorted({x.rsplit(" ", 1)[-1] for x in flagged(piece, s, rep).split("; ") if x})


_LICENSE_FLAGS = {LicenseClass.NONE: ["no-license"], LicenseClass.UNKNOWN: ["license-unclear"], LicenseClass.STRONG_COPYLEFT: ["gpl"],
                  LicenseClass.NETWORK_COPYLEFT: ["gpl", "agpl"], LicenseClass.SOURCE_AVAILABLE: ["source-available"]}


def _flags(piece: Piece, s: CandidateScore, rep: ReadReport | None) -> list[str]:
    """The score stage's flags, with the ones about the license taken from the license that was read, not GitHub's label."""
    about_license = {f for fs in _LICENSE_FLAGS.values() for f in fs}
    return ([f for f in s.flags if f not in about_license] + _LICENSE_FLAGS.get(license_class_of(s, rep), [])
            + _held(piece, s, rep))


def _is_public(repo: Repo | None) -> bool:
    """The user's login can open private repos; an answer must not show them. Not known counts as private."""
    return repo is not None and repo.private is False


def _part(s: CandidateScore, name: str) -> float:
    return round(next((p.value for p in s.parts if p.name == name), 0.0), 2)


def _detail(s: CandidateScore, name: str) -> str:
    return next((p.detail for p in s.parts if p.name == name), "")


# ---------------------------------------------------------------------------
# find_piece
# ---------------------------------------------------------------------------


def find_piece(ctx: Context, need: str, query: str, alternates: list[str] | None = None,
               language: str | None = None, size: str | None = None, project_license: str | None = None,
               distribution: str | None = None) -> dict:
    """The best candidates for one piece, with evidence, and what Puzzle's rules would do."""
    mcfg = ctx.cfg.get("mcp") or {}
    piece, notes = _piece(mcfg, need, query, alternates or [], language, size)
    policy, judged_for = _policy(ctx.cfg, project_license, distribution)
    call = _Call(ctx, "find", policy)
    call.notes += notes
    about = {"searched": [_plain(q) for q in (piece.queries.short, *piece.queries.alternates)], "judged_for": judged_for}
    with call.running():
        try:
            found = _find(call, piece)
            return _clean_all(found | about | call.ending(found["suggestion"]["mode"] == "unknown"))
        except Exception as e:  # noqa: BLE001 - whatever it was, there is no answer
            call.crashed("find_piece", e)
            why = "Puzzle could not finish looking (see notes), so this is no reason to build."
            return {"suggestion": {"mode": "unknown", "pick": None, "why": why}, "candidates": []} | about | call.ending()


def _find(call: _Call, piece: Piece) -> dict:
    c, pieces, policy = call.ctx, PieceSet(plan_title=PIECE_ID, pieces=[piece]), call.policy
    found = search(c, pieces)
    if found.pieces[0].unfinished and call.complete:
        call.failed("search")

    def drop_hidden() -> None:  # whichever way a private repo came in (a package's link, a fork's original), it goes here
        for ps in found.pieces:
            rows = {x.repo_id: c.db.get_repo(x.repo_id) for x in ps.candidates}
            ps.candidates = [x for x in ps.candidates if _is_public(rows[x.repo_id])]
            if call.complete and any(r is None or r.private is None for r in rows.values()):
                call.failed("a found repo's visibility")  # it may have been the best one

    drop_hidden()
    # Ranking needs no requests, so rank, read the top few (license file, package, deprecation) and
    # only then spend what is left of the budget on contributors, releases and dependents.
    quick = score(_without_deep_checks(c), pieces, found).pieces[0].scores
    for s in [s for s in quick if s.eligible][:int(c.cfg.get_path("read.top_n", 3))]:
        call.read(piece, s)
    drop_hidden()  # reading asks GitHub again: some are gone or private by now
    scores = score(c, pieces, found)
    decision = call.decide(piece, pieces, scores)

    ranked = [s for s in scores.pieces[0].scores if s.eligible and _is_public(c.db.get_repo(s.repo_id))]
    shown = ranked[:int(c.cfg.get_path("mcp.candidates", 5))]
    shown += [s for s in ranked if s.full_name in (decision.pick, decision.runner_up) and s not in shown]
    pick = next((s for s in ranked if s.full_name == decision.pick), None)
    above = ranked[:ranked.index(pick)] if pick else ranked
    # the best repo Puzzle can't vouch for, if it ranks above the pick: a lead to check, never a suggestion
    lead = next(((s.full_name, v) for s in above if call.clears_the_bar(s) and (v := call.judge(piece, s)).unknown), None)

    suggestion: dict[str, Any] = {"mode": decision.mode.value, "pick": decision.pick}
    suggestion["why"] = "; ".join(t.effect for t in decision.rule_trace if not t.rule.startswith("llm"))
    if decision.mode == Mode.BUILD and (lead or not call.complete):  # "build it" needs every answer
        suggestion["mode"] = "unknown"
        suggestion["why"] = (f"{lead[0]} looks right, but {lead[1].unknown}. "
                             + ("Look its package up there before using it." if lead[1].elsewhere else "Ask check_repo about it before using it.")
                             if lead else "Nothing found is good enough, but part of the evidence is missing (see notes), so this is "
                                          "no reason to build.")
    elif decision.mode == Mode.BUILD:
        call.notes.append("Before building it yourself, try other words: GitHub only finds repos whose name, "
                          "description or topics hold every word of a query.")
    elif lead:
        suggestion["why"] += f". {lead[0]} ranks higher, but {lead[1].unknown}" + ("" if lead[1].elsewhere else ": ask check_repo if you prefer it")
    if pick:
        suggestion |= {"install": decision.install_hint, "install_note": decision.install_note, "runner_up": decision.runner_up,
                       "risks": risks_for(pick, call.reads.get(pick.repo_id), decision.mode, policy, piece.language)}
    if decision.decided_by != "rules":
        suggestion["judge_says"] = clean(decision.reason, 400)  # an LLM's words, written after reading the repos

    return {"suggestion": suggestion, "candidates": [_candidate(call, piece, s, len(ranked)) for s in shown]}


def _without_deep_checks(ctx: Context) -> Context:
    return dataclasses.replace(ctx, cfg=Config(deep_merge(ctx.cfg, {"score": {"finalists_for_deep_checks": 0}})))


_PUBLIC = " is:public"  # the user's login can see private repos; answers must not


def _plain(q: str) -> str:
    return q.removesuffix(_PUBLIC)


def _piece(mcfg: dict, need: str, query: str, alternates: list[str], language: str | None,
           size: str | None) -> tuple[Piece, list[str]]:
    limit = int(mcfg.get("query_words", 3))
    need = clean(need, 300)
    short, cut = _words(query, limit)
    if not need:
        raise BadRequest("need must say in one line what the piece does")
    if not short:
        raise BadRequest(f"query must hold 1 to {limit} plain words, without qualifiers such as user: or language:")
    alts: list[str] = []
    for a in alternates[:int(mcfg.get("max_alternates", 3))]:
        words, more = _words(a, limit)
        cut = cut or more
        if words and words != short and words not in alts:
            alts.append(words)
    lang = _language(language)
    try:
        size_class = SizeClass(size or SizeClass.SMALL_FOCUSED)
    except ValueError:
        raise BadRequest(f"size must be one of {', '.join(SizeClass)}") from None
    notes = [f"Only the first {limit} words of each query were searched: GitHub needs every word to match."] if cut else []
    return Piece(id=PIECE_ID, title=need, size=size_class, language=lang,
                 queries=QuerySet(short=short + _PUBLIC, alternates=[a + _PUBLIC for a in alts],
                                  language=lang, language_strict=bool(lang))), notes


def _candidate(call: _Call, piece: Piece, s: CandidateScore, n_candidates: int) -> dict:
    repo = call.ctx.db.get_repo(s.repo_id) or Repo(id=s.repo_id, full_name=s.full_name)
    rep, v = call.reads.get(s.repo_id), call.judge(piece, s)
    if not call.clears_the_bar(s):
        use = Mode.REFERENCE.value
    elif v.unknown:
        use = "unknown"
    else:
        prefs, _ = size_preferences(piece, s, rep, n_candidates, call.ctx)
        use = next((m for m in prefs if m in v.modes or m == Mode.BUILD), Mode.REFERENCE).value
    lic = rep.license if rep else None
    return {
        "repo": s.full_name, "url": f"https://github.com/{s.full_name}", "stars": repo.stars,
        "license": (lic.spdx if lic else repo.license_spdx) or "none", "last_push": (repo.pushed_at or "")[:10] or None,
        "repo_says": _says(call, description=repo.description, **call.said.get(s.repo_id, {})),
        "fit": round(fit_of(s), 2), "health": _part(s, "health"), "popularity": _part(s, "popularity"),
        "flags": _flags(piece, s, rep), "modes": [m.value for m in v.modes], "modes_why": v.why, "use": use,
        "checked": "read" if rep else "search facts only",
    }


def _says(call: _Call, **texts: str | None) -> dict[str, str]:
    """The one place an owner's words may appear in an answer."""
    return {k: t for k, v in texts.items() if (t := clean(v, call.text_chars))}


# ---------------------------------------------------------------------------
# check_repo
# ---------------------------------------------------------------------------

_CARE_FLAGS = {"stale", "dead", "star-burst", "superseded", "license-unclear", "below-floor"}


def check_repo(ctx: Context, repo: str, project_license: str | None = None, distribution: str | None = None) -> dict:
    """Is this one repo safe to depend on, or to copy from, in the caller's project?"""
    name = _repo_name(repo)
    policy, judged_for = _policy(ctx.cfg, project_license, distribution)
    call = _Call(ctx, "check", policy)
    with call.running():
        try:
            return _clean_all(_check(call, name, judged_for))
        except Exception as e:  # noqa: BLE001 - whatever it was, there is no answer
            call.crashed("check_repo", e)
            return {"repo": name, "found": None} | call.ending()


def _check(call: _Call, name: str, judged_for: str) -> dict:
    c = call.ctx
    try:
        facts = call.repo(name)
        if facts is None:
            call.notes.append("No public GitHub repo has this name. Check the spelling: a package or repo that does not exist may "
                              "be a made-up or look-alike name.")
            return {"repo": name, "found": False} | call.ending()
    except NetError:
        facts = c.db.find_repo(name)
        if not _is_public(facts):
            return {"repo": name, "found": None} | call.ending()
        when = parse_dt(facts.fetched_at)  # type: ignore[union-attr]
        call.fetcher.dated(when.timestamp() if when else 0)
        call.notes.append(f"GitHub gave no answer; the repo facts are the ones stored on {facts.fetched_at[:10]}.")  # type: ignore[union-attr]
    piece = Piece(id=PIECE_ID, title=facts.name, size=SizeClass.SMALL_FOCUSED, language=facts.language,
                  queries=QuerySet(short=facts.name))
    cand = Candidate(repo_id=facts.id, full_name=facts.full_name, rank=1, fused_score=1.0)
    s = score(c, PieceSet(plan_title=PIECE_ID, pieces=[piece]), SearchResult(
        strategy_set="none", pieces=[PieceSearch(piece_id=PIECE_ID, strategies=[], candidates=[cand])])).pieces[0].scores[0]
    raw_rep, rep = call.read(piece, s)
    has_notice = bool(raw_rep.license and "NOTICE file" in raw_rep.license.notes)
    if not call.complete:
        # a star sample cut short would pass for a full one until its fact expires
        _quietly(c.db.execute, "DELETE FROM facts WHERE repo_id=? AND key='star_sample_v2' AND fetched_at>=?", (facts.id, call.started))

    v = call.judge(piece, s)
    flags = _flags(piece, s, rep)
    package = install_target(facts.language, facts.full_name, rep)  # proven to be this repo's own, or None
    versions = {(m.ecosystem, m.package_name) for m in rep.manifests if m.version} \
        | {(i.ecosystem, i.name) for i in rep.identities or [] if i.version}
    care = [f for f in flags if f in _CARE_FLAGS]
    if any("affects the current version" in x for x in rep.vulns):
        care.append("open advisory")
    elif rep.vulns and package and (package.ecosystem, package.name) not in versions:
        care.append("advisories, but its current version is not known")
    if package and not ECOSYSTEMS[package.ecosystem].page and package.ecosystem == "go":
        care.append("its latest version and deprecation were not checked")
    if status_note(package):
        care.append("package unconfirmed")
    if not call.complete:
        care.append("evidence incomplete")
    if v.unknown:
        depend = "unknown"
    elif Mode.DEPEND not in v.modes:
        depend = "no"
    else:
        depend = "with care" if care else "yes"
    note = status_note(package) if package else None if v.unknown else why_no_package(facts.language, rep)
    lic = rep.license or _UNREAD
    origin = c.db.get_fact(facts.id, "fork_source") or c.db.get_fact(facts.id, "fork_parent") or {}
    named = facts.is_fork and (origin.get("private") is False or _is_public(c.db.get_repo(origin.get("id") or 0)))
    none_known = package and facts.id not in call.gaps and f"{package.ecosystem}:{package.name}" in rep.vulns_checked
    pushed = days_since(facts.pushed_at, datetime.now(UTC))
    out: dict[str, Any] = {
        "repo": facts.full_name, "url": f"https://github.com/{facts.full_name}", "found": True,
        "depend": depend, "copy": "yes" if Mode.COPY in v.modes else "no", "care_because": care, "why": v.why,
        "modes": [m.value for m in v.modes], "judged_for": judged_for,
        "license": {"spdx": lic.spdx or "none", "class": lic.license_class.value, "source": lic.source,
                    "confidence": round(lic.confidence, 2)},
        "status": {"archived": facts.archived, "fork_of": origin["full_name"] if named else None,
                   "last_push": f"{(facts.pushed_at or '')[:10]}, {pushed:.0f}d ago" if pushed is not None else None,
                   "registry": rep.registry},
        "stars": facts.stars, "health": _detail(s, "health"), "adoption": _detail(s, "adoption"),
        "authenticity": _detail(s, "authenticity"), "flags": flags, "advisories": rep.vulns or ([] if none_known else "not checked"),
        "packages": {eco: i.name for eco, i in primary(rep).items()}, "install": install_command(package, rep) if depend in ("yes", "with care") else None, "install_note": note,
        "obligations": {m.value: obligations(lic.spdx, m) for m in v.modes if m != Mode.REFERENCE},
        "repo_says": _says(call, description=facts.description, readme_notice=superseded(rep.readme_excerpt[:600]),
                           **call.said.get(facts.id, {})),
    } | call.ending(depend == "unknown")
    if name.lower() != facts.full_name.lower():
        out["renamed_from"] = name
    if has_notice:
        out["notes"].append("It has a NOTICE file: carry it along when copying or adapting.")
    return out


# ---------------------------------------------------------------------------
# explain_piece
# ---------------------------------------------------------------------------


def explain_piece(ctx: Context, run: str, piece: str) -> dict:
    """Why a saved run decided what it did for one piece: what `puzzle explain` prints, as data. A run may have found
    private repos, so only the ones known to be public are named. GitHub is asked about the ones the store can't vouch for."""
    root = ctx.cfg.path("runs").resolve()
    folder = root / run if _RUN_ID.fullmatch(run or "") else None
    if folder is None or folder.resolve() != folder or not (folder / "run.json").is_file():
        raise BadRequest("no run with that id in Puzzle's runs folder. Give the folder name of a saved run, not a path "
                         "(runs made with --runs-dir are elsewhere and can't be read here)")
    store = RunStore(folder)
    try:
        plan = store.load("pieces")
        pieces = plan.pieces  # type: ignore[attr-defined]
        scored = store.load("score").pieces if store.has("score") else []  # type: ignore[attr-defined]
        decided = store.load("decide").decisions if store.has("decide") else []  # type: ignore[attr-defined]
        reads = {r.repo_id: r for r in store.load("read").reports} if store.has("read") else {}  # type: ignore[attr-defined]
    except (OSError, ValueError):
        raise BadRequest("that run's files are missing or can't be read") from None
    p = next((x for x in pieces if x.id == piece), None)
    if p is None:
        raise BadRequest(clean(f"no piece with that id in this run; it has {', '.join(x.id for x in pieces[:40])}", 600))
    call = _Call(ctx, "check", dict(ctx.cfg.get("policy") or {}))
    call.notes = []
    made = parse_dt(store.meta().created_at)
    call.fetcher.dated(made.timestamp() if made else 0)
    out: dict[str, Any] = {"piece": p.id, "title": clean(p.title, 200), "size": p.size.value}
    ps = next((x for x in scored if x.piece_id == piece), None)
    d = next((x for x in decided if x.piece_id == piece), None)
    top = ps.scores[:10] if ps else []
    told = d.model_dump_json() if d else ""
    names = {s.repo_id: s.full_name for s in (ps.scores if ps else [])}
    if d:
        names |= {i: n for i, n in ((d.pick_repo_id, d.pick), (d.runner_up_repo_id, d.runner_up)) if i and n}
    with call.running():
        hidden = {i: n for i, n in names.items() if (n in told or any(s.repo_id == i for s in top)) and not _may_be_named(call, i, n)}
    if ps:
        out["candidates"] = [{
            "repo": s.full_name, "total": round(s.total, 3), "eligible": s.eligible,
            "parts": " ".join(f"{x.name}={x.value:.2f}" for x in s.parts),
            "gates_failed": [g.name for g in s.gates if not g.passed], "flags": s.flags} for s in top if s.repo_id not in hidden]
    if d and any(n in told for n in hidden.values()):
        out["decision"] = {"mode": d.mode.value, "reason": "Left out: it names a repo that is private or gone, or that GitHub gave no "
                                                           "answer about. The run's own report has it."}
    elif d:
        d = printable(d, p.language, reads, plan=plan_text(plan))  # runs saved before package checks can hold a stranger's package name
        out["decision"] = {
            "mode": d.mode.value, "pick": d.pick, "runner_up": d.runner_up, "decided_by": d.decided_by,
            "reason": clean(d.reason, 1200), "license": clean(d.license_consequence, 800),
            "rules": [clean(f"{t.rule}: {t.effect}", 300) for t in d.rule_trace]}
    return _clean_all(out | call.ending())


def _may_be_named(call: _Call, repo_id: int, name: str) -> bool:
    """Is it public, as far as the store knows, or does GitHub show a repo by this name to everyone?"""
    try:
        known = call.ctx.db.get_repo(repo_id)
        if (known is None or known.private is None) and valid_full_name(name):
            known = call.ctx.gh.get_repo(name)
        return _is_public(known)
    except (NetError, sqlite3.Error):
        return False
