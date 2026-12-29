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
import re
import subprocess
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Protocol

from .models import CallStats


class LLMUnavailable(RuntimeError):
    pass


_CLEAN = [  # what a failing CLI prints ends up in runs/, which people commit
    (re.compile(r"://[^/\s@]+@"), "://"),  # logins inside URLs
    (re.compile(r"(?i)\b(bearer|token|api[-_ ]?key|password)\b(\s*[:=]\s*|\s+)\S+"), r"\1 <hidden>"),
    (re.compile(r"\b(?:sk-|gh[a-z]_|github_pat_|xox[a-z]-)[\w-]{8,}"), "<hidden>"),
    (re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+"), "<email>"),
    (re.compile(r"(?:/Users|/home)/[^/\s:]+|\b[A-Za-z]:\\Users\\[^\\\s]+"), "~"),
]


def clean_error(text: Any) -> str:
    """An error as one short line without home paths, emails or credentials."""
    s = " ".join(str(text or "").split())
    for pattern, put in _CLEAN:
        s = pattern.sub(put, s)
    return (s if len(s) <= 240 else s[:239] + "…") or "no reason given"


@dataclass
class LLMLog:
    """What happened to the LLM calls of one stage. Stages may fall back to rules, but the run has to say so."""

    asked: int = 0
    failed: list[str] = field(default_factory=list)  # one reason per failed call
    fell_back: dict[str, str] = field(default_factory=dict)  # piece id -> why rules decided instead
    lock: Any = field(default_factory=threading.Lock, repr=False)

    def fall_back(self, who: str, why: Any) -> None:
        with self.lock:
            self.fell_back[who] = clean_error(why)

    def recovered(self, who: str) -> None:
        with self.lock:
            self.fell_back.pop(who, None)

    def summary(self, unit: str = "piece") -> str | None:
        if not self.failed and not self.fell_back:
            return None
        n = max(len(self.failed), len(self.fell_back))  # an answer nobody could use is a failed call too
        who = sorted(self.fell_back)  # threads finish in any order
        what = (f"rules decided instead for {len(who)} {unit}(s): {', '.join(who[:8])}{', ...' if len(who) > 8 else ''}"
                if who else f"every {unit} still got an LLM answer")
        return f"{n} of {max(n, self.asked)} call(s); {what}. {[*self.fell_back.values(), *self.failed][-1]}"


class LLM(Protocol):
    name: str
    stats: CallStats

    def complete_json(self, prompt: str, schema: dict, *, system: str | None = None,
                      model: str | None = None, tag: str | None = None) -> dict: ...


DEFAULT_SYSTEM = (
    "You are a careful software engineering analyst inside a tool called Puzzle. "
    "Answer only with JSON matching the given schema. Be concise and concrete."
)


class NoLLM:
    name = "none"

    def __init__(self) -> None:
        self.stats = CallStats()

    def complete_json(self, prompt: str, schema: dict, **kw: Any) -> dict:
        raise LLMUnavailable("LLM backend is 'none'")


class ClaudeCLI:
    name = "claude-cli"

    def __init__(self, model: str = "sonnet", timeout: float = 180, binary: str = "claude"):
        self.model = model
        self.timeout = timeout
        self.binary = binary
        self.stats = CallStats()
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
        t0 = time.time()
        last_err = ""
        for _attempt in range(2):
            try:
                p = subprocess.run(cmd, input=prompt, capture_output=True, text=True, timeout=self.timeout)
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
            return result
        raise LLMUnavailable(f"claude-cli failed: {last_err}")


class FixtureLLM:
    """Replays answers keyed by tag (preferred) or prompt hash. Records if `inner` given."""

    name = "fixture"

    def __init__(self, directory: str | Path, inner: LLM | None = None):
        self.dir = Path(directory)
        self.inner = inner
        self.stats = CallStats()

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

    def __init__(self, inner: LLM, db, ttl_hours: float = 720, model: str | None = None):
        self.inner = inner
        self.db = db
        self.ttl = ttl_hours
        self.name = inner.name
        self.default_model = model

    @property
    def stats(self) -> CallStats:  # type: ignore[override]
        return self.inner.stats

    def complete_json(self, prompt: str, schema: dict, *, system: str | None = None,
                      model: str | None = None, tag: str | None = None) -> dict:
        blob = json.dumps([model or self.default_model, system, schema, prompt], sort_keys=True)
        key = "llm:" + hashlib.sha256(blob.encode()).hexdigest()
        hit = self.db.cache_get(key)
        if hit is not None:
            self.inner.stats.cached_calls += 1
            return json.loads(hit["body"])
        result = self.inner.complete_json(prompt, schema, system=system, model=model, tag=tag)
        # cache only well-formed answers: a malformed one would otherwise repeat for the TTL
        required = schema.get("required", []) if isinstance(schema, dict) else []
        if isinstance(result, dict) and all(k in result for k in required):
            self.db.cache_put(key, f"llm://{self.name}/{tag or ''}", 200, {}, json.dumps(result), self.ttl)
        return result

    def forget(self, prompt: str, schema: dict, *, system: str | None = None, model: str | None = None) -> None:
        """Drop a cached answer (callers use this when their own validation rejects it)."""
        blob = json.dumps([model or self.default_model, system, schema, prompt], sort_keys=True)
        self.db.execute("DELETE FROM http_cache WHERE key=?", ("llm:" + hashlib.sha256(blob.encode()).hexdigest(),))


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


def probe(llm: LLM) -> str | None:
    """One tiny real call. None when the LLM answers, else the reason it can't."""
    inner = getattr(llm, "inner", None) or llm  # past the cache: a cached answer proves nothing
    schema = {"type": "object", "properties": {"ok": {"type": "boolean"}}, "required": ["ok"]}
    try:
        inner.complete_json('Reply {"ok": true}.', schema, tag="probe")
    except LLMUnavailable as e:
        return clean_error(str(e).removeprefix("claude-cli failed: "))
    return None


def available(llm: LLM) -> bool:
    return not isinstance(getattr(llm, "inner", llm), NoLLM)
