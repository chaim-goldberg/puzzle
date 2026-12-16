"""Stage 6b: check the assembly without running third-party code.

The decisions say what to depend on; this stage asks whether those pieces fit together
and what they drag in, using only metadata:

1. resolve  every Python `depend` pick, together, with `uv pip compile --only-binary :all:`.
            Wheels only, so no package's build code (setup.py) runs; uv only reads metadata.
            Catches picks that conflict with each other and packages with no usable wheel
            for the target Python.
2. audit    each `depend` pick's transitive dependency graph on deps.dev (free, no key), with
            the declared license of every node. Catches the classic trap: an MIT library that
            pulls in a GPL dependency, which the top-level license check never sees.

Nothing is installed and nothing third-party is executed, so this is safe to run anywhere.
What it cannot tell you is whether the code works; that needs tests in a real sandbox
(see DESIGN.md, "If this grew up").
"""

from __future__ import annotations

import shutil
import subprocess
import tempfile
import urllib.parse

from .context import Context
from .licenses import classify_spdx
from .models import (
    DecisionResult,
    LicenseClass,
    Mode,
    PackageCheck,
    ReadResult,
    ResolveCheck,
    VerifyResult,
)
from .net import RecordedTransport

DEPS_DEV = "https://api.deps.dev/v3/systems"
SYSTEMS = {"pypi": "PYPI", "npm": "NPM", "cargo": "CARGO", "go": "GO"}
COPYLEFT = {LicenseClass.STRONG_COPYLEFT, LicenseClass.NETWORK_COPYLEFT}


def _q(s: str) -> str:
    return urllib.parse.quote(s, safe="")


def depend_packages(decisions: DecisionResult, reads: ReadResult) -> list[tuple[str, str, str]]:
    """(piece id, ecosystem, package name) for every depend decision with a known package."""
    by_id = {r.repo_id: r for r in reads.reports}
    out = []
    for d in decisions.decisions:
        if d.mode != Mode.DEPEND or d.pick_repo_id not in by_id:
            continue
        for eco, name in by_id[d.pick_repo_id].package_names.items():
            if eco in SYSTEMS:
                out.append((d.piece_id, eco, name))
    return out


def resolve_python(names: list[str], python_version: str = "3.12", timeout: int = 180) -> ResolveCheck:
    chk = ResolveCheck(ecosystem="pypi", requirements=sorted(set(names)))
    uv = shutil.which("uv")
    if not uv:
        chk.error = "uv not found on PATH; resolution skipped"
        return chk
    cmd = [uv, "pip", "compile", "-", "--python-version", python_version, "--only-binary", ":all:",
           "--no-header", "--no-annotate", "-q"]
    with tempfile.TemporaryDirectory() as tmp:  # no project files around: uv sees only stdin
        try:
            p = subprocess.run(cmd, input="\n".join(chk.requirements) + "\n", capture_output=True, text=True,
                               timeout=timeout, cwd=tmp)
        except subprocess.TimeoutExpired:
            chk.error = f"uv pip compile timed out after {timeout}s"
            return chk
    chk.ok = p.returncode == 0
    if chk.ok:
        chk.resolved = [ln.strip() for ln in p.stdout.splitlines() if ln.strip() and not ln.startswith("#")]
    else:
        chk.error = "\n".join(p.stderr.strip().splitlines()[:14])
    return chk


def _licenses(ctx: Context, system: str, name: str, version: str) -> list[str]:
    data = ctx.fetcher.get_json(f"{DEPS_DEV}/{system}/packages/{_q(name)}/versions/{_q(version)}",
                                cache_kind="other")
    return [str(x) for x in (data or {}).get("licenses") or [] if x]


def audit_package(ctx: Context, piece_id: str, eco: str, name: str, policy: dict,
                  max_nodes: int = 80) -> PackageCheck:
    system = SYSTEMS[eco]
    chk = PackageCheck(piece_id=piece_id, ecosystem=eco, package=name)
    pkg = ctx.fetcher.get_json(f"{DEPS_DEV}/{system}/packages/{_q(name)}", cache_kind="other")
    versions = (pkg or {}).get("versions") or []
    if not versions:
        chk.error = "package not on deps.dev"
        return chk
    default = next((v for v in versions if v.get("isDefault")), versions[-1])
    chk.version = (default.get("versionKey") or {}).get("version")
    graph = ctx.fetcher.get_json(f"{DEPS_DEV}/{system}/packages/{_q(name)}/versions/{_q(chk.version or '')}"
                                 ":dependencies", cache_kind="other")
    nodes = [n for n in (graph or {}).get("nodes") or [] if n.get("relation") != "SELF"]
    if graph is None:
        chk.error = "dependency graph unavailable"
        return chk
    chk.transitive = len(nodes)
    allow_gpl = bool(policy.get("allow_gpl_dependencies", False))
    allow_agpl = bool(policy.get("allow_agpl", False))
    for n in nodes[:max_nodes]:
        vk = n.get("versionKey") or {}
        dep, ver = vk.get("name"), vk.get("version")
        if not dep or not ver:
            continue
        lic = _licenses(ctx, system, dep, ver)
        if not lic:
            chk.unknown.append(f"{dep} {ver}")
            continue
        expr = " AND ".join(f"({x})" if " " in x else x for x in lic)  # several declared: assume all apply
        lc = classify_spdx(expr)
        if (lc == LicenseClass.STRONG_COPYLEFT and not allow_gpl) or \
           (lc == LicenseClass.NETWORK_COPYLEFT and not allow_agpl) or lc == LicenseClass.SOURCE_AVAILABLE:
            chk.flagged.append(f"{dep} {ver}: {', '.join(lic)} ({lc.value})")
    if len(nodes) > max_nodes:
        chk.error = f"only the first {max_nodes} of {len(nodes)} dependencies were checked"
    return chk


def verify(ctx: Context, decisions: DecisionResult, reads: ReadResult) -> VerifyResult:
    vcfg = ctx.cfg.get("verify", {}) or {}
    policy = ctx.cfg.get("policy", {}) or {}
    pkgs = depend_packages(decisions, reads)
    result = VerifyResult()
    py = [name for _, eco, name in pkgs if eco == "pypi"]
    offline = isinstance(ctx.fetcher.transport, RecordedTransport) and ctx.fetcher.transport.inner is None
    if py and offline:  # replaying fixtures: uv would go to the network
        result.resolves.append(ResolveCheck(ecosystem="pypi", requirements=sorted(set(py)),
                                            error="offline (recorded transport): resolution skipped"))
    elif py and vcfg.get("resolve_python", True):
        result.resolves.append(resolve_python(py, str(vcfg.get("python_version", "3.12")),
                                              int(vcfg.get("timeout_seconds", 180))))
    seen: dict[tuple[str, str], list[str]] = {}
    for pid, eco, name in pkgs:
        seen.setdefault((eco, name), []).append(pid)
    for (eco, name), pids in seen.items():
        if len(pids) > 1:
            result.notes.append(f"{eco}:{name} is the pick for {', '.join(pids)}: one dependency covers them")
    if (ctx.cfg.get("external", {}) or {}).get("deps_dev", True) and vcfg.get("audit_licenses", True):
        for (eco, name), pids in seen.items():
            try:
                result.packages.append(audit_package(ctx, pids[0], eco, name, policy,
                                                     int(vcfg.get("max_nodes", 80))))
            except Exception as e:  # one bad package never sinks the stage
                result.packages.append(PackageCheck(piece_id=pids[0], ecosystem=eco, package=name,
                                                    error=f"{type(e).__name__}: {str(e)[:160]}"))
    return result


def verify_markdown(v: VerifyResult) -> str:
    lines = ["# Assembly check", "",
             "Metadata only: nothing installed, no third-party code run (see verify.py).", ""]
    for r in v.resolves:
        status = "resolves together" if r.ok else ("does NOT resolve" if r.ok is False else "not checked")
        lines += [f"## {r.ecosystem}: {len(r.requirements)} depend pick(s) {status}", "",
                  "Requirements: " + ", ".join(f"`{x}`" for x in r.requirements), ""]
        if r.ok:
            lines += [f"{len(r.resolved)} packages in the resolved set (wheels only).", ""]
        elif r.error:
            lines += ["```", r.error, "```", ""]
    if v.packages:
        lines += ["## Transitive licenses (deps.dev)", "",
                  "| Piece | Package | Version | Deps | Flagged | No license data |", "|---|---|---|---|---|---|"]
        for p in v.packages:
            flag = "<br>".join(p.flagged) if p.flagged else "none"
            unk = f"{len(p.unknown)}" if p.unknown else "0"
            note = f" ({p.error})" if p.error else ""
            lines.append(f"| `{p.piece_id}` | {p.ecosystem}:{p.package} | {p.version or '-'} | {p.transitive} | "
                         f"{flag} | {unk}{note} |")
        lines.append("")
    if v.notes:
        lines += ["## Notes", "", *[f"- {n}" for n in v.notes], ""]
    if not v.resolves and not v.packages:
        lines += ["No depend decisions with a known package: nothing to check.", ""]
    return "\n".join(lines)


def verify_summary(v: VerifyResult) -> list[str]:
    """One line per finding, for REPORT.md."""
    out = []
    for r in v.resolves:
        if r.ok is False:
            out.append(f"The {r.ecosystem} depend picks do not resolve together (see VERIFY.md).")
        elif r.ok:
            out.append(f"All {len(r.requirements)} {r.ecosystem} depend picks resolve together "
                       f"({len(r.resolved)} packages, wheels only).")
    for p in v.packages:
        if p.flagged:
            out.append(f"`{p.piece_id}` ({p.ecosystem}:{p.package}) pulls in: " + "; ".join(p.flagged[:3]))
    return out
