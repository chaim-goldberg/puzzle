"""SQLite data layer.

One file (data/puzzle.sqlite). Repos are keyed by GitHub's numeric id, never
by name. Every scraped fact keeps its source and fetch date. The HTTP cache
lives in the same file (table http_cache) so reruns cost nothing; clear it
with `puzzle db clear-cache` without losing repo facts.

Private repos are never stored (github.py drops them), and an export holds only repos known to
be public: a store can be older than that rule.

Nothing here is GitHub-specific beyond the repo columns, and everything can
be exported to CSV/JSON (`puzzle db export`), so the store is never a trap.
"""

from __future__ import annotations

import csv
import json
import re
import sqlite3
import threading
import time
import urllib.parse
from collections.abc import Iterable
from pathlib import Path
from typing import Any

from .models import Repo, now_iso

SCHEMA = """
CREATE TABLE IF NOT EXISTS repos (
    id INTEGER PRIMARY KEY,
    full_name TEXT NOT NULL,
    description TEXT,
    stars INTEGER,
    forks INTEGER,
    open_issues INTEGER,
    license_spdx TEXT,
    archived INTEGER,
    is_fork INTEGER,
    is_template INTEGER,
    pushed_at TEXT,
    created_at TEXT,
    default_branch TEXT,
    topics TEXT,          -- JSON list
    language TEXT,
    homepage TEXT,
    html_url TEXT,
    source TEXT,          -- where these columns came from (github:search, github:repo, ...)
    fetched_at TEXT,
    private INTEGER       -- NULL: not known
);
CREATE INDEX IF NOT EXISTS repos_name ON repos(full_name COLLATE NOCASE);

-- every name a repo has been seen under (renames: prisma/prisma -> prisma/orm)
CREATE TABLE IF NOT EXISTS repo_names (
    repo_id INTEGER NOT NULL,
    full_name TEXT NOT NULL COLLATE NOCASE,
    first_seen TEXT,
    last_seen TEXT,
    PRIMARY KEY (repo_id, full_name)
);
CREATE INDEX IF NOT EXISTS repo_names_name ON repo_names(full_name COLLATE NOCASE);

-- fetched text: README, LICENSE, manifests, file trees, repo maps
CREATE TABLE IF NOT EXISTS documents (
    repo_id INTEGER NOT NULL,
    kind TEXT NOT NULL,       -- readme | license | manifest | tree | repomap | notice | other
    path TEXT NOT NULL,       -- path inside the repo ('' if n/a)
    content TEXT,
    sha TEXT,                 -- blob or commit sha when known
    source TEXT,
    fetched_at TEXT,
    PRIMARY KEY (repo_id, kind, path)
);

-- scalar or JSON facts with provenance: contributors, stargazer sample, scorecard, dependents...
CREATE TABLE IF NOT EXISTS facts (
    repo_id INTEGER NOT NULL,
    key TEXT NOT NULL,
    value TEXT,               -- JSON
    source TEXT,
    fetched_at TEXT,
    PRIMARY KEY (repo_id, key)
);

CREATE TABLE IF NOT EXISTS http_cache (
    key TEXT PRIMARY KEY,
    url TEXT,
    status INTEGER,
    headers TEXT,             -- JSON
    body TEXT,
    bytes INTEGER,
    fetched_at REAL,
    expires_at REAL           -- 0 = never
);

CREATE TABLE IF NOT EXISTS api_calls (
    ts TEXT,
    resource TEXT,            -- search | code_search | core | deps_dev | osv | npm | llm
    url TEXT,
    cached INTEGER,
    status INTEGER,
    bytes INTEGER,
    ms INTEGER,
    tag TEXT                  -- run or eval id
);
"""

EXPORTABLE = ("repos", "repo_names", "documents", "facts", "api_calls")

# the repo an API address names, by name or by id
_REPO_URL = re.compile(r"^https://(?:api\.github\.com/(?:repos/(?P<name>[^/?]+/[^/?]+)|repositories/(?P<id>\d+))"
                       r"|api\.deps\.dev/v3/projects/github\.com%2F(?P<project>[^/?:]+))", re.I)


class Database:
    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self.conn = sqlite3.connect(str(self.path), check_same_thread=False, timeout=30)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA journal_mode=WAL")
        self.wait_at_most(30)
        self.conn.executescript(SCHEMA)
        self._add_column("repos", "private", "INTEGER")
        self.conn.commit()

    def _add_column(self, table: str, name: str, kind: str) -> None:
        """For a store made before the column existed."""
        def there() -> bool:
            return name in {r["name"] for r in self.conn.execute(f"PRAGMA table_info({table})")}

        if not there():
            try:
                self.conn.execute(f"ALTER TABLE {table} ADD COLUMN {name} {kind}")
            except sqlite3.OperationalError:
                if not there():  # otherwise another process was first
                    raise

    # -- low level -----------------------------------------------------------

    def wait_at_most(self, seconds: float) -> None:
        """How long to wait for another process that is writing."""
        self.conn.execute(f"PRAGMA busy_timeout={int(seconds * 1000)}")

    def execute(self, sql: str, params: Iterable[Any] = ()) -> sqlite3.Cursor:
        with self._lock:
            cur = self.conn.execute(sql, tuple(params))
            self.conn.commit()
            return cur

    def query(self, sql: str, params: Iterable[Any] = ()) -> list[dict]:
        with self._lock:
            return [dict(r) for r in self.conn.execute(sql, tuple(params)).fetchall()]

    def close(self) -> None:
        with self._lock:
            self.conn.close()

    # -- repos ---------------------------------------------------------------

    def upsert_repo(self, repo: Repo) -> None:
        """Newer facts replace older ones, never the other way round: a cached reply can be older than the row."""
        now = now_iso()
        with self._lock:
            self.conn.execute(
                """INSERT INTO repos (id, full_name, description, stars, forks, open_issues,
                       license_spdx, archived, is_fork, is_template, pushed_at, created_at,
                       default_branch, topics, language, homepage, html_url, source, fetched_at, private)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
                   ON CONFLICT(id) DO UPDATE SET
                       full_name=excluded.full_name, description=excluded.description,
                       stars=excluded.stars, forks=excluded.forks, open_issues=excluded.open_issues,
                       license_spdx=excluded.license_spdx, archived=excluded.archived,
                       is_fork=excluded.is_fork, is_template=excluded.is_template,
                       pushed_at=excluded.pushed_at, created_at=excluded.created_at,
                       default_branch=COALESCE(excluded.default_branch, repos.default_branch),
                       topics=excluded.topics, language=excluded.language,
                       homepage=excluded.homepage, html_url=excluded.html_url,
                       source=excluded.source, fetched_at=excluded.fetched_at,
                       private=COALESCE(excluded.private, repos.private)
                   WHERE repos.fetched_at IS NULL OR excluded.fetched_at >= repos.fetched_at""",
                (
                    repo.id, repo.full_name, repo.description, repo.stars, repo.forks,
                    repo.open_issues, repo.license_spdx, int(repo.archived), int(repo.is_fork),
                    int(repo.is_template), repo.pushed_at, repo.created_at, repo.default_branch,
                    json.dumps(repo.topics), repo.language, repo.homepage, repo.html_url,
                    repo.source, repo.fetched_at, None if repo.private is None else int(repo.private),
                ),
            )
            if repo.private is not None:  # a newer row from before this column existed says nothing about it
                self.conn.execute("UPDATE repos SET private=? WHERE id=? AND private IS NULL", (int(repo.private), repo.id))
            self.conn.execute(
                """INSERT INTO repo_names (repo_id, full_name, first_seen, last_seen)
                   VALUES (?,?,?,?)
                   ON CONFLICT(repo_id, full_name) DO UPDATE SET last_seen=excluded.last_seen""",
                (repo.id, repo.full_name, now, now),
            )
            self.conn.commit()

    def hide_repo(self, repo_id: int) -> None:
        """GitHub no longer shows this repo to everyone. What was stored while it did is kept, and shown to nobody."""
        self.execute("UPDATE repos SET private=1, fetched_at=? WHERE id=?", (now_iso(), repo_id))

    @staticmethod
    def _row_to_repo(row: dict) -> Repo:
        row = dict(row)
        row["topics"] = json.loads(row.get("topics") or "[]")
        for b in ("archived", "is_fork", "is_template"):
            row[b] = bool(row.get(b))
        return Repo(**{k: v for k, v in row.items() if k in Repo.model_fields and v is not None})

    def get_repo(self, repo_id: int) -> Repo | None:
        rows = self.query("SELECT * FROM repos WHERE id=?", (repo_id,))
        return self._row_to_repo(rows[0]) if rows else None

    def find_repo(self, full_name: str) -> Repo | None:
        """Look up by current or any past name."""
        rows = self.query("SELECT * FROM repos WHERE full_name=? COLLATE NOCASE", (full_name,))
        if not rows:
            ids = self.query(
                "SELECT repo_id FROM repo_names WHERE full_name=? COLLATE NOCASE", (full_name,)
            )
            if ids:
                rows = self.query("SELECT * FROM repos WHERE id=?", (ids[0]["repo_id"],))
        return self._row_to_repo(rows[0]) if rows else None

    def name_history(self, repo_id: int) -> list[dict]:
        return self.query(
            "SELECT full_name, first_seen, last_seen FROM repo_names WHERE repo_id=? ORDER BY first_seen, rowid",
            (repo_id,),
        )

    def add_alias(self, repo_id: int, full_name: str) -> None:
        """Record an old name that redirected to this repo."""
        now = now_iso()
        self.execute(
            """INSERT INTO repo_names (repo_id, full_name, first_seen, last_seen) VALUES (?,?,?,?)
               ON CONFLICT(repo_id, full_name) DO NOTHING""",
            (repo_id, full_name, now, now),
        )

    # -- documents & facts ---------------------------------------------------

    def put_document(self, repo_id: int, kind: str, path: str, content: str | None,
                     source: str, sha: str | None = None) -> None:
        self.execute(
            """INSERT INTO documents (repo_id, kind, path, content, sha, source, fetched_at)
               VALUES (?,?,?,?,?,?,?)
               ON CONFLICT(repo_id, kind, path) DO UPDATE SET content=excluded.content,
                   sha=excluded.sha, source=excluded.source, fetched_at=excluded.fetched_at""",
            (repo_id, kind, path, content, sha, source, now_iso()),
        )

    def get_document(self, repo_id: int, kind: str, path: str = "") -> dict | None:
        rows = self.query(
            "SELECT * FROM documents WHERE repo_id=? AND kind=? AND path=?", (repo_id, kind, path)
        )
        return rows[0] if rows else None

    def documents(self, repo_id: int, kind: str | None = None) -> list[dict]:
        if kind:
            return self.query("SELECT * FROM documents WHERE repo_id=? AND kind=?", (repo_id, kind))
        return self.query("SELECT * FROM documents WHERE repo_id=?", (repo_id,))

    def put_fact(self, repo_id: int, key: str, value: Any, source: str) -> None:
        self.execute(
            """INSERT INTO facts (repo_id, key, value, source, fetched_at) VALUES (?,?,?,?,?)
               ON CONFLICT(repo_id, key) DO UPDATE SET value=excluded.value,
                   source=excluded.source, fetched_at=excluded.fetched_at""",
            (repo_id, key, json.dumps(value), source, now_iso()),
        )

    def get_fact(self, repo_id: int, key: str) -> Any:
        rows = self.query("SELECT value FROM facts WHERE repo_id=? AND key=?", (repo_id, key))
        return json.loads(rows[0]["value"]) if rows else None

    def facts(self, repo_id: int) -> list[dict]:
        return self.query("SELECT key, value, source, fetched_at FROM facts WHERE repo_id=?", (repo_id,))

    # -- HTTP cache ----------------------------------------------------------

    def cache_get(self, key: str) -> dict | None:
        rows = self.query("SELECT * FROM http_cache WHERE key=?", (key,))
        if not rows:
            return None
        row = rows[0]
        if row["expires_at"] and row["expires_at"] < time.time():
            return None
        row["headers"] = json.loads(row["headers"] or "{}")
        return row

    def cache_put(self, key: str, url: str, status: int, headers: dict, body: str,
                  ttl_hours: float) -> None:
        now = time.time()
        expires = now + ttl_hours * 3600 if ttl_hours else 0
        self.execute(
            """INSERT INTO http_cache (key, url, status, headers, body, bytes, fetched_at, expires_at)
               VALUES (?,?,?,?,?,?,?,?)
               ON CONFLICT(key) DO UPDATE SET status=excluded.status, headers=excluded.headers,
                   body=excluded.body, bytes=excluded.bytes, fetched_at=excluded.fetched_at,
                   expires_at=excluded.expires_at""",
            (key, url, status, json.dumps(headers), body, len(body.encode()), now, expires),
        )

    def clear_cache(self, url_like: str | None = None) -> int:
        if url_like:
            cur = self.execute("DELETE FROM http_cache WHERE url LIKE ?", (url_like,))
        else:
            cur = self.execute("DELETE FROM http_cache")
        return cur.rowcount

    # -- call log ------------------------------------------------------------

    def log_call(self, resource: str, url: str, cached: bool, status: int, nbytes: int,
                 ms: int, tag: str | None = None) -> None:
        self.execute(
            "INSERT INTO api_calls (ts, resource, url, cached, status, bytes, ms, tag) VALUES (?,?,?,?,?,?,?,?)",
            (now_iso(), resource, url, int(cached), status, nbytes, ms, tag),
        )

    # -- inspection & export -------------------------------------------------

    def summary(self) -> dict:
        out = {}
        for t in ("repos", "repo_names", "documents", "facts", "http_cache", "api_calls"):
            out[t] = self.query(f"SELECT COUNT(*) AS n FROM {t}")[0]["n"]
        out["live_calls"] = self.query("SELECT COUNT(*) AS n FROM api_calls WHERE cached=0")[0]["n"]
        out["cached_calls"] = self.query("SELECT COUNT(*) AS n FROM api_calls WHERE cached=1")[0]["n"]
        return out

    def _public_only(self, table: str, rows: list[dict]) -> list[dict]:
        """Without every row that is about, or names, a repo not known to be public."""
        public = {r["id"] for r in self.query("SELECT id FROM repos WHERE private=0")}
        names: dict[str, set[int]] = {}
        for r in self.query("SELECT id, full_name FROM repos UNION SELECT repo_id, full_name FROM repo_names"):
            names.setdefault(r["full_name"].lower(), set()).add(r["id"])

        def may_show(row: dict) -> bool:
            if table == "api_calls":
                m = _REPO_URL.match(row["url"] or "")
                if m is None:
                    return True
                name = urllib.parse.unquote(m["name"] or m["project"] or "").lower()
                ids = {int(m["id"])} if m["id"] else names.get(name)
                return bool(ids) and ids <= public
            if row["id" if table == "repos" else "repo_id"] not in public:
                return False
            if table == "facts" and row["key"] in ("fork_parent", "fork_source"):  # these name another repo
                return ((json.loads(row["value"] or "null") or {}).get("id")) in public
            return True

        return [r for r in rows if may_show(r)]

    def export(self, table: str, fmt: str, out_path: str | Path) -> tuple[int, int]:
        """-> (rows written, rows left out because they are about a repo not known to be public)"""
        if table not in EXPORTABLE:
            raise ValueError(f"table must be one of {EXPORTABLE}")
        found = self.query(f"SELECT * FROM {table}")
        rows = self._public_only(table, found)
        out_path = Path(out_path)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        if fmt == "json":
            out_path.write_text(json.dumps(rows, indent=2, default=str))
        elif fmt == "csv":
            with open(out_path, "w", newline="") as f:
                if rows:
                    w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
                    w.writeheader()
                    w.writerows(rows)
        else:
            raise ValueError("fmt must be json or csv")
        return len(rows), len(found) - len(rows)
