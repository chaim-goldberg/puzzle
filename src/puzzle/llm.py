"""Swappable LLM backend for judgment steps.

Backends:
  claude-cli  Claude Code headless (`claude -p --output-format json --json-schema`),
              runs on the user's existing subscription, no API key. We replace the
              default system prompt and disable tools/MCP so each call costs ~3k tokens
              of overhead instead of ~240k.
  fixture     Replays recorded JSON answers (tests). Can record from another backend.
  none        No LLM: callers must fall back to rules / hand-written YAML.

To add a provider, implement `complete_json` and register it in `make_llm`.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import threading
import time
from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Protocol

from .models import CallStats, LLMUse, RunMeta


class LLMUnavailable(RuntimeError):
    pass


_SECRET_NAME = r"[\w-]*(?:token|api[-_ ]?key|password|secret|authorization|credential)[\w-]*"
_CLEAN = [  # what a failing CLI prints ends up in runs/, which people commit
    (re.compile(r"://[^/\s@]+@"), "://"),  # logins inside URLs
    (re.compile(rf"(?i)({_SECRET_NAME}[\"']?\s*[:=]\s*[\"']?)(?:(?:bearer|basic)\s+)?[^\s\"',;&}}]+"), r"\1<hidden>"),
    (re.compile(r"(?i)\bbearer\s+\S+"), "bearer <hidden>"),
    (re.compile(r"\b(?:sk-|gh[a-z]_|github_pat_|xox[a-z]-)[\w-]{8,}"), "<hidden>"),
    (re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+"), "<email>"),
    (re.compile(r"(?:/Users|/home)/[^/\s:]+|\b[A-Za-z]:\\Users\\[^\\\s]+"), "~"),
]


def clean_error(text: Any) -> str:
    """An error as one short line without credentials, emails, home paths or the name of whoever ran it."""
    s = " ".join(str(text or "").split())
    for pattern, put in _CLEAN:
        s = pattern.sub(put, s)
    user = Path.home().name
    if len(user) > 2 and user.lower() not in ("root", "user", "home", "admin", "runner"):  # these are ordinary words
        s = re.sub(rf"(?i)(?<![a-z0-9]){re.escape(user)}(?![a-z0-9])", "~", s)
    return (s if len(s) <= 240 else s[:239] + "…") or "no reason given"


@dataclass
class LLMLog:
    """The LLM calls of one stage. Kept by Context.ask; the stage turns it into the LLMUse it saves."""

    asked: int = 0
    failed: list[str] = field(default_factory=list)  # one reason per failed call
    about: dict[str, str] = field(default_factory=dict)  # piece id -> why its latest call failed ("" = answered)
    lock: Any = field(default_factory=threading.Lock, repr=False)

    def use(self, rules_only: Iterable[str]) -> LLMUse:
        """`rules_only` comes from the result being saved, not from the calls: a retry can fail or work without
        its answer being the one that is kept."""
        only = sorted(rules_only)
        reason = self.failed[-1] if self.failed else "The answers had no usable rating." if only else ""
        return LLMUse(asked=self.asked, failed=len(self.failed), reason=reason, rules_only=only)


def _names(ids: list[str]) -> str:
    return ", ".join(ids[:8]) + (f" and {len(ids) - 8} more" if len(ids) > 8 else "")


def _stale(meta: RunMeta) -> list[str]:
    """Pieces decided on rules-only scores that have been scored properly since."""
    decide, score = meta.llm.get("decide", LLMUse()), meta.llm.get("score", LLMUse())
    return sorted(set(decide.from_scores) - set(score.rules_only))


def llm_warnings(meta: RunMeta, run: str) -> list[str]:
    """What a reader has to know. Worked out from what the stages recorded, so it can't outlive its cause.
    `run` names the run in the command to fix it (RunStore.shown_path)."""
    out = []
    for stage, u in meta.llm.items():
        if u.failed or u.rules_only:
            out.append(f"LLM failed in {stage}: " + (f"{u.failed} of {u.asked} calls failed; " if u.asked else "")
                       + (f"rules decided instead for {_names(u.rules_only)}" if u.rules_only
                          else "nothing was left to the rules") + f". {u.reason}")
    if _stale(meta):
        out.append(f"The decisions for {_names(_stale(meta))} still rest on rules-only scores; the scores were "
                   f"redone since. Run `puzzle run --resume {run} --start-at score`.")
    return out


def rules_only_banner(meta: RunMeta, run: str, fix: str) -> str:
    """Markdown for the top of a report. Empty when no result rests on rules that the LLM should have checked."""
    from .report import md

    if not _stale(meta) and not any(u.rules_only for u in meta.llm.values()):
        return ""
    return ("> **Partly or fully rules only.** This run asked for the LLM and didn't always get it, so fit and picks "
            f"are weaker than usual. {fix}\n" + "".join(f">\n> - {md(w)}\n" for w in llm_warnings(meta, run)) + "\n")


class LatestAnswer(threading.local):
    """Which exact models gave this thread's latest answer: "sonnet" means a new one every few months.
    Empty when the backend didn't say."""

    models: tuple[str, ...] = ()


class LLM(Protocol):
    name: str
    stats: CallStats
    latest: LatestAnswer

    def complete_json(self, prompt: str, schema: dict, *, system: str | None = None,
                      model: str | None = None, tag: str | None = None) -> dict: ...


DEFAULT_SYSTEM = (
    "You are a careful software engineering analyst inside a tool called Puzzle. "
    "Answer only with JSON matching the given schema. Be concise and concrete."
)


class NoLLM:
    name = "none"

    def __init__(self) -> None:
        self.stats, self.latest = CallStats(), LatestAnswer()

    def complete_json(self, prompt: str, schema: dict, **kw: Any) -> dict:
        raise LLMUnavailable("LLM backend is 'none'")


class ClaudeCLI:
    name = "claude-cli"

    def __init__(self, model: str = "sonnet", timeout: float = 180, binary: str = "claude"):
        self.model = model
        self.timeout = timeout
        self.binary = binary
        self.stats, self.latest = CallStats(), LatestAnswer()
        self._lock = threading.Lock()

    def complete_json(self, prompt: str, schema: dict, *, system: str | None = None,
                      model: str | None = None, tag: str | None = None) -> dict:
        cmd = [
            self.binary, "-p",
            "--output-format", "json",
            "--json-schema", json.dumps(schema),
            "--system-prompt", system or DEFAULT_SYSTEM,
            "--model", model or self.model,
            "--tools", "",
            "--strict-mcp-config",
            "--disable-slash-commands",
            "--no-session-persistence",
        ]
        # without the user's CLAUDE.md and memory: answers go into files that may become public. As a variable, so a
        # `claude` too old to know it still answers
        env = {**os.environ, "CLAUDE_CODE_SAFE_MODE": "1"}
        t0 = time.time()
        last_err = ""
        for _attempt in range(2):
            try:
                p = subprocess.run(cmd, input=prompt, capture_output=True, text=True, timeout=self.timeout, env=env)
            except subprocess.TimeoutExpired:
                last_err = "timeout"
                continue
            except OSError as e:  # no such binary
                last_err = clean_error(f"{type(e).__name__}: {e}")
                break
            try:
                out = json.loads(p.stdout)
            except json.JSONDecodeError:
                last_err = clean_error(p.stderr or p.stdout)
                continue
            if not isinstance(out, dict):
                last_err = clean_error(f"unexpected output: {p.stdout}")
                continue
            if out.get("is_error"):
                last_err = clean_error(out.get("result"))
                continue
            usage = out.get("usage") or {}
            with self._lock:
                self.stats.llm_calls += 1
                self.stats.llm_input_tokens += int(usage.get("input_tokens", 0)) + int(
                    usage.get("cache_creation_input_tokens", 0)) + int(usage.get("cache_read_input_tokens", 0))
                self.stats.llm_output_tokens += int(usage.get("output_tokens", 0))
                self.stats.seconds += time.time() - t0
            result = out.get("structured_output")
            if result is None:
                try:
                    result = json.loads(out.get("result") or "")
                except json.JSONDecodeError:
                    last_err = "no structured output"
                    continue
            used = out.get("modelUsage")
            self.latest.models = tuple(sorted(used)) if isinstance(used, dict) else ()
            return result
        raise LLMUnavailable(f"claude-cli failed: {last_err}")


class FixtureLLM:
    """Replays answers keyed by tag (preferred) or prompt hash. Records if `inner` given."""

    name = "fixture"

    def __init__(self, directory: str | Path, inner: LLM | None = None):
        self.dir = Path(directory)
        self.inner = inner
        self.stats, self.latest = CallStats(), LatestAnswer()

    def _path(self, prompt: str, tag: str | None) -> Path:
        key = tag or hashlib.sha1(prompt.encode()).hexdigest()[:20]
        return self.dir / f"{key}.json"

    def complete_json(self, prompt: str, schema: dict, *, system: str | None = None,
                      model: str | None = None, tag: str | None = None) -> dict:
        path = self._path(prompt, tag)
        if path.exists():
            self.stats.llm_calls += 1
            return json.loads(path.read_text())
        if self.inner is None:
            raise LLMUnavailable(f"no LLM fixture at {path}")
        result = self.inner.complete_json(prompt, schema, system=system, model=model, tag=tag)
        self.dir.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(result, indent=2))
        return result


class CachedLLM:
    """Caches answers in the SQLite store, keyed by model + system + schema + prompt.

    Makes reruns of a stage repeatable (the same evidence gets the same judgment) and free.
    A changed prompt (new evidence, new rules) is a new key, so nothing stale is reused.
    """

    SEEN = "prompt only"  # what the model saw besides our prompt. Before Dec 31, 2026: also the user's personal notes

    def __init__(self, inner: LLM, db, ttl_hours: float = 720, model: str | None = None):
        self.inner = inner
        self.db = db
        self.ttl = ttl_hours
        self.name = inner.name
        self.default_model = model
        self.latest = LatestAnswer()

    @property
    def stats(self) -> CallStats:  # type: ignore[override]
        return self.inner.stats

    def complete_json(self, prompt: str, schema: dict, *, system: str | None = None,
                      model: str | None = None, tag: str | None = None) -> dict:
        key = self._key(prompt, schema, system, model)
        hit = self.db.cache_get(key)
        if hit is not None:
            self.inner.stats.cached_calls += 1
            self.latest.models = tuple(hit["headers"].get("models", ()))
            return json.loads(hit["body"])
        result = self.inner.complete_json(prompt, schema, system=system, model=model, tag=tag)
        self.latest.models = getattr(self.inner, "latest", LatestAnswer).models
        # cache only well-formed answers: a malformed one would otherwise repeat for the TTL
        required = schema.get("required", []) if isinstance(schema, dict) else []
        if isinstance(result, dict) and all(k in result for k in required):
            self.db.cache_put(key, f"llm://{self.name}/{tag or ''}", 200, {"models": self.latest.models},
                              json.dumps(result), self.ttl)
        return result

    def forget(self, prompt: str, schema: dict, *, system: str | None = None, model: str | None = None) -> None:
        """Drop a cached answer (callers use this when their own validation rejects it)."""
        self.db.execute("DELETE FROM http_cache WHERE key=?", (self._key(prompt, schema, system, model),))

    def _key(self, prompt: str, schema: dict, system: str | None, model: str | None) -> str:
        blob = json.dumps([self.SEEN, model or self.default_model, system, schema, prompt], sort_keys=True)
        return "llm:" + hashlib.sha256(blob.encode()).hexdigest()


def make_llm(cfg: dict, backend: str | None = None) -> LLM:
    llm_cfg = cfg.get("llm", {})
    backend = backend or llm_cfg.get("backend", "claude-cli")
    if backend == "none":
        return NoLLM()
    if backend == "claude-cli":
        return ClaudeCLI(model=llm_cfg.get("model", "sonnet"), timeout=llm_cfg.get("timeout_seconds", 180))
    if backend == "fixture":
        return FixtureLLM(llm_cfg.get("fixture_dir", "tests/fixtures/llm"))
    if backend == "record":
        return FixtureLLM(llm_cfg.get("fixture_dir", "tests/fixtures/llm"),
                          inner=ClaudeCLI(model=llm_cfg.get("model", "sonnet")))
    raise ValueError(f"unknown llm backend {backend}")


def not_ok(out: Any) -> str | None:
    """Why an answer to "reply {"ok": true}" is one that no stage could use."""
    return None if isinstance(out, dict) and isinstance(out.get("ok"), bool) else "the answer was not the JSON that was asked for"


def probe(llm: LLM) -> str | None:
    """One tiny real call. None when the LLM answers, else the reason it can't."""
    inner = getattr(llm, "inner", None) or llm  # past the cache: a cached answer proves nothing
    schema = {"type": "object", "properties": {"ok": {"type": "boolean"}}, "required": ["ok"]}
    try:
        out = inner.complete_json('Reply {"ok": true}.', schema, tag="probe")
    except LLMUnavailable as e:
        return clean_error(str(e).removeprefix("claude-cli failed: "))
    why = not_ok(out)
    return clean_error(f"{why}: {str(out)[:80]}") if why else None


def available(llm: LLM) -> bool:
    return not isinstance(getattr(llm, "inner", llm), NoLLM)
