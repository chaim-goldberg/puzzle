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
  answer Puzzle didn't get is never an answer. `_failure` decides what counts as one, for every
  service; `_Call.judge` turns a yes or no that hinges on a missing one into "unknown".
- Text written by a repo's owner is hostile input. It appears only under `repo_says`, trimmed
  and without control characters; every other string is Puzzle's own words or a validated name.
"""

from __future__ import annotations

import dataclasses
import difflib
import functools
import re
import time
import unicodedata
from collections.abc import Callable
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
from .github import API, GitHub
from .identity import can_depend, install_command, install_target, primary, printable, status_note, why_no_package
from .licenses import classify_spdx, license_modes, obligations
from .llm import LLMLog, available
from .manifests import valid_full_name
from .models import (
    Candidate,
    CandidateScore,
    Decision,
    LicenseClass,
    Mode,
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
from .signals import days_since, superseded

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


_SEARCH = re.compile(r"^https://(?:api\.github\.com/search/repositories|registry\.npmjs\.org/-/v1/search)\?")
_ONE_REPO = re.compile(r"^https://api\.github\.com/(?:repos/[^/?]+/[^/?]+|repositories/\d+)$")


def _as_asked(url: str, resp: Response) -> bool:
    """A search reply lists repos or packages, a repo reply describes one. JSON without that comes from something in between."""
    if not _SEARCH.match(url) and not _ONE_REPO.match(url):
        return True
    try:
        data = resp.json()
        found = data.get("items", data.get("objects")) if _SEARCH.match(url) else [data]
        return isinstance(found, list) and all("package" in x or x["id"] and x["full_name"] for x in found)
    except (ValueError, TypeError, AttributeError, KeyError):
        return False


def _failure(url: str, resp: Response) -> str | None:
    """Why this is no answer, or None. The one place that decides it, for every service: a success that holds what was
    asked for is an answer, and so is "there is none". Whatever else comes back is not, whatever its status."""
    if resp.ok:
        return None if _as_asked(url, resp) else "network"
    body = resp.body[:2000].lower()
    if not _SEARCH.match(url):  # a search that finds nothing says so with an empty list
        if resp.status in (404, 410) or (resp.status == 403 and "too large to list" in body):  # contributors of linux
            return None
        if resp.status == 409 and classify(url) == "core":  # a repo without a commit
            return None
    if resp.status == 429 or (resp.status == 403 and ("rate limit" in body or "abuse" in body
                                                      or resp.headers.get("x-ratelimit-remaining") == "0")):
        return "limit"
    if resp.status == 401:
        return "login"
    return "refused" if resp.status in (403, 422, 451) else "network"


class BudgetFetcher(Fetcher):
    """The shared fetcher (same cache, same rate limits) for one call with a deadline.

    A request that got no answer raises instead of returning an empty result, and is counted in
    `problems`: the stages carry on without it, and the caller is told.
    """

    def __init__(self, base: Fetcher, budget: Budget, gcfg: dict):
        super().__init__(base.db, base.transport, _Gate(base.limiter, budget), base.ttl,  # type: ignore[arg-type]
                         int(gcfg.get("retries", 1)), float(gcfg.get("backoff_seconds", 2)), base.use_cache, base.tag)
        self.budget = budget
        self.problems: list[tuple[str, str, str]] = []  # (why, resource, url) of each request without an answer

    def _retry_delay(self, resp: Response, attempt: int) -> float | None:
        delay = super()._retry_delay(resp, attempt)
        return None if delay is None or delay >= self.budget.left() else delay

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
        except NetError:
            why = "network"
        if why:
            self.problems.append((why, classify(url), url))
            raise NetError(f"no answer ({why})")
        if cut_short(resp):  # what it did find counts, what it didn't is no answer
            self.problems.append(("cut", classify(url), url))
        return resp


class _BudgetLLM:
    """Puzzle's judge under the same deadline (only with mcp.llm)."""

    def __init__(self, inner, budget: Budget):
        self.inner, self.budget = inner, budget
        self.name, self.stats = inner.name, inner.stats

    def complete_json(self, *a: Any, **kw: Any) -> dict:
        return self.budget.run(lambda: self.inner.complete_json(*a, **kw))


_SERVICE = {"deps_dev": "deps.dev", "osv": "OSV", "npm": "npm", "pypi": "PyPI", "crates": "crates.io"}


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
    """A license id we or GitHub know. A manifest may claim any `LicenseRef-<text>`."""
    if spdx is None or spdx == github or spdx in ("NOASSERTION", "OTHER"):
        return spdx
    return spdx if classify_spdx(spdx) != LicenseClass.UNKNOWN and len(spdx) <= 80 else "NOASSERTION"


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
    if not ids:
        older = re.search(r": \+(\d+) older advisories$", line)
        return f"+{older[1]} older advisories" if older else "1 advisory without a known id"
    affects = re.search(r" \[affects [^\]\s]+\]$", line)
    return " / ".join(ids) + (" (affects the current version)" if affects else "")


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


class _Call:
    """The stages' Context for one lookup, with its budget, its policy, what it read and what went wrong."""

    def __init__(self, ctx: Context, part: str, policy: dict):
        mcfg = ctx.cfg.get("mcp") or {}
        self.use_llm = bool(mcfg.get("llm", False))
        self.budget = Budget(float(mcfg.get("time_budget_seconds", 45)))
        self.text_chars = int(mcfg.get("repo_text_chars", 160))
        cfg = deep_merge(ctx.cfg, mcfg.get(part) or {})
        cfg = Config(deep_merge(cfg, {"policy": policy, "score": {"llm_fit": self.use_llm}}))
        self.fetcher = BudgetFetcher(ctx.fetcher, self.budget, cfg.get("github") or {})
        self.ctx = dataclasses.replace(ctx, cfg=cfg, fetcher=self.fetcher, gh=GitHub(self.fetcher, ctx.db, ctx.gh.per_page),
                                       llm=_BudgetLLM(ctx.llm, self.budget), llm_log=LLMLog())
        self.policy = policy
        self.started = now_iso()
        self.notes: list[str] = []
        ours = str(policy.get("project_license") or "")
        if classify_spdx(ours) == LicenseClass.UNKNOWN and ours.lower() not in _CLOSED:
            self.notes.append(f"Puzzle doesn't know the project license {ours}: only what suits any published project counts as allowed.")
        self.reads: dict[int, ReadReport] = {}  # repos whose files were read
        self.said: dict[int, dict[str, str]] = {}  # their owners' own words
        self.gaps: dict[int, str] = {}  # repo id -> what got no answer when it was read

    @property
    def complete(self) -> bool:
        return not self.fetcher.problems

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
            }.get(why, f"{n} request(s) to {where} failed."))
        return out

    def read(self, piece: Piece, s: CandidateScore) -> tuple[ReadReport, ReadReport]:
        """Read one repo and remember what got no answer. -> (the report, the report without its owner's words)"""
        before = len(self.fetcher.problems)
        try:
            raw = read_repo(self.ctx, s.full_name, repo_id=s.repo_id)
        except Exception:  # noqa: BLE001 - as in the read stage: one repo never ends the call
            raw = ReadReport(repo_id=s.repo_id, full_name=s.full_name, errors=["read failed"])
        rep, self.said[s.repo_id] = quarantine(raw, self.ctx.db.get_repo(s.repo_id))
        if any(e.startswith(("read failed", "repo not found", "tree")) for e in raw.errors):
            self.gaps[s.repo_id] = "its files could not be read"
            if len(self.fetcher.problems) == before:  # an answer came, but not one that could be used
                self.fetcher.problems.append(("network", "core", s.full_name))
        else:
            self.reads[s.repo_id] = rep
            lost = _services(self.fetcher.problems[before:])
            if lost and not can_depend(piece.language, s.full_name, rep):
                self.gaps[s.repo_id] = f"its package could not be checked ({lost} gave no answer)"
        return raw, rep

    def judge(self, piece: Piece, s: CandidateScore) -> Verdict:
        """The decide stage's rules for one candidate, except that a question without an answer is neither a yes nor a no."""
        rep = self.reads.get(s.repo_id)
        gap = self.gaps.get(s.repo_id) or (None if rep else "it was not read")
        floor_ratio = float(self.ctx.cfg.get_path("score.floor_mode_ratio", 0.25))
        modes, why = allowed_modes_for(
            s, rep, self.policy, piece=piece, floor_ratio=floor_ratio,
            min_license_confidence=float(self.ctx.cfg.get_path("decide.min_license_confidence", 0.6)))
        if gap and rep:
            why = why.replace(f"Depend is off: {why_no_package(piece.language, rep)}.", f"Depend is unknown: {gap}.")
        # the scoring stage takes modes away without a word in `why`: say it here
        limits = score_restrictions(s, floor_ratio)
        if "other-language" in s.flags:
            limits[Mode.COPY] = "it is written in another language, so port it (adapt) or study it"
        why += "".join(f" {m.value.capitalize()} is off: {reason}." for m, reason in limits.items()
                       if m not in modes and reason not in why)
        blocked = [g.name for g in s.gates if g.hard and not g.passed] + _held(piece, s, rep)
        if blocked and Mode.DEPEND in modes:
            modes.remove(Mode.DEPEND)
        off = f" Depend is off: {', '.join(_BLOCK_WORDS.get(b, b) for b in blocked)}." if blocked else ""
        lic = rep.license if rep else None
        licensed, _ = license_modes(license_class_of(s, rep), self.policy, lic.spdx if lic else None)
        unknown = gap if gap and Mode.DEPEND in licensed and Mode.DEPEND not in limits and not blocked else None
        if rep is None:  # GitHub's license label alone allows nothing
            return Verdict([Mode.REFERENCE], f"Nothing is proven: {gap}; check_repo reads it.{off}", unknown)
        return Verdict(modes, why + off, unknown)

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
    c, pieces = call.ctx, PieceSet(plan_title=PIECE_ID, pieces=[piece])

    found = search(c, pieces)
    for ps in found.pieces:  # whichever way a private repo came in (a package's link, a fork's original), it goes here
        ps.candidates = [x for x in ps.candidates if _is_public(c.db.get_repo(x.repo_id))]
    # Ranking needs no requests, so rank, read the top few (license file, package, deprecation) and
    # only then spend what is left of the budget on contributors, releases and dependents.
    quick = score(_without_deep_checks(c), pieces, found).pieces[0].scores
    for s in [s for s in quick if s.eligible][:int(c.cfg.get_path("read.top_n", 3))]:
        call.read(piece, s)
    scores = score(c, pieces, found)
    decision = call.decide(piece, pieces, scores)

    ranked = [s for s in scores.pieces[0].scores if s.eligible]
    shown = ranked[:int(mcfg.get("candidates", 5))]
    shown += [s for s in ranked if s.full_name in (decision.pick, decision.runner_up) and s not in shown]
    pick = next((s for s in ranked if s.full_name == decision.pick), None)
    above = ranked[:ranked.index(pick)] if pick else ranked
    # the best repo Puzzle can't vouch for, if it ranks above the pick: a lead to check, never a suggestion
    lead = next(((s.full_name, why) for s in above if call.clears_the_bar(s) and (why := call.judge(piece, s).unknown)), None)

    suggestion: dict[str, Any] = {"mode": decision.mode.value, "pick": decision.pick}
    suggestion["why"] = "; ".join(t.effect for t in decision.rule_trace if not t.rule.startswith("llm"))
    if decision.mode == Mode.BUILD and (lead or not call.complete):  # "build it" needs every answer
        suggestion["mode"] = "unknown"
        suggestion["why"] = (f"{lead[0]} looks right, but {lead[1]}. Ask check_repo about it before using it." if lead else
                             "Nothing found is good enough, but part of the evidence is missing (see notes), so this is no "
                             "reason to build.")
    elif decision.mode == Mode.BUILD:
        call.notes.append("Before building it yourself, try other words: GitHub only finds repos whose name, "
                          "description or topics hold every word of a query.")
    elif lead:
        suggestion["why"] += f". {lead[0]} ranks higher, but {lead[1]}: ask check_repo if you prefer it"
    if pick:
        suggestion |= {"install": decision.install_hint, "install_note": decision.install_note, "runner_up": decision.runner_up,
                       "risks": risks_for(pick, call.reads.get(pick.repo_id), decision.mode, policy, piece.language)}
    if decision.decided_by != "rules":
        suggestion["judge_says"] = clean(decision.reason, 400)  # an LLM's words, written after reading the repos

    return _clean_all({
        "suggestion": suggestion,
        "candidates": [_candidate(call, piece, s, len(ranked)) for s in shown],
        "searched": [_plain(q) for q in (piece.queries.short, *piece.queries.alternates)],
        "judged_for": judged_for,
        "complete": call.complete,
        "notes": call.all_notes(),
    })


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
    c = call.ctx

    try:
        raw = c.fetcher.get_json(f"{API}/repos/{name}", cache_kind="repo")
        if raw and raw.get("private") is not False:
            c.db.execute("UPDATE repos SET private=1 WHERE id=?", (raw["id"],))  # it may have been public when it was stored
            raw = None
        if raw is None:
            return {"repo": name, "found": False, "complete": True,
                    "notes": ["No public GitHub repo has this name. Check the spelling: a package or repo that does "
                              "not exist may be a made-up or look-alike name."]}
        facts = c.gh.get_repo(name)  # the same response, from the cache
    except NetError:
        facts = c.db.find_repo(name)
        facts = facts if _is_public(facts) else None
        if facts:
            call.notes.append(f"GitHub gave no answer; the repo facts are the ones stored on {facts.fetched_at[:10]}.")
    if facts is None:
        return {"repo": name, "found": None, "complete": False, "notes": call.all_notes()}

    piece = Piece(id=PIECE_ID, title=facts.name, size=SizeClass.SMALL_FOCUSED, language=facts.language,
                  queries=QuerySet(short=facts.name))
    cand = Candidate(repo_id=facts.id, full_name=facts.full_name, rank=1, fused_score=1.0)
    s = score(c, PieceSet(plan_title=PIECE_ID, pieces=[piece]), SearchResult(
        strategy_set="none", pieces=[PieceSearch(piece_id=PIECE_ID, strategies=[], candidates=[cand])])).pieces[0].scores[0]
    raw_rep, rep = call.read(piece, s)
    has_notice = bool(raw_rep.license and "NOTICE file" in raw_rep.license.notes)
    if not call.complete:
        # a star sample cut short would pass for a full one until its fact expires
        c.db.execute("DELETE FROM facts WHERE repo_id=? AND key='star_sample_v2' AND fetched_at>=?", (facts.id, call.started))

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
    note = status_note(package) if package else call.gaps.get(facts.id) or why_no_package(facts.language, rep)
    lic = rep.license
    fork_of = (c.db.get_fact(facts.id, "fork_source") or c.db.get_fact(facts.id, "fork_parent") or {}).get("full_name")
    pushed = days_since(facts.pushed_at, datetime.now(UTC))
    out: dict[str, Any] = {
        "repo": facts.full_name, "url": f"https://github.com/{facts.full_name}", "found": True,
        "depend": depend, "copy": "yes" if Mode.COPY in v.modes else "no", "care_because": care, "why": v.why,
        "modes": [m.value for m in v.modes], "judged_for": judged_for,
        "license": {"spdx": (lic.spdx if lic else facts.license_spdx) or "none", "class": s.license_class.value,
                    "source": "github-repo-field", "confidence": 0.8}
        if lic is None else {"spdx": lic.spdx or "none", "class": lic.license_class.value, "source": lic.source,
                             "confidence": round(lic.confidence, 2)},
        "status": {"archived": facts.archived, "fork_of": fork_of if facts.is_fork else None,
                   "last_push": f"{(facts.pushed_at or '')[:10]}, {pushed:.0f}d ago" if pushed is not None else None,
                   "registry": rep.registry},
        "stars": facts.stars, "health": _detail(s, "health"), "adoption": _detail(s, "adoption"),
        "authenticity": _detail(s, "authenticity"), "flags": flags, "advisories": rep.vulns,
        "packages": {eco: i.name for eco, i in primary(rep).items()}, "install": install_command(package, rep) if depend in ("yes", "with care") else None, "install_note": note,
        "obligations": {m.value: obligations(lic.spdx if lic else facts.license_spdx, m)
                        for m in v.modes if m != Mode.REFERENCE},
        "repo_says": _says(call, description=facts.description, readme_notice=superseded(rep.readme_excerpt[:600]),
                           **call.said[facts.id]),
        "complete": call.complete, "notes": call.all_notes(),
    }
    if name.lower() != facts.full_name.lower():
        out["renamed_from"] = name
    if has_notice:
        out["notes"].append("It has a NOTICE file: carry it along when copying or adapting.")
    return _clean_all(out)


# ---------------------------------------------------------------------------
# explain_piece
# ---------------------------------------------------------------------------


def explain_piece(cfg: Config, run: str, piece: str, db: Database | None = None) -> dict:
    """Why a saved run decided what it did for one piece: what `puzzle explain` prints, as data. A run may have found
    private repos: the ones the store knows to be private are left out."""
    root = cfg.path("runs").resolve()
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
    out: dict[str, Any] = {"piece": p.id, "title": clean(p.title, 200), "size": p.size.value}
    ps = next((x for x in scored if x.piece_id == piece), None)
    d = next((x for x in decided if x.piece_id == piece), None)
    seen = {s.repo_id: s.full_name for s in (ps.scores if ps else [])}
    if d:
        seen |= {i: n for i, n in ((d.pick_repo_id, d.pick), (d.runner_up_repo_id, d.runner_up)) if i and n}
    hidden = {i: n for i, n in seen.items() if db and (r := db.get_repo(i)) and r.private}
    if ps:
        out["candidates"] = [{
            "repo": s.full_name, "total": round(s.total, 3), "eligible": s.eligible,
            "parts": " ".join(f"{x.name}={x.value:.2f}" for x in s.parts),
            "gates_failed": [g.name for g in s.gates if not g.passed], "flags": s.flags} for s in ps.scores[:10] if s.repo_id not in hidden]
    if d and any(n in d.model_dump_json() for n in hidden.values()):
        out["decision"] = {"mode": d.mode.value, "reason": "Left out: it names a private repo. The run's own report has it."}
    elif d:
        d = printable(d, p.language, reads, plan=plan_text(plan))  # runs saved before package checks can hold a stranger's package name
        out["decision"] = {
            "mode": d.mode.value, "pick": d.pick, "runner_up": d.runner_up, "decided_by": d.decided_by,
            "reason": clean(d.reason, 1200), "license": clean(d.license_consequence, 800),
            "rules": [clean(f"{t.rule}: {t.effect}", 300) for t in d.rule_trace]}
    return _clean_all(out)
