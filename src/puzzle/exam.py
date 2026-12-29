"""Held-out exam: grade Puzzle on pieces nobody can tune to, and publish totals only.

The exam file is written by someone else and lives in a git-ignored folder. This module never
prints or publishes anything that identifies a piece. The split:

  beside the exam file (private)       log.txt                   warnings and tracebacks of every command
                                       runs/<stamp>-<label>/     run folders, state.json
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
  any             error: Puzzle broke on it. Counts as not correct.
                  unanswered: GitHub, a registry or the LLM never answered about it. In no share, never a miss.

Puzzle's stages carry on when a call fails: a failed search finds nothing, a failed rating is a rule's. That
would grade the outage and call it Puzzle. So: the LLM must answer a tiny call before the run starts; a stage
with a failed call is run again; if the service is really down, or left more than a few pieces unanswered,
the run stops without a score, and `--resume` goes on from the last finished stage.
"""

from __future__ import annotations

import contextlib
import fcntl
import hashlib
import json
import logging
import os
import re
import subprocess
import time
import traceback
from collections import Counter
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
from .exam_guard import CLONE, GITHUB, LLM, ExamError, ExamStopped, Failure, Guard, hushed
from .exam_report import UNANSWERED, compare_results, find_result, summarize, summary_markdown
from .models import CallStats, Mode, Piece, PieceSet, QuerySet, SearchResult, SizeClass, now_iso
from .runeval import grade_piece
from .runstore import RunStore
from .search.queries import STOPWORDS

DEV_SET = PROJECT_ROOT / "tests" / "fixtures" / "testset.yaml"
STAGES = ("pieces", "search", "score", "read", "decide", "verify")
TEMPFAIL = 75  # exit code of a run that stopped and can be resumed (sysexits EX_TEMPFAIL)
CORRECT = {"pick", "acceptable", "right-build"}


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


class _RepeatedKey(yaml.MarkedYAMLError):
    pass


class _StrictLoader(yaml.SafeLoader):
    """YAML keeps the last of two equal keys and says nothing: a second `answers:` would replace the first."""

    def construct_mapping(self, node: yaml.MappingNode, deep: bool = False) -> dict:
        seen = set()
        for key, _ in node.value:
            if (key.tag, key.value) in seen if isinstance(key, yaml.ScalarNode) else False:
                raise _RepeatedKey(problem_mark=key.start_mark)
            seen.add((key.tag, str(key.value)))
        return super().construct_mapping(node, deep=deep)


def load_exam(path: Path) -> tuple[Exam | None, str, list[Problem]]:
    """(exam or None, SHA-256 of the file's bytes, what is wrong with its shape)."""
    try:
        raw = path.read_bytes()
    except OSError as e:
        raise ExamError(f"can't read the exam file ({type(e).__name__})") from None
    sha = hashlib.sha256(raw).hexdigest()
    try:
        data = yaml.load(raw, _StrictLoader)  # noqa: S506 - a SafeLoader
    except (yaml.YAMLError, UnicodeDecodeError) as e:
        mark = getattr(e, "problem_mark", None)
        what = "a key is written twice" if isinstance(e, _RepeatedKey) else "the exam is not valid YAML"
        raise ExamError(what + (f" (line {mark.line + 1})" if mark else "")) from None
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


LOG = "log.txt"


def git_ignores(*paths: Path) -> bool:
    """Would git leave all of these out of a commit? Outside a repo the answer is no: nothing protects them."""
    names = {os.fsencode(p.resolve()) for p in paths}
    base = next(p for p in paths[0].resolve().parents if p.is_dir())
    p = subprocess.run(["git", "-C", str(base), "check-ignore", "-z", "--stdin"], input=b"\0".join(names) + b"\0",
                       capture_output=True)
    return p.returncode == 0 and set(p.stdout.split(b"\0")) - {b""} == names


def require_private(exam_path: Path) -> Path:
    """The exam's folder, once git is known to ignore the exam and everything we will write beside it."""
    folder = exam_path.resolve().parent
    if not git_ignores(exam_path, *(folder / x for x in ("runs/x", "results/x", "store/x", "sandbox/x", LOG, "seal-problems.txt"))):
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


# ---------------------------------------------------------------------------
# seal
# ---------------------------------------------------------------------------


def _repo_ids(cfg: Config, folder: Path, names: Iterable[str], ctx_kw: dict) -> dict[str, int | None]:
    """Name -> repo id, or None if GitHub has no such repo, from the answers' own store: known since the seal,
    whatever was renamed after it. If one lookup gets no answer there are no ids at all, since a check that was
    skipped looks like a check that passed."""
    ctx = open_context(cfg, folder, "answers.sqlite", **{**ctx_kw, "llm_backend": "none"})
    guard = Guard(ctx, int(cfg.get_path("exam.stop_after_failures", 3)))
    ids: dict[str, int | None] = {}
    try:
        for n in names:
            try:
                ids[n] = ctx.gh.resolve_id(n)
            except Exception:
                if not guard.failures:
                    raise  # a bug, not an outage
    finally:
        ctx.close()
    if guard.failures:
        raise ExamStopped(GITHUB, f"GitHub gave no answer to {len(guard.failures)} lookups")
    return ids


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
        ids = _repo_ids(cfg, folder, [*exam.repo_names(), *dev], ctx_kw)
        problems = repo_problems(exam, {n: ids[n] for n in exam.repo_names()}, dev, {i for n in dev if (i := ids[n])})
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


class NoAnswer(RuntimeError):
    """A service that works never answered a call of this stage. args: which services."""


class ExamRun:
    """One labelled run: its folder, its state, and the stages it still has to do.

    A plan is one unit of work. If a stage raises on a plan, the plan is split and every piece runs as
    its own unit (cheap: answers and responses are cached), so only the culprit ends without a result.
    """

    def __init__(self, folder: Path, exam: Exam, state: dict, ctx: Context, guard: Guard):
        self.dir, self.exam, self.state, self.ctx, self.guard = folder, exam, state, ctx, guard
        self.search_only = state["mode"] == "search-only"
        self.no_llm = state["graded_by"] == "rules"
        self.max_ungraded = int(ctx.cfg.get_path("exam.max_ungraded", 3))
        self.log = logging.getLogger("puzzle.exam")

    def save(self) -> None:
        write_json(self.dir / "state.json", self.state)

    def unit(self, name: str) -> dict:
        return self.state["units"].setdefault(name, {"stages": [], "status": "open"})

    def unit_of(self, p: ExamPiece) -> str:
        """Its plan, or its own once the plan was split. No id contains a plus, so no plan is called that."""
        return f"{p.plan}+{p.id}" if self.unit(p.plan)["status"] == "split" else p.plan

    def reopen_unanswered(self) -> None:
        for p in self.exam.pieces:
            if self.state["unanswered"].pop(p.id, None):
                self.unit(self.unit_of(p))["status"] = "open"

    # -- doing -----------------------------------------------------------------

    def run_plan(self, plan: str) -> None:
        pieces = [p for p in self.exam.pieces if p.plan == plan]
        if pieces and not self._run_unit(plan, pieces):
            for p in pieces:
                self._run_unit(self.unit_of(p), [p])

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
                    pid = pieces[0].id
                    if isinstance(e, NoAnswer):
                        self.state["unanswered"][pid] = f"{stage}: {', '.join(e.args)}"
                    else:
                        self.state["errors"][pid] = f"{stage}: {type(e).__name__}: {e}"[:500]
            self.save()
            if (n := len(self.state["unanswered"])) > self.max_ungraded:
                raise ExamStopped("a service", f"{n} pieces got no answer, too many for a score")
        return unit["status"] != "split"

    def _stage(self, store: RunStore, stage: str, pieces: list[ExamPiece]) -> None:
        if stage == "score" and store.file(pipeline.FIRST_PASS).exists():  # an earlier try may have escalated
            store.file("search.json").write_text(store.file(pipeline.FIRST_PASS).read_text())
        if stage == "pieces":
            self._write_pieces(store, pieces)
        elif not store.load("pieces").pieces:  # type: ignore[attr-defined]
            pass  # no usable queries for any piece of this plan
        elif stage == "decide":
            pipeline.stage_decide(self.ctx, store, False if self.no_llm else None)
        else:
            getattr(pipeline, f"stage_{stage}")(self.ctx, store)

    def _run_stage(self, store: RunStore, stage: str, pieces: list[ExamPiece]) -> None:
        """Run a stage; if a call in it got no answer, run it once more (only what failed is asked again).

        Still none? Then either the service is gone, and the run stops; or it answers other questions, and
        this is about one piece. The plan is split to find out which one, and that piece stays unanswered.
        """
        self.ctx.fetcher.tag = f"exam:{self.dir.name}:{store.run_id}:{stage}"
        lost: list[Failure] = []
        for _ in range(2):
            seen, self.guard.losing = len(self.guard.failures), False
            with self._metered():
                try:
                    self._stage(store, stage, pieces)
                except Exception:
                    if len(self.guard.failures) == seen:
                        raise  # a bug, not an outage
                lost = self.guard.failures[seen:] or self._fallbacks(store, stage)
            if not lost:
                return
        self.guard.check(lost)
        raise NoAnswer(*sorted({f.who for f in lost}))

    def _fallbacks(self, store: RunStore, stage: str) -> list[Failure]:
        """What the stage itself wrote down about answers it had to do without."""
        if stage in ("score", "decide") and not self.no_llm:
            use = store.meta().llm.get(stage)
            return [Failure(LLM, pid) for pid in (use.rules_only if use else [])]
        if stage == "read" and store.has("read"):
            return [Failure(GITHUB, CLONE) for r in store.load("read").reports  # type: ignore[attr-defined]
                    if r.depth != "deep" and any(e.startswith("deep read: ") for e in r.errors)]  # the clone never came
        return []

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
            self.state["failed"] = dict(Counter(self.state["failed"]) + Counter(f.who for f in self.guard.failures[seen:]))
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
        if p.id in self.state["unanswered"]:
            return {**row, "outcome": UNANSWERED, "correct": None, "error": self.state["unanswered"][p.id]}
        if p.id in self.state["errors"]:
            return {**row, "error": self.state["errors"][p.id]}
        store = RunStore(self.dir / self.unit_of(p))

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
    run_dir = run_dir or folder / "runs" / f"{datetime.now():%Y%m%d-%H%M%S}-{label}"
    with _locked(run_dir):
        state_file = run_dir / "state.json"
        if state_file.exists():
            state = json.loads(state_file.read_text())
            if state.get("finished_at"):
                say(f"{label} is already finished.")
                md = published_dir(cfg) / f"{run_dir.name}.md"  # not there: it was finished in another worktree
                return md.read_text() if md.exists() else _publish(cfg, folder, run_dir.name, exam)
            _check_same_setup(state, setup)
        else:
            state = {"label": label, "started_at": now_iso(), **setup, "commits": [], "dirty": False, "units": {},
                     "errors": {}, "unanswered": {}, "failed": {}, "cost": CallStats().model_dump(), "llm_cached": 0}

        ctx = open_context(cfg, folder, **ctx_kw)
        try:
            guard = Guard(ctx, int(cfg.get_path("exam.stop_after_failures", 3)), _secrets(exam))
            if not no_llm and (why := guard.llm_outage()):
                raise ExamError(f"not started, {why}. Fix that, or measure the rules alone with --no-llm.")
            commit = _git("rev-parse", "HEAD")
            state["commits"] += [commit] if commit not in state["commits"] else []
            state["dirty"] |= bool(_git("status", "--porcelain", "--", "src", "config", "uv.lock"))
            ids = _answer_ids(cfg, folder, exam, ctx_kw)
            run = ExamRun(run_dir, exam, state, ctx, guard)
            run.reopen_unanswered()
            run.save()
            for n, plan in enumerate(exam.plans, 1):
                run.run_plan(plan)
                say(f"  {n} of {len(exam.plans)} plans done")
            rows = run.rows(ids)
        finally:
            ctx.close()

        summary = summarize(rows, state, int(cfg.get_path("exam.min_cell", 5)))
        write_json(folder / "results" / f"{run_dir.name}.json", {
            "label": label, "started_at": state["started_at"], "finished_at": now_iso(), "commit": commit,
            "commits": state["commits"], "dirty": state["dirty"], **setup, "summary": summary, "rows": rows})
        md = _publish(cfg, folder, run_dir.name, exam)
        state["finished_at"] = now_iso()
        run.save()
        return md


@contextlib.contextmanager
def _locked(run_dir: Path):
    """One process per run folder. The system drops the lock when the process ends, however it ends."""
    run_dir.mkdir(parents=True, exist_ok=True)
    with (run_dir / "lock").open("w") as f:
        try:
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            raise ExamError("this run is still going in another window") from None
        try:
            yield
        finally:
            if not (run_dir / "state.json").exists():  # refused before it began
                (run_dir / "lock").unlink()
                run_dir.rmdir()


def _publish(cfg: Config, folder: Path, name: str, exam: Exam) -> str:
    """Write the published half of a private result, all but its rows."""
    public = json.loads((folder / "results" / f"{name}.json").read_text())
    del public["rows"]
    md = summary_markdown(public, int(cfg.get_path("exam.min_cell", 5)))
    if any(secret.lower() in (json.dumps(public) + md).lower() for secret in _secrets(exam)):
        raise ExamError("not published: the summary would contain words from the exam. It is with the private results.")
    write_json(published_dir(cfg) / f"{name}.json", public)
    (published_dir(cfg) / f"{name}.md").write_text(md)
    return md


def _answer_ids(cfg: Config, folder: Path, exam: Exam, ctx_kw: dict) -> dict[str, int]:
    ids = _repo_ids(cfg, folder, exam.repo_names(), ctx_kw)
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
# CLI
# ---------------------------------------------------------------------------

exam_app = typer.Typer(no_args_is_help=True, help="Grade Puzzle on a private held-out exam; publish totals only.")
_EXAM = typer.Option(..., "--exam", help="The exam YAML, in a folder git ignores")


@contextlib.contextmanager
def _discreet(folder: Path):
    """Run a whole command hushed. Prints refusals; tracebacks, which can quote the exam, stay in its folder."""
    from rich.markup import escape

    log = folder / LOG if folder.is_dir() and git_ignores(folder / LOG) else None
    with hushed(log) as console:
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
            logging.getLogger("puzzle.exam").exception("the command crashed")
            where = f" Details: {LOG}, beside the exam file." if log else ""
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
        limit = int(cfg.get_path("exam.max_ungraded", 3))
        r = compare_results(ra, rb, float(cfg.get_path("exam.alpha", 0.05)), limit)
        console.print(f"{rb['label']} against {ra['label']}: won {r['won']}, lost {r['lost']}, unchanged {r['unchanged']}")
        if r["left_out"]:
            console.print(f"[yellow]left out: {r['left_out']} pieces with no result in {ra['label']} ({r['ungraded'][0]}) "
                          f"or {rb['label']} ({r['ungraded'][1]})[/yellow]")
        if r["p"] is None:
            console.print(f"[bold]no verdict[/bold]: more than {limit} pieces are left out. Repeat the run that lacks them.")
        else:
            console.print(f"sign test p = {r['p']:.4f}: [bold]{r['verdict']}[/bold]")
