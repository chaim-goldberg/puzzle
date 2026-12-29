"""Held-out exam: grade Puzzle on pieces nobody can tune to, and publish totals only.

The exam file is written by someone else and lives in a git-ignored folder. This module never
prints or publishes anything that identifies a piece. The split:

  beside the exam file (private)       runs/<stamp>-<label>/     run folders, state.json, log.txt
                                       results/<stamp>-<label>.json   one row per piece
                                       store/puzzle.sqlite       the evidence store of exam runs
                                       store/answers.sqlite      ids of the repos the exam names
                                       sandbox/                  clones made while reading
  <paths.evals>/exam/ (published)      SEAL.json                 SHA-256 of the exam, and counts
                                       <stamp>-<label>.json/.md  aggregate scores

The answers get their own store so the one the pipeline reads has never looked them up. Both
share the normal store's rate-limit files: GitHub's limits are per login, not per file.

Outcomes, per piece:
  answers piece   pick | acceptable | trap | built | not-found | gated | outranked | decided-away
                  (runeval.grade_piece decides; `built` = Puzzle said build although a good repo
                  exists, and `lost_at` keeps the stage that lost it)
  build piece     right-build | reference-only | forced-pick | trap
  any             error: the piece has no gradable result. It stays in every denominator.

A run never turns into a rules-only run on its own. Puzzle's stages fall back to rules when the LLM
fails, which would grade the rules and call it the LLM. So: the LLM must answer a tiny call before the
run starts; a stage with a failed call is run again; if the LLM (or GitHub) is really down the run stops
and `--resume` goes on from the last finished stage; if only one piece's call keeps failing, that piece
is an error.
"""

from __future__ import annotations

import contextlib
import hashlib
import json
import logging
import math
import re
import subprocess
import threading
import time
import traceback
from collections import Counter, defaultdict
from collections.abc import Callable, Iterable
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path
from typing import Annotated, Any, Literal

import typer
import yaml
from pydantic import BaseModel, BeforeValidator, ConfigDict, Field, ValidationError

from . import pipeline
from .config import PROJECT_ROOT, Config, deep_merge, main_checkout, rel_path
from .context import Context, make_context
from .decompose import clean_topic, normalize_language
from .evaluate import blind_queries, fused_rank, load_fixture
from .llm import CachedLLM, LLMUnavailable, available
from .models import CallStats, Mode, Piece, PieceSet, QuerySet, SearchResult, SizeClass, now_iso
from .net import Response, classify
from .runeval import grade_piece
from .runstore import RunStore
from .search.queries import STOPWORDS

DEV_SET = PROJECT_ROOT / "tests" / "fixtures" / "testset.yaml"
STAGES = ("pieces", "search", "score", "read", "decide", "verify")
TEMPFAIL = 75  # exit code of a run that stopped and can be resumed (sysexits EX_TEMPFAIL)
CORRECT = {"pick", "acceptable", "right-build"}
WRONG_ANSWER = ["not-found", "gated", "outranked", "decided-away", "built", "trap"]
WRONG_BUILD = ["reference-only", "forced-pick", "trap"]
LLM, GITHUB = "LLM", "GitHub"


class ExamError(RuntimeError):
    """A refusal. Its message is printed, so it never names a piece, a repo or a plan."""


class ExamStopped(BaseException):
    """The LLM or GitHub stopped answering. Not an Exception on purpose: the stages catch those and
    fall back, which is right for a user's run and wrong for a measurement."""

    def __init__(self, who: str, message: str):
        super().__init__(message)
        self.who = who


# ---------------------------------------------------------------------------
# The exam file
# ---------------------------------------------------------------------------

# ids become file names, repo names become URLs
Slug = Annotated[str, BeforeValidator(str), Field(pattern=r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")]
RepoName = Annotated[str, Field(pattern=r"^[A-Za-z0-9][A-Za-z0-9-]*/[A-Za-z0-9._-]+$")]
Text = Annotated[str, Field(min_length=1)]
LABELS = ("project-fact", "objective", "ai-pick", "person")


class ExamPlan(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: Text
    language: str | None = None


class ExamPiece(BaseModel):
    model_config = ConfigDict(extra="forbid")  # catches typos, and queries: Puzzle writes its own
    id: Slug
    plan: Slug
    title: Text
    size: SizeClass
    language: str | None = None
    language_strict: bool | None = None
    answers: list[RepoName] = []
    acceptable: list[RepoName] = []
    avoid: list[RepoName] = []
    build: bool = False
    label: Literal["project-fact", "objective", "ai-pick", "person"]
    evidence: Text


class Exam(BaseModel):
    model_config = ConfigDict(extra="forbid")
    version: Literal[1]
    plans: dict[Slug, ExamPlan]
    pieces: list[ExamPiece] = Field(min_length=1)

    def language(self, p: ExamPiece) -> str | None:
        return normalize_language(p.language if "language" in p.model_fields_set else self.plans[p.plan].language)

    def repo_names(self) -> list[str]:
        return sorted({n for p in self.pieces for n in [*p.answers, *p.acceptable, *p.avoid]}, key=str.lower)


Problem = tuple[str, str]  # (kind: safe to print, detail: private)


def _shape_problem(err: dict) -> Problem:
    """A pydantic error as (kind, detail). Keys and values come from the file, so only known field names are safe."""
    loc = err["loc"]
    model, at = {"pieces": (ExamPiece, 2), "plans": (ExamPlan, 2)}.get(str(loc[0]) if loc else "", (Exam, 0))
    if len(loc) <= at:
        model, at = Exam, 0
    name = str(loc[at]) if loc else ""
    what = {ExamPiece: "piece ", ExamPlan: "plan "}.get(model, "")
    if name == "[key]":
        kind = "plan id"
    elif name in model.model_fields:
        kind = f"{what}{name}"
    else:
        kind = "unknown field" if err["type"] == "extra_forbidden" else "file layout"
    return f"{kind}: {err['type'].replace('_', ' ')}", f"{'.'.join(map(str, loc))}: {err['msg']}"


def load_exam(path: Path) -> tuple[Exam | None, str, list[Problem]]:
    """(exam or None, SHA-256 of the file's bytes, what is wrong with its shape)."""
    try:
        raw = path.read_bytes()
    except OSError as e:
        raise ExamError(f"can't read the exam file ({type(e).__name__})") from None
    sha = hashlib.sha256(raw).hexdigest()
    try:
        data = yaml.safe_load(raw)
    except (yaml.YAMLError, UnicodeDecodeError) as e:
        mark = getattr(e, "problem_mark", None)
        raise ExamError("the exam is not valid YAML" + (f" (line {mark.line + 1})" if mark else "")) from None
    try:
        return Exam.model_validate(data), sha, []
    except ValidationError as e:
        return None, sha, [_shape_problem(dict(err)) for err in e.errors()]


def content_problems(exam: Exam) -> list[Problem]:
    out: list[Problem] = []
    for kind, ids in (("piece", [p.id for p in exam.pieces]), ("plan", list(exam.plans))):
        # case-insensitively: they name folders
        out += [(f"repeated {kind} id", i) for i, n in Counter(x.lower() for x in ids).items() if n > 1]
    for p in exam.pieces:
        if p.plan not in exam.plans:
            out.append(("unknown plan", f"{p.id}: {p.plan}"))
        if p.answers and p.build:
            out.append(("both answers and build", p.id))
        if not p.answers and not p.build:
            out.append(("neither answers nor build", p.id))
        if p.acceptable and p.build:  # it would never be graded
            out.append(("acceptable on a build piece", p.id))
    return out


def repo_problems(exam: Exam, ids: dict[str, int | None], dev_names: Iterable[str], dev_ids: set[int]) -> list[Problem]:
    """Checks that need GitHub's numeric ids: a renamed repo is the same repo."""
    out: list[Problem] = [("repo not found", n) for n, i in ids.items() if i is None]
    dev = {n.lower() for n in dev_names}
    out += [("also in the dev set", n) for n, i in ids.items() if n.lower() in dev or i in dev_ids]
    for p in exam.pieces:
        good = {ids[n] for n in [*p.answers, *p.acceptable]} - {None}
        if good & {ids[n] for n in p.avoid}:
            out.append(("answer is also on the avoid list", p.id))
    return out


# ---------------------------------------------------------------------------
# Where things go
# ---------------------------------------------------------------------------


def git_ignores(path: Path) -> bool:
    """Would git leave this path out of a commit? Outside a repo the answer is no: nothing protects it."""
    path = path.resolve()
    base = next(p for p in path.parents if p.is_dir())
    return subprocess.run(["git", "-C", str(base), "check-ignore", "-q", "--", str(path)],
                          capture_output=True).returncode == 0


def require_private(exam_path: Path) -> Path:
    """The exam's folder, once git is known to ignore the exam and everything we will write beside it."""
    folder = exam_path.resolve().parent
    for p in [exam_path, *(folder / x for x in ("runs/x", "results/x", "store/x", "sandbox/x", "error.txt", "seal-problems.txt"))]:
        if not git_ignores(p):
            raise ExamError("git does not ignore the exam file and the folders beside it, so they could be "
                            "published. Keep the exam under private/.")
    return folder


def published_dir(cfg: Config) -> Path:
    return cfg.path("evals") / "exam"


def open_context(cfg: Config, folder: Path, store: str = "puzzle.sqlite", **kw: Any) -> Context:
    """A context whose store and clones live with the exam, on the shared request budget."""
    own = Config(deep_merge(cfg, {"paths": {"db": str(folder / "store" / store), "sandbox": str(folder / "sandbox"),
                                            "runs": str(folder / "runs")}}))
    return make_context(own, limiter_dir=cfg.path("db").parent, **kw)


def write_json(path: Path, obj: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(obj, indent=1, default=str) + "\n")
    tmp.replace(path)


@contextlib.contextmanager
def private_logs(path: Path):
    """Send the package's warnings (they name pieces and repos) to a file instead of stderr."""
    log = logging.getLogger("puzzle")
    path.parent.mkdir(parents=True, exist_ok=True)
    handler, propagate = logging.FileHandler(path, encoding="utf-8"), log.propagate
    log.addHandler(handler)
    log.propagate = False
    try:
        yield
    finally:
        log.removeHandler(handler)
        log.propagate = propagate
        handler.close()


# ---------------------------------------------------------------------------
# Outages
# ---------------------------------------------------------------------------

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
        ctx.fetcher._trackers.stack = _ById(ctx.fetcher._trackers.stack)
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


class _ById(list):
    """Fetcher.track() takes its counter off the stack with list.remove, which compares by value, so a stage
    that fetches nothing can remove its caller's equal counter and crash. By identity, until net.py does it."""

    def remove(self, x: Any) -> None:
        del self[next(i for i, y in enumerate(self) if y is x)]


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


# ---------------------------------------------------------------------------
# seal
# ---------------------------------------------------------------------------


def _resolve(ctx: Context, names: Iterable[str]) -> dict[str, int | None]:
    return {n: ctx.gh.resolve_id(n) for n in names}


def seal_exam(cfg: Config, exam_path: Path, dev_set: Path = DEV_SET, **ctx_kw: Any) -> dict:
    """Validate the exam and write SEAL.json. Never replaces the seal of a different exam."""
    folder = require_private(exam_path)
    exam, sha, problems = load_exam(exam_path)
    seal_file = published_dir(cfg) / "SEAL.json"
    if seal_file.exists():
        old = json.loads(seal_file.read_text())
        if old["sha256"] == sha:
            return old
        raise ExamError("a different exam is already sealed. A seal that can be replaced proves nothing: to start "
                        "a new exam, delete SEAL.json in its own commit first.")
    if exam:
        problems = content_problems(exam)
    if exam and not problems:
        dev = [n for e in load_fixture(dev_set)["pieces"] for n in [*(e.get("answers") or []), *(e.get("acceptable") or [])]]
        ctx = open_context(cfg, folder, "answers.sqlite", **{**ctx_kw, "llm_backend": "none"})
        try:
            Guard(ctx, int(cfg.get_path("exam.stop_after_failures", 3)))
            problems = repo_problems(exam, _resolve(ctx, exam.repo_names()), dev,
                                     {i for i in _resolve(ctx, dev).values() if i})
        finally:
            ctx.close()
    details = folder / "seal-problems.txt"
    if problems or not exam:
        details.write_text("".join(f"{kind}: {detail}\n" for kind, detail in problems))
        kinds = ", ".join(f"{n} x {kind}" for kind, n in Counter(k for k, _ in problems).items())
        raise ExamError(f"not sealed: {kinds}. Which ones: {details.name}, beside the exam file.")
    details.unlink(missing_ok=True)
    sizes, labels = Counter(p.size.value for p in exam.pieces), Counter(p.label for p in exam.pieces)
    seal = {"version": exam.version, "sha256": sha, "sealed_at": now_iso(), "pieces": len(exam.pieces),
            "plans": len(exam.plans), "by_size": {s.value: sizes[s.value] for s in SizeClass if sizes[s.value]},
            "by_label": {x: labels[x] for x in LABELS if labels[x]},
            "build": sum(p.build for p in exam.pieces), "traps": sum(bool(p.avoid) for p in exam.pieces)}
    write_json(seal_file, seal)
    return seal


# ---------------------------------------------------------------------------
# Queries without an LLM
# ---------------------------------------------------------------------------

_VERBS = {"add", "build", "calculate", "check", "compute", "connect", "convert", "create", "detect", "display", "do",
          "draw", "export", "extract", "find", "format", "generate", "get", "give", "handle", "import", "keep", "let",
          "load", "make", "manage", "match", "parse", "play", "provide", "read", "render", "run", "save", "send",
          "show", "store", "support", "sync", "take", "tell", "track", "turn", "validate", "watch", "write"}


def mechanical_queries(title: str, language: str | None, strict: bool | None) -> QuerySet:
    """Queries by rule, from the title alone.

    Drop stop words and a leading verb ("Parse bobbin winder logs" -> bobbin, winder, logs). The first two
    words left are the short query, each later pair of neighbours is an alternate, the first pair is
    the topic. `language_strict` is off unless the exam sets it, as in a hand-written pieces file.
    """
    raw = [w.strip(".") for w in re.findall(r"[a-z0-9][a-z0-9+#.]*", title.lower())]
    words = [w for w in raw if w not in STOPWORDS]
    if len(words) > 1 and words[0] in _VERBS:
        words = words[1:]
    if not words or (len(words) == 1 and words[0] in _VERBS):
        words = raw[:3] or [title.strip()]
    pairs = [" ".join(words[i:i + 2]) for i in range(max(1, len(words) - 1))]
    return QuerySet(short=pairs[0], alternates=pairs[1:5], long=" ".join(words[:6]) if len(words) > 2 else None,
                    topics=[clean_topic(pairs[0])], language=language, language_strict=bool(strict and language))


# ---------------------------------------------------------------------------
# run
# ---------------------------------------------------------------------------


def _git(*args: str) -> str:
    p = subprocess.run(["git", "-C", str(PROJECT_ROOT), *args], capture_output=True, text=True)
    return p.stdout.strip() if p.returncode == 0 else "unknown"


def _digest(obj: Any) -> str:
    return hashlib.sha256(json.dumps(obj, sort_keys=True, default=str).encode()).hexdigest()


def setup_facts(cfg: Config, sha: str, *, search_only: bool, no_llm: bool, backend: str) -> dict:
    """What is being measured. Same facts = the same measurement, so a run may be resumed."""
    src = Path(__file__).parent
    return {
        "exam_sha256": sha,
        "mode": "search-only" if search_only else "full",
        "graded_by": "rules" if no_llm else "llm",
        "llm": None if no_llm else {"backend": backend, "model": cfg.get_path("llm.model"),
                                    "fast_model": cfg.get_path("llm.fast_model")},
        # paths and the exam's own reporting settings don't change what Puzzle does
        "config_sha256": _digest({k: v for k, v in cfg.items() if k not in ("paths", "exam")}),
        "code_sha256": _digest({str(f.relative_to(src)): f.read_text() for f in sorted(src.rglob("*.py"))}),
    }


class ExamRun:
    """One labelled run: its folder, its state, and the stages it still has to do.

    A plan is one unit of work. If a stage raises on a plan, the plan is split and every piece runs as
    its own unit (cheap: answers and responses are cached), so only the culprit ends as an error.
    """

    def __init__(self, folder: Path, exam: Exam, state: dict, ctx: Context, guard: Guard):
        self.dir, self.exam, self.state, self.ctx, self.guard = folder, exam, state, ctx, guard
        self.search_only = state["mode"] == "search-only"
        self.no_llm = state["graded_by"] == "rules"
        self.log = logging.getLogger("puzzle.exam")

    def save(self) -> None:
        write_json(self.dir / "state.json", self.state)

    def unit(self, name: str) -> dict:
        return self.state["units"].setdefault(name, {"stages": [], "status": "open"})

    # -- doing -----------------------------------------------------------------

    def run_plan(self, plan: str) -> None:
        pieces = [p for p in self.exam.pieces if p.plan == plan]
        if pieces and not self._run_unit(plan, pieces):
            for p in pieces:
                self._run_unit(f"{plan}--{p.id}", [p])

    def _run_unit(self, name: str, pieces: list[ExamPiece]) -> bool:
        """False if the unit has to be split."""
        unit, store, stage = self.unit(name), RunStore(self.dir / name), STAGES[0]
        if unit["status"] == "open":
            store.dir.mkdir(parents=True, exist_ok=True)
            try:
                for stage in STAGES[:2] if self.search_only else STAGES:
                    if stage not in unit["stages"]:
                        self._run_stage(store, stage, pieces)
                        unit["stages"].append(stage)
                        self.save()
                unit["status"] = "done"
            except Exception as e:  # noqa: BLE001 - whatever broke, the other pieces still count
                self.log.warning("%s failed at %s\n%s", name, stage, traceback.format_exc())
                unit["status"] = "split" if len(pieces) > 1 else "error"
                if len(pieces) == 1:
                    self.state["errors"][pieces[0].id] = f"{stage}: {type(e).__name__}: {e}"[:500]
            self.save()
        return unit["status"] != "split"

    def _stage(self, store: RunStore, stage: str, pieces: list[ExamPiece]) -> None:
        if stage == "pieces":
            self._write_pieces(store, pieces)
        elif not store.load("pieces").pieces:  # type: ignore[attr-defined]
            pass  # no piece of this plan got its queries
        elif stage == "decide":
            pipeline.stage_decide(self.ctx, store, False if self.no_llm else None)
        else:
            getattr(pipeline, f"stage_{stage}")(self.ctx, store)

    def _run_stage(self, store: RunStore, stage: str, pieces: list[ExamPiece]) -> None:
        """Run a stage; if a call in it failed, run it once more (only what failed is asked again)."""
        self.ctx.fetcher.tag = f"exam:{self.dir.name}:{store.run_id}:{stage}"
        failed: list[tuple[str, str]] = []
        for _ in range(2):
            raised: LLMUnavailable | None = None
            seen = len(self.guard.failures)
            with self._metered():
                try:
                    self._stage(store, stage, pieces)
                except LLMUnavailable as e:
                    raised = e
            failed = self.guard.failures[seen:]
            if not failed and not raised:
                return
        for who in sorted({w for w, _ in failed} | ({LLM} if raised else set())):
            if why := self.guard.outage(who):
                raise ExamStopped(who, why)
        # It answers other questions, so this is about the piece. Its rules-only result is not the LLM's.
        for who, what in failed:
            self.state["unanswered"][who] = self.state["unanswered"].get(who, 0) + 1
            for p in pieces:
                if who == LLM and what in (f"fit-{p.id}", f"decide-{p.id}"):
                    self.state["errors"][p.id] = f"{stage}: the LLM failed twice on this piece"
        if raised:
            raise raised

    @contextlib.contextmanager
    def _metered(self):
        """Add the block's requests, calls, failures and seconds to the run's cost, also when it is cut off."""
        llm, web = self.ctx.llm.stats.model_copy(), self.ctx.fetcher.total.model_copy()
        t0, seen = time.monotonic(), len(self.guard.failures)
        try:
            yield
        finally:
            def grown(now: CallStats, then: CallStats, keep: Callable[[str], bool]) -> CallStats:
                return CallStats(**{k: getattr(now, k) - getattr(then, k) for k in CallStats.model_fields if keep(k)})

            spent = grown(self.ctx.fetcher.total, web, lambda k: k != "seconds").add(
                grown(self.ctx.llm.stats, llm, lambda k: k.startswith("llm_")))
            spent.seconds = time.monotonic() - t0
            self.state["cost"] = CallStats(**self.state["cost"]).add(spent).model_dump()
            self.state["llm_cached"] += self.ctx.llm.stats.cached_calls - llm.cached_calls
            for who, _ in self.guard.failures[seen:]:
                self.state["failed"][who] = self.state["failed"].get(who, 0) + 1
            self.save()

    def _write_pieces(self, store: RunStore, pieces: list[ExamPiece]) -> None:
        plan_title = self.exam.plans[pieces[0].plan].title

        def one(p: ExamPiece) -> Piece | str:
            lang = self.exam.language(p)
            piece = Piece(id=p.id, title=p.title, size=p.size, language=lang,
                          queries=mechanical_queries(p.title, lang, p.language_strict))
            if self.no_llm:
                return piece
            try:
                qs = blind_queries(self.ctx, piece, plan_title)
                if not qs.short:
                    raise ValueError("empty short query")
            except Exception as e:  # noqa: BLE001 - no answer, or a malformed one
                return f"queries: {type(e).__name__}: {e}"[:500]
            if p.language_strict is not None:
                qs.language_strict = p.language_strict and bool(lang)
            piece.queries = qs
            return piece

        with ThreadPoolExecutor(max_workers=max(1, int(self.ctx.cfg.get_path("llm.max_parallel", 4)))) as ex:
            got = dict(zip([p.id for p in pieces], ex.map(one, pieces), strict=True))
        for pid, result in got.items():
            self.state["errors"].pop(pid, None)
            if isinstance(result, str):
                self.state["errors"][pid] = result
        store.save("pieces", PieceSet(plan_title=plan_title, pieces=[p for p in got.values() if isinstance(p, Piece)],
                                      source="exam:rules" if self.no_llm else "exam:llm"))

    # -- grading ---------------------------------------------------------------

    def rows(self, ids: dict[str, int]) -> list[dict]:
        return [self._grade(p, ids) for p in self.exam.pieces]

    def _grade(self, p: ExamPiece, ids: dict[str, int]) -> dict:
        row: dict[str, Any] = {"piece": p.id, "plan": p.plan, "size": p.size.value, "label": p.label,
                               "kind": "build" if p.build else "known answer", "trap": bool(p.avoid),
                               "outcome": "error", "correct": False}
        if p.id in self.state["errors"]:
            return {**row, "error": self.state["errors"][p.id]}
        split = self.unit(p.plan)["status"] == "split"
        store = RunStore(self.dir / (f"{p.plan}--{p.id}" if split else p.plan))

        def part(result: Any, field: str) -> Any:
            return next((x for x in getattr(result, field) if x.piece_id == p.id), None)

        good, ok, avoid = ({ids[n] for n in names} for names in (p.answers, p.acceptable, p.avoid))
        # the rank before escalation: what --search-only measures too
        first = store.file(pipeline.FIRST_PASS)
        found = SearchResult.model_validate_json(first.read_text()) if first.exists() else store.load("search")
        first_pass = part(found, "pieces")
        if first_pass is None:
            return {**row, "error": "search: no result for this piece"}
        if not p.build:
            row["first_rank"] = fused_rank(first_pass, good)
        if self.search_only:
            if p.build:
                return {**row, "outcome": "not graded", "correct": None}
            rank = row["first_rank"]
            top = next((k for k in (1, 5, 10) if rank and rank <= k), None)
            return {**row, "outcome": f"top-{top}" if top else "missed", "correct": bool(rank and rank <= 5)}

        d = part(store.load("decide"), "decisions")
        if d is None:
            return {**row, "error": "decide: no decision for this piece"}
        row |= {"mode": d.mode.value, "pick": d.pick, "decided_by": d.decided_by}
        if p.build:
            row["outcome"] = {Mode.BUILD: "right-build", Mode.REFERENCE: "reference-only"}.get(d.mode, "forced-pick")
        else:
            row |= grade_piece(part(store.load("search"), "pieces"), part(store.load("score"), "pieces"), d, good, ok)
            if d.mode == Mode.BUILD:
                row |= {"outcome": "built", "lost_at": row["outcome"]}
        if d.pick_repo_id in avoid and d.mode != Mode.REFERENCE:
            row["outcome"] = "trap"
        row["correct"] = row["outcome"] in CORRECT
        return row


def _find_run(runs: Path, label: str) -> Path | None:
    # names are <15-char stamp>-<label>
    dirs = sorted(d for d in runs.glob(f"*-{label}") if d.name[16:] == label and (d / "state.json").exists())
    return dirs[-1] if dirs else None


def _check_same_setup(old: dict, new: dict) -> None:
    what = {"exam_sha256": "the exam", "mode": "--search-only", "graded_by": "--no-llm", "llm": "the LLM",
            "config_sha256": "the config", "code_sha256": "Puzzle's code"}
    changed = [what[k] for k in new if old.get(k) != new[k]]
    if changed:
        raise ExamError("can't resume: " + ", ".join(changed) + " changed since the run started, and half of each "
                        "is not a measurement. Start a new run.")


def run_exam(cfg: Config, exam_path: Path, label: str, *, search_only: bool = False, no_llm: bool = False,
             resume: bool = False, say: Callable[[str], None] = print, **ctx_kw: Any) -> str:
    """Run Puzzle on the sealed exam, grade it, publish aggregates. Returns the published markdown."""
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,39}", label):
        raise ExamError("a label is 1-40 letters, digits, dots, dashes or underscores")
    folder = require_private(exam_path)
    seal_file = published_dir(cfg) / "SEAL.json"
    if not seal_file.exists():
        raise ExamError("no SEAL.json: run `puzzle exam seal` first")
    exam, sha, _ = load_exam(exam_path)
    if sha != json.loads(seal_file.read_text())["sha256"] or not exam:
        raise ExamError("the file differs from the sealed exam (SHA-256 mismatch)")
    backend = ctx_kw.get("llm_backend") or cfg.get_path("llm.backend", "claude-cli")
    no_llm = no_llm or backend == "none"
    ctx_kw["llm_backend"] = "none" if no_llm else backend

    setup = setup_facts(cfg, sha, search_only=search_only, no_llm=no_llm, backend=backend)
    run_dir = _find_run(folder / "runs", label) if resume else None
    if run_dir:
        state = json.loads((run_dir / "state.json").read_text())
        if state.get("finished_at"):
            say(f"{label} is already finished.")
            return (published_dir(cfg) / f"{run_dir.name}.md").read_text()
        _check_same_setup(state, setup)
    else:
        run_dir = folder / "runs" / f"{datetime.now():%Y%m%d-%H%M%S}-{label}"
        state = {"label": label, "started_at": now_iso(), **setup, "commits": [], "dirty": False, "units": {},
                 "errors": {}, "failed": {}, "unanswered": {}, "cost": CallStats().model_dump(), "llm_cached": 0}

    limit = int(cfg.get_path("exam.stop_after_failures", 3))
    ctx = open_context(cfg, folder, **ctx_kw)
    try:
        guard = Guard(ctx, limit)
        if not no_llm and (why := guard.outage(LLM)):
            raise ExamError(f"not started, {why}. Fix that, or measure the rules alone with --no-llm.")
        commit = _git("rev-parse", "HEAD")
        state["commits"] += [commit] if commit not in state["commits"] else []
        state["dirty"] |= bool(_git("status", "--porcelain", "--", "src", "config", "uv.lock"))
        with private_logs(run_dir / "log.txt"):
            ids = _answer_ids(cfg, folder, exam, limit, ctx_kw)
            run = ExamRun(run_dir, exam, state, ctx, guard)
            run.save()
            try:
                for n, plan in enumerate(exam.plans, 1):
                    run.run_plan(plan)
                    say(f"  {n} of {len(exam.plans)} plans done")
            except ExamStopped as e:  # the failed call's own message can quote the exam: ask again for a clean one
                raise ExamStopped(e.who, (guard.outage(LLM) if e.who == LLM else None) or str(e)) from None
            rows = run.rows(ids)
    finally:
        ctx.close()

    floor = int(cfg.get_path("exam.min_cell", 5))
    public = {"label": label, "started_at": state["started_at"], "finished_at": now_iso(), "commit": commit,
              "commits": state["commits"], "dirty": state["dirty"], **setup, "summary": summarize(rows, state, floor)}
    write_json(folder / "results" / f"{run_dir.name}.json", {**public, "rows": rows})
    md = summary_markdown(public, floor)
    if any(secret.lower() in (json.dumps(public) + md).lower() for secret in _secrets(exam)):
        raise ExamError("not published: the summary would contain words from the exam. It is with the private results.")
    write_json(published_dir(cfg) / f"{run_dir.name}.json", public)
    (published_dir(cfg) / f"{run_dir.name}.md").write_text(md)
    state["finished_at"] = now_iso()
    run.save()
    return md


def _answer_ids(cfg: Config, folder: Path, exam: Exam, limit: int, ctx_kw: dict) -> dict[str, int]:
    """Name -> repo id, from the answers' own store: known since the seal, whatever was renamed after it."""
    ctx = open_context(cfg, folder, "answers.sqlite", **{**ctx_kw, "llm_backend": "none"})
    try:
        Guard(ctx, limit)
        ids = _resolve(ctx, exam.repo_names())
    finally:
        ctx.close()
    if missing := sum(i is None for i in ids.values()):
        raise ExamError(f"{missing} of the exam's repos can't be found on GitHub")
    return ids  # type: ignore[return-value]


def _secrets(exam: Exam) -> set[str]:
    """Strings that must never be in a published file: a last check, the tests are the real one. Short ids and
    single words are left out, since "2a" is in any hash and "objective" is in every report."""
    words = {*(p.title for p in exam.plans.values()), *exam.repo_names(),
             *(x for p in exam.pieces for x in (p.title, p.evidence, p.id))}
    return {w for w in words if len(w) > 5 and not w.isalpha()}


# ---------------------------------------------------------------------------
# Arithmetic
# ---------------------------------------------------------------------------


def wilson(k: int, n: int, z: float = 1.959963984540054) -> tuple[float, float]:
    """Wilson score interval for k of n (95% by default)."""
    if not n:
        return 0.0, 1.0
    p, zz = k / n, z * z
    mid = (p + zz / (2 * n)) / (1 + zz / n)
    half = z * math.sqrt(p * (1 - p) / n + zz / (4 * n * n)) / (1 + zz / n)
    return max(0.0, mid - half), min(1.0, mid + half)


def sign_test(won: int, lost: int) -> float:
    """Exact two-sided sign test: how likely is a split at least this lopsided if both sides are equal?"""
    n = won + lost
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(min(won, lost) + 1)) / 2 ** n)


def rate(rows: list[dict], hit: Callable[[dict], bool]) -> dict:
    k, n = sum(map(hit, rows)), len(rows)
    low, high = wilson(k, n)
    return {"k": k, "n": n, "rate": round(k / n, 4) if n else None, "low": round(low, 4), "high": round(high, 4)}


def pool(rows: list[dict], key: str, floor: int) -> dict[str, list[dict]]:
    """Rows by row[key], groups under `floor` merged into one.

    If the merged group is still too small, the next smallest joins it: a lone hidden group could be worked
    out from the total. {} when that leaves no breakdown.
    """
    groups: dict[str, list[dict]] = defaultdict(list)
    for r in rows:
        groups[r[key]].append(r)
    merged: list[str] = []
    for k in sorted(groups, key=lambda k: (len(groups[k]), k)):
        if len(groups[k]) < floor or (merged and sum(len(groups[m]) for m in merged) < floor):
            merged.append(k)
    out = {k: v for k, v in groups.items() if k not in merged}
    if merged:
        out[" + ".join(sorted(merged))] = [r for k in merged for r in groups[k]]
    return out if len(out) > 1 else {}


def mask(counts: dict[str, int], floor: int) -> dict[str, int | str]:
    """Counts under `floor` as "<floor". If only one is hidden, the next smallest is blurred to "floor+" so
    the total can't give it away."""
    out: dict[str, int | str] = {k: v if v >= floor else f"<{floor}" for k, v in counts.items()}
    shown = sorted((v, k) for k, v in counts.items() if v >= floor)
    if len(counts) - len(shown) == 1 and shown:
        out[shown[0][1]] = f"{floor}+"
    return out


def summarize(rows: list[dict], state: dict, floor: int) -> dict:
    """Aggregates only. A rate needs a group of at least `floor` pieces; outcome counts under it are masked."""
    full = state["mode"] == "full"
    known = [r for r in rows if r["kind"] == "known answer"]
    build = [r for r in rows if r["kind"] == "build"]
    traps = [r for r in rows if r["trap"]]

    def ok(r: dict) -> bool:
        return bool(r["correct"])

    def counts(part: list[dict], outcomes: list[str]) -> dict:
        return mask({o: sum(r["outcome"] == o for r in part) for o in outcomes}, floor)

    def top(k: int) -> Callable[[dict], bool]:
        return lambda r: bool(r.get("first_rank") and r["first_rank"] <= k)

    graded = rows if full else known
    big_enough = len(graded) >= floor
    by_kind = pool(rows, "kind", floor) if full else {}
    detail = full and (len(by_kind) == 2 or not (known and build))  # else one kind is too small to talk about
    cost = CallStats(**state["cost"])
    live = cost.search_calls + cost.code_search_calls + cost.core_calls + cost.other_calls
    out: dict[str, Any] = {
        "pieces": len(rows), "errors": sum(r["outcome"] == "error" for r in rows),
        "correct": rate(rows, ok) if full else None,
        "by_kind": {k: rate(v, ok) for k, v in by_kind.items()},
        "by_size": {k: rate(v, ok) for k, v in pool(graded, "size", floor).items()} if big_enough else {},
        "by_label": {k: rate(v, ok) for k, v in pool(graded, "label", floor).items()} if big_enough else {},
        "found": None, "lost": None, "build": None, "traps": None,
        "search": {f"top{k}": rate(known, top(k)) for k in (1, 5, 10)} if len(known) >= floor else None,
        "cost": {"requests": live + cost.cached_calls, "live_requests": live, "cached_requests": cost.cached_calls,
                 "search_requests": cost.search_calls + cost.code_search_calls,
                 "llm_calls": cost.llm_calls, "llm_calls_cached": state["llm_cached"],
                 "llm_input_tokens": cost.llm_input_tokens, "llm_output_tokens": cost.llm_output_tokens,
                 "seconds": round(cost.seconds, 1)},
        # failed: every call that failed, also those a second try or a resume put right. unanswered: the rest.
        "llm_calls_failed": state["failed"].get(LLM, 0), "llm_calls_unanswered": state["unanswered"].get(LLM, 0),
        "github_requests_failed": state["failed"].get(GITHUB, 0),
        "github_requests_unanswered": state["unanswered"].get(GITHUB, 0),
    }
    if detail and len(known) >= floor:
        right = [r for r in known if ok(r)]
        out["found"] = {**counts(right, ["pick", "acceptable"]), "of these, decided as reference":
                        mask({"n": sum(r["mode"] == "reference" for r in right)}, floor)["n"]}
        out["lost"] = counts(known, WRONG_ANSWER)
    if detail and len(build) >= floor:
        out["build"] = counts(build, WRONG_BUILD)
    if full and len(traps) >= floor:
        out["traps"] = rate(traps, lambda r: r["outcome"] not in ("trap", "error"))
    return out


# ---------------------------------------------------------------------------
# Reports
# ---------------------------------------------------------------------------


def _cells(r: dict) -> str:
    return f"{r['k']} of {r['n']} | {r['rate']:.0%} | {r['low']:.0%} to {r['high']:.0%}"


def summary_markdown(res: dict, floor: int) -> str:
    s, c = res["summary"], res["summary"]["cost"]
    full = res["mode"] == "full"
    judge = f"LLM ({res['llm']['model']}, {res['llm']['fast_model']})" if res["llm"] else "rules only, no LLM"
    L = [f"# Held-out exam: {res['label']}", "",
         f"{res['finished_at'][:10]} · {'full pipeline' if full else 'search only'} · {judge} · commit "
         f"`{res['commit'][:7]}`{' with uncommitted changes' if res['dirty'] else ''} · config "
         f"`{res['config_sha256'][:12]}` · exam `{res['exam_sha256'][:12]}`", ""]
    if full:
        r = s["correct"]
        L += [f"**Correct: {r['k']} of {r['n']} ({r['rate']:.0%}, 95% interval {r['low']:.0%} to {r['high']:.0%}).** "
              "It picked the known answer or an acceptable one, or said build where nothing fits.", ""]
    if s["errors"]:
        L += [f"**{s['errors']} of {s['pieces']} pieces ended in an error** and count as not correct.", ""]
    L += [f"LLM calls that failed: {s['llm_calls_failed']}, never answered: {s['llm_calls_unanswered']}. GitHub requests "
          f"that failed: {s['github_requests_failed']}, never answered: {s['github_requests_unanswered']}.", ""]
    head = ["| | Pieces | Share | 95% interval |", "|---|---|---|---|"]
    measure = "correct" if full else "known answer in the top 5"
    for title, key in (("kind", "by_kind"), ("size", "by_size"), ("where the answer came from", "by_label")):
        if s[key]:
            L += [f"## By {title} ({measure})", "", *head, *(f"| {k} | {_cells(r)} |" for k, r in s[key].items()), ""]
    if s["search"]:
        L += ["## Search: where the known answer ranked, before escalation", "", *head,
              *(f"| Top {k} | {_cells(s['search'][f'top{k}'])} |" for k in (1, 5, 10)), ""]
    if s["traps"]:
        L += ["## Traps", "", *head, f"| Avoided | {_cells(s['traps'])} |", ""]
    for title, key in (("Known answer: found as", "found"), ("Known answer: lost at", "lost"),
                       ("Build pieces: missed as", "build")):
        if s[key]:
            L += [f"## {title}", "", "| | Pieces |", "|---|---|", *(f"| {k} | {v} |" for k, v in s[key].items()), ""]
    L += ["## Cost", "",
          f"{c['requests']} requests ({c['search_requests']} new searches, {c['cached_requests']} from the cache), "
          f"{c['llm_calls']} new LLM calls ({c['llm_calls_cached']} from the cache), {c['llm_input_tokens']:,} tokens in, "
          f"{c['llm_output_tokens']:,} out, {c['seconds']:.0f} seconds.", "",
          f"Groups under {floor} pieces are merged and counts under {floor} are hidden, so no single piece can be "
          "worked out. The exam is private; `SEAL.json` holds its SHA-256.", ""]
    return "\n".join(L)


# ---------------------------------------------------------------------------
# compare
# ---------------------------------------------------------------------------


def find_result(folder: Path, ref: str) -> dict:
    """A private result by file or by label (the latest one)."""
    path = Path(ref)
    if not path.is_file():
        hits = sorted(f for f in (folder / "results").glob("*.json") if f.stem[16:] == ref)
        if not hits:
            raise ExamError(f"no result labelled {ref}")
        path = hits[-1]
    try:
        res = json.loads(path.read_text())
    except (OSError, ValueError):
        raise ExamError(f"{path.name} is not a result file") from None
    if not isinstance(res, dict) or "rows" not in res:
        raise ExamError("that file has no per-piece rows: compare needs the private results, not the published ones")
    return res


def compare_results(a: dict, b: dict, alpha: float = 0.05) -> dict:
    """B against A, paired by piece. Counts only."""
    if a["exam_sha256"] != b["exam_sha256"]:
        raise ExamError("these results are from different exams")
    if a["mode"] != b["mode"]:
        raise ExamError("one result is search-only, the other is not: they measure different things")
    ra, rb = ({r["piece"]: r for r in x["rows"] if r["correct"] is not None} for x in (a, b))
    both = [(ra[k], rb[k]) for k in ra if k in rb]
    won = sum(y["correct"] and not x["correct"] for x, y in both)
    lost = sum(x["correct"] and not y["correct"] for x, y in both)
    p = sign_test(won, lost)
    return {"won": won, "lost": lost, "unchanged": len(both) - won - lost, "p": p,
            "errors": sum("error" in (x["outcome"], y["outcome"]) for x, y in both),
            "verdict": "noise" if p >= alpha else "better" if won > lost else "worse"}


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

exam_app = typer.Typer(no_args_is_help=True, help="Grade Puzzle on a private held-out exam; publish totals only.")
_EXAM = typer.Option(..., "--exam", help="The exam YAML, in a folder git ignores")


@contextlib.contextmanager
def _discreet(folder: Path):
    """Print refusals; keep tracebacks, which can quote the exam, in the exam's folder."""
    from rich.markup import escape

    from .cli import console

    try:
        yield console
    except ExamError as e:
        console.print(f"[red]{escape(str(e))}[/red]")
        raise typer.Exit(1) from None
    except (ExamStopped, KeyboardInterrupt) as e:
        console.print(f"[yellow]Stopped: {escape(str(e)) or 'interrupted'}. Nothing was graded. When it works again, "
                      "repeat the command; `run` continues where it was with --resume.[/yellow]")
        raise typer.Exit(TEMPFAIL) from None
    except Exception as e:  # noqa: BLE001
        where = ""
        if folder.is_dir() and git_ignores(folder / "error.txt"):
            (folder / "error.txt").write_text(traceback.format_exc())
            where = " Details: error.txt, beside the exam file."
        console.print(f"[red]Unexpected {type(e).__name__}.{where}[/red]")
        raise typer.Exit(1) from None


def _cli_setup() -> tuple[Config, dict]:
    from .cli import _STATE
    from .config import load_config

    return load_config(_STATE.get("config")), {
        "transport": _STATE.get("transport"), "llm_backend": _STATE.get("llm"), "use_cache": not _STATE.get("no_cache")}


@exam_app.command("seal")
def seal_cmd(exam: Path = _EXAM):
    """Check the exam and freeze it: writes its SHA-256 and counts to evals/exam/SEAL.json."""
    with _discreet(exam.resolve().parent) as console:
        cfg, kw = _cli_setup()
        seal = seal_exam(cfg, exam, **kw)
        console.print(f"[green]sealed[/green] {seal['pieces']} pieces in {seal['plans']} plans ({seal['build']} to build, "
                      f"{seal['traps']} traps), SHA-256 {seal['sha256']}")


@exam_app.command("run")
def run_cmd(
    exam: Path = _EXAM,
    label: str = typer.Option(..., help="Name of this run; it is published"),
    search_only: bool = typer.Option(False, "--search-only", help="Stop after search: does the known answer rank?"),
    no_llm: bool = typer.Option(False, "--no-llm", help="Rules only; queries are cut from the title mechanically"),
    resume: bool = typer.Option(False, "--resume", help="Continue the last run with this label (starts one if there is none)"),
):
    """Run Puzzle on the sealed exam and publish aggregate scores. Exit code 75: stopped, resume later."""
    with _discreet(exam.resolve().parent) as console:
        cfg, kw = _cli_setup()
        md = run_exam(cfg, exam, label, search_only=search_only, no_llm=no_llm, resume=resume, say=console.print, **kw)
        console.print(md)
        console.print(f"[green]published[/green] {rel_path(published_dir(cfg))}")


@exam_app.command("compare")
def compare_cmd(a: str = typer.Argument(..., help="Label or private result file: the baseline"),
                b: str = typer.Argument(..., help="Label or private result file: the change"),
                exam: Path | None = typer.Option(None, "--exam", help="The exam YAML (default: exam.dir in the config)")):
    """Is B better than A on the same pieces, or is it noise? Counts and an exact sign test."""
    cfg, _ = _cli_setup()
    folder = exam.resolve().parent if exam else main_checkout(PROJECT_ROOT) / cfg.get_path("exam.dir", "private/holdout")
    with _discreet(folder) as console:
        ra, rb = find_result(folder, a), find_result(folder, b)
        r = compare_results(ra, rb, float(cfg.get_path("exam.alpha", 0.05)))
        console.print(f"{rb['label']} against {ra['label']}: won {r['won']}, lost {r['lost']}, unchanged {r['unchanged']}")
        console.print(f"sign test p = {r['p']:.4f}: [bold]{r['verdict']}[/bold]")
        if r["errors"]:
            console.print(f"[yellow]{r['errors']} pieces ended in an error in one of the two and count as not correct[/yellow]")
