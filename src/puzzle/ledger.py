"""Stage 7a: provenance ledger + THIRD_PARTY_NOTICES.md.

The ledger is the record of where every borrowed piece came from and under what
license (fields from research-notes.md section 3). It is built only from tool
evidence: the read stage's license findings, the repo record in the DB, and
licenses.obligations. Nothing here asks a model what a license is.

Copy/adapt entries have empty file paths and line ranges: those are only known
once the implementing agent actually copies code (see ASSEMBLY.md), and the
entry says so in its notes.
"""

from __future__ import annotations

import re

from .context import Context
from .licenses import classify_spdx, copyright_lines, obligations
from .manifests import valid_package_name
from .models import (
    Decision,
    DecisionResult,
    Ledger,
    LedgerEntry,
    LicenseClass,
    Mode,
    Piece,
    PieceSet,
    ReadReport,
    ReadResult,
)

ROLE = {
    Mode.DEPEND: "depends on",
    Mode.COPY: "copied from",
    Mode.ADAPT: "adapted from",
    Mode.REFERENCE: "learned from",
}

# piece language -> package ecosystem, for picking an install name
ECOSYSTEM_BY_LANGUAGE = {
    "python": "pypi", "javascript": "npm", "typescript": "npm", "js": "npm", "ts": "npm",
    "swift": "swiftpm", "rust": "cargo", "go": "go", "java": "maven", "kotlin": "maven",
    "ruby": "rubygems", "php": "packagist", "c#": "nuget", "csharp": "nuget",
}
# install command prefix -> ecosystem, for when the read stage found no package name
INSTALL_PREFIX = [
    (re.compile(r"^(?:uv add|uv pip install|pip install|pipx install|poetry add)\s+(\S+)"), "pypi"),
    (re.compile(r"^(?:npm (?:i|install)|pnpm add|yarn add|bun add)\s+(?:-\S+\s+)*(\S+)"), "npm"),
    (re.compile(r"^cargo add\s+(\S+)"), "cargo"),
    (re.compile(r"^go get\s+(\S+)"), "go"),
    (re.compile(r"^gem install\s+(\S+)"), "rubygems"),
]


def repo_url(full_name: str | None) -> str | None:
    return f"https://github.com/{full_name}" if full_name else None


def _reads_by_id(reads: ReadResult) -> dict[int, ReadReport]:
    return {r.repo_id: r for r in reads.reports}


def resolve_license(ctx: Context | None, repo_id: int | None, rr: ReadReport | None
                    ) -> tuple[str | None, str | None, dict[str, str], list[str]]:
    """(spdx_root, license_source, spdx_files, copyright) from the best tool evidence we have.

    Order of trust: the read stage's resolved verdict, then its other findings, then
    GitHub's license field from the repo record. Per-file findings (a finding with a
    file_path that is not the root LICENSE) go in spdx_files.
    """
    spdx_root: str | None = None
    source: str | None = None
    files: dict[str, str] = {}
    cr: list[str] = []
    if rr is not None:
        if rr.license is not None:
            spdx_root, source = rr.license.spdx, rr.license.source
            cr.extend(rr.license.copyright_lines)
        for f in rr.licenses:
            for line in f.copyright_lines:
                if line not in cr:
                    cr.append(line)
            if f.file_path and f.spdx:
                files[f.file_path] = f.spdx
        if spdx_root is None and rr.license is None:
            # no resolved verdict: take the most confident identified finding
            known = sorted((f for f in rr.licenses if f.spdx), key=lambda f: -f.confidence)
            if known:
                spdx_root, source = known[0].spdx, known[0].source
            elif rr.licenses:
                source = rr.licenses[0].source  # tools looked and found no license
    if spdx_root is None and source is None and ctx is not None and repo_id is not None:
        repo = ctx.db.get_repo(repo_id)
        if repo is not None:
            spdx_root, source = repo.license_spdx, f"github-api ({repo.source})"
    if not cr and ctx is not None and repo_id is not None:
        for doc in ctx.db.documents(repo_id, "license"):
            for line in copyright_lines(doc.get("content") or ""):
                if line not in cr:
                    cr.append(line)
    return spdx_root, source, files, cr


def package_for(piece: Piece, decision: Decision, rr: ReadReport | None) -> str | None:
    """ecosystem:name for a depend pick."""
    # repo-supplied names: keep only names well-formed for their registry
    names = {e: n for e, n in (rr.package_names if rr else {}).items() if valid_package_name(e, n)}
    if rr:
        for m in rr.manifests:
            if m.package_name and m.ecosystem not in names and m.ecosystem != "swiftpm" \
                    and valid_package_name(m.ecosystem, m.package_name):
                names[m.ecosystem] = m.package_name
    want = ECOSYSTEM_BY_LANGUAGE.get((piece.language or "").lower())
    if want and want in names:
        return f"{want}:{names[want]}"
    hint = (decision.install_hint or "").strip()
    for rx, eco in INSTALL_PREFIX:
        m = rx.match(hint)
        if m:
            return f"{eco}:{m.group(1)}"
    if names:
        eco, name = next(iter(names.items()))
        return f"{eco}:{name}"
    return None


def build_ledger(ctx: Context, pieces: PieceSet, decisions: DecisionResult, reads: ReadResult,
                 project: str) -> Ledger:
    by_id = _reads_by_id(reads)
    dec_by_piece = {d.piece_id: d for d in decisions.decisions}
    entries: list[LedgerEntry] = []
    for piece in pieces.pieces:
        d = dec_by_piece.get(piece.id)
        if d is None:
            continue
        if d.mode == Mode.BUILD or not d.pick:
            entries.append(LedgerEntry(
                component=piece.title, piece_id=piece.id, mode=d.mode,
                obligations=obligations(None, Mode.BUILD) if d.mode == Mode.BUILD else [],
                notes=["Built ourselves: no third-party source."] if d.mode == Mode.BUILD
                else ["Decision has no picked repo; nothing to record."]))
            continue
        rr = by_id.get(d.pick_repo_id) if d.pick_repo_id is not None else None
        if rr is None:
            rr = next((r for r in reads.reports if r.full_name == d.pick), None)
        repo_id = d.pick_repo_id or (rr.repo_id if rr else None)
        spdx_root, source, files, cr = resolve_license(ctx, repo_id, rr)
        notes: list[str] = []
        obl = obligations(spdx_root, d.mode)
        if d.mode == Mode.REFERENCE:
            obl = [f"Clean-room: study {d.pick} for the approach only; write our own code and "
                   "do not paste or closely paraphrase it."] + [o for o in obl if "Write our own" not in o]
            notes.append("Studied, not copied: no notice required while nothing is copied.")
        if d.mode in (Mode.COPY, Mode.ADAPT):
            notes.append("File paths and line ranges are empty until assembly: fill them in when "
                         "code is actually copied.")
        if rr is None or not rr.head_sha:
            notes.append("Commit SHA unknown (repo not read): pin one at assembly time.")
        lc = classify_spdx(spdx_root)
        if lc == LicenseClass.UNKNOWN:
            notes.append(f"License reported as {spdx_root or 'unknown'}: confirm by hand or with scancode.")
        if lc == LicenseClass.NONE and d.mode != Mode.REFERENCE:
            notes.append("No license found: only reference use is allowed. Check this decision.")
        if lc == LicenseClass.SOURCE_AVAILABLE and d.mode != Mode.REFERENCE:
            notes.append("Source-available license (not open source): only reference use is allowed "
                         "without a commercial license. Check this decision.")
        entries.append(LedgerEntry(
            component=piece.title, piece_id=piece.id, mode=d.mode,
            source_repo_url=repo_url(d.pick), source_repo_id=repo_id,
            commit_sha=rr.head_sha if rr else None,
            spdx_root=spdx_root, spdx_files=files, license_source=source, copyright=cr,
            modified=d.mode == Mode.ADAPT,
            package=package_for(piece, d, rr) if d.mode == Mode.DEPEND else None,
            obligations=obl, source_role=ROLE.get(d.mode), notes=notes,
        ))
    return Ledger(project=project, entries=entries)


# ---------------------------------------------------------------------------
# THIRD_PARTY_NOTICES.md
# ---------------------------------------------------------------------------


def _fence(text: str) -> str:
    """Fence text in a code block whose fence is longer than any backtick run inside it."""
    longest = max((len(m) for m in re.findall(r"`+", text)), default=0)
    fence = "`" * max(3, longest + 1)
    return f"{fence}text\n{text.rstrip()}\n{fence}"


def _md(text: str | None) -> str:
    """Neutralise markdown/HTML in untrusted one-line strings."""
    if not text:
        return ""
    return (text.replace("\\", "\\\\").replace("<", "&lt;").replace(">", "&gt;")
            .replace("|", "\\|").replace("\n", " ").strip())


def _docs(ctx: Context, repo_id: int | None, kind: str) -> list[dict]:
    if repo_id is None:
        return []
    docs = [d for d in ctx.db.documents(repo_id, kind) if (d.get("content") or "").strip()]
    # root files first, then by path
    return sorted(docs, key=lambda d: ("/" in (d.get("path") or ""), d.get("path") or ""))


def notices_markdown(ctx: Context, ledger: Ledger, reads: ReadResult) -> str:
    used = [e for e in ledger.entries if e.mode in (Mode.DEPEND, Mode.COPY, Mode.ADAPT)]
    studied = [e for e in ledger.entries if e.mode == Mode.REFERENCE and e.source_repo_url]
    by_id = _reads_by_id(reads)
    out = [
        "# Third-party notices",
        "",
        f"Project: **{_md(ledger.project)}** · generated by {ledger.generator} on {ledger.generated_at[:10]}.",
        "",
        "This file lists third-party code this project depends on, copies or adapts, with the "
        "license text each requires. It is generated from `puzzle-ledger.json`; licenses were "
        "identified by tools (GitHub's license field, LICENSE-text fingerprints, SPDX headers), "
        "not by a model. Not legal advice.",
        "",
    ]
    if not used:
        out += ["_No third-party code is used._", ""]
    todo = 0
    for e in used:
        name = e.source_repo_url.removeprefix("https://github.com/") if e.source_repo_url else "?"
        out += [f"## {_md(e.component)}", ""]
        out.append(f"- **Source:** [{_md(name)}]({e.source_repo_url})"
                   + (f" (repo id {e.source_repo_id})" if e.source_repo_id else ""))
        out.append(f"- **Use:** {e.mode.value}" + (" (modified)" if e.modified else "")
                   + (f" · package `{e.package}`" if e.package else ""))
        if e.commit_sha:
            out.append(f"- **Commit:** `{e.commit_sha}`")
        out.append(f"- **License:** {e.spdx_root or 'none found'}"
                   + (f" (established by {e.license_source})" if e.license_source else ""))
        extra = {p: s for p, s in e.spdx_files.items() if s != e.spdx_root}
        if extra:
            out.append("- **Per-file licenses:** " + ", ".join(f"`{_md(p)}` {s}" for p, s in sorted(extra.items())))
        if e.copyright:
            out.append("- **Copyright:**")
            out += [f"  - {_md(c)}" for c in e.copyright]
        else:
            out.append("- **Copyright:** TODO: no copyright line found; copy it from the upstream LICENSE.")
        if e.file_paths:
            out.append("- **Files:** " + ", ".join(f"`{p}`" for p in e.file_paths))
        elif e.mode in (Mode.COPY, Mode.ADAPT):
            out.append("- **Files:** TODO: record copied file paths here and in the ledger after assembly.")
        out.append("")
        lic_docs = _docs(ctx, e.source_repo_id, "license")
        if lic_docs:
            for doc in lic_docs:
                out += [f"**License text** (`{_md(doc.get('path') or 'LICENSE')}`):", "", _fence(doc["content"]), ""]
        else:
            todo += 1
            where = e.source_repo_url or "the upstream repo"
            if e.commit_sha and e.source_repo_url:
                where = f"{e.source_repo_url}/tree/{e.commit_sha}"
            out += [f"> **TODO:** license text not fetched. Copy the {e.spdx_root or ''} license file "
                    f"from {where} into this section before distributing.".replace("  ", " "), ""]
        is_apache = bool(e.spdx_root and "Apache" in e.spdx_root)
        notice_docs = _docs(ctx, e.source_repo_id, "notice")
        if notice_docs:
            for doc in notice_docs:
                out += [f"**NOTICE** (`{_md(doc.get('path') or 'NOTICE')}`):", "", _fence(doc["content"]), ""]
        elif is_apache:
            rr = by_id.get(e.source_repo_id) if e.source_repo_id else None
            has_notice = rr is not None and any(t.rstrip("/").upper().startswith("NOTICE") for t in rr.tree_summary)
            if has_notice:
                todo += 1
                out += ["> **TODO:** upstream has a NOTICE file but it was not fetched. Apache-2.0 "
                        "requires carrying it; copy it here.", ""]
            else:
                out += ["_Apache-2.0: no upstream NOTICE file recorded._", ""]
    if studied:
        out += ["## Studied, not copied", "",
                "These sources informed our design. No code was copied from them, so no notice is "
                "legally required; they are listed for transparency.", ""]
        for e in studied:
            name = e.source_repo_url.removeprefix("https://github.com/") if e.source_repo_url else "?"
            sha = f" at `{e.commit_sha[:12]}`" if e.commit_sha else ""
            out.append(f"- **{_md(e.component)}**: [{_md(name)}]({e.source_repo_url}){sha}, "
                       f"{e.spdx_root or 'no license'}")
        out.append("")
    if todo:
        out += ["---", "", f"{todo} TODO item(s) above must be resolved before distributing.", ""]
    return "\n".join(out)
