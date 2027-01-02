"""License knowledge. Deterministic: licenses come from tools and tables, never a model's guess.

classify_spdx / obligations live here so every stage agrees. Text matching
(LICENSE files, SPDX headers, copyright lines) is used by the read stage.
"""

from __future__ import annotations

import functools
import re
from collections.abc import Callable
from typing import Any

from .license_match import surplus
from .models import LicenseClass, LicenseFinding, Mode

PERMISSIVE = {
    "MIT", "MIT-0", "BSD-2-Clause", "BSD-3-Clause", "BSD-3-Clause-Clear", "0BSD", "ISC",
    "Apache-2.0", "Unlicense", "Zlib", "BSL-1.0", "CC0-1.0", "PSF-2.0", "Python-2.0",
    "WTFPL", "X11", "NCSA", "UPL-1.0", "BlueOak-1.0.0", "Artistic-2.0", "PostgreSQL",
    "HPND", "CC-BY-4.0", "AFL-3.0",
}
WEAK_COPYLEFT = {
    "LGPL-2.0", "LGPL-2.1", "LGPL-3.0", "LGPL-2.0-only", "LGPL-2.1-only", "LGPL-3.0-only",
    "LGPL-2.0-or-later", "LGPL-2.1-or-later", "LGPL-3.0-or-later",
    "MPL-1.1", "MPL-2.0", "EPL-1.0", "EPL-2.0", "CDDL-1.0", "CDDL-1.1", "OSL-3.0", "EUPL-1.2",
    "CC-BY-SA-4.0", "MS-RL", "MS-PL",  # MS-PL: distributed source stays MS-PL
}
STRONG_COPYLEFT = {
    "GPL-2.0", "GPL-3.0", "GPL-2.0-only", "GPL-3.0-only", "GPL-2.0-or-later", "GPL-3.0-or-later",
}
NETWORK_COPYLEFT = {"AGPL-3.0", "AGPL-3.0-only", "AGPL-3.0-or-later", "AGPL-1.0"}
# Source-available, not open source: the code is readable but use is restricted
# (production use, competing services, commercial use). Reference only.
SOURCE_AVAILABLE = {"BUSL-1.0", "BUSL-1.1", "Elastic-2.0", "SSPL-1.0", "LicenseRef-Commons-Clause",
                    "Commons-Clause", "PolyForm-Noncommercial-1.0.0", "PolyForm-Small-Business-1.0.0",
                    "PolyForm-Strict-1.0.0", "PolyForm-Shield-1.0.0", "PolyForm-Perimeter-1.0.0",
                    "PolyForm-Internal-Use-1.0.0", "PolyForm-Free-Trial-1.0.0"}


_GNU = re.compile(
    r"(?:the )?(?:gnu )?(?P<kind>a|affero |l|lesser |library )?(?:gpl|general public licen[cs]e)"
    r"(?:[ ,-]*(?:version |v\.? ?)?(?P<version>[123](?:\.[01])?))?(?P<then>[ ,-]*(?:\+|or-later|only))?(?: licen[cs]e)?", re.I)
_OR_LATER = re.compile(r"[ ,-]+or[ -](?:\(at your option\) )?(?:any[ -])?(?:later|newer)(?:[ -]version)?\b", re.I)
_OPERATOR = re.compile(r"(\s+(?:OR|AND|WITH)\s+|[()])", re.I)


def _one_name(name: str) -> str:
    """The SPDX id for one license as people write it, or the text as it came."""
    low = name.lower()
    known = {i.lower(): i for i in _known_ids()}
    if low in known:
        return known[low]
    if m := _GNU.fullmatch(name):
        kind = {"a": "A", "l": "L"}.get((m["kind"] or "")[:1].lower(), "")
        version = f"-{m['version']}" + ("" if "." in m["version"] else ".0") if m["version"] else ""
        then = (m["then"] or "").strip(" ,-").lower()
        return f"{kind}GPL{version}" + ({"only": "-only"}.get(then, "-or-later") if then and version else "")
    bare = re.sub(r"^the | licen[cs]e$", "", low)
    return next((spdx for rx, spdx in _NAME_RE if rx.fullmatch(low) or rx.fullmatch(bare)), name)


@functools.lru_cache(maxsize=4096)
def normalize_spdx(spdx: str | None) -> str | None:
    """License names as people write them ("GPLv3", "GNU GPL v2 or later", "mit or apache 2.0") as SPDX ids. Every rule
    below reads its license through this. A name that isn't fully understood stays as it is, so it counts as unknown."""
    if not spdx:
        return spdx
    parts = _OPERATOR.split(_OR_LATER.sub("-or-later", " ".join(spdx.split())))
    return "".join(f" {x.strip().upper()} " if x.strip().upper() in ("OR", "AND", "WITH") else x if x in ("(", ")") else _one_name(x)
                   for x in parts)


def _is_source_available(s: str) -> bool:
    low = s.lower()
    return (s in SOURCE_AVAILABLE or low.startswith(("busl", "sspl", "polyform", "elastic-"))
            or "commons-clause" in low or "commons clause" in low)


def _classify_id(spdx: str) -> LicenseClass:
    """One license id (no operators)."""
    s = spdx.strip()
    if not s or s.upper() == "NONE":
        return LicenseClass.NONE
    if s in ("NOASSERTION", "OTHER", "UNKNOWN"):
        return LicenseClass.UNKNOWN
    if _is_source_available(s):
        return LicenseClass.SOURCE_AVAILABLE
    if s in PERMISSIVE:
        return LicenseClass.PERMISSIVE
    if s in WEAK_COPYLEFT or s.startswith(("LGPL", "MPL", "EPL")):
        return LicenseClass.WEAK_COPYLEFT
    if s in NETWORK_COPYLEFT or s.startswith("AGPL"):
        return LicenseClass.NETWORK_COPYLEFT
    if s in STRONG_COPYLEFT or s.startswith("GPL"):
        return LicenseClass.STRONG_COPYLEFT
    return LicenseClass.UNKNOWN


_TOKEN = re.compile(r"\(|\)|[^\s()]+")


class _ExprError(ValueError):
    pass


def _parse_expr(tokens: list[str], i: int, atom: Callable, any_of: Callable, all_of: Callable) -> tuple[Any, int]:
    """or-expr := and-expr (OR and-expr)* ; and-expr := atom (AND atom)*, so AND binds tighter than OR.
    `atom(id, exception)` values one license, `any_of` and `all_of` join a list of values."""
    options = []
    while True:
        parts = []
        while True:
            value, i = _parse_atom(tokens, i, atom, any_of, all_of)
            parts.append(value)
            if i >= len(tokens) or tokens[i].upper() != "AND":
                break
            i += 1
        options.append(all_of(parts))
        if i >= len(tokens) or tokens[i].upper() != "OR":
            return any_of(options), i
        i += 1


def _parse_atom(tokens: list[str], i: int, atom: Callable, any_of: Callable, all_of: Callable) -> tuple[Any, int]:
    """atom := '(' or-expr ')' | id [WITH exception]"""
    if i >= len(tokens):
        raise _ExprError("unexpected end")
    t = tokens[i]
    if t == "(":
        value, i = _parse_expr(tokens, i + 1, atom, any_of, all_of)
        if i >= len(tokens) or tokens[i] != ")":
            raise _ExprError("missing )")
        return value, i + 1
    if t == ")" or t.upper() in ("AND", "OR", "WITH"):
        raise _ExprError(f"unexpected {t}")
    if i + 1 < len(tokens) and tokens[i + 1].upper() == "WITH":
        if i + 2 >= len(tokens) or tokens[i + 2] in ("(", ")"):
            raise _ExprError("WITH without exception")
        return atom(t, tokens[i + 2]), i + 3
    return atom(t, None), i + 1


def _evaluate(tokens: list[str], atom: Callable, any_of: Callable, all_of: Callable) -> Any:
    value, i = _parse_expr(tokens, 0, atom, any_of, all_of)
    if i != len(tokens):
        raise _ExprError("trailing tokens")
    return value


def _class_with(spdx: str, exception: str | None) -> LicenseClass:
    """"X WITH Y" counts as X (exceptions only grant extra permissions), except Commons Clause, which takes them away."""
    return LicenseClass.SOURCE_AVAILABLE if exception and _is_source_available(exception) else _classify_id(spdx)


def classify_spdx(spdx: str | None) -> LicenseClass:
    """Class of an SPDX id or expression. Expressions are parsed with SPDX precedence:
    parentheses first, AND binds tighter than OR; OR -> the most permissive option,
    AND -> the most restrictive part, "X WITH exception" -> X."""
    spdx = normalize_spdx(spdx)
    if spdx is None or spdx.strip() == "" or spdx.strip().upper() == "NONE":
        return LicenseClass.NONE
    tokens = _TOKEN.findall(spdx)
    if len(tokens) == 1:
        return _classify_id(tokens[0])
    try:
        return _evaluate(tokens, _class_with, lambda opts: min(opts, key=_rank), lambda parts: max(parts, key=_rank))
    except _ExprError:
        return LicenseClass.UNKNOWN  # malformed expression: a license exists, we can't read it


_ORDER = [LicenseClass.PERMISSIVE, LicenseClass.WEAK_COPYLEFT, LicenseClass.UNKNOWN,
          LicenseClass.STRONG_COPYLEFT, LicenseClass.NETWORK_COPYLEFT, LicenseClass.SOURCE_AVAILABLE,
          LicenseClass.NONE]


def _rank(c: LicenseClass) -> int:
    return _ORDER.index(c)


_EVERY_GPL = frozenset({1, 2, 3})
# Which GPL versions code under these may be combined with, where that isn't all of them (gnu.org/licenses/license-list.html)
_GPL_FIT = {
    **dict.fromkeys(("Apache-2.0", "LGPL-3.0", "LGPL-3.0-only", "LGPL-3.0-or-later", "AGPL-3.0", "AGPL-3.0-only", "AGPL-3.0-or-later",
                     "CC-BY-SA-4.0"), frozenset({3})),
    **dict.fromkeys(("MPL-1.1", "EPL-1.0", "EPL-2.0", "CDDL-1.0", "CDDL-1.1", "OSL-3.0", "AFL-3.0", "MS-PL", "MS-RL", "BSD-4-Clause",
                     "AGPL-1.0"), frozenset())}
_GPL_ID = re.compile(r"GPL(?:-([123])\.\d(-or-later|\+)?)?(?:-only)?")
_LINKING_EXCEPTION = re.compile(r"(?:LLVM-exception|(?:Classpath|GCC)-exception-\d\.\d)", re.I)  # written to allow the combination
_OTHER_EXCEPTION = re.compile(r"(?:Autoconf|Bison|Bootloader|Font|Libtool|Linux-syscall|OCaml-LGPL-linking|OpenJDK-assembly|Qt-L?GPL|Swift|u-boot|WxWindows)"
                              r"-(?:exception|note)(?:-\d\.\d)?", re.I)


def is_known_name(token: str) -> bool:
    """One word of a license expression that comes from the SPDX list. A repo may write anything else there."""
    return (token.upper() in ("AND", "OR", "WITH", "NOASSERTION", "NONE", "OTHER") or token in _known_ids()
            or bool(_LINKING_EXCEPTION.fullmatch(token) or _OTHER_EXCEPTION.fullmatch(token)))


def _gpl_fit(spdx: str, exception: str | None = None) -> frozenset[int]:
    if exception and _LINKING_EXCEPTION.fullmatch(exception):
        return _EVERY_GPL
    if (m := _GPL_ID.fullmatch(spdx)) and m[1]:  # without a version, the GPL itself says: any version
        return frozenset(range(int(m[1]), 4)) if m[2] else frozenset({int(m[1])})
    return _GPL_FIT.get(spdx, _EVERY_GPL)


def gpl_versions(spdx: str | None) -> frozenset[int]:
    """The GPL versions code under this license may be combined with: GPL-2.0-only {2}, Apache-2.0 {3}, MIT all of them."""
    tokens = _TOKEN.findall(normalize_spdx(spdx) or "")
    try:
        return _evaluate(tokens, _gpl_fit, lambda opts: frozenset().union(*opts), lambda parts: frozenset.intersection(*parts))
    except _ExprError:
        return _EVERY_GPL  # not a license we can read: its class says so already


def gpl_clash(spdx: str | None, policy: dict) -> str | None:
    """The project's own license, when it is a published GPL project whose GPL version can't be combined with `spdx`."""
    ours = policy.get("project_license")
    if (spdx and policy.get("distribution", "public") == "public"
            and classify_spdx(ours) in (LicenseClass.STRONG_COPYLEFT, LicenseClass.NETWORK_COPYLEFT)
            and not gpl_versions(ours) & gpl_versions(spdx)):
        return normalize_spdx(ours)
    return None


def license_modes(lc: LicenseClass, policy: dict, spdx: str | None = None) -> tuple[list[Mode], str]:
    """Which modes a license allows for the target project, and why. With `spdx`, a published GPL project is also asked
    whether its GPL version can be combined with that license.

    policy: {project_license, distribution: public|private, allow_gpl_dependencies, allow_agpl}
    """
    public = policy.get("distribution", "public") == "public"
    all_modes = [Mode.DEPEND, Mode.COPY, Mode.ADAPT, Mode.REFERENCE]
    if ours := gpl_clash(spdx, policy):
        return [Mode.REFERENCE], (f"This license can't be combined with the project's {ours}: no version of the GPL "
                                  "fits both. Reference only.")
    if lc == LicenseClass.PERMISSIVE:
        return all_modes, "Permissive: depend, copy or adapt, keeping the copyright and license notice."
    if lc == LicenseClass.WEAK_COPYLEFT:
        return [Mode.DEPEND, Mode.REFERENCE], (
            "Weak copyleft (LGPL/MPL): fine as a dependency; copying its code in pulls those files "
            "under its terms, so copy/adapt is off by default.")
    if lc == LicenseClass.STRONG_COPYLEFT:
        if not public:
            return all_modes, "GPL: fine while the project stays private; publishing makes the combined work GPL."
        if policy.get("allow_gpl_dependencies"):
            return [Mode.DEPEND, Mode.REFERENCE], "GPL: allowed as a dependency by policy; copying makes the project GPL."
        return [Mode.REFERENCE], (
            "GPL and the project will be published: copying or adapting makes it GPL, and even linking "
            "is risky. Reference only unless the project can be GPL.")
    if lc == LicenseClass.NETWORK_COPYLEFT:
        if not public or policy.get("allow_agpl"):
            return [Mode.DEPEND, Mode.REFERENCE], "AGPL: network users get source rights; only as a separate tool or privately."
        return [Mode.REFERENCE], "AGPL and the project will be published: reference only."
    if lc == LicenseClass.UNKNOWN:
        return [Mode.DEPEND, Mode.REFERENCE], (
            "License not identified by tools (NOASSERTION): check by hand before copying; depend or reference meanwhile.")
    if lc == LicenseClass.SOURCE_AVAILABLE:
        return [Mode.REFERENCE], (
            "Source-available, not open source (BUSL, Elastic, SSPL, Commons Clause, PolyForm): the terms restrict "
            "production, commercial or competing use, so depending on, copying or adapting it needs a commercial "
            "license. Reference only.")
    return [Mode.REFERENCE], "No license: all rights reserved. Reference only (learn the approach, write our own)."


def obligations(spdx: str | None, mode: Mode) -> list[str]:
    """What the project must do if it uses this piece in this mode."""
    spdx = normalize_spdx(spdx)
    lc = classify_spdx(spdx)
    if mode in (Mode.REFERENCE, Mode.BUILD):
        return ["Write our own code; do not paste or closely paraphrase the source."]
    out: list[str] = []
    if mode == Mode.DEPEND:
        out.append("Declare the dependency; keep its license in THIRD_PARTY_NOTICES when distributing.")
    if mode in (Mode.COPY, Mode.ADAPT):
        out.append("Keep the original copyright line and license text with the copied files.")
        if mode == Mode.ADAPT:
            out.append("Mark the files as modified (header comment with date and what changed).")
    if spdx and spdx.startswith("Apache"):
        out.append("Apache-2.0: carry the upstream NOTICE file if it has one; state changes.")
    if lc == LicenseClass.WEAK_COPYLEFT and mode in (Mode.COPY, Mode.ADAPT):
        out.append("Copied files stay under their weak-copyleft license; keep them as separate files.")
    if lc in (LicenseClass.STRONG_COPYLEFT, LicenseClass.NETWORK_COPYLEFT):
        out.append("Copyleft: distributing the combined work requires releasing it under the same license.")
    if lc == LicenseClass.UNKNOWN:
        out.append("Confirm the license by hand (or with scancode) before distributing.")
    if lc == LicenseClass.SOURCE_AVAILABLE:
        out.append("Source-available license: any use beyond reading needs the licensor's permission "
                   "(a commercial license); check its use restrictions and change date.")
    return out


# ---------------------------------------------------------------------------
# Text detection (used by read.py). Deterministic fingerprints, no model.
# ---------------------------------------------------------------------------

SPDX_HEADER = re.compile(
    r"SPDX-License-Identifier:\s*([A-Za-z0-9.\-+ ()]+?)\s*(?:\*/|-->|\"|'|;|$)", re.M)
COPYRIGHT_LINE = re.compile(r"^\s*(?:[#*/;!\-]+\s*|<!--\s*|\"\s*)?(Copyright\b.{3,160})$", re.I | re.M)

# Fingerprints: (spdx, required regexes over lowercased, whitespace-collapsed text,
# forbidden regexes, confidence). Order matters: most specific first. Title lines
# ("gnu general public license version 3, 29 june 2007") are the strongest signal.
_MIT_GRANT = r"permission is hereby granted, free of charge, to any person obtaining a copy"
_FP: list[tuple[str, list[str], list[str], float]] = [
    ("AGPL-3.0", [r"gnu affero general public license\s*version 3"], [], 0.95),
    ("LGPL-3.0", [r"gnu lesser general public license\s*version 3"], [], 0.95),
    ("LGPL-2.1", [r"gnu lesser general public license\s*version 2\.1"], [], 0.95),
    ("LGPL-2.0", [r"gnu library general public license\s*version 2"], [], 0.95),
    ("GPL-3.0", [r"gnu general public license\s*version 3, 29 june 2007"], [], 0.95),
    ("GPL-2.0", [r"gnu general public license\s*version 2, june 1991"], [], 0.95),
    ("SSPL-1.0", [r"server side public license"], [], 0.9),
    ("MPL-2.0", [r"mozilla public license,? (?:version )?2\.0"], [], 0.95),
    ("MPL-1.1", [r"mozilla public license,? (?:version )?1\.1"], [], 0.9),
    ("EPL-2.0", [r"eclipse public license\s*-?\s*v(?:ersion)?\s*2\.0"], [], 0.95),
    ("EPL-1.0", [r"eclipse public license\s*-?\s*v(?:ersion)?\s*1\.0"], [], 0.95),
    ("EUPL-1.2", [r"european union public licen[cs]e\s*v(?:ersion|\.)?\s*1\.2"], [], 0.9),
    ("CDDL-1.0", [r"common development and distribution license"], [], 0.85),
    ("BUSL-1.1", [r"business source license"], [], 0.9),
    ("Elastic-2.0", [r"elastic license 2\.0"], [], 0.9),
    ("Apache-2.0", [r"apache license,?\s*version 2\.0"], [], 0.95),
    ("BSL-1.0", [r"boost software license"], [], 0.95),
    ("Artistic-2.0", [r"the artistic license 2\.0"], [], 0.9),
    ("PSF-2.0", [r"python software foundation license"], [], 0.85),
    ("Unlicense", [r"this is free and unencumbered software released into the public domain"], [], 0.95),
    ("CC0-1.0", [r"cc0 1\.0 universal"], [], 0.95),
    ("WTFPL", [r"do what the fuck you want to public license"], [], 0.95),
    ("BSD-3-Clause", [r"redistribution and use in source and binary forms",
                      r"(?:neither the name|the names? of (?:its|the) contributors may not be used)"], [], 0.9),
    ("BSD-2-Clause", [r"redistribution and use in source and binary forms",
                      r"this list of conditions and the following disclaimer"], [], 0.85),
    ("0BSD", [r"permission to use, copy, modify, and/?or distribute this software for any purpose with or without fee is hereby granted"],
     [r"provided that the above copyright notice"], 0.9),
    ("ISC", [r"permission to use, copy, modify, and/?or distribute this software for any purpose",
             r"provided that the above copyright notice"], [], 0.9),
    # the whole grant, not just its first words: paid licenses borrow those ("permission is hereby granted,
    # free of charge, to any person eligible for the Free License")
    ("MIT", [_MIT_GRANT, r"the above copyright notice"], [], 0.9),
    ("MIT-0", [_MIT_GRANT, r"to deal in the software without restriction"],
     [r"the above copyright notice", r"subject to the following"], 0.85),
    ("Zlib", [r"this software is provided ['‘’]as-is['‘’]", r"altered source versions must be plainly marked"], [], 0.9),
    ("CC-BY-SA-4.0", [r"attribution-sharealike 4\.0 international"], [], 0.9),
    ("CC-BY-4.0", [r"attribution 4\.0 international"], [], 0.85),
]
# Families whose plain-title text appears inside other family texts: skip the weaker
# match when a stronger one already matched (LGPL texts mention the GPL, etc.).
_SUBSUMES = {"AGPL-3.0": {"GPL-3.0"}, "LGPL-3.0": {"GPL-3.0"}, "LGPL-2.1": {"GPL-2.0"},
             "LGPL-2.0": {"GPL-2.0"}, "BSD-3-Clause": {"BSD-2-Clause"}, "ISC": {"0BSD"}}

_FP_RE = [(s, [re.compile(r) for r in req], [re.compile(r) for r in forb], c) for s, req, forb, c in _FP]


def _norm(text: str) -> str:
    t = text.lower().replace(" ", " ")
    t = re.sub(r"[*#>]+", " ", t)  # markdown decoration in LICENSE.md
    return re.sub(r"\s+", " ", t)


def match_license_texts(text: str) -> list[tuple[str, float]]:
    """Every license whose fingerprint appears in the text (a file can hold several)."""
    if not text:
        return []
    t = _norm(text)
    found: list[tuple[str, float]] = []
    for spdx, req, forb, conf in _FP_RE:
        if all(r.search(t) for r in req) and not any(f.search(t) for f in forb):
            found.append((spdx, conf))
    names = {s for s, _ in found}
    drop = set().union(*(_SUBSUMES.get(s, set()) for s in names)) if names else set()
    return [(s, c) for s, c in found if s not in drop]


def match_license_text(text: str) -> tuple[str | None, float]:
    """Identify a license from its text by fingerprint phrases. Returns (spdx, confidence).

    If several distinct licenses appear (one file carrying MIT and Apache texts), the
    relationship is unknowable from text alone, so the first (most specific) wins and
    the confidence drops; use match_license_texts to see them all.
    """
    found = match_license_texts(text)
    if not found:
        return None, 0.0
    spdx, conf = found[0]
    if len(found) > 1:
        conf = min(conf, 0.6)
    return spdx, conf


def read_license_text(text: str, claimed: str | None = None) -> tuple[str | None, float, str]:
    """(spdx, confidence, note) for a LICENSE file; `claimed` is what GitHub calls it, if it was asked.

    A permissive license has to be proven: the text is that license and nothing more. Everything else that
    looks permissive, or like nothing known, is NOASSERTION, and the note says why. (None, 0, "") means the
    text adds nothing: it is empty, or only GitHub recognised it, as a license that isn't permissive."""
    if not (text or "").strip():
        return None, 0.0, ""
    found = match_license_texts(text)
    proven = next((s for s in sorted(PERMISSIVE) if surplus(text, s) is None), None)
    if proven:
        return proven, dict(found).get(proven, 0.9), ""
    names = [s for s, _ in found]
    looks = names[0] if names else claimed
    if not looks or looks in ("NOASSERTION", "OTHER", "NONE"):
        return "NOASSERTION", 0.5, "holds terms Puzzle doesn't know"
    if classify_spdx(looks) in (LicenseClass.PERMISSIVE, LicenseClass.UNKNOWN):
        return "NOASSERTION", 0.5, f"looks like {' and '.join(names or [looks])} but is not just that license ({surplus(text, looks)})"
    if not names:
        return None, 0.0, ""
    return looks, match_license_text(text)[1], "file also contains: " + ", ".join(names[1:]) if names[1:] else ""


def spdx_headers(text: str) -> list[str]:
    out = set()
    for m in SPDX_HEADER.finditer(text or ""):
        v = m.group(1).strip().strip("()").strip()
        if v and not v.lower().startswith(("the ", "a ")):
            out.add(v)
    return sorted(out)


_PLACEHOLDER = re.compile(r"<[^>]*(?:year|name|author|owner|copyright holder)[^>]*>|\[(?:yyyy|year|name)[^\]]*\]|\{(?:yyyy|year)\}", re.I)
_LICENSE_DOC_OWNERS = ("free software foundation", "fsf.org", "franklin st", "temple place",
                       "mozilla foundation", "apache software foundation <", "creative commons")


def copyright_lines(text: str, limit: int = 5) -> list[str]:
    """Real copyright statements: needs (c), the copyright sign or a year; skips license
    boilerplate ("copyright notice", "copyright holders") and template placeholders."""
    out: list[str] = []
    for m in COPYRIGHT_LINE.finditer(text or ""):
        line = re.sub(r"\s*(?:\*/|-->|\"|\\n)\s*$", "", m.group(1).strip()).strip()
        low = line.lower()
        if any(w in low for w in ("copyright notice", "copyright holder", "copyright owner",
                                  "copyright law", "copyright license", "copyright and license",
                                  "copyright statement", "copyright (c) <", "copyright [")):
            continue
        if _PLACEHOLDER.search(line) or any(w in low for w in _LICENSE_DOC_OWNERS):
            continue
        if not re.search(r"\(c\)|©|\b(?:19|20)\d\d\b", low):
            continue
        if line not in out:
            out.append(line)
        if len(out) >= limit:
            break
    return out


# ---------------------------------------------------------------------------
# License names in prose and manifests -> SPDX
# ---------------------------------------------------------------------------

# (regex over lowercased text, spdx). Checked in order; first match per position wins.
_NAME_PATTERNS: list[tuple[str, str]] = [
    (r"\bbusl[- ]?1\.1\b|\bbusiness source license\b", "BUSL-1.1"),
    (r"\belastic license,? (?:version |v)?2(?:\.0)?\b|\belastic-2\.0\b", "Elastic-2.0"),
    (r"\bsspl\b|\bserver side public license\b", "SSPL-1.0"),
    (r"\bcommons clause\b|\bcommons-clause\b", "LicenseRef-Commons-Clause"),
    (r"\bpolyform noncommercial\b", "PolyForm-Noncommercial-1.0.0"),
    (r"\bpolyform small business\b", "PolyForm-Small-Business-1.0.0"),
    (r"\bpolyform shield\b", "PolyForm-Shield-1.0.0"),
    (r"\bpolyform perimeter\b", "PolyForm-Perimeter-1.0.0"),
    (r"\bagpl[- ]?v?3(?:\.0)?(?:[- ]only)?\b|affero general public license,? (?:version )?3|\bagpl-3\.0", "AGPL-3.0"),
    (r"\blgpl[- ]?v?3(?:\.0)?(?:[- ](?:only|or[- ]later))?\b|lesser general public license,? (?:version |v)?3", "LGPL-3.0"),
    (r"\blgpl[- ]?v?2\.1(?:[- ](?:only|or[- ]later))?\b|lesser general public license,? (?:version |v)?2\.1", "LGPL-2.1"),
    (r"\blgpl[- ]?v?2(?:\.0)?(?:\+|[- ](?:only|or[- ]later))?(?![.\d])|(?:lesser|library) general public license,? (?:version |v)?2(?!\.1)", "LGPL-2.0"),
    (r"\bgpl[- ]?v?3(?:\.0)?(?:[- ](?:only|or[- ]later)|\+)?\b|(?<!lesser )(?<!affero )general public license,? (?:version |v)?3", "GPL-3.0"),
    (r"\bgpl[- ]?v?2(?:\.0)?(?:[- ](?:only|or[- ]later)|\+)?\b|(?<!lesser )(?<!library )general public license,? (?:version |v)?2(?!\.1)", "GPL-2.0"),
    (r"\bmpl[- ]?v?2(?:\.0)?\b|mozilla public license,? (?:version |v)?2", "MPL-2.0"),
    (r"\bepl[- ]?v?2(?:\.0)?\b|eclipse public license,? (?:version |v)?2", "EPL-2.0"),
    (r"\bapache(?: software)?(?: license)?,?[- ]?(?:version |v)?2(?:\.0)?\b|\bapache software license\b|\bapache license\b", "Apache-2.0"),
    (r"\bbsd[- ]?3[- ]?clause\b|\b3[- ]clause bsd\b|\bnew bsd\b|\bmodified bsd\b|\brevised bsd\b", "BSD-3-Clause"),
    (r"\bbsd[- ]?2[- ]?clause\b|\b2[- ]clause bsd\b|\bsimplified bsd\b|\bfreebsd license\b", "BSD-2-Clause"),
    (r"\b0bsd\b|\bzero[- ]clause bsd\b", "0BSD"),
    (r"\bmit[- ]0\b|\bmit no attribution\b", "MIT-0"),
    (r"\bmit\b(?! no attribution)", "MIT"),
    (r"\bisc\b", "ISC"),
    (r"\bunlicense\b", "Unlicense"),
    (r"\bcc0\b", "CC0-1.0"),
    (r"\bzlib\b(?: license)?", "Zlib"),
    (r"\bboost software license\b|\bbsl-1\.0\b", "BSL-1.0"),
    (r"\bpsf\b|python software foundation", "PSF-2.0"),
    (r"\bwtfpl\b", "WTFPL"),
]
_NAME_RE = [(re.compile(p), s) for p, s in _NAME_PATTERNS]
_SPDX_ID = re.compile(r"^[A-Za-z0-9.\-+]+$")
_KNOWN_IDS = None


def _known_ids() -> set[str]:
    global _KNOWN_IDS
    if _KNOWN_IDS is None:
        _KNOWN_IDS = (PERMISSIVE | WEAK_COPYLEFT | STRONG_COPYLEFT | NETWORK_COPYLEFT | SOURCE_AVAILABLE
                      | {"Unicode-DFS-2016", "Unicode-3.0", "MIT-CMU"})
    return _KNOWN_IDS


def license_from_name(s: str | None) -> str | None:
    """Turn a manifest license field or a prose statement into an SPDX id or expression.

    "MIT License" -> MIT; "Apache Software License" -> Apache-2.0; "MIT/Apache-2.0"
    (old Cargo style) -> "MIT OR Apache-2.0"; "dual-licensed under MIT or Apache 2.0"
    -> "MIT OR Apache-2.0"; already-valid SPDX expressions pass through. Plain "BSD"
    and "GPL" without a version are too vague and return None.
    """
    if not s:
        return None
    raw = s.strip().strip("\"'").strip()
    if not raw or raw.upper() in ("UNKNOWN", "NONE", "UNLICENSED", "SEE LICENSE IN LICENSE", "PROPRIETARY"):
        return None
    if raw.lower().startswith("see license"):
        return None
    # valid SPDX expression already?
    parts = re.split(r"\s+(?:OR|AND|WITH)\s+|[()]", raw)
    parts = [p.strip() for p in parts if p.strip()]
    if parts and all(p in _known_ids() or p.endswith("-exception") or p.startswith("LicenseRef-") for p in parts):
        return re.sub(r"\s+", " ", raw)
    if "/" in raw and all(p.strip() in _known_ids() for p in raw.split("/")):
        return " OR ".join(p.strip() for p in raw.split("/"))
    low = raw.lower()
    hits: list[tuple[int, str]] = []
    taken: list[tuple[int, int]] = []
    for rx, spdx in _NAME_RE:
        for m in rx.finditer(low):
            if any(a < m.end() and m.start() < b for a, b in taken):
                continue
            taken.append((m.start(), m.end()))
            hits.append((m.start(), spdx))
    ids: list[str] = []
    for _, spdx in sorted(hits):
        if spdx not in ids:
            ids.append(spdx)
    if not ids:
        return None
    if len(ids) == 1:
        return ids[0]
    # several names: a choice ("A OR B") only when the text says so (or / either / dual);
    # otherwise every license applies (AND), which never overstates what the reader may do
    said_choice = re.search(r"\b(?:or|either|dual)\b", re.sub(r"\bor[- ]later\b", " ", low))
    return (" OR " if said_choice else " AND ").join(ids)


_README_LICENSE_SECTION = re.compile(r"^#{1,4}\s*(?:license|licence|licensing|copyright)\b[^\n]*\n(.*?)(?=^#{1,4}\s|\Z)",
                                     re.I | re.M | re.S)


def license_from_readme(readme: str | None) -> tuple[str | None, str]:
    """Look for a License section (or a "licensed under" sentence) in a README.

    Returns (spdx expression or None, the sentence it came from)."""
    if not readme:
        return None, ""
    m = _README_LICENSE_SECTION.search(readme)
    candidates = []
    if m:
        candidates.append(m.group(1)[:800])
    for s in re.finditer(r"[^.\n]*\b(?:licen[cs]ed under|released under|distributed under|available under|dual[- ]licen[cs]ed)\b[^.\n]*", readme, re.I):
        candidates.append(s.group(0)[:400])
    for c in candidates:
        c = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", c)  # markdown links -> text
        c = re.sub(r"<[^>]+>", " ", c)
        text = " ".join(c.split())
        # sentence by sentence: the first one that names a license states the project's license;
        # later sentences ("it bundles a parser from bar, which is MIT licensed") describe other code
        for sentence in re.split(r"(?<=[.!?;])\s+", text):
            sentence = sentence[:300]
            spdx = license_from_name(sentence)
            if spdx:
                return spdx, sentence
    return None, ""


# ---------------------------------------------------------------------------
# Files that carry license terms or notices
# ---------------------------------------------------------------------------

_LICENSE_FILE = re.compile(r"^(?:un)?licen[cs]e(?:[-_.][\w.-]+)?$|^copying(?:[-_.][\w.-]+)?$|^copyright(?:\.\w+)?$", re.I)
_NOTICE_FILE = re.compile(r"^(?:notice|notices|third[-_]?party[-_]?notices?|thirdpartynotices|third[-_]party[-_]licen[cs]es?|acknowledg(?:e)?ments?)(?:\.\w+)?$", re.I)


def is_license_path(path: str) -> bool:
    return bool(_LICENSE_FILE.match(path.rsplit("/", 1)[-1]))


def is_notice_path(path: str) -> bool:
    """NOTICE (Apache-2.0 section 4d), THIRD_PARTY_NOTICES and similar attribution files."""
    return bool(_NOTICE_FILE.match(path.rsplit("/", 1)[-1]))


# ---------------------------------------------------------------------------
# Resolving many findings into one verdict
# ---------------------------------------------------------------------------

# How much each source is trusted for the *root* license. A LICENSE file legally
# governs; GitHub's detection reads that same file; manifests and READMEs are
# claims by the author that sometimes lag; per-file headers describe one file.
SOURCE_WEIGHT = {"scancode": 1.0, "github-api": 0.9, "license-file-match": 0.9, "github-repo-field": 0.8,
                 "manifest": 0.6, "readme": 0.5, "spdx-header": 0.3}
_FILE_SOURCES = ("scancode", "github-api", "license-file-match")
# sources that read the LICENSE file itself (GitHub's repo license field is its detection of it)
_LICENSE_FILE_SOURCES = {"scancode", "github-api", "license-file-match", "github-repo-field"}
# claims by the author in prose or metadata: never override what the LICENSE file says
_CLAIM_SOURCES = {"manifest", "readme"}
# sources that speak for the repo root; "spdx-header" (one file) only adds support,
# "vendored-license" (a bundled third-party dir) never decides the root verdict
ROOT_SOURCES = {"scancode", "github-api", "license-file-match", "github-repo-field", "manifest", "readme"}


def _family(spdx: str) -> str:
    """GPL-3.0-only / GPL-3.0-or-later / GPL-3.0 agree with each other."""
    return re.sub(r"-(?:only|or-later)$|\+$", "", spdx.strip())


def _ids(expr: str) -> set[str]:
    return {_family(p) for p in re.split(r"\s+(?:OR|AND|WITH)\s+|[()]", expr) if p.strip()}


def resolve_license(findings: list[LicenseFinding]) -> LicenseFinding:
    """Combine every finding into one verdict.

    - two or more independent sources agree -> high confidence
    - a permissive verdict has to be proven by the LICENSE file: when its text holds more than the license,
      or GitHub can't name it and no text matched, the answer is unknown, whatever a manifest or README claims
    - an expression ("MIT OR Apache-2.0") that contains the other findings' ids wins
      over them (dual-licensed repos often show one id in one place, both in another)
    - disagreement -> the most trusted source wins, confidence drops, notes say why
    - nothing anywhere -> spdx=None, class NONE (all rights reserved)
    """
    usable = [f for f in findings if f.spdx and f.spdx not in ("NOASSERTION", "OTHER", "NONE")
              and (f.source in ROOT_SOURCES or f.source == "spdx-header")]
    copyrights: list[str] = []
    for f in findings:
        if f.source not in ROOT_SOURCES:
            continue
        for c in f.copyright_lines:
            if c not in copyrights:
                copyrights.append(c)
    root = [f for f in usable if f.source in ROOT_SOURCES]
    doubt = _unproven(findings)

    def unknown(says: str = "") -> LicenseFinding:
        assert doubt is not None
        return LicenseFinding(spdx="NOASSERTION", license_class=LicenseClass.UNKNOWN, source=doubt.source, confidence=0.5,
                              copyright_lines=copyrights[:5], file_path=doubt.file_path,
                              notes=f"{doubt.file_path or 'the license file'} "
                                    + (doubt.notes if doubt.source == "license-file-match" and doubt.notes else "was not recognised")
                                    + (f"; {says}" if says else "") + "; check it by hand")

    if not root and usable:
        # only per-file headers: the most common one hints at the project license
        counts: dict[str, int] = {}
        for f in usable:
            counts[f.spdx] = counts.get(f.spdx, 0) + 1  # type: ignore[index]
        best = max(counts, key=counts.get)  # type: ignore[arg-type]
        if doubt is not None and classify_spdx(best) == LicenseClass.PERMISSIVE:
            return unknown(f"file headers say {best}")
        return LicenseFinding(spdx=best, license_class=classify_spdx(best), source="spdx-header",
                              confidence=0.4, copyright_lines=copyrights[:5],
                              notes="no root license; inferred from per-file SPDX headers")
    if not root:
        if doubt is not None:
            return unknown()
        return LicenseFinding(spdx=None, license_class=LicenseClass.NONE, source="none", confidence=0.8,
                              copyright_lines=copyrights[:5],
                              notes="no license file, manifest field or README statement found: all rights reserved")

    # ids that the LICENSE file(s) themselves back (GitHub detection, text match, scancode)
    file_ids: set[str] = set()
    for f in root:
        if f.source in _LICENSE_FILE_SOURCES:
            file_ids |= _ids(f.spdx or "")
    claim_only = {f.spdx for f in root} - {f.spdx for f in root if f.source not in _CLAIM_SOURCES}

    # score each candidate verdict by the trust of every finding it agrees with
    def supports(cand: str, f: LicenseFinding) -> bool:
        ci, fi = _ids(cand), _ids(f.spdx or "")
        if ci == fi:
            return True
        if not (len(ci) > 1 and fi <= ci):
            return False
        # an expression only a README/manifest states ("A OR B") takes credit from a finding
        # of just A only if that finding is a claim too, or the license files back every id in
        # it (LICENSE-MIT + LICENSE-APACHE). Otherwise one stray sentence ("bundles a parser,
        # which is MIT") would outscore the LICENSE file.
        if cand in claim_only and f.source not in _CLAIM_SOURCES:
            return ci <= file_ids
        return True

    cands = {f.spdx for f in root}  # type: ignore[misc]
    scored = []
    for c in cands:
        sup = [f for f in usable if supports(c, f)]
        w = sum(SOURCE_WEIGHT.get(f.source, 0.4) * f.confidence for f in sup)
        # ties (same ids, different spelling/order): prefer the most trusted source's wording
        stated = max(SOURCE_WEIGHT.get(f.source, 0.4) for f in root if f.spdx == c)
        scored.append((round(w, 6), len(_ids(c)), stated, c, sup))
    # when a LICENSE file or GitHub's detection exists, a verdict no license-file source
    # backs (README / manifest claims alone) cannot win over it
    if file_ids:
        backed = [x for x in scored if any(f.source in _LICENSE_FILE_SOURCES for f in x[4])]
        scored = backed or scored
    scored.sort(key=lambda x: (x[0], x[1], x[2]), reverse=True)
    w, _, _, best, sup = scored[0]
    sources = sorted({f.source for f in sup})
    # GitHub's repo field and its license endpoint are one detection, not two witnesses
    independent = {"github-api" if s == "github-repo-field" else s for s in sources}
    against = [f for f in root if not supports(best, f)]
    file_path = next((f.file_path for f in sup if f.file_path and f.source in _FILE_SOURCES), None)
    if len(independent) >= 2 and not against:
        conf = min(0.99, 0.85 + 0.05 * len(independent))
        notes = "agreed by " + ", ".join(sources)
    elif not against:
        conf = min(0.85, max(f.confidence for f in sup) * SOURCE_WEIGHT.get(sources[0], 0.5) / 0.9)
        notes = "single source: " + sources[0]
    else:
        conf = 0.55
        notes = ("conflict: " + ", ".join(sources) + f" say {best}; "
                 + "; ".join(f"{f.source} says {f.spdx}" for f in against))
    # same family, more specific spelling stated somewhere (GPL-2.0 vs GPL-2.0-or-later): use it
    specific = [f.spdx for f in sup if f.spdx and f.spdx != best and _ids(f.spdx) == _ids(best)
                and re.search(r"-(?:only|or-later)\b|\+", f.spdx)]
    if specific and not re.search(r"-(?:only|or-later)\b", best):
        best = specific[0]
    if not copyrights:  # e.g. a GPL COPYING file carries no project copyright; use source headers
        for f in findings:
            if f.source in ("spdx-header", "source-copyright"):
                copyrights += [c for c in f.copyright_lines if c not in copyrights]
    gh = [f for f in findings if f.source == "github-api"]
    if gh and gh[0].spdx in ("NOASSERTION", "OTHER") and any(f.source == "license-file-match" for f in sup):
        notes += "; GitHub said NOASSERTION, the license text matched"
    if doubt is not None and classify_spdx(best) == LicenseClass.PERMISSIVE:
        return unknown(f"{', '.join(sources)} say {best}")
    return LicenseFinding(spdx=best, license_class=classify_spdx(best), source="+".join(sources),
                          confidence=round(conf, 2), copyright_lines=copyrights[:5], file_path=file_path,
                          notes=notes)


def _unproven(findings: list[LicenseFinding]) -> LicenseFinding | None:
    """The finding that says a LICENSE file is not a plain open license. What GitHub couldn't name still
    counts as proven when the text itself is a known license and nothing more."""
    unclear = [f for f in findings if f.source in ROOT_SOURCES and f.spdx in ("NOASSERTION", "OTHER")]
    read = [f for f in findings if f.source == "license-file-match"]
    return next((f for f in unclear if f in read), None) or (unclear[0] if unclear and not read else None)


# ---------------------------------------------------------------------------
# scancode hook (optional; never installed by Puzzle)
# ---------------------------------------------------------------------------


def scancode_available() -> bool:
    import shutil
    return shutil.which("scancode") is not None


def scancode_scan(path: str, timeout: int = 600) -> list[LicenseFinding]:
    """Run scancode-toolkit on a local checkout if the user has it on PATH.

    Puzzle never installs it. Returns [] when it is missing or fails, so callers can
    always call it. Only the license-detection plugins run (no package scanning)."""
    import json
    import subprocess
    import tempfile

    if not scancode_available():
        return []
    with tempfile.NamedTemporaryFile(suffix=".json") as out:
        try:
            subprocess.run(["scancode", "--license", "--copyright", "--quiet", "--json", out.name, path],
                           capture_output=True, timeout=timeout, check=True)
            data = json.loads(open(out.name).read() or "{}")
        except Exception:
            return []
    expr = None
    for key in ("license_detections", "summary"):
        v = data.get(key)
        if isinstance(v, dict) and v.get("declared_license_expression"):
            expr = v["declared_license_expression"]
    if not expr:
        return []
    spdx = license_from_name(expr) or expr
    return [LicenseFinding(spdx=spdx, license_class=classify_spdx(spdx), source="scancode", confidence=0.95)]
