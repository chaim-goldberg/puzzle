"""Run folders: one JSON file per stage so any stage can be rerun from saved output.

runs/<run-id>/
  plan.md               the input plan (copied)
  run.json              RunMeta: stages done, per-stage call stats, config snapshot
  pieces.json           PieceSet        (decompose)
  search.json           SearchResult    (search)
  scores.json           ScoreResult     (score)
  reads.json            ReadResult      (read)
  decisions.json        DecisionResult  (decide; verify and merge change it)
  merge.json            MergeResult     (merge; counts only while decisions.json names it)
  puzzle-ledger.json    Ledger          (ledger)
  THIRD_PARTY_NOTICES.md, REPORT.md, ASSEMBLY.md, board.html   (report)
  prove-jobs.json       ProveSpec       (prove plan: what the throwaway runner gets)
  prove.json, PROVE.md  ProveResult     (prove: what is known about each pick)
"""

from __future__ import annotations

import re
import shlex
import shutil
from datetime import datetime
from pathlib import Path
from typing import TypeVar

from pydantic import BaseModel

from .config import load_config
from .models import (
    CallStats,
    DecisionResult,
    Ledger,
    MergeResult,
    PieceSet,
    ProveResult,
    ProveSpec,
    ReadResult,
    RunMeta,
    ScoreResult,
    SearchResult,
    VerifyResult,
)
from .prose import Prose, plan_text, repo_names

M = TypeVar("M", bound=BaseModel)

STAGE_FILES: dict[str, tuple[str, type[BaseModel]]] = {
    "pieces": ("pieces.json", PieceSet),
    "search": ("search.json", SearchResult),
    "score": ("scores.json", ScoreResult),
    "read": ("reads.json", ReadResult),
    "decide": ("decisions.json", DecisionResult),
    "verify": ("verify.json", VerifyResult),
    "merge": ("merge.json", MergeResult),
    "ledger": ("puzzle-ledger.json", Ledger),
    "prove-jobs": ("prove-jobs.json", ProveSpec),  # run by hand, so not in STAGE_ORDER
    "prove": ("prove.json", ProveResult),
}

STAGE_ORDER = ["pieces", "search", "score", "read", "decide", "verify", "merge", "ledger", "report"]


def slugify(text: str, maxlen: int = 40) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return s[:maxlen].strip("-") or "run"


class RunStore:
    def __init__(self, run_dir: str | Path):
        self.dir = Path(run_dir)

    @classmethod
    def create(cls, runs_root: Path, title: str, plan_path: str | Path | None = None) -> RunStore:
        run_id = f"{datetime.now().strftime('%Y%m%d-%H%M%S')}-{slugify(title)}"
        store = cls(runs_root / run_id)
        store.dir.mkdir(parents=True, exist_ok=True)
        if plan_path and Path(plan_path).exists():
            shutil.copy(plan_path, store.dir / ("plan" + Path(plan_path).suffix))
        store.save_meta(RunMeta(run_id=run_id, plan_title=title,
                                plan_path=str(plan_path) if plan_path else None))
        return store

    @property
    def run_id(self) -> str:
        return self.dir.name

    def shown_path(self) -> str:
        """How to name this run in a command: findable by `resolve_run`, and without the username."""
        d = self.dir.resolve()
        if d.parent == load_config().path("runs").resolve():
            return d.name
        for base, prefix in ((Path.cwd(), ""), (Path.home(), "~/")):
            if d.is_relative_to(base.resolve()):
                return prefix + shlex.quote(str(d.relative_to(base.resolve())))
        return shlex.quote(str(d))

    def file(self, name: str) -> Path:
        return self.dir / name

    def has(self, stage: str) -> bool:
        return (self.dir / STAGE_FILES[stage][0]).exists()

    def readable(self, obj: M) -> M:
        """`obj` without install commands in text by a model, a registry or a repo's owner. Everything a run
        folder takes in or gives out goes through here, so an old or hand-edited file is no way round. The
        user's plan passes as it is, and what was cleaned once stays the same."""
        from .identity import prose_for

        reads = obj if isinstance(obj, ReadResult) else self._raw("read") if self.has("read") else ReadResult(reports=[])
        decisions = obj if isinstance(obj, DecisionResult) else self._raw("decide") if self.has("decide") else DecisionResult(decisions=[])
        pieces = obj if isinstance(obj, PieceSet) else self._raw("pieces") if self.has("pieces") else PieceSet(plan_title="", pieces=[])
        languages = {p.id: p.language for p in pieces.pieces}  # type: ignore[attr-defined]
        return prose_for(reads.reports, decisions.decisions, languages, repo_names(obj), plan_text(pieces)).clean(obj)  # type: ignore[attr-defined]

    def save(self, stage: str, obj: BaseModel, stats: CallStats | None = None) -> Path:
        fname, _ = STAGE_FILES[stage]
        path = self.write_text(fname, self.readable(obj).model_dump_json(indent=2))
        meta = self.meta()
        if stage not in meta.stages_done:
            meta.stages_done.append(stage)
        if stats is not None:
            meta.stats[stage] = stats
        self.save_meta(meta)
        return path

    def _raw(self, stage: str) -> BaseModel:
        fname, model = STAGE_FILES[stage]
        return model.model_validate_json((self.dir / fname).read_text())

    def load(self, stage: str) -> BaseModel:
        return self.readable(self._raw(stage))

    def meta(self) -> RunMeta:
        p = self.dir / "run.json"
        if p.exists():
            return Prose().clean(RunMeta.model_validate_json(p.read_text()))
        return RunMeta(run_id=self.dir.name, plan_title=self.dir.name)

    def save_meta(self, meta: RunMeta) -> None:
        self.dir.mkdir(parents=True, exist_ok=True)
        self.write_text("run.json", Prose().clean(meta).model_dump_json(indent=2))

    def write_text(self, name: str, text: str) -> Path:
        """A run cut off here leaves the old file, never half of the new one."""
        p = self.dir / name
        half = self.dir / f"{name}.part"
        half.write_text(text)
        half.replace(p)
        return p

    def merge(self) -> MergeResult | None:
        """The merge that decisions.json went through. A run cut off between two writes can leave a merge.json about
        other decisions: that one doesn't count."""
        if not self.has("merge") or not self.has("decide"):
            return None
        result: MergeResult = self.load("merge")  # type: ignore[assignment]
        return result if result.id == self._raw("decide").merge else None  # type: ignore[attr-defined]


def latest_run(runs_root: Path) -> RunStore | None:
    if not runs_root.exists():
        return None
    # `_sample` is a committed example: a command without --run must not overwrite it
    dirs = sorted(d for d in runs_root.iterdir() if (d / "run.json").exists() and not d.name.startswith("_"))
    return RunStore(dirs[-1]) if dirs else None
