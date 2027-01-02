"""Held-out exam: grade Puzzle on pieces nobody can tune to, and publish totals only.

The exam file is written by someone else and lives in a git-ignored folder. This module never
prints or publishes anything that identifies a piece. The split:

  beside the exam file (private)       log.txt                   warnings and tracebacks of every command
                                       runs/<stamp>-<label>/     run folders, state.json
                                       results/<stamp>-<label>.json   one row per piece
                                       store/puzzle.sqlite       the evidence store of exam runs
                                       store/answers.sqlite      ids of the repos the exam names
                                       sandbox/                  clones made while reading
                                       SEAL.json                 the seal again: every checkout sees this one
  <paths.evals>/exam/ (published)      SEAL.json                 SHA-256 of the exam, and counts
                                       <stamp>-<label>.json/.md  aggregate scores

The answers get their own store so the one the pipeline reads has never looked them up. Both
share the normal store's rate-limit files: GitHub's limits are per login, not per file.

Outcomes, per piece:
  answers piece   pick | acceptable | trap | built | not-found | gated | outranked | decided-away
                  (runeval.grade_piece decides; `built` = Puzzle said build although a good repo
                  exists, and `lost_at` keeps the stage that lost it)
  build piece     right-build | reference-only | forced-pick | trap
  any             error: Puzzle broke on it. Counts as not correct. A few pieces broken in the same way are one
                  cause, not a score: the run stops.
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
from pydantic import BaseModel, BeforeValidator, ConfigDict, Field, StringConstraints, ValidationError

from . import pipeline
from .config import PROJECT_ROOT, Config, deep_merge, main_checkout, rel_path
from .context import Context, make_context
from .decompose import clean_topic, normalize_language
from .evaluate import blind_queries, fused_rank
from .exam_guard import CLONE, GITHUB, LLM, ExamError, ExamStopped, Failure, Guard
from .exam_quiet import TEMPFAIL, hushed
from .exam_report import UNANSWERED, compare_results, find_result, own_words, summarize, summary_markdown
from .llm import LLMUnavailable
from .models import CallStats, Mode, Piece, PieceSet, QuerySet, SearchResult, SizeClass, now_iso
from .runeval import grade_piece
from .runstore import RunStore
from .search.queries import STOPWORDS

SRC = Path(__file__).parent
# What Puzzle is tried and tuned on: any file here that names a repo. tests/test_exam_break.py checks that no
# expectation is committed anywhere else
DEV_FILES = ("examples/**/*.*", "tests/fixtures/**/*.y*ml")
MADE_UP = "tests/fixtures/exam/"  # the exam of the tests
STAGES = ("pieces", "search", "score", "read", "decide", "verify")
CORRECT = {"pick", "acceptable", "right-build"}


# ---------------------------------------------------------------------------
# The exam file
# ---------------------------------------------------------------------------

# ids become file names, repo names become URLs
Slug = Annotated[str, BeforeValidator(str), Field(pattern=r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")]
RepoName = Annotated[str, Field(pattern=r"^[A-Za-z0-9][A-Za-z0-9-]*/[A-Za-z0-9._-]+$")]
Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
LABELS = ("project-fact", "objective", "ai-pick", "person")
# As GitHub's language: filter spells them. A typo there finds nothing and says nothing
LANGUAGES = frozenset("""
    ada apex applescript assembly astro awk c c# c++ clojure cmake cobol coffeescript crystal css cuda cython d dart
    dockerfile elixir elm emacs-lisp erlang f# fennel fortran gdscript gleam glsl go groovy hack haskell haxe hcl hlsl
    html idris java javascript jinja json julia jupyter-notebook kotlin less lua makefile markdown matlab mdx metal
    mojo nim nix objective-c objective-c++ ocaml odin pascal perl php powershell prolog purescript python qml r racket
    raku reason ruby rust sass scala scheme scss shell solidity sql starlark svelte swift tcl tex typescript v vala
    vhdl verilog vim-script visual-basic-.net vue webassembly wgsl yaml zig""".split())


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
        elif (lang := exam.language(p)) and lang.replace(" ", "-") not in LANGUAGES:
            out.append(("unknown language", f"{p.id}: {lang}"))
        if p.answers and p.build:
            out.append(("both answers and build", p.id))
        if not p.answers and not p.build:
            out.append(("neither answers nor build", p.id))
        if p.acceptable and p.build:  # it would never be graded
            out.append(("acceptable on a build piece", p.id))
    out += [("plan without pieces", plan) for plan in exam.plans if plan not in {p.plan for p in exam.pieces}]
    return out


_REPO = re.compile(r"(?<![\w./@-])[A-Za-z0-9][A-Za-z0-9-]*/[A-Za-z0-9._-]*[A-Za-z0-9_-](?![\w/-])"
                   r"|(?<=github\.com/)[A-Za-z0-9-]+/[A-Za-z0-9._-]*[A-Za-z0-9_-]")


def dev_repos(root: Path = PROJECT_ROOT) -> dict[str, str]:
    """Repo -> the file that names it, for everything Puzzle is tried on. The files are read as plain text, so an
    answer, a trap, a reference and a remark count alike, whatever the layout. What only looks like a repo costs
    one lookup."""
    files = {f.relative_to(root).as_posix(): f for pattern in DEV_FILES for f in root.glob(pattern) if f.is_file()}
    return {name.removesuffix(".git"): rel for rel, f in sorted(files.items()) if not rel.startswith(MADE_UP)
            for name in _REPO.findall(f.read_text(errors="replace"))}


def repo_problems(exam: Exam, ids: dict[str, int | None], dev: dict[str, str]) -> list[Problem]:
    """Checks that need GitHub's numeric ids: a renamed repo is the same repo. `ids`: of the exam's and dev's repos."""
    out: list[Problem] = [("repo not found", n) for n in exam.repo_names() if ids[n] is None]
    used = {n.lower(): f for n, f in dev.items()} | {i: f for n, f in dev.items() if (i := ids[n])}
    for kind, field in (("answer", "answers"), ("acceptable repo", "acceptable"), ("repo to avoid", "avoid")):
        for n in sorted({n for p in exam.pieces for n in getattr(p, field)}, key=str.lower):
            if where := used.get(n.lower()) or used.get(ids[n]):
                out.append((f"{kind} also in the dev set", f"{n}: {where}"))
    for p in exam.pieces:
        good = {ids[n] for n in [*p.answers, *p.acceptable]} - {None}
        if good & {ids[n] for n in p.avoid}:
            out.append(("answer is also on the avoid list", p.id))
    return out


# ---------------------------------------------------------------------------
# Where things go
# ---------------------------------------------------------------------------


LOG, SEAL = "log.txt", "SEAL.json"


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
    if not git_ignores(exam_path, *(folder / x for x in ("runs/x", "results/x", "store/x", "sandbox/x", LOG, SEAL, "seal-problems.txt"))):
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
        who = guard.failures[0].who
        raise ExamStopped(who, f"{who} gave no answer to {len(guard.failures)} lookups")
    return ids


def read_seals(cfg: Config, folder: Path) -> tuple[dict | None, dict | None]:
    """(the published seal, its copy beside the exam). A checkout has its own published files, so without the copy
    another one could seal a changed exam."""
    published, copy = (json.loads(f.read_text()) if f.exists() else None for f in (published_dir(cfg) / SEAL, folder / SEAL))
    if published and copy and published != copy:
        raise ExamError(f"the published {SEAL} and its copy beside the exam differ: one of them was changed, or two "
                        "checkouts sealed different exams. Nothing runs until that is sorted out.")
    return published, copy


def seal_exam(cfg: Config, exam_path: Path, dev: dict[str, str] | None = None, **ctx_kw: Any) -> dict:
    """Validate the exam and write SEAL.json, here and beside the exam. Never replaces the seal of a different exam.
    `dev`: the repos an exam may not use, see dev_repos."""
    folder = require_private(exam_path)
    exam, sha, problems = load_exam(exam_path)
    published, copy = read_seals(cfg, folder)
    if old := published or copy:
        if old["sha256"] != sha:
            raise ExamError(f"a different exam is already sealed. A seal that can be replaced proves nothing: to start "
                            f"a new exam, delete {SEAL} in its own commit first, and its copy beside the exam.")
        return _write_seal(cfg, folder, old)
    if exam:
        problems = content_problems(exam) + [("words every report uses", w) for w in _giveaways(exam, own_words(_floor(cfg)))]
    if exam and not problems:
        dev = dev_repos() if dev is None else dev
        problems = repo_problems(exam, _repo_ids(cfg, folder, [*exam.repo_names(), *dev], ctx_kw), dev)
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
    return _write_seal(cfg, folder, seal)


def _write_seal(cfg: Config, folder: Path, seal: dict) -> dict:
    for f in (folder / SEAL, published_dir(cfg) / SEAL):
        if not f.exists():
            write_json(f, seal)
    return seal


def _floor(cfg: Config) -> int:
    return int(cfg.get_path("exam.min_cell", 5))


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
    return {
        "exam_sha256": sha,
        "mode": "search-only" if search_only else "full",
        "graded_by": "rules" if no_llm else "llm",
        "llm": None if no_llm else {"backend": backend, "model": cfg.get_path("llm.model"),
                                    "fast_model": cfg.get_path("llm.fast_model")},
        # paths and the exam's own reporting settings don't change what Puzzle does
        "config_sha256": _digest({k: v for k, v in cfg.items() if k not in ("paths", "exam")}),
        # with the data files it reads as it runs (license templates, languages), not what Python or Finder left behind
        "code_sha256": _digest({f.relative_to(SRC).as_posix(): hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(SRC.rglob("*"))
                                if f.is_file() and "__pycache__" not in f.parts and not f.name.startswith(".")}),
    }


class NoAnswer(RuntimeError):
    """A service that works never answered a call of this stage. args: which services."""


class _NoQuery(ValueError):
    """The LLM answered, with nothing to search for."""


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
        self.max_crashes = int(ctx.cfg.get_path("exam.stop_after_crashes", 3))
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
                        self._crashed(pid, stage, e)
            self.save()
            if (n := len(self.state["unanswered"])) > self.max_ungraded:
                raise ExamStopped("a service", f"{n} pieces got no answer, too many for a score")
        return unit["status"] != "split"

    def _crashed(self, pid: str, stage: str, e: Exception) -> None:
        """Puzzle broke on this piece, which counts as not correct. But a few pieces broken in the same way have one
        cause, often outside Puzzle: then the run stops, and a resumed one does them again."""
        ours = [f for f in traceback.extract_tb(e.__traceback__) if Path(f.filename).is_relative_to(SRC)]
        cause = " ".join([type(e).__name__, *(f"{Path(f.filename).name}:{f.lineno}" for f in ours[-1:])])
        self.state["errors"][pid] = f"{stage}: {type(e).__name__}: {e}"[:500]
        self.state["causes"][pid] = cause
        same = {p for p, c in self.state["causes"].items() if c == cause}
        if len(same) < self.max_crashes:
            return
        for p in self.exam.pieces:
            if p.id in same:
                del self.state["errors"][p.id], self.state["causes"][p.id]
                self.unit(self.unit_of(p)).update(status="open", stages=[])
        self.save()
        raise ExamStopped("Puzzle", f"Puzzle broke on {len(same)} pieces in the same way ({type(e).__name__} in the "
                                    f"{stage} stage). {LOG}, beside the exam, says where")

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
            for kind, names in self.guard.models.items():
                self.state["models"][kind] = dict(Counter(self.state["models"].get(kind, {})) + names)
            self.guard.models.clear()
            self.state["failed"] = dict(Counter(self.state["failed"]) + Counter(f.who for f in self.guard.failures[seen:]))
            self.save()

    def _write_pieces(self, store: RunStore, pieces: list[ExamPiece]) -> None:
        plan_title = self.exam.plans[pieces[0].plan].title

        def one(p: ExamPiece) -> Piece | Exception:
            lang = self.exam.language(p)
            piece = Piece(id=p.id, title=p.title, size=p.size, language=lang,
                          queries=mechanical_queries(p.title, lang, p.language_strict))
            if self.no_llm:
                return piece
            try:
                qs = blind_queries(self.ctx, piece, plan_title)
                if not qs.short:
                    raise _NoQuery("empty short query")
            except Exception as e:  # noqa: BLE001 - no answer, or a malformed one
                return e
            if p.language_strict is not None:
                qs.language_strict = p.language_strict and bool(lang)
            piece.queries = qs
            return piece

        with ThreadPoolExecutor(max_workers=max(1, int(self.ctx.cfg.get_path("llm.max_parallel", 4)))) as ex:
            got = dict(zip([p.id for p in pieces], ex.map(one, pieces), strict=True))
        for pid, result in got.items():
            self.state["errors"].pop(pid, None)
            self.state["causes"].pop(pid, None)
            if isinstance(result, (LLMUnavailable, _NoQuery)):  # the LLM's doing, not a crash
                self.state["errors"][pid] = f"queries: {type(result).__name__}: {result}"[:500]
            elif isinstance(result, Exception):
                self._crashed(pid, "queries", result)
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
    """Run Puzzle on the sealed exam, grade it, publish aggregates. Returns the published markdown, or why there is none."""
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,39}", label):
        raise ExamError("a label is 1-40 letters, digits, dots, dashes or underscores")
    folder = require_private(exam_path)
    published, copy = read_seals(cfg, folder)
    if not (published and copy):
        raise ExamError(f"no {SEAL} {'beside the exam' if published else 'in this checkout'}: run `puzzle exam seal` first")
    exam, sha, _ = load_exam(exam_path)
    if sha != published["sha256"] or not exam:
        raise ExamError("the file differs from the sealed exam (SHA-256 mismatch)")
    if _giveaways(exam, label):
        raise ExamError("not started: the label is published, and it contains words from the exam")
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
                     "errors": {}, "causes": {}, "unanswered": {}, "failed": {}, "models": {}, "cost": CallStats().model_dump(), "llm_cached": 0}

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

        summary = summarize(rows, state, _floor(cfg))
        write_json(folder / "results" / f"{run_dir.name}.json", {
            "label": label, "started_at": state["started_at"], "finished_at": now_iso(), "commit": commit,
            "commits": state["commits"], "dirty": state["dirty"], **setup, "models": state["models"],
            "summary": summary, "rows": rows})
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


NOT_PUBLISHED = "Not published"


def _publish(cfg: Config, folder: Path, name: str, exam: Exam) -> str:
    """Write the published half of a private result, all but its rows. Nothing at all when few pieces were graded: "1 of 1"
    says how that piece went, and so do the run's cost, its models and its length."""
    public = json.loads((folder / "results" / f"{name}.json").read_text())
    floor = _floor(cfg)
    graded = [r for r in public.pop("rows") if r["outcome"] != UNANSWERED and (public["mode"] == "full" or r["kind"] == "known answer")]
    if len(graded) < max(floor, 1):
        return (f"{NOT_PUBLISHED}: fewer than {floor} pieces were graded, so few that the report would show how single ones went. "
                "It is with the private results.")
    md = summary_markdown(public, floor)
    if _giveaways(exam, json.dumps(public, ensure_ascii=False) + md):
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


def _giveaways(exam: Exam, text: str) -> list[str]:
    return sorted(w for w in _secrets(exam) if w.lower() in text.lower())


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
        if not md.startswith(NOT_PUBLISHED):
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
        for n, what in ((r["errors"], "Puzzle broke on {} pieces, which count as not correct"),
                        (r["ungraded"], "left out: {} pieces nobody answered about"),
                        (r["missing"], "left out: {} pieces that are not in this result at all")):
            for res, count in zip((ra, rb), n, strict=True):
                if count:
                    console.print(f"[yellow]{res['label']}: {what.format(count)}[/yellow]")
        for change in r["models"]:
            console.print(f"[yellow]not the same model: {change}[/yellow]")
        if r["models"]:
            console.print("[bold]no verdict[/bold]: the models differ, so this can be their doing. Run the baseline again.")
        elif r["p"] is None:
            console.print(f"[bold]no verdict[/bold]: more than {limit} pieces are left out. Repeat the run that lacks them.")
        else:
            console.print(f"sign test p = {r['p']:.4f}: [bold]{r['verdict']}[/bold]")
