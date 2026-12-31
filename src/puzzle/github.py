"""GitHub API client: thin, cached, trimmed.

A private repo the user's login can open is treated as not there: it is never stored or returned.
Responses are always trimmed to what Puzzle keeps (search-run-1: a raw search
response is ~14k tokens, trimmed ~400). Every repo seen is upserted into the
data layer by numeric id.
"""

from __future__ import annotations

import base64
import json
import re
import urllib.parse
from datetime import UTC, datetime
from typing import Any

from .db import Database
from .models import Repo
from .net import Fetcher

API = "https://api.github.com"
STAR_ACCEPT = "application/vnd.github.star+json"


def trim_repo(item: dict, source: str, fetched_at: float) -> Repo:
    lic = item.get("license") or {}
    return Repo(
        id=item["id"],
        full_name=item["full_name"],
        description=(item.get("description") or "")[:300] or None,
        stars=item.get("stargazers_count", 0) or 0,
        forks=item.get("forks_count", 0) or 0,
        open_issues=item.get("open_issues_count", 0) or 0,
        license_spdx=lic.get("spdx_id") if lic else None,
        archived=bool(item.get("archived")),
        is_fork=bool(item.get("fork")),
        is_template=bool(item.get("is_template")),
        private=item.get("private"),
        pushed_at=item.get("pushed_at"),
        created_at=item.get("created_at"),
        default_branch=item.get("default_branch"),
        topics=item.get("topics") or [],
        language=item.get("language"),
        homepage=item.get("homepage") or None,
        html_url=item.get("html_url"),
        fetched_at=datetime.fromtimestamp(fetched_at, UTC).replace(microsecond=0).isoformat(),
        source=source,
    )


def last_page_from_link(link: str | None) -> int | None:
    if not link:
        return None
    m = re.search(r'[?&]page=(\d+)>;\s*rel="last"', link)
    return int(m.group(1)) if m else None


class GitHub:
    def __init__(self, fetcher: Fetcher, db: Database, per_page: int = 10):
        self.f = fetcher
        self.db = db
        self.per_page = per_page

    # -- search --------------------------------------------------------------

    def search_repos(self, q: str, sort: str | None = None, per_page: int | None = None) -> tuple[list[Repo], int]:
        """Repo search. Returns (trimmed repos in rank order, total_count). [] on a bad query or no answer.

        An empty or short list is not proof that nothing exists: searches that failed or that GitHub cut
        short (`incomplete_results`) are counted in CallStats.failed_searches by the fetcher."""
        params = {"q": q, "per_page": str(per_page or self.per_page)}
        if sort:
            params["sort"] = sort
            params["order"] = "desc"
        url = f"{API}/search/repositories?{urllib.parse.urlencode(params)}"
        resp = self.f.request(url, cache_kind="search")
        data = resp.json() if resp.ok else None
        if not data:
            return [], 0
        repos = []
        for it in data.get("items", []):
            if it.get("private"):
                self.db.hide_repo(it["id"])
                continue
            repos.append(trim_repo(it, "github:search", resp.fetched_at))
            self.db.upsert_repo(repos[-1])
        self.f.add_trimmed(sum(len(r.model_dump_json(include={"full_name", "stars", "license_spdx", "description"})) for r in repos))
        return repos, int(data.get("total_count", 0))

    def search_code(self, q: str, per_page: int | None = None) -> list[dict]:
        """Code search (10/min). Returns [{repo_id, full_name, path}]."""
        params = {"q": q, "per_page": str(per_page or self.per_page)}
        url = f"{API}/search/code?{urllib.parse.urlencode(params)}"
        data = self.f.get_json(url, cache_kind="search")
        if not data:
            return []
        out = []
        for it in data.get("items", []):
            repo = it.get("repository") or {}
            out.append({"repo_id": repo.get("id"), "full_name": repo.get("full_name"), "path": it.get("path")})
        return out

    # -- repo details ----------------------------------------------------------

    def get_repo(self, ref: str | int) -> Repo | None:
        """Fetch by 'owner/name' (follows renames) or numeric id. None if there is no such public repo."""
        url = f"{API}/repositories/{ref}" if isinstance(ref, int) or str(ref).isdigit() else f"{API}/repos/{ref}"
        resp = self.f.request(url, cache_kind="repo")
        data = resp.json() if resp.ok else None
        if not data or "id" not in data:
            return None
        if data.get("private"):
            self.db.hide_repo(data["id"])
            return None
        repo = trim_repo(data, "github:repo", resp.fetched_at)
        self.db.upsert_repo(repo)
        if isinstance(ref, str) and not ref.isdigit() and ref.lower() != repo.full_name.lower():
            self.db.add_alias(repo.id, ref)  # renamed: remember the old name
        for key in ("parent", "source"):
            if origin := data.get(key):
                keep = {k: origin.get(k) for k in ("id", "full_name", "private")} if not origin.get("private") else None
                self.db.put_fact(repo.id, f"fork_{key}", keep, "github:repo")
        return repo

    def resolve_id(self, full_name: str) -> int | None:
        known = self.db.find_repo(full_name)
        if known:
            return known.id
        repo = self.get_repo(full_name)
        return repo.id if repo else None

    def readme(self, full_name: str) -> tuple[str | None, str | None]:
        """(text, path) of the repo's README."""
        data = self.f.get_json(f"{API}/repos/{full_name}/readme", cache_kind="content")
        if not data or "content" not in data:
            return None, None
        return _b64(data["content"]), data.get("path")

    def file_text(self, full_name: str, path: str, ref: str | None = None) -> str | None:
        q = f"?ref={urllib.parse.quote(ref)}" if ref else ""
        data = self.f.get_json(f"{API}/repos/{full_name}/contents/{urllib.parse.quote(path)}{q}", cache_kind="content")
        if not data or isinstance(data, list) or "content" not in data:
            return None
        return _b64(data["content"])

    def license_info(self, full_name: str) -> dict | None:
        """GitHub's license endpoint: detected SPDX id, file path, and file text."""
        data = self.f.get_json(f"{API}/repos/{full_name}/license", cache_kind="content")
        if not data or "license" not in data:
            return None
        return {
            "spdx": (data.get("license") or {}).get("spdx_id"),
            "path": data.get("path"),
            "text": _b64(data.get("content", "")),
        }

    def tree(self, full_name: str, ref: str) -> tuple[list[dict], bool]:
        """Recursive file tree at ref: [{path, type, size, mode}], truncated flag. Mode 120000 is a link; "" is not known."""
        data = self.f.get_json(f"{API}/repos/{full_name}/git/trees/{urllib.parse.quote(ref)}?recursive=1", cache_kind="content")
        if not data:
            return [], False
        items = [{"path": t["path"], "type": t["type"], "size": t.get("size", 0), "mode": t.get("mode") or ""} for t in data.get("tree", [])]
        return items, bool(data.get("truncated"))

    def head_sha(self, full_name: str, branch: str) -> str | None:
        # the sha media type returns the bare 40-char sha as the body (cheap, not JSON)
        resp = self.f.request(f"{API}/repos/{full_name}/commits/{urllib.parse.quote(branch)}",
                              headers={"Accept": "application/vnd.github.sha"}, cache_kind="repo")
        sha = resp.body.strip() if resp.ok else ""
        return sha if re.fullmatch(r"[0-9a-f]{40}", sha) else None

    def contributors_count(self, full_name: str) -> int | None:
        resp = self.f.request(f"{API}/repos/{full_name}/contributors?per_page=1&anon=1", cache_kind="repo")
        if not resp.ok:
            return None
        last = last_page_from_link(resp.headers.get("link"))
        if last:
            return last
        try:
            return len(resp.json() or [])
        except Exception:
            return None

    def latest_release(self, full_name: str) -> dict | None:
        data = self.f.get_json(f"{API}/repos/{full_name}/releases?per_page=1", cache_kind="repo")
        if not data:
            return None
        r = data[0]
        return {"tag": r.get("tag_name"), "published_at": r.get("published_at")}

    def closed_issues_sample(self, full_name: str, n: int = 30) -> list[dict]:
        data = self.f.get_json(f"{API}/repos/{full_name}/issues?state=closed&per_page={n}&sort=updated", cache_kind="repo")
        if not data:
            return []
        return [
            {"created_at": i.get("created_at"), "closed_at": i.get("closed_at"), "comments": i.get("comments", 0),
             "is_pr": "pull_request" in i}
            for i in data
        ]

    def stargazer_page(self, full_name: str, page: int, per_page: int = 100) -> tuple[list[dict], int | None]:
        """One page of stargazers with starred_at dates; returns (rows, last_page)."""
        resp = self.f.request(
            f"{API}/repos/{full_name}/stargazers?per_page={per_page}&page={page}",
            headers={"Accept": STAR_ACCEPT}, cache_kind="stargazers",
        )
        if not resp.ok:
            return [], None
        rows = [{"starred_at": s.get("starred_at"), "login": (s.get("user") or {}).get("login")}
                for s in (resp.json() or [])]
        return rows, last_page_from_link(resp.headers.get("link"))

    def recent_stars(self, full_name: str, pages: int = 2) -> dict:
        """Recent stars from the public events feed (WatchEvent = starred).

        GitHub hides stargazer lists (REST 404, GraphQL empty) but the events feed still
        shows who starred and when, for the last 90 days and at most 300 events.
        """
        stars: list[dict] = []
        forks = events = 0
        for page in range(1, max(1, pages) + 1):
            data = self.f.get_json(f"{API}/repos/{full_name}/events?per_page=100&page={page}",
                                   cache_kind="stargazers")
            if not data:
                break
            for e in data:
                events += 1
                if e.get("type") == "WatchEvent":
                    stars.append({"login": (e.get("actor") or {}).get("login"), "starred_at": e.get("created_at")})
                elif e.get("type") == "ForkEvent":
                    forks += 1
            if len(data) < 100:
                break
        return {"stars": stars, "forks": forks, "events": events}

    def user(self, login: str) -> dict | None:
        data = self.f.get_json(f"{API}/users/{login}", cache_kind="stargazers")
        if not data:
            return None
        keep = ("login", "public_repos", "followers", "following", "created_at", "bio")
        return {k: data.get(k) for k in keep}


def _b64(content: str) -> str:
    try:
        return base64.b64decode(content).decode("utf-8", "replace")
    except Exception:
        return ""


def dumps(obj: Any) -> str:
    return json.dumps(obj, default=str)
