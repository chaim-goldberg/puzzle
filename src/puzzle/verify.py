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

3. apply    the findings to the decisions (`apply_verify`): a depend pick with no package proven to
            be the repo's (identity.py), or whose name is not published, can't be installed, so it
            becomes adapt (if the license allows) or reference; copyleft deep in the graph adds a risk and caps the
            confidence, and blocks depend only when `verify.transitive_copyleft: block`. All findings about
            a pick count, and the strongest one decides.

Nothing is installed and nothing third-party is executed, so this is safe to run anywhere.
What it cannot tell you is whether the code works; that needs tests in a real sandbox
(see DESIGN.md, "If this grew up").
"""

from __future__ import annotations

import re
import shutil
import subprocess
import tempfile
import urllib.parse

from .context import Context
from .identity import DEPS_DEV, can_depend, primary, registry_url, why_no_package
from .identity import DEPS_DEV_SYSTEM as SYSTEMS
from .licenses import classify_spdx, gpl_clash
from .llm import clean_error
from .models import (
    Decision,
    DecisionResult,
    LicenseClass,
    Mode,
    PackageCheck,
    PackageStatus,
    PieceSet,
    ReadResult,
    ResolveCheck,
    RuleStep,
    VerifyChange,
    VerifyResult,
)
from .net import RecordedTransport
from .prose import CUT, GONE, Prose

COPYLEFT = {LicenseClass.STRONG_COPYLEFT, LicenseClass.NETWORK_COPYLEFT}
COPYLEFT_RULE = "verify: transitive copyleft"


def _q(s: str) -> str:
    return urllib.parse.quote(s, safe="")


def depend_packages(decisions: DecisionResult, reads: ReadResult) -> list[tuple[str, str, str]]:
    """(piece id, ecosystem, package name) for every depend decision with a proven package."""
    by_id = {r.repo_id: r for r in reads.reports}
    out = []
    for d in decisions.decisions:
        if d.mode != Mode.DEPEND or d.pick_repo_id not in by_id:
            continue
        for eco, i in primary(by_id[d.pick_repo_id]).items():
            if eco in SYSTEMS:
                out.append((d.piece_id, eco, i.name))
    return out


def unproven_picks(decisions: DecisionResult, reads: ReadResult, pieces: PieceSet | None = None) -> dict[str, str]:
    """depend piece id -> why none of the pick's package names is proven to be its own."""
    by_id = {r.repo_id: r for r in reads.reports}
    lang = {p.id: p.language for p in pieces.pieces} if pieces else {}
    out = {}
    for d in decisions.decisions:
        rr = by_id.get(d.pick_repo_id) if d.pick_repo_id is not None else None
        if d.mode == Mode.DEPEND and not can_depend(lang.get(d.piece_id), d.pick, rr):
            out[d.piece_id] = why_no_package(lang.get(d.piece_id), rr)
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
        # saved in runs/, so no home paths or index logins
        chk.error = "\n".join(clean_error(ln) for ln in p.stderr.splitlines() if ln.strip())[:2000]
    return chk


def _licenses(ctx: Context, system: str, name: str, version: str) -> list[str]:
    data = ctx.fetcher.get_json(f"{DEPS_DEV}/{system}/packages/{_q(name)}/versions/{_q(version)}",
                                cache_kind="other")
    return [str(x) for x in (data or {}).get("licenses") or [] if x]


def is_published(ctx: Context, eco: str, name: str) -> bool | None:
    """True/False from the registry itself; None when it can't tell (no URL, network error)."""
    url = registry_url(eco, name)
    if not url:
        return None
    try:
        resp = ctx.fetcher.request(url, cache_kind="other")
    except Exception:
        return None
    if resp.status == 404:
        return False
    return True if resp.ok else None


CLASH = "can't be combined with"  # how a flagged dependency says that our own GPL version is the problem


def audit_package(ctx: Context, piece_id: str, eco: str, name: str, policy: dict,
                  max_nodes: int = 80) -> PackageCheck:
    system = SYSTEMS[eco]
    chk = PackageCheck(piece_id=piece_id, ecosystem=eco, package=name)
    chk.published = is_published(ctx, eco, name)
    if chk.published is False:
        chk.error = f"not published on the {eco} registry"
        return chk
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
        if ours := gpl_clash(expr, policy):
            chk.flagged.append(f"{dep} {ver}: {', '.join(lic)} ({CLASH} {ours})")
        elif (lc == LicenseClass.STRONG_COPYLEFT and not allow_gpl) or \
           (lc == LicenseClass.NETWORK_COPYLEFT and not allow_agpl) or lc == LicenseClass.SOURCE_AVAILABLE:
            chk.flagged.append(f"{dep} {ver}: {', '.join(lic)} ({lc.value})")
    if len(nodes) > max_nodes:
        chk.error = f"only the first {max_nodes} of {len(nodes)} dependencies were checked"
    return chk


def verify(ctx: Context, decisions: DecisionResult, reads: ReadResult, pieces: PieceSet | None = None) -> VerifyResult:
    vcfg = ctx.cfg.get("verify", {}) or {}
    policy = ctx.cfg.get("policy", {}) or {}
    pkgs = depend_packages(decisions, reads)
    result = VerifyResult(unproven=unproven_picks(decisions, reads, pieces))
    status = {(eco, i.name): i.status.value for r in reads.reports for eco, i in primary(r).items()}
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
            unsure = " (unconfirmed)" if status.get((eco, name)) == PackageStatus.UNCONFIRMED else ""
            result.notes.append(f"{eco}:{name}{unsure} is the pick for {', '.join(pids)}: one dependency covers them")
    if (ctx.cfg.get("external", {}) or {}).get("deps_dev", True) and vcfg.get("audit_licenses", True):
        for (eco, name), pids in seen.items():
            try:
                chk = audit_package(ctx, pids[0], eco, name, policy, int(vcfg.get("max_nodes", 80)))
            except Exception as e:  # one bad package never sinks the stage
                chk = PackageCheck(piece_id=pids[0], ecosystem=eco, package=name,
                                   error=f"{type(e).__name__}: {str(e)[:160]}")
            chk.piece_ids, chk.identity = list(pids), status.get((eco, name))
            result.packages.append(chk)
    return result


def _dependencies(warning: str) -> list[str]:
    """The dependencies a copyleft warning names, without their versions: those move on between runs."""
    named = re.match(r"pulls in (.+?) \(", warning)
    return [x.rsplit(" ", 1)[0] for x in named[1].split(", ")] if named else []


def _already_warned(d: Decision, warning: str) -> bool:
    """Does the decision's trace hold this copyleft warning? In a saved run prose.py may have cut it short: then
    it is the same one if it starts the same and this one is cut short there too."""
    now, kept = _dependencies(warning), _dependencies(Prose().text(warning))
    for step in d.rule_trace:
        if step.rule == COPYLEFT_RULE:
            then = _dependencies(step.effect)
            cut = CUT in step.effect or step.effect == GONE
            if now[:len(then)] == then and then[:len(kept)] == kept if cut else set(now) <= set(then):
                return True
    return False


def apply_verify(decisions: DecisionResult, v: VerifyResult, vcfg: dict | None = None) -> list[VerifyChange]:
    """Let the assembly check change the decisions it found problems with. Mutates `decisions`.

    Every check of a pick counts and the strongest outcome wins, in whatever order the checks come. What an
    earlier run already wrote into a decision is not written again."""
    vcfg = vcfg or {}
    block_copyleft = str(vcfg.get("transitive_copyleft", "warn")) == "block"
    cap = float(vcfg.get("copyleft_confidence_cap", 0.4))
    checks: dict[str, list[PackageCheck]] = {}
    for chk in sorted(v.packages, key=lambda c: (c.ecosystem, c.package)):
        for pid in chk.piece_ids or [chk.piece_id]:
            checks.setdefault(pid, []).append(chk)
    changes: list[VerifyChange] = []
    for d in decisions.decisions:
        if d.mode != Mode.DEPEND:
            continue
        blocks: dict[str, str] = {}  # why it can't stay a dependency -> the rule that says so
        warnings: list[str] = []
        if d.piece_id in v.unproven:
            blocks[v.unproven[d.piece_id]] = "verify: package identity"
        for chk in checks.get(d.piece_id, []):
            if chk.published is False:
                blocks[f"its {chk.ecosystem} package is not published, so it can't be installed"] = "verify: unpublished package"
            clash = [f for f in chk.flagged if f"({CLASH} " in f]
            for what, deps in (("licenses our GPL version can't take", clash),
                               ("copyleft/source-available", [f for f in chk.flagged if f not in clash])):
                if not deps:
                    continue
                why = f"pulls in {', '.join(f.split(':')[0] for f in deps[:4])} ({what})"
                if block_copyleft:
                    blocks[why] = COPYLEFT_RULE
                elif why not in warnings and not _already_warned(d, why):
                    warnings.append(why)
        if not blocks and not warnings:
            continue
        after = "depend (review)"
        for why in warnings:
            d.rule_trace.append(RuleStep(rule=COPYLEFT_RULE, effect=f"{why}; confidence capped at {cap}"))
            d.license_consequence += f" Transitively {why}: check these before distributing."
            d.confidence = round(min(d.confidence, cap), 2)
        if blocks:
            new = Mode.ADAPT if Mode.ADAPT in d.allowed_modes else Mode.REFERENCE
            after = new.value
            d.rule_trace += [RuleStep(rule=rule, effect=f"{why} -> {after}") for why, rule in blocks.items()]
            d.mode, d.install_hint, d.install_note = new, None, None
            d.allowed_modes = [m for m in d.allowed_modes if m != Mode.DEPEND]
            d.confidence = round(min(d.confidence, 0.5), 2)
        found = [*blocks, *warnings]
        d.risks += [why for why in found if why not in d.risks]
        changes.append(VerifyChange(piece_id=d.piece_id, before="depend", after=after, why="; ".join(found)))
    return changes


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
            unsure = " (unconfirmed)" if p.identity == PackageStatus.UNCONFIRMED else ""
            lines.append(f"| `{p.piece_id}` | {p.ecosystem}:{p.package}{unsure} | {p.version or '-'} | {p.transitive} | "
                         f"{flag} | {unk}{note} |")
        lines.append("")
    if v.notes:
        lines += ["## Notes", "", *[f"- {n}" for n in v.notes], ""]
    if v.changes:
        lines += ["## Decisions changed by this check", "", "| Piece | Before | After | Why |", "|---|---|---|---|",
                  *[f"| `{c.piece_id}` | {c.before} | {c.after} | {c.why} |" for c in v.changes], ""]
    if not v.resolves and not v.packages:
        lines += ["No depend decisions with a known package: nothing to check.", ""]
    return "\n".join(lines)


def verify_summary(v: VerifyResult) -> list[str]:
    """One line per finding, for REPORT.md."""
    out = [f"`{c.piece_id}`: {c.before} → {c.after}: {c.why}." for c in v.changes]
    for r in v.resolves:
        if r.ok is False:
            out.append(f"The {r.ecosystem} depend picks do not resolve together (see VERIFY.md).")
        elif r.ok:
            out.append(f"All {len(r.requirements)} {r.ecosystem} depend picks resolve together "
                       f"({len(r.resolved)} packages, wheels only).")
    for p in v.packages:
        if p.flagged and not any(c.piece_id == p.piece_id for c in v.changes):
            unsure = ", unconfirmed" if p.identity == PackageStatus.UNCONFIRMED else ""
            out.append(f"`{p.piece_id}` ({p.ecosystem}:{p.package}{unsure}) pulls in: " + "; ".join(p.flagged[:3]))
    return out
