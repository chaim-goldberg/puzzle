"""Stage 6: decide per piece: depend / copy / adapt / reference / build.

Rules first, each step recorded as a RuleStep so a verdict can be explained:
  1. reuse threshold: no eligible candidate, or best fit / total too low -> build
  2. license class x policy -> allowed modes per candidate (licenses.license_modes,
     intersected with the scoring stage's soft-gate restrictions)
  3. size class (+ read evidence) -> preferred mode order
  4. a copyleft / no-license top pick whose license blocks the preferred mode ->
     a close permissive runner-up wins, else reference the top pick
Then (optionally) the LLM, once per piece in parallel, chooses mode + pick from the
options the rules allow and writes the reason. An answer outside the allowed set is
discarded and the override is logged in the rule trace.

License consequence, install hint and risks are always computed here, never by the LLM.
"""

from __future__ import annotations

import logging
from concurrent.futures import ThreadPoolExecutor
from typing import Any

from . import licenses
from .context import Context
from .identity import (
    can_depend,
    install_command,
    install_target,
    primary,
    printable,
    status_note,
    usable,
    why_no_package,
)
from .llm import available, clean_error
from .manifests import invalid_package_names, valid_package_name
from .models import (
    CandidateScore,
    Decision,
    DecisionResult,
    LicenseClass,
    Mode,
    PackageStatus,
    Piece,
    PieceSet,
    ReadReport,
    ReadResult,
    RuleStep,
    ScoreResult,
    SizeClass,
)
from .prose import plan_text

log = logging.getLogger(__name__)

ALL_REUSE = [Mode.DEPEND, Mode.COPY, Mode.ADAPT, Mode.REFERENCE]
COPYLEFT_OR_NONE = {LicenseClass.STRONG_COPYLEFT, LicenseClass.NETWORK_COPYLEFT, LicenseClass.SOURCE_AVAILABLE,
                    LicenseClass.NONE}
MIN_LICENSE_CONFIDENCE = 0.6  # below this, copy/adapt wait for a human to confirm the license

_SIZE_WORDS = {
    SizeClass.BIG_STANDARD: "a big, standard piece (an obvious leader usually exists)",
    SizeClass.BIG_UNUSUAL: "a big, unusual piece (few direct matches)",
    SizeClass.SMALL_FOCUSED: "a small, focused piece (one job, readable in full)",
    SizeClass.COMMODITY: "a commodity helper",
}


# ---------------------------------------------------------------------------
# Small evidence helpers
# ---------------------------------------------------------------------------


def _part(s: CandidateScore, name: str) -> float | None:
    for p in s.parts:
        if p.name == name:
            return p.value
    return None


def fit_of(s: CandidateScore) -> float:
    f = _part(s, "fit")
    return s.total if f is None else f


def license_class_of(s: CandidateScore, read: ReadReport | None) -> LicenseClass:
    """The read stage's resolved license (tools: license file, SPDX headers) beats the
    scoring stage's class, which usually comes from GitHub's license field alone."""
    if read and read.license is not None:
        return read.license.license_class
    return s.license_class


def spdx_of(s: CandidateScore, read: ReadReport | None, ctx: Context | None = None) -> str | None:
    if read and read.license is not None:
        return read.license.spdx
    if ctx is not None:
        try:
            repo = ctx.db.get_repo(s.repo_id)
            if repo:
                return repo.license_spdx
        except Exception:  # noqa: BLE001 - evidence is optional here
            pass
    return None


def score_restrictions(s: CandidateScore, floor_ratio: float = 0.25) -> dict[Mode, str]:
    """Modes the scoring stage removed for reasons other than the license, recomputed from
    its flags and gates (score.py: superseded -> no depend; far below the star floor -> no
    depend; another language -> no copy). Needed because the scorer's allowed_modes mix these with its license view."""
    out: dict[Mode, str] = {}
    gates = {g.name: g for g in s.gates}
    sup = gates.get("superseded")
    if "superseded" in s.flags or (sup is not None and not sup.passed):
        out[Mode.DEPEND] = "superseded by a newer project, so no new dependency on it"
    floor = gates.get("star_floor")
    if floor is not None and not floor.passed:
        far = "not as a dependency" in floor.detail
        ev = next((p.evidence for p in s.parts if p.name == "popularity"), {}) or {}
        try:
            far = far or float(ev["stars"]) < float(ev["floor"]) * floor_ratio
        except (KeyError, TypeError, ValueError):
            pass
        if far:
            out.setdefault(Mode.DEPEND, f"far below the star floor (under {floor_ratio:g}x), so not as a dependency")
    if "other-language" in s.flags:
        out[Mode.COPY] = "it is written in another language, so port it (adapt) or study it"
    return out


def installable(piece: Piece | None, s: CandidateScore, read: ReadReport | None) -> bool:
    """Is there a package proven to be this repo's? Not read counts as yes here: verify, which
    runs last, drops a dependency nobody checked."""
    return read is None or can_depend(piece.language if piece else None, s.full_name, read)


def allowed_modes_for(s: CandidateScore, read: ReadReport | None, policy: dict, *,
                      piece: Piece | None = None, floor_ratio: float = 0.25,
                      min_license_confidence: float = MIN_LICENSE_CONFIDENCE) -> tuple[list[Mode], str]:
    """License modes for the final license class, intersected with the scoring stage's
    non-license restrictions. Modes the scorer removed only because of *its* license view
    are not held against the candidate when the read stage resolved the license better,
    but its non-license limits (superseded, far below the star floor) are re-applied."""
    lc = license_class_of(s, read)
    scored = next((p.evidence.get("spdx") for p in s.parts if p.name == "license" and p.evidence), None)  # GitHub's label
    lic_modes, why = licenses.license_modes(lc, policy, read.license.spdx if read and read.license else scored)
    if s.allowed_modes:
        score_lic_modes, _ = licenses.license_modes(s.license_class, policy, scored)
        removed_for_license = set(ALL_REUSE) - set(score_lic_modes)
        score_ok = set(s.allowed_modes) | removed_for_license
        allowed = [m for m in lic_modes if m in score_ok]
    else:
        allowed = list(lic_modes)
    extra: list[str] = []
    for m, reason in score_restrictions(s, floor_ratio).items():
        if m in allowed:
            allowed.remove(m)
            extra.append(f"{m.value.capitalize()} is off: {reason}.")
    lic = read.license if read else None
    if lic is not None and lic.confidence < min_license_confidence:
        dropped = [m for m in (Mode.COPY, Mode.ADAPT) if m in allowed]
        if dropped:
            allowed = [m for m in allowed if m not in dropped]
            extra.append(f"The license verdict is uncertain (confidence {lic.confidence:.2f} < "
                         f"{min_license_confidence:g}), so {'/'.join(m.value for m in dropped)} wait until "
                         "it is confirmed by hand.")
    if Mode.DEPEND in allowed and not installable(piece, s, read):
        allowed.remove(Mode.DEPEND)
        extra.append(f"Depend is off: {why_no_package(piece.language if piece else None, read)}.")
    if Mode.REFERENCE not in allowed:
        allowed.append(Mode.REFERENCE)  # learning the approach is always allowed
    return allowed, " ".join([why, *extra])


def has_package(read: ReadReport | None) -> bool:
    return bool(usable(read))


def source_kb(read: ReadReport | None) -> int | None:
    if read and read.approx_source_kb and read.approx_source_kb > 0:
        return read.approx_source_kb
    return None


def _is_stale(s: CandidateScore) -> bool:
    return any(k in f.lower() for f in s.flags for k in ("stale", "dead", "archived", "unmaintained"))


def _cfg(ctx: Context, key: str, default: Any) -> Any:
    return ctx.cfg.get_path(f"decide.{key}", default)


# ---------------------------------------------------------------------------
# Rules
# ---------------------------------------------------------------------------


def size_preferences(piece: Piece, best: CandidateScore, read: ReadReport | None,
                     n_candidates: int, ctx: Context) -> tuple[list[Mode], str]:
    """Rule 3: preferred mode order for this size class, using read evidence."""
    size = piece.size
    fit = fit_of(best)
    kb = source_kb(read)
    pkg = has_package(read)
    copy_max = _cfg(ctx, "copy_max_source_kb", 60)
    if size == SizeClass.BIG_STANDARD:
        prefs = [Mode.DEPEND, Mode.ADAPT, Mode.REFERENCE]
        why = "big standard -> depend on the leader whole; copying parts out drags tied-together code"
    elif size == SizeClass.COMMODITY:
        trivial = _cfg(ctx, "trivial_source_kb", 8)
        tiny_pkg_ok = not _cfg(ctx, "build_tiny_even_if_packaged", True)
        if read is not None and kb is not None and kb <= trivial and (not pkg or not tiny_pkg_ok):
            prefs = [Mode.BUILD]
            why = (f"commodity with only ~{kb} KB of source"
                   + (" (a package exists, but a dependency this small is supply-chain risk for code "
                      "written in minutes: left-pad, 2016)" if pkg else " and no published package")
                   + " -> trivial, write it")
        else:
            prefs = [Mode.DEPEND, Mode.REFERENCE]
            why = "commodity -> depend on the standard package"
    elif size == SizeClass.SMALL_FOCUSED:
        copy_min_fit = _cfg(ctx, "copy_min_fit", 0.7)
        if pkg and not _is_stale(best):
            prefs = [Mode.DEPEND, Mode.COPY, Mode.ADAPT, Mode.REFERENCE]
            why = "small focused and a maintained package exists -> depend"
        elif kb is not None and kb <= copy_max:
            first = Mode.COPY if fit >= copy_min_fit else Mode.ADAPT
            second = Mode.ADAPT if first == Mode.COPY else Mode.COPY
            prefs = [first, second, Mode.DEPEND, Mode.REFERENCE]
            stale = " (package looks unmaintained)" if pkg else ""
            why = (f"small focused, ~{kb} KB of source <= {copy_max} KB{stale} -> readable in full, "
                   f"{first.value} (fit {fit:.2f} {'>=' if first == Mode.COPY else '<'} {copy_min_fit})")
        elif kb is not None:
            prefs = [Mode.DEPEND, Mode.REFERENCE] if pkg else [Mode.REFERENCE, Mode.DEPEND]
            why = (f"small focused but ~{kb} KB of source > {copy_max} KB -> too big to copy; "
                   + ("depend on the package" if pkg else "no package found, reference it"))
        else:
            prefs = [Mode.DEPEND, Mode.ADAPT, Mode.REFERENCE]
            why = "small focused, source size unknown (not read) -> depend"
    else:  # BIG_UNUSUAL
        strong = _cfg(ctx, "strong_fit", 0.8)
        if fit >= strong and not piece.central:
            prefs = [Mode.DEPEND, Mode.ADAPT, Mode.REFERENCE]
            why = f"big unusual, but a direct match fits well (fit {fit:.2f} >= {strong}) -> depend on it whole"
        elif n_candidates >= 2:
            prefs = [Mode.REFERENCE, Mode.ADAPT, Mode.BUILD]
            why = "big unusual -> reference: study the top 2+ repos, then build our own"
        else:
            prefs = [Mode.ADAPT, Mode.REFERENCE, Mode.BUILD]
            why = "big unusual with a single candidate -> adapt it, or reference it"
    if piece.central and size != SizeClass.BIG_STANDARD:
        prefs = [Mode.REFERENCE] + [m for m in prefs if m != Mode.REFERENCE]
        why += "; central/novel piece -> lean reference: own the core, learn from others"
    return prefs, why


class _Plan:
    """The rules' answer for one piece, plus what the LLM may choose from."""

    def __init__(self) -> None:
        self.mode: Mode = Mode.BUILD
        self.pick: CandidateScore | None = None
        self.runner_up: CandidateScore | None = None
        self.trace: list[RuleStep] = []
        self.allowed: dict[int, list[Mode]] = {}  # repo_id -> allowed modes
        self.license_why: dict[int, str] = {}
        self.cands: list[CandidateScore] = []
        self.below_threshold = False
        self.notes: list[str] = []  # sentences for the templated reason
        self.prefs: list[Mode] = []


def flagged(piece: Piece, s: CandidateScore, read: ReadReport | None) -> str:
    """What the registries hold against the package this piece would install. The repo's other packages don't
    count, unless it isn't known which one it would be."""
    if read is None or not read.registry:
        return ""
    target = install_target(piece.language, s.full_name, read)
    return "; ".join(f"{k} {v}" for k, v in read.registry.items() if target is None or k == f"{target.ecosystem}:{target.name}")


def rules_for(ctx: Context, piece: Piece, s: CandidateScore, read: ReadReport | None,
              policy: dict) -> tuple[list[Mode], str, str]:
    """What this piece may use this candidate for: (modes, why the license allows them, what the registry holds
    against its package). Every rule on a candidate alone is applied here, for a pick and for a merge (merge.py)."""
    modes, why = allowed_modes_for(
        s, read, policy, piece=piece, floor_ratio=float(ctx.cfg.get_path("score.floor_mode_ratio", 0.25) or 0.25),
        min_license_confidence=float(_cfg(ctx, "min_license_confidence", MIN_LICENSE_CONFIDENCE)))
    # the registry says the package is deprecated, or OSV that its current version is malware
    problem = flagged(piece, s, read)
    return [m for m in modes if m != Mode.DEPEND or not problem], why, problem


def falls_short(ctx: Context, s: CandidateScore) -> list[str]:
    """Why a candidate fits too badly to reuse. Empty when it clears the bar."""
    min_fit, min_total = _cfg(ctx, "min_fit_to_reuse", 0.35), _cfg(ctx, "min_total_to_reuse", 0.40)
    return ([f"best fit {fit_of(s):.2f} < {min_fit}"] if fit_of(s) < min_fit else []) \
        + ([f"best total {s.total:.2f} < {min_total}"] if s.total < min_total else [])


def modes_if_dependable(ctx: Context, piece: Piece, s: CandidateScore, read: ReadReport | None, policy: dict) -> list[Mode]:
    """For a dependency this piece didn't pick itself: its modes, or nothing if the rules wouldn't let the piece
    depend on it. A pick may still be unread, because verify checks it later. Here that is too late."""
    if read is None or not s.eligible or falls_short(ctx, s):
        return []
    modes, _, _ = rules_for(ctx, piece, s, read, policy)
    return modes if Mode.DEPEND in modes else []


def apply_rules(ctx: Context, piece: Piece, scores: list[CandidateScore],
                reads: dict[int, ReadReport], policy: dict) -> _Plan:
    plan = _Plan()
    cands = sorted([s for s in scores if s.eligible], key=lambda s: s.total, reverse=True)
    plan.cands = cands
    deprecated: dict[int, str] = {}
    for s in cands:
        plan.allowed[s.repo_id], plan.license_why[s.repo_id], problem = rules_for(ctx, piece, s, reads.get(s.repo_id), policy)
        if problem:
            deprecated[s.repo_id] = problem

    # Rule 0: a package with a registry problem is no new dependency (rules_for), and a healthy candidate that
    # clears the reuse bar goes first
    if cands and cands[0].repo_id in deprecated:
        top = cands[0]
        alt = next((s for s in cands[1:] if s.repo_id not in deprecated and not falls_short(ctx, s)), None)
        effect = f"{top.full_name}: {deprecated[top.repo_id]} -> no depend"
        if alt is not None:
            cands.remove(alt)
            cands.insert(0, alt)
            effect += f"; {alt.full_name} (fit {fit_of(alt):.2f}, no such problem) goes first"
            what = "is listed as malware" if " malware: " in deprecated[top.repo_id] else "is marked deprecated in its registry"
            plan.notes.append(f"{top.full_name} scored highest, but its package {what} "
                              f"({deprecated[top.repo_id][:120]}), so {alt.full_name} is preferred.")
        plan.trace.append(RuleStep(rule="0 registry status", effect=effect))

    # Rule 1: reuse threshold
    if not cands:
        n_all = len(scores)
        plan.trace.append(RuleStep(rule="1 reuse threshold",
                                   effect=f"no eligible candidate ({n_all} found, all failed hard gates) -> build"
                                   if n_all else "no candidates found -> build"))
        plan.notes.append("No eligible candidate was found" + (f" ({n_all} failed hard gates)" if n_all else "") + ".")
        return plan
    best = cands[0]
    if why := falls_short(ctx, best):
        plan.below_threshold = True
        plan.runner_up = best
        plan.trace.append(RuleStep(rule="1 reuse threshold",
                                   effect=f"{best.full_name}: {' and '.join(why)} -> build"))
        plan.notes.append(f"The closest candidate, {best.full_name}, falls short ({', '.join(why)}), "
                          "so nothing fits well enough to reuse; at most read it for ideas.")
        # The LLM may still point at a candidate, but only to reference it.
        plan.allowed = {s.repo_id: [Mode.REFERENCE] for s in cands}
        return plan
    plan.trace.append(RuleStep(rule="1 reuse threshold",
                               effect=f"{best.full_name}: fit {fit_of(best):.2f} >= {_cfg(ctx, 'min_fit_to_reuse', 0.35)}, "
                                      f"total {best.total:.2f} >= {_cfg(ctx, 'min_total_to_reuse', 0.40)} -> reuse possible"))

    # Rule 2: license x policy
    top_allowed = plan.allowed[best.repo_id]
    lc = license_class_of(best, reads.get(best.repo_id))
    plan.trace.append(RuleStep(rule="2 license x policy",
                               effect=f"{best.full_name} is {lc.value} -> allowed: "
                                      f"{', '.join(m.value for m in top_allowed)}"))

    top_read = reads.get(best.repo_id)
    unproven = [i for i in (top_read.identities if top_read else None) or []
                if i.status in (PackageStatus.WRONG, PackageStatus.UNKNOWN)]
    if unproven and not installable(piece, best, top_read):
        plan.trace.append(RuleStep(rule="2b package identity",
                                   effect=f"{best.full_name}: {why_no_package(piece.language, top_read)} -> no depend"))

    # Rule 3: size class
    prefs, why = size_preferences(piece, best, reads.get(best.repo_id), len(cands), ctx)
    plan.prefs = prefs
    plan.trace.append(RuleStep(rule="3 size class", effect=f"{why}; order: {', '.join(m.value for m in prefs)}"))
    preferred = prefs[0]

    if preferred == Mode.BUILD:
        plan.mode, plan.pick, plan.runner_up = Mode.BUILD, None, best
        plan.notes.append(f"It is {_SIZE_WORDS[piece.size]} small enough to write directly; "
                          f"{best.full_name} shows the shape.")
        return plan

    # Rule 4: copyleft / no-license top pick that blocks the preferred mode
    if preferred not in top_allowed and preferred != Mode.REFERENCE and lc in COPYLEFT_OR_NONE:
        margin = _cfg(ctx, "close_score_margin", 0.08)
        alt, alt_mode = None, preferred
        for s in cands[1:]:
            if s.total < best.total - margin:
                break
            # the runner-up's own evidence (size of its source, package or not) sets its mode
            s_prefs, _ = size_preferences(piece, s, reads.get(s.repo_id), len(cands), ctx)
            s_mode = next((m for m in s_prefs if m in plan.allowed[s.repo_id]), Mode.REFERENCE)
            if s_mode not in (Mode.REFERENCE, Mode.BUILD):
                alt, alt_mode = s, s_mode
                break
        if alt is not None:
            blocked = preferred
            plan.mode, plan.pick, plan.runner_up = alt_mode, alt, best
            alc = license_class_of(alt, reads.get(alt.repo_id))
            plan.trace.append(RuleStep(
                rule="4 copyleft top pick",
                effect=f"{best.full_name} ({lc.value}) blocks {blocked.value}; runner-up {alt.full_name} "
                       f"({alc.value}) is within {margin:g} ({alt.total:.2f} vs {best.total:.2f}) -> "
                       f"{alt_mode.value} {alt.full_name}"))
            plan.notes.append(f"The top-scoring repo, {best.full_name}, is {lc.value.replace('_', ' ')}, which "
                              f"rules out {blocked.value} for this project; {alt.full_name} scores almost as "
                              f"well ({alt.total:.2f} vs {best.total:.2f}) under a {alc.value.replace('_', ' ')} "
                              "license, so it wins.")
            return plan
        plan.mode, plan.pick = Mode.REFERENCE, best
        plan.runner_up = cands[1] if len(cands) > 1 else None
        plan.trace.append(RuleStep(
            rule="4 copyleft top pick",
            effect=f"{best.full_name} ({lc.value}) blocks {preferred.value} and no permissive runner-up "
                   f"within {margin:g} -> reference {best.full_name}"))
        plan.notes.append(f"{best.full_name} is the best fit but its license "
                          f"({lc.value.replace('_', ' ')}) rules out {preferred.value} for a "
                          f"{policy.get('distribution', 'public')} project, and no permissively licensed "
                          "candidate comes close, so learn its approach and write our own.")
        return plan

    # Otherwise: first preferred mode the top pick allows
    plan.pick = best
    plan.runner_up = cands[1] if len(cands) > 1 else None
    chosen = next((m for m in prefs if m in top_allowed or m == Mode.BUILD), Mode.REFERENCE)
    plan.mode = chosen
    if chosen != preferred:
        plan.trace.append(RuleStep(rule="fallback",
                                   effect=f"{preferred.value} not allowed for {best.full_name} -> {chosen.value}"))
    if chosen == Mode.BUILD:
        plan.pick, plan.runner_up = None, best
    return plan


# ---------------------------------------------------------------------------
# Deterministic fields
# ---------------------------------------------------------------------------


def license_consequence(mode: Mode, s: CandidateScore | None, read: ReadReport | None,
                        policy: dict, ctx: Context | None = None) -> str:
    if mode == Mode.BUILD or s is None:
        return "Nothing borrowed: no third-party license obligations."
    lc = license_class_of(s, read)
    spdx = spdx_of(s, read, ctx)
    _, why = licenses.license_modes(lc, policy, spdx)
    obl = licenses.obligations(spdx, mode)
    proj = f"project license {policy.get('project_license', '?')}, {policy.get('distribution', 'public')}"
    label = spdx or lc.value
    return f"{label} ({lc.value}; {proj}). {why} If we {mode.value}: " + " ".join(obl)


def install_hint(mode: Mode, piece: Piece, s: CandidateScore | None, read: ReadReport | None) -> str | None:
    """A shell/manifest line to install the pick, only for a package proven to be the repo's
    (identity.py). None when nothing is proven: no command rather than a guess."""
    if mode != Mode.DEPEND or s is None:
        return None
    return install_command(install_target(piece.language, s.full_name, read), read)


_FLAG_TEXT = [
    ("burst", "Star burst in the stargazer sample: popularity may be inflated (fake-star campaigns skew toward spam and malware)."),
    ("ghost", "Many stargazers look like empty accounts: star count may be inflated."),
    ("stale", "No recent pushes: may be unmaintained; check open issues before relying on it."),
    ("dead", "No activity for years: treat as unmaintained."),
    ("archived", "Archived by its owner: read-only, no fixes coming."),
    ("superseded", "Superseded by a newer project: check whether the successor fits better."),
    ("floor", "Below the star floor for its size class: niche, verify quality by reading it."),
]


_LICENSE_FLAGS = {"no-license", "license-unclear", "gpl", "agpl", "copyleft", "noassertion"}


def risks_for(s: CandidateScore | None, read: ReadReport | None, mode: Mode, policy: dict,
              language: str | None = None) -> list[str]:
    if s is None:
        return []
    out: list[str] = []
    for f in s.flags:
        if f.lower() in _LICENSE_FLAGS:
            continue  # license risks are recomputed below from the best license evidence
        text = next((t for k, t in _FLAG_TEXT if k in f.lower()), None)
        out.append(text or f"Flag from scoring: {f}.")
    lc = license_class_of(s, read)
    if lc in (LicenseClass.STRONG_COPYLEFT, LicenseClass.NETWORK_COPYLEFT):
        out.append(f"Copyleft license ({lc.value.replace('_', ' ')}): copying or adapting would make a published "
                   "project carry the same license.")
    elif lc == LicenseClass.NONE:
        out.append("No license: all rights reserved; do not copy code, reference only.")
    elif lc == LicenseClass.UNKNOWN:
        out.append("License not identified by tools (NOASSERTION): confirm it by hand before distributing.")
    elif lc == LicenseClass.SOURCE_AVAILABLE:
        out.append("Source-available license (not open source): use is restricted; reference only unless a "
                   "commercial license is obtained.")
    if read and read.license is not None and read.license.confidence < MIN_LICENSE_CONFIDENCE \
            and lc not in (LicenseClass.NONE, LicenseClass.UNKNOWN):
        out.append(f"License verdict is uncertain (confidence {read.license.confidence:.2f}"
                   + (f"; {read.license.notes[:140]}" if read.license.notes else "")
                   + "): confirm it by hand before copying or adapting.")
    if read:
        for eco, path in invalid_package_names(read.manifests):
            out.append(f"Manifest {path[:80]} declares a package name that is not a valid {eco} name: "
                       "no install command was generated from it; check the repo by hand.")
        for eco in dict.fromkeys(i.ecosystem for i in read.identities or []
                                 if not valid_package_name(i.ecosystem, i.name)):
            out.append(f"Recorded {eco} package name is malformed: no install command was generated from it.")
        found = {f.spdx for f in read.licenses if f.spdx}
        if len(found) > 1:
            out.append(f"License findings disagree ({', '.join(sorted(found))}): check per-file headers.")
        vulns = getattr(read, "vulns", None)
        if vulns:
            ids = []
            for v in list(vulns)[:5]:
                if isinstance(v, dict):
                    ids.append(str(v.get("id") or v.get("summary") or v))
                else:
                    ids.append(str(getattr(v, "id", v))[:90])
            out.append(f"Known vulnerabilities (OSV): {', '.join(ids)}" + (" ..." if len(vulns) > 5 else ""))
        if mode == Mode.DEPEND:
            target = install_target(language, s.full_name, read)
            note = status_note(target)
            if target is not None and note:
                out.append(f"Package `{target.name}` is {note} (look-alike packages).")
            elif target is None:
                out.append(f"No install command: {why_no_package(language, read)}.")
        if read.errors:
            out.append(f"Reading the repo was incomplete ({len(read.errors)} error(s)); evidence is partial.")
    return list(dict.fromkeys(out))


def rules_confidence(plan: _Plan) -> float:
    if plan.pick is None:
        return 0.7 if not plan.cands else 0.55
    total = plan.pick.total
    margin = total - plan.runner_up.total if plan.runner_up and plan.runner_up is not plan.pick else 0.15
    c = 0.35 + 0.45 * total + min(max(margin, 0), 0.2)
    return round(min(c, 0.9), 2)


def templated_reason(piece: Piece, plan: _Plan, mode: Mode, pick: CandidateScore | None,
                     runner_up: CandidateScore | None, reads: dict[int, ReadReport],
                     hint: str | None, note: str | None = None) -> str:
    bits: list[str] = []
    verb = {Mode.DEPEND: "Depend on", Mode.COPY: "Copy from", Mode.ADAPT: "Adapt",
            Mode.REFERENCE: "Reference", Mode.BUILD: "Build"}[mode]
    if pick is None:
        bits.append(f"Build this ourselves: {piece.title.rstrip('.')}.")
    else:
        bits.append(f"{verb} {pick.full_name} (score {pick.total:.2f}, fit {fit_of(pick):.2f}) for "
                    f"{_SIZE_WORDS[piece.size]}.")
    bits.extend(plan.notes)
    size_step = next((t for t in plan.trace if t.rule.startswith("3")), None)
    if size_step and pick is not None and not plan.notes:
        bits.append("Rule: " + size_step.effect.split("; order:")[0] + ".")
    if pick is not None:
        rd = reads.get(pick.repo_id)
        lic = plan.license_why.get(pick.repo_id)
        if lic:
            bits.append(lic)
        kb = source_kb(rd)
        if mode in (Mode.COPY, Mode.ADAPT) and kb:
            bits.append(f"About {kb} KB of source{f' at {rd.head_sha[:7]}' if rd and rd.head_sha else ''}.")
        if mode == Mode.REFERENCE and piece.size == SizeClass.BIG_UNUSUAL and runner_up is not None:
            bits.append(f"Study {pick.full_name} and {runner_up.full_name} side by side before designing ours.")
    if hint and mode == Mode.DEPEND:
        bits.append(f"Install: {hint}" + (f" ({note})." if note else "."))
    if runner_up is not None and pick is not None:
        bits.append(f"Runner-up: {runner_up.full_name} ({runner_up.total:.2f}).")
    return " ".join(bits)


# ---------------------------------------------------------------------------
# LLM step
# ---------------------------------------------------------------------------

DECIDE_SYSTEM = """\
You are the decision step of Puzzle, a tool that recommends how to get each piece of a \
software plan: depend (install the package), copy (code in unchanged, keep notices), adapt \
(copy then change to fit, mark changes), reference (learn the approach, write our own code) \
or build (nothing fits). Deterministic rules have already computed which modes each candidate \
allows (license x project policy, size class); you must choose a mode from the candidate's \
allowed list, or build with pick null. Prefer the cheapest trustworthy option. Adapted pieces \
beat code shown only as context and code copied unchanged (LEGO, arXiv 2610.09079), but \
depending on a maintained package beats both when it does the whole job. Weigh fit to the \
piece first, then health, license and risk flags. Choose build when the job is a few lines \
or the language's standard library already does it (Array.prototype.flat, Python's \
itertools.batched, Go's slices.Contains): a dependency or a reference repo then adds risk and nothing else, \
and a joke or parody repo is never a pick. The reason is one paragraph of 2-4 \
sentences that names the evidence. Answer only with JSON matching the schema.\
"""

DECIDE_SCHEMA: dict[str, Any] = {
    "type": "object",
    "additionalProperties": False,
    "required": ["mode", "pick", "runner_up", "reason", "risks", "confidence"],
    "properties": {
        "mode": {"type": "string", "enum": [m.value for m in Mode]},
        "pick": {"type": ["string", "null"]},
        "runner_up": {"type": ["string", "null"]},
        "reason": {"type": "string"},
        "risks": {"type": "array", "items": {"type": "string"}},
        "confidence": {"type": "number"},
    },
}


def _read_summary(read: ReadReport | None, readme_chars: int = 900) -> dict:
    if read is None:
        return {"read": "not read"}
    lic = read.license
    return {
        "readme_excerpt": (read.readme_excerpt or "")[:readme_chars],
        "license": ({"spdx": lic.spdx, "class": lic.license_class.value, "source": lic.source,
                     "confidence": lic.confidence} if lic else None),
        "packages": {eco: i.name for eco, i in primary(read).items()},  # proven names only
        "approx_source_kb": read.approx_source_kb,
        "source_files": read.source_file_count,
        "top_level": read.tree_summary[:15],
        "entry_points": read.entry_points[:8],
        "repo_map": [f"{e.path}: {', '.join(e.symbols[:6])}" for e in read.repo_map[:8]],
        "vulns": [str(v) for v in (getattr(read, "vulns", None) or [])][:5],
    }


def llm_prompt(piece: Piece, plan: _Plan, shown: list[CandidateScore], reads: dict[int, ReadReport],
               policy: dict) -> str:
    import json

    cands = []
    for s in shown:
        cands.append({
            "full_name": s.full_name,
            "total": round(s.total, 3),
            "parts": {p.name: {"value": round(p.value, 2), "detail": p.detail[:160]} for p in s.parts},
            "flags": s.flags,
            "license_class": license_class_of(s, reads.get(s.repo_id)).value,
            "allowed_modes": [m.value for m in plan.allowed.get(s.repo_id, [Mode.REFERENCE])],
            "read": _read_summary(reads.get(s.repo_id)),
        })
    payload = {
        "piece": {"id": piece.id, "title": piece.title, "description": piece.description,
                  "size": piece.size.value, "language": piece.language, "central": piece.central,
                  "why": piece.why},
        "project_policy": policy,
        "rules_answer": {"mode": plan.mode.value, "pick": plan.pick.full_name if plan.pick else None,
                         "runner_up": plan.runner_up.full_name if plan.runner_up else None,
                         "trace": [f"{t.rule}: {t.effect}" for t in plan.trace]},
        "candidates": cands,
    }
    return ("Decide how to get this piece. Choose `pick` from the candidates' full_name values (or null "
            "with mode build) and `mode` from that candidate's allowed_modes. Agree with the rules' answer "
            "unless the evidence clearly says otherwise.\n\n" + json.dumps(payload, indent=1))


def _validate_llm(ans: Any, plan: _Plan, shown: list[CandidateScore]) -> tuple[bool, str]:
    if not isinstance(ans, dict):
        return False, "answer was not an object"
    try:
        mode = Mode(str(ans.get("mode", "")).lower())
    except ValueError:
        return False, f"unknown mode '{ans.get('mode')}'"
    pick = ans.get("pick")
    if pick in (None, "", "null", "none"):
        if mode != Mode.BUILD:
            return False, f"mode {mode.value} with no pick"
        return True, ""
    by_name = {s.full_name.lower(): s for s in shown}
    s = by_name.get(str(pick).lower())
    if s is None:
        return False, f"pick '{pick}' is not one of the candidates"
    if mode == Mode.BUILD:
        return True, ""  # "build, inspired by X" is acceptable; pick is dropped
    if mode not in plan.allowed.get(s.repo_id, []):
        allowed = ", ".join(m.value for m in plan.allowed.get(s.repo_id, []))
        return False, f"{mode.value} is not allowed for {s.full_name} (allowed: {allowed})"
    return True, ""


def _ask_llm(ctx: Context, piece: Piece, plan: _Plan, reads: dict[int, ReadReport],
             policy: dict) -> tuple[dict | None, list[CandidateScore], str]:
    shown = list(plan.cands[:3])
    for extra in (plan.pick, plan.runner_up):
        if extra is not None and extra not in shown:
            shown.append(extra)
    try:
        ans = ctx.ask(llm_prompt(piece, plan, shown, reads, policy), DECIDE_SCHEMA,
                      about=piece.id, system=DECIDE_SYSTEM, tag=f"decide-{piece.id}")
        return ans, shown, ""
    except Exception as e:  # noqa: BLE001 - LLM is optional; rules stand
        return None, shown, clean_error(e)


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------


def _finish(ctx: Context, piece: Piece, plan: _Plan, reads: dict[int, ReadReport], policy: dict,
            llm_ans: dict | None, shown: list[CandidateScore], llm_err: str) -> Decision:
    mode, pick, runner = plan.mode, plan.pick, plan.runner_up
    trace = list(plan.trace)
    decided_by = "rules"
    reason: str | None = None
    extra_risks: list[str] = []
    confidence = rules_confidence(plan)
    if llm_err:
        trace.append(RuleStep(rule="llm", effect=f"LLM call failed ({llm_err}); rules' answer stands"))
    elif llm_ans is not None:
        ok, why = _validate_llm(llm_ans, plan, shown)
        if not ok:
            trace.append(RuleStep(rule="llm override",
                                  effect=f"LLM answered {llm_ans.get('mode') if isinstance(llm_ans, dict) else '?'} "
                                         f"{llm_ans.get('pick') if isinstance(llm_ans, dict) else ''}: {why}; "
                                         "rules' answer wins"))
        else:
            by_name = {s.full_name.lower(): s for s in shown}
            mode = Mode(str(llm_ans["mode"]).lower())
            pk = llm_ans.get("pick")
            new_pick = by_name.get(str(pk).lower()) if pk else None
            if mode == Mode.BUILD:
                new_runner = new_pick or plan.runner_up or (plan.cands[0] if plan.cands else None)
                new_pick = None
            else:
                ru = llm_ans.get("runner_up")
                new_runner = by_name.get(str(ru).lower()) if ru else None
                if new_runner is None or new_runner is new_pick:
                    new_runner = next((s for s in plan.cands if s is not new_pick), None)
            if mode != plan.mode or (new_pick and plan.pick and new_pick.repo_id != plan.pick.repo_id) \
                    or (new_pick is None) != (plan.pick is None):
                trace.append(RuleStep(rule="llm",
                                      effect=f"LLM chose {mode.value} {new_pick.full_name if new_pick else ''}".rstrip()
                                             + f" (rules said {plan.mode.value} "
                                             f"{plan.pick.full_name if plan.pick else ''})".replace(" )", ")")
                                             + "; within allowed modes, accepted"))
            else:
                trace.append(RuleStep(rule="llm", effect="LLM agreed with the rules"))
            pick, runner = new_pick, new_runner
            reason = str(llm_ans.get("reason") or "").strip() or None
            extra_risks = [str(r) for r in (llm_ans.get("risks") or []) if str(r).strip()]
            try:
                confidence = round(min(max(float(llm_ans.get("confidence", confidence)), 0.0), 1.0), 2)
            except (TypeError, ValueError):
                pass
            decided_by = f"rules+llm:{ctx.llm.name}"
    read = reads.get(pick.repo_id) if pick else None
    hint = install_hint(mode, piece, pick, read)
    note = None
    if mode == Mode.DEPEND and pick is not None:
        target = install_target(piece.language, pick.full_name, read)
        note = status_note(target) if target else why_no_package(piece.language, read)
        if target is not None:
            trace.append(RuleStep(rule="package identity",
                                  effect=f"{target.ecosystem} `{target.name}` {target.status.label}: "
                                         + "; ".join(target.evidence)))
    if reason is None:
        reason = templated_reason(piece, plan, mode, pick, runner, reads, hint, note)
    risks = risks_for(pick, read, mode, policy, piece.language) + extra_risks
    allowed = plan.allowed.get(pick.repo_id, []) if pick else [Mode.BUILD]
    return Decision(
        piece_id=piece.id, mode=mode,
        pick=pick.full_name if pick else None, pick_repo_id=pick.repo_id if pick else None,
        runner_up=runner.full_name if runner else None, runner_up_repo_id=runner.repo_id if runner else None,
        reason=reason, license_consequence=license_consequence(mode, pick, read, policy, ctx),
        risks=list(dict.fromkeys(risks)), install_hint=hint, install_note=note, confidence=confidence,
        rule_trace=trace, allowed_modes=list(allowed) + ([Mode.BUILD] if Mode.BUILD not in allowed else []),
        decided_by=decided_by)


def decide(ctx: Context, pieces: PieceSet, scores: ScoreResult, reads: ReadResult,
           use_llm: bool | None = None) -> DecisionResult:
    policy = dict(ctx.cfg.get("policy") or {})
    read_by_id = {r.repo_id: r for r in reads.reports}
    score_by_piece = {ps.piece_id: ps.scores for ps in scores.pieces}
    if use_llm is None:
        use_llm = bool(ctx.cfg.get_path("decide.llm", True))
    use_llm = bool(use_llm) and available(ctx.llm)

    plans = [(p, apply_rules(ctx, p, score_by_piece.get(p.id, []), read_by_id, policy)) for p in pieces.pieces]
    answers: dict[str, tuple[dict | None, list[CandidateScore], str]] = {}
    if use_llm:
        todo = [(p, pl) for p, pl in plans if pl.cands]
        workers = max(1, int(ctx.cfg.get_path("llm.max_parallel", 4)))
        with ThreadPoolExecutor(max_workers=workers) as ex:
            futs = {p.id: ex.submit(_ask_llm, ctx, p, pl, read_by_id, policy) for p, pl in todo}
            for pid, f in futs.items():
                answers[pid] = f.result()
    decisions, plan = [], plan_text(pieces)
    for p, pl in plans:
        ans, shown, err = answers.get(p.id, (None, list(pl.cands[:3]), ""))
        # printable: reasons, risks and the rule trace quote models and registries
        decisions.append(printable(_finish(ctx, p, pl, read_by_id, policy, ans, shown, err), p.language, read_by_id, plan=plan))
    return DecisionResult(decisions=decisions, policy=policy)
