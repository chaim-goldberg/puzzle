"""Stage 5: read candidates cheapest-first.

For each piece, the top `read.top_n` eligible candidates are read (each repo once,
even if it is a candidate for several pieces), in this order:

1. README (API) -> trimmed excerpt, plus any "licensed under" statement.
2. License: GitHub's detection + our fingerprint match on the LICENSE text +
   other root license files (LICENSE-MIT, COPYING.LESSER...) + manifest license
   field + README statement; resolved into one verdict (licenses.resolve_license).
   LICENSE text is stored as document kind "license", NOTICE files as "notice".
3. File tree (API, at the head commit) -> counts, source size by language,
   top-level summary, entry points, manifests (fetched and parsed), head SHA.
4. Deep read (top `read.deep_top_n` per piece): shallow blob-filtered clone into
   sandbox/, a repo map of signatures (tree-sitter or regex), SPDX headers and
   copyright lines from source files, vendored license files, scancode if present.
   Cloned code is never executed and its dependencies are never installed.
5. Which registry packages are really this repo's (identity.py): the names later stages may print.
6. OSV advisories and registry status for those packages (free, keyless).

One repo failing never stops the stage: its report carries `errors`.
"""

from __future__ import annotations

import json
import re

from .context import Context
from .identity import ECOSYSTEMS, attach, registry_url
from .licenses import (
    classify_spdx,
    copyright_lines,
    is_license_path,
    license_from_readme,
    read_license_text,
    resolve_license,
    scancode_available,
    scancode_scan,
    spdx_headers,
)
from .manifests import manifest_license, parse_manifest
from .models import LicenseClass, LicenseFinding, PieceSet, ReadReport, ReadResult, RepoMapEntry, ScoreResult
from .repomap import classify_tree, file_symbols, focus_terms, is_source, language_of, rank_files, render_map
from .sandbox import read_text, shallow_clone

OSV_URL = "https://api.osv.dev/v1/query"
GITHUB_API = "https://api.github.com"


# ---------------------------------------------------------------------------
# Stage entry point
# ---------------------------------------------------------------------------


def read(ctx: Context, pieces: PieceSet, scores: ScoreResult, top_n: int | None = None,
         deep_top_n: int | None = None) -> ReadResult:
    rcfg = ctx.cfg.get("read", {}) or {}
    top_n = int(rcfg.get("top_n", 3) if top_n is None else top_n)
    deep_top_n = int(rcfg.get("deep_top_n", 1) if deep_top_n is None else deep_top_n)
    by_id = {p.id: p for p in pieces.pieces}

    plan: dict[int, dict] = {}  # repo_id -> {full_name, deep, pieces}; insertion order = read order
    for ps in scores.pieces:
        eligible = [s for s in ps.scores if s.eligible][:top_n]
        for i, s in enumerate(eligible):
            e = plan.setdefault(s.repo_id, {"full_name": s.full_name, "deep": False, "pieces": []})
            e["deep"] = e["deep"] or i < deep_top_n
            e["pieces"].append(ps.piece_id)

    reports: list[ReadReport] = []
    with ctx.fetcher.track() as stats:
        for repo_id, e in plan.items():
            texts: list[str] = []
            for pid in e["pieces"]:
                p = by_id.get(pid)
                if p:
                    texts += [p.title, p.description, p.queries.short, *p.queries.alternates, *p.queries.topics]
            try:
                rep = read_repo(ctx, e["full_name"], repo_id=repo_id, deep=e["deep"], terms=focus_terms(*texts))
            except Exception as ex:  # never crash the stage on one repo
                rep = ReadReport(repo_id=repo_id, full_name=e["full_name"], errors=[f"read failed: {type(ex).__name__}: {ex}"])
            reports.append(rep)
    return ReadResult(reports=reports, stats=stats)


# ---------------------------------------------------------------------------
# One repo
# ---------------------------------------------------------------------------


class _Steps:
    """Collect errors per step instead of raising."""

    def __init__(self, rep: ReadReport):
        self.rep = rep

    def run(self, name: str, fn, *a, **kw):
        try:
            return fn(*a, **kw)
        except Exception as ex:
            self.rep.errors.append(f"{name}: {type(ex).__name__}: {str(ex)[:200]}")
            return None


def read_repo(ctx: Context, full_name: str, *, repo_id: int | None = None, deep: bool = False,
              terms: set[str] | None = None) -> ReadReport:
    """Read one repo cheapest-first and return a compact ReadReport."""
    rcfg = ctx.cfg.get("read", {}) or {}
    repo = ctx.db.get_repo(repo_id) if repo_id else ctx.db.find_repo(full_name)
    if repo is None or not repo.default_branch:
        repo = _fetch_repo(ctx, full_name, repo_id) or repo
    if repo is None:
        return ReadReport(repo_id=repo_id or 0, full_name=full_name, errors=["repo not found via API"])
    full_name = repo.full_name
    branch = repo.default_branch or "HEAD"
    rep = ReadReport(repo_id=repo.id, full_name=full_name, default_branch=repo.default_branch)
    steps = _Steps(rep)
    findings: list[LicenseFinding] = []
    notices: list[str] = []

    # head commit first, so the tree and manifests are read at the same commit the ledger records
    rep.head_sha = steps.run("head_sha", ctx.gh.head_sha, full_name, branch)
    if rep.head_sha:
        ctx.db.put_fact(repo.id, "head_sha", rep.head_sha, "github:commits")
    ref = rep.head_sha or branch

    # 1. README
    readme = steps.run("readme", ctx.gh.readme, full_name)
    if readme and readme[0]:
        text, path = readme
        ctx.db.put_document(repo.id, "readme", path or "README", text, "github:readme", sha=rep.head_sha)
        rep.files_read.append(path or "README")
        rep.readme_excerpt = clean_readme(text, int(rcfg.get("readme_chars", 6000)))
        spdx, sentence = license_from_readme(text)
        if spdx:
            findings.append(LicenseFinding(spdx=spdx, license_class=classify_spdx(spdx), source="readme",
                                           confidence=0.7, file_path=path, notes=sentence[:160]))

    # 2. License (GitHub's detection + our fingerprint on the same text)
    n_err = len(rep.errors)
    lic = steps.run("license", ctx.gh.license_info, full_name)
    license_failure = None  # why the license endpoint gave nothing, when it was not a plain 404
    if lic is None:
        license_failure = (rep.errors[-1] if len(rep.errors) > n_err
                           else _license_endpoint_failure(ctx, full_name))
        if license_failure and len(rep.errors) == n_err:
            rep.errors.append(f"license: {license_failure}")
    # GitHub's repo license field (stored at search time) is a second view of the same detection;
    # it keeps an MIT repo from reading as "no license" when the license endpoint fails
    repo_spdx = repo.license_spdx
    if repo_spdx and repo_spdx not in ("NOASSERTION", "OTHER", "NONE"):
        findings.append(LicenseFinding(spdx=repo_spdx, license_class=classify_spdx(repo_spdx),
                                       source="github-repo-field", confidence=0.8,
                                       notes="GitHub repo metadata license field"))
    read_license_paths: set[str] = set()  # the ones whose text we have
    unread: list[str] = []  # what may hold other terms and wasn't read: it can't be called permissive then
    if lic:
        path, text = lic.get("path") or "LICENSE", lic.get("text") or ""
        if text.strip():
            read_license_paths.add(path)
        ctx.db.put_document(repo.id, "license", path, text, "github:license", sha=rep.head_sha)
        rep.files_read.append(path)
        cr = copyright_lines(text)
        gh_spdx = lic.get("spdx")
        if gh_spdx:
            findings.append(LicenseFinding(spdx=gh_spdx, license_class=classify_spdx(gh_spdx), source="github-api",
                                           confidence=0.5 if gh_spdx in ("NOASSERTION", "OTHER") else 0.9,
                                           copyright_lines=cr, file_path=path))
        findings += _text_findings(text, path, cr, gh_spdx)

    # 3. Tree, manifests, other root license files, NOTICE
    tree = steps.run("tree", ctx.gh.tree, full_name, ref)
    info = None
    if tree and tree[0]:
        items, truncated = tree
        info = classify_tree(items, truncated)
        _apply_tree(rep, info)
        compact = [[it["path"], it.get("size", 0)] for it in items if it.get("type") == "blob"][:20000]
        ctx.db.put_document(repo.id, "tree", "", json.dumps({"ref": ref, "truncated": truncated, "files": compact}),
                            "github:git/trees", sha=rep.head_sha)

        others = [p for p in info.license_files if p not in read_license_paths and not _CODE_FILE.search(p)]
        limit = int(rcfg.get("max_license_files", 3))
        if others[limit:]:
            unread.append(f"{len(others) - limit} more license files: {', '.join(others[limit:][:5])} not read")
        for path in others[:limit]:
            text = steps.run(f"license file {path}", ctx.gh.file_text, full_name, path, ref)
            if not (text or "").strip():
                unread.append(f"{path} could not be read")
            else:
                read_license_paths.add(path)
                ctx.db.put_document(repo.id, "license", path, text, "github:contents", sha=rep.head_sha)
                rep.files_read.append(path)
                findings += _text_findings(text, path, copyright_lines(text))

        for path in info.notice_files[:3]:
            text = steps.run(f"notice {path}", ctx.gh.file_text, full_name, path, ref)
            if text:
                ctx.db.put_document(repo.id, "notice", path, text, "github:contents", sha=rep.head_sha)
                rep.files_read.append(path)
                notices.append(path)

        manifests = []
        for path in sorted(info.manifests, key=lambda p: (p.count("/"), p))[:6]:
            text = steps.run(f"manifest {path}", ctx.gh.file_text, full_name, path, ref)
            if not text:
                continue
            ctx.db.put_document(repo.id, "manifest", path, text, "github:contents", sha=rep.head_sha)
            rep.files_read.append(path)
            m = parse_manifest(path, text)
            if m:
                manifests.append(m)
        rep.manifests = manifests
        spdx, m = manifest_license(manifests)
        if spdx and m:
            findings.append(LicenseFinding(spdx=spdx, license_class=classify_spdx(spdx), source="manifest",
                                           confidence=0.8, file_path=m.path, notes=f"license field: {m.license_field}"))

    # 4. Deep read
    if deep:
        steps.run("deep read", _deep_read, ctx, rep, info, findings, terms or set())

    # resolve one verdict from every finding
    rep.licenses = findings
    verdict = resolve_license(findings)
    if lic and not read_license_paths and not unread:
        unread.append(f"{lic.get('path') or 'LICENSE'} could not be read")
    if not read_license_paths:
        if license_failure:
            unread.insert(0, f"license endpoint failed ({license_failure[:120]})")
        if repo_spdx in ("NOASSERTION", "OTHER"):
            unread.append(f"GitHub's record of this repo says {repo_spdx}, a license it can't name")
    if info is None and verdict.license_class == LicenseClass.PERMISSIVE:
        unread.append("the file list could not be read, so there may be more license files")
    # a failed read is no evidence of "no license", and no proof of an open one either
    if unread and verdict.license_class in (LicenseClass.NONE, LicenseClass.PERMISSIVE):
        says = f"{verdict.source} say {verdict.spdx}" if verdict.spdx else "no license evidence either way"
        verdict = LicenseFinding(spdx="NOASSERTION", license_class=LicenseClass.UNKNOWN, source="none", confidence=0.3,
                                 copyright_lines=verdict.copyright_lines, file_path=verdict.file_path,
                                 notes="; ".join([*unread, says]) + "; check it by hand")
    if notices:
        verdict.notes = (verdict.notes + "; " if verdict.notes else "") + "NOTICE file(s): " + ", ".join(notices)
    rep.license = verdict
    ctx.db.put_fact(repo.id, "license_verdict", verdict.model_dump(), "puzzle:read")

    # 5. whose packages are these? Only proven names go further
    steps.run("package identity", attach, ctx, rep)
    if rep.package_names:
        ctx.db.put_fact(repo.id, "package_names", rep.package_names, "puzzle:read")

    # 6. OSV advisories
    if (ctx.cfg.get("external", {}) or {}).get("osv", True) and rep.package_names:
        vulns = steps.run("osv", osv_vulns, ctx, rep)
        if vulns is not None:
            rep.vulns = vulns
            rep.vulns_checked = [f"{eco}:{name}" for eco, name in rep.package_names.items() if _osv_name(eco, name)]
            ctx.db.put_fact(repo.id, "osv_vulns", vulns, "osv.dev")

    # 7. package registry status: maintainers can deprecate a package without archiving the repo
    if (ctx.cfg.get("external", {}) or {}).get("registry_status", True) and rep.package_names:
        status = steps.run("registry", registry_status, ctx, rep)
        if status:
            rep.registry = status
            ctx.db.put_fact(repo.id, "registry_status", status, "registry")
    rep.registry = rep.registry | malware_status(rep)

    rep.tokens_estimate = len(rep.model_dump_json(exclude={"tokens_estimate", "fetched_at"})) // 4
    return rep


def _fetch_repo(ctx: Context, full_name: str, repo_id: int | None):
    """Fetch repo metadata by numeric id first: after a rename or transfer the old name may
    point at a different repo. The name is a fallback only when it resolves to the same id."""
    if repo_id:
        try:
            r = ctx.gh.get_repo(int(repo_id))
        except Exception:  # noqa: BLE001 - fall back to the name
            r = None
        if r is not None:
            return r
    try:
        r = ctx.gh.get_repo(full_name)
    except Exception:  # noqa: BLE001
        return None
    if r is not None and repo_id and r.id != repo_id:
        return None  # the name now belongs to another repo
    return r


def _license_endpoint_failure(ctx: Context, full_name: str) -> str | None:
    """None when the license endpoint answered 404 (no license file) or OK; otherwise a short
    reason (HTTP 403/5xx, network error). 404s are cached, so this costs no extra call then."""
    try:
        resp = ctx.fetcher.request(f"{GITHUB_API}/repos/{full_name}/license", cache_kind="content")
    except Exception as ex:  # noqa: BLE001
        return f"{type(ex).__name__}: {str(ex)[:120]}"
    if resp.ok or resp.status == 404:
        return None
    return f"license endpoint returned HTTP {resp.status}"


_CODE_FILE = re.compile(r"\.(?:[cm]?[jt]s|py|rb|sh|go|rs|java|json|ya?ml|toml)$", re.I)  # license-update.mjs is a script
_COPYRIGHT_FILE = re.compile(r"(?:^|/)copyright(?:\.\w+)?$", re.I)  # often only names


def _text_findings(text: str, path: str, cr: list[str], claimed: str | None = None) -> list[LicenseFinding]:
    spdx, conf, notes = read_license_text(text, claimed)
    if spdx is None or _CODE_FILE.search(path):
        return []
    if spdx == "NOASSERTION" and claimed is None and _COPYRIGHT_FILE.search(path):
        return []
    return [LicenseFinding(spdx=spdx, license_class=classify_spdx(spdx), source="license-file-match",
                           confidence=conf, copyright_lines=cr, file_path=path, notes=notes)]


def _apply_tree(rep: ReadReport, info) -> None:
    rep.file_count = info.file_count
    rep.source_file_count = len(info.source_files)
    rep.approx_source_kb = round(info.source_bytes / 1024)
    langs = sorted(info.bytes_by_language.items(), key=lambda kv: -kv[1])
    lang_txt = ", ".join(f"{lang} {round(b / 1024)} KB" for lang, b in langs[:4])
    head = f"source: {rep.source_file_count} files, {rep.approx_source_kb} KB" + (f" ({lang_txt})" if lang_txt else "")
    rep.tree_summary = [head, *info.summary]
    rep.entry_points = info.entry_points


# ---------------------------------------------------------------------------
# Deep read: clone + repo map + headers
# ---------------------------------------------------------------------------


def _deep_read(ctx: Context, rep: ReadReport, info, findings: list[LicenseFinding], terms: set[str]) -> None:
    rcfg = ctx.cfg.get("read", {}) or {}
    max_mb = float(rcfg.get("max_clone_mb", 200))
    if info is not None and info.total_bytes / 1e6 > max_mb:
        rep.errors.append(f"deep read skipped: repo is {info.total_bytes / 1e6:.0f} MB > read.max_clone_mb={max_mb:g}")
        return
    url = clone_url(rep.full_name)
    clone = shallow_clone(url, ctx.cfg.path("sandbox"), rep.full_name, rep.default_branch,
                          expected_sha=rep.head_sha)
    rep.depth = "deep"
    if not rep.head_sha and clone.head_sha:
        rep.head_sha = clone.head_sha
    if info is None or info.truncated:  # API tree missing or partial: the clone is authoritative
        info = classify_tree(clone.files)
        _apply_tree(rep, info)
    have = set(clone.checked_out)

    # repo map over the most relevant source files
    max_files = int(rcfg.get("repo_map_max_files", 60))
    max_syms = int(rcfg.get("repo_map_max_symbols_per_file", 25))
    sources = [p for p in info.source_files if p in have]
    ranked = rank_files(sources, info.sizes, terms, info.entry_points)[:max_files]
    entries: list[tuple[str, list[str]]] = []
    methods: set[str] = set()
    for p in ranked:
        text = read_text(clone, p)
        if text is None:
            continue
        syms, method = file_symbols(p, text, max_syms)
        if method != "none":
            methods.add(method)
        if syms:
            entries.append((p, syms))
    full_map = render_map(entries)
    ctx.db.put_document(rep.repo_id, "repomap", "", full_map,
                        f"sandbox:{'+'.join(sorted(methods)) or 'none'}", sha=clone.head_sha)
    rep.repo_map_method = "+".join(sorted(methods)) if methods else "none"
    # the report (what the decide LLM sees) gets a denser cut: no trivial exception
    # classes, at most 12 symbols per file, within a char budget; the DB keeps the full map
    budget = int(rcfg.get("repo_map_report_chars", 5000))
    used = 0
    for p, syms in entries:
        keep = [s for s in syms if not _NOISE_SYMBOL.match(s.strip())][:12]
        if not keep:
            continue
        cost = len(p) + sum(len(s) + 3 for s in keep)
        if used + cost > budget and rep.repo_map:
            break
        rep.repo_map.append(RepoMapEntry(path=p, symbols=keep))
        used += cost

    # SPDX headers + copyright lines in source heads (library and vendored code)
    scan_max = int(rcfg.get("header_scan_max_files", 400))
    candidates = [f["path"] for f in clone.files if f["path"] in have and language_of(f["path"])]
    candidates.sort(key=lambda p: (not is_source(p), p.count("/"), p))
    by_id: dict[str, list[str]] = {}
    file_copyrights: list[str] = []
    for p in candidates[:scan_max]:
        head = read_text(clone, p, max_bytes=3000)
        if not head:
            continue
        for sid in spdx_headers(head):
            by_id.setdefault(sid, []).append(p)
        for c in copyright_lines(head, limit=2):
            if c not in file_copyrights and len(file_copyrights) < 8:
                file_copyrights.append(c)
    for i, (sid, paths) in enumerate(sorted(by_id.items(), key=lambda kv: -len(kv[1]))):
        findings.append(LicenseFinding(spdx=sid, license_class=classify_spdx(sid), source="spdx-header",
                                       confidence=0.8, file_path=paths[0],
                                       copyright_lines=file_copyrights[:3] if i == 0 else [],
                                       notes=f"{len(paths)} file(s), e.g. {', '.join(paths[:3])}"))
    if file_copyrights and not by_id:
        findings.append(LicenseFinding(spdx=None, license_class=LicenseClass.UNKNOWN, source="source-copyright",
                                       confidence=0.5, copyright_lines=file_copyrights[:5],
                                       notes="copyright lines in source file headers"))

    # license files inside vendored dirs: their terms apply to those files only
    vendored = [f["path"] for f in clone.files if f["path"] in have and is_license_path(f["path"])
                and "/" in f["path"] and _is_vendored(f["path"])][:10]
    for p in vendored:
        text = read_text(clone, p, max_bytes=60000) or ""
        spdx, conf, _ = read_license_text(text)
        spdx = spdx or "NOASSERTION"
        findings.append(LicenseFinding(spdx=spdx, license_class=classify_spdx(spdx), source="vendored-license",
                                       confidence=conf or 0.3, file_path=p,
                                       copyright_lines=copyright_lines(text, 2),
                                       notes=f"applies to {p.rsplit('/', 1)[0]}/ only"))

    rep.files_read.append(f"clone@{(clone.head_sha or '')[:12]}: {len(entries)} files mapped, "
                          f"{min(len(candidates), scan_max)} headers scanned, {len(vendored)} vendored licenses")

    if scancode_available():  # pluggable; never installed by Puzzle
        findings += scancode_scan(str(clone.path))


_NOISE_SYMBOL = re.compile(r"(?:\w+\s+)*class\s+(?:\w*(?:Error|Exception|Warning)|error)\b")


def _is_vendored(path: str) -> bool:
    from .repomap import VENDOR_DIRS
    return any(d.lower() in VENDOR_DIRS for d in path.split("/")[:-1])


def clone_url(full_name: str) -> str:
    return f"https://github.com/{full_name}.git"


# ---------------------------------------------------------------------------
# README cleanup
# ---------------------------------------------------------------------------

_DROP_SECTIONS = re.compile(r"^(?:table of contents|contents|toc|contributors?|sponsors?|backers|supporters|"
                            r"star history|stargazers|acknowledg(?:e)?ments?|thanks|donate|donations|"
                            r"funding|maintainers?|authors?|code of conduct)\b", re.I)


def clean_readme(text: str, limit: int = 6000) -> str:
    """README -> dense text: no badges, images, HTML wrappers, TOC or sponsor sections;
    long code blocks shortened; trimmed to `limit` chars at a paragraph boundary."""
    t = text.replace("\r\n", "\n")
    t = re.sub(r"<!--.*?-->", "", t, flags=re.S)
    # reStructuredText images/badges: ".. image:: url" / ".. |x| image:: url" + indented ":opt:" lines
    t = re.sub(r"^\.\. (?:\|[^|]+\| )?(?:image|figure|raw)::.*\n(?:[ \t]+:.*\n)*", "", t, flags=re.M)
    t = re.sub(r"^(?:\|[\w-]+\|[ \t]*)+$|^\|[ \t]*$", "", t, flags=re.M)  # |badge| lines, bare RST "|"
    t = re.sub(r"\[!\[[^\]]*\]\([^)]*\)\]\([^)]*\)", "", t)  # linked badges
    t = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", t)  # images
    t = re.sub(r"\[!\[[^\]]*\]\[[^\]]*\]\]\[[^\]]*\]|!\[[^\]]*\]\[[^\]]*\]", "", t)  # reference-style badges
    t = re.sub(r"<(?:img|source|br|hr)\b[^>]*/?>", "", t, flags=re.I)
    t = re.sub(r"</?(?:p|div|a|picture|span|sup|sub|center|details|summary|table|tr|td|th|tbody|thead|b|i|em|"
               r"strong|kbd|h[1-6]|ul|li|ol|font|small|big)\b[^>]*>", " ", t, flags=re.I)
    t = re.sub(r"^\s*\[[^\]]+\]:\s*\S+.*$", "", t, flags=re.M)  # link reference definitions
    t = re.sub(r"\[!\[[^\]]*\]\]\([^)]*\)", "", t)  # [![ref-badge]](url)
    t = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", t)  # links -> text
    t = re.sub(r"\[\s*\]\([^)]*\)", "", t)  # links left empty by badge removal
    t = re.sub(r"^[ \t]*[^\n•]{1,40}?[ \t]+•[ \t]*$", "", t, flags=re.M)  # "Install •" nav bars

    out: list[str] = []
    in_code, code_lines, dropping, drop_level = False, 0, False, 0
    for line in t.split("\n"):
        s = line.rstrip()
        if s.lstrip().startswith(("```", "~~~")):
            in_code = not in_code
            code_lines = 0
            if not dropping:
                out.append(s.strip())
            continue
        if in_code:
            code_lines += 1
            if not dropping:
                if code_lines <= 15:
                    out.append(s)
                elif code_lines == 16:
                    out.append("    ...")
            continue
        h = re.match(r"^(#{1,6})\s+(.*)$", s.strip())
        if h:
            level = len(h.group(1))
            title = re.sub(r"[^\w\s]", "", h.group(2)).strip()
            if dropping and level <= drop_level:
                dropping = False
            if not dropping and _DROP_SECTIONS.match(title):
                dropping, drop_level = True, level
                continue
        if dropping:
            continue
        if re.fullmatch(r"[\s|:\-·•*_=]*", s) and s.strip() not in ("", "---") and "|" not in s:
            continue
        out.append(s.strip() if not s.startswith(("    ", "\t")) else s)
    t = "\n".join(out)
    t = re.sub(r"[ \t]{2,}", " ", t)
    t = re.sub(r"\n{3,}", "\n\n", t).strip()
    if len(t) <= limit:
        return t
    cut = t.rfind("\n\n", 0, limit)
    if cut < limit * 0.6:
        cut = t.rfind("\n", 0, limit)
    if cut < limit * 0.6:
        cut = limit
    return t[:cut].rstrip() + "\n[...]"


# ---------------------------------------------------------------------------
# OSV
# ---------------------------------------------------------------------------


def registry_status(ctx: Context, rep: ReadReport) -> dict[str, str]:
    """Deprecation straight from the package registry (free, no key).

    npm: the latest version's `deprecated` message (request/request: deprecated in 2020 while
    the repo stayed unarchived). PyPI: the "Development Status :: 7 - Inactive" classifier.
    """
    out: dict[str, str] = {}
    for eco, name in rep.package_names.items():
        if eco == "npm":
            data = ctx.fetcher.get_json(registry_url(eco, name), cache_kind="other")
            msg = (data or {}).get("deprecated")
            if msg:
                out[f"npm:{name}"] = f"deprecated: {str(msg)[:200]}"
        elif eco == "pypi":
            data = ctx.fetcher.get_json(registry_url(eco, name), cache_kind="other")
            classifiers = ((data or {}).get("info") or {}).get("classifiers") or []
            if any("Development Status :: 7 - Inactive" in c for c in classifiers):
                out[f"pypi:{name}"] = "inactive: classifier 'Development Status :: 7 - Inactive'"
    return out


def _semver(v: str) -> tuple | None:
    """Sort key of a semantic version (1.2.0-beta.3 < 1.2.0), or None."""
    m = re.match(r"^v?(\d+)(?:\.(\d+))?(?:\.(\d+))?(?:-([0-9A-Za-z.-]+))?(?:\+.*)?$", v.strip())
    if not m:
        return None
    pre = tuple((0, int(x), "") if x.isdigit() else (1, 0, x) for x in m[4].split(".")) if m[4] else ()
    return int(m[1]), int(m[2] or 0), int(m[3] or 0), not pre, pre


def _affects(version: str, affected: dict) -> bool:
    """Does an OSV `affected` entry cover this version? npm, Go and crates.io entries mostly give
    ranges and no version list; PyPI entries list every version."""
    if version in (affected.get("versions") or []):
        return True
    v = _semver(version)
    for r in affected.get("ranges") or []:
        if v is None or r.get("type") != "SEMVER":
            continue
        start = None
        for e in r.get("events") or []:
            if "introduced" in e:
                start = _semver(str(e["introduced"]))
                continue
            end = _semver(str(e.get("fixed") or e.get("last_affected") or ""))
            if start is not None and end is not None and start <= v and (v < end or "fixed" not in e and v == end):
                return True
            start = None
        if start is not None and v >= start:
            return True
    return False


def _osv_name(eco: str, name: str) -> dict | None:
    """The package as OSV knows it. A Swift package is its URL there too, without the https://."""
    known = ECOSYSTEMS[eco].osv if eco in ECOSYSTEMS else None
    return {"name": name.removeprefix("https://"), "ecosystem": known} if known else None


def osv_vulns(ctx: Context, rep: ReadReport, limit: int = 8) -> list[str]:
    """Known advisories for the repo's packages (all versions): those that hit the current version
    first, marked, then newest first. Current means what an install fetches: the registry's latest.
    The repo's own manifest says nothing about a version pushed from a stolen account. It is used
    only when the registry's version isn't known."""
    out: list[str] = []
    versions = {(m.ecosystem, m.package_name): m.version for m in rep.manifests if m.version}
    versions |= {(i.ecosystem, i.name): i.version for i in rep.identities or [] if i.version}
    for eco, name in rep.package_names.items():
        package = _osv_name(eco, name)
        if not package:
            continue
        resp = ctx.fetcher.request(OSV_URL, method="POST", json_body={"package": package}, cache_kind="other")
        if not resp.ok:
            raise RuntimeError(f"OSV HTTP {resp.status}")
        vulns = (resp.json() or {}).get("vulns") or []
        cur = versions.get((eco, name))

        def now(v: dict, cur=cur) -> bool:
            return bool(cur) and any(_affects(cur, a) for a in v.get("affected", []))
        vulns.sort(key=lambda v: (now(v), now(v) and str(v.get("id")).startswith("MAL-"),
                                  v.get("published") or v.get("modified") or ""), reverse=True)
        for v in vulns[:limit]:
            ids = [v.get("id", "?")] + [a for a in v.get("aliases", []) if a.startswith("CVE-")][:1]
            summary = (v.get("summary") or v.get("details") or "").split("\n")[0][:90]
            out.append(f"{eco}:{name} {' / '.join(ids)}: {summary}" + (f" [affects {cur}]" if now(v) else ""))
        if len(vulns) > limit:
            out.append(f"{eco}:{name}: +{len(vulns) - limit} older advisories")
    return out


def malware_status(rep: ReadReport) -> dict[str, str]:
    """Packages whose current version OSV lists as malicious (MAL- ids), in the form of `registry_status`:
    either rules out depending on the package."""
    out: dict[str, str] = {}
    for line in rep.vulns:
        m = re.match(r"^(\S+) (MAL-[\w-]+).* \[affects ([^\]\s]+)\]$", line)
        if m:
            out[m[1]] = f"malware: version {m[3]}, the one an install fetches now, is listed as malicious ({m[2]})"
    return out
