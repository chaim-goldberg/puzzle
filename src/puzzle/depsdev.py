"""deps.dev lookups (free, no key) for the adoption signal.

    GET /v3/projects/github.com%2F{owner}%2F{name}                 OpenSSF scorecard, stars, license
    GET /v3/projects/github.com%2F{owner}%2F{name}:packageversions packages built from the repo
    GET /v3/systems/{system}/packages/{name}                       versions (+ which is default)
    GET /v3alpha/systems/{system}/packages/{name}/versions/{v}:dependents   dependent counts (alpha)

Dependents are counted per *version*, so a release published yesterday has almost
none. We ask for the default version and for the newest version that is at least
`mature_days` old, and keep the larger count. All of it is best effort: any failure
just leaves the field as None.
"""

from __future__ import annotations

import re
import urllib.parse
from datetime import datetime, timezone

from .net import Fetcher
from .signals import parse_dt

BASE = "https://api.deps.dev"


def _q(s: str) -> str:
    return urllib.parse.quote(s, safe="")


def project(f: Fetcher, full_name: str) -> dict | None:
    resp = f.request(f"{BASE}/v3/projects/{_q('github.com/' + full_name.lower())}", cache_kind="other")
    if not resp.ok:
        return None
    return resp.json()


def packages(f: Fetcher, full_name: str) -> list[dict]:
    """Distinct (system, name) packages whose versions name this repo as source, with version counts."""
    data = f.get_json(f"{BASE}/v3/projects/{_q('github.com/' + full_name.lower())}:packageversions",
                      cache_kind="other")
    counts: dict[tuple[str, str], int] = {}
    for v in (data or {}).get("versions", []):
        k = v.get("versionKey") or {}
        key = (k.get("system", ""), k.get("name", ""))
        counts[key] = counts.get(key, 0) + 1
    return [{"system": s, "name": n, "versions": c} for (s, n), c in
            sorted(counts.items(), key=lambda kv: -kv[1]) if s and n]


def _norm(s: str) -> str:
    return re.sub(r"[^a-z0-9]", "", s.lower().rsplit("/", 1)[-1])


def _related(pkg: str, names: list[str]) -> bool:
    a = _norm(pkg)
    for n in names:
        b = _norm(n)
        if not a or not b:
            continue
        short, long_ = sorted((a, b), key=len)
        if short == long_ or (len(short) >= 4 and short in long_ and len(short) / len(long_) >= 0.55):
            return True
    return False


def primary_package(pkgs: list[dict], repo_name: str, owner: str = "") -> dict | None:
    """The registry package that represents the repo: its name must resemble the repo (or owner) name.

    deps.dev also lists packages that merely *claim* the repo as source (republished forks such
    as pydejavu-rollong for worldveil/dejavu); those are not the repo's own and are ignored.
    GO module entries exist for every GitHub repo and are ignored too.
    """
    real = [p for p in pkgs if p["system"].upper() != "GO"]
    names = [repo_name] + ([owner] if owner else [])
    same = [p for p in real if _norm(p["name"]) == _norm(repo_name)]
    related = same or [p for p in real if _related(p["name"], names)]
    return related[0] if related else None


def dependents(f: Fetcher, system: str, name: str, mature_days: int = 180) -> tuple[int | None, str | None]:
    pkg = f.get_json(f"{BASE}/v3/systems/{system.lower()}/packages/{_q(name)}", cache_kind="other")
    versions = (pkg or {}).get("versions") or []
    if not versions:
        return None, None
    now = datetime.now(timezone.utc)
    default = next((v for v in versions if v.get("isDefault")), versions[-1])
    dated = sorted((v for v in versions if parse_dt(v.get("publishedAt"))),
                   key=lambda v: parse_dt(v["publishedAt"]))
    mature = [v for v in dated if (now - parse_dt(v["publishedAt"])).days >= mature_days]
    tries = [default] + ([mature[-1]] if mature and mature[-1] is not default else [])
    best: tuple[int | None, str | None] = (None, None)
    for v in tries:
        ver = (v.get("versionKey") or {}).get("version")
        if not ver:
            continue
        d = f.get_json(f"{BASE}/v3alpha/systems/{system.lower()}/packages/{_q(name)}/versions/{_q(ver)}:dependents",
                       cache_kind="other")
        if d and isinstance(d.get("dependentCount"), int):
            if best[0] is None or d["dependentCount"] > best[0]:
                best = (d["dependentCount"], ver)
    return best


def adoption_facts(f: Fetcher, full_name: str, repo_name: str, mature_days: int = 180) -> dict:
    """Everything the adoption part needs, as one JSON-able dict (stored as a fact)."""
    out: dict = {"found": False}
    try:
        proj = project(f, full_name)
    except Exception as e:  # network / offline miss
        return {"found": False, "error": f"{type(e).__name__}: {e}"[:200]}
    if not proj:
        return out
    out["found"] = True
    sc = proj.get("scorecard") or {}
    out["scorecard"] = sc.get("overallScore")
    out["scorecard_date"] = sc.get("date")
    maint = next((c for c in sc.get("checks") or [] if c.get("name") == "Maintained"), None)
    out["maintained"] = maint.get("score") if maint else None
    out["license"] = proj.get("license")
    try:
        pk = packages(f, full_name)
        out["packages"] = [p for p in pk if p["system"].upper() != "GO"]
        prim = primary_package(pk, repo_name, full_name.split("/", 1)[0])
        if prim:
            out["primary_package"] = f"{prim['system'].lower()}:{prim['name']}"
            out["dependents"], out["dependents_version"] = dependents(f, prim["system"], prim["name"], mature_days)
        elif out["packages"]:
            out["note"] = "packages naming this repo as source do not match its name (likely republished copies)"
    except Exception as e:
        out["error"] = f"{type(e).__name__}: {e}"[:200]
    return out
