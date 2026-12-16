"""License knowledge. Deterministic: licenses come from tools and tables, never a model's guess.

classify_spdx / obligations live here so every stage agrees. Text matching
(LICENSE files, SPDX headers, copyright lines) is used by the read stage.
"""

from __future__ import annotations

import re

from .models import LicenseClass, Mode

PERMISSIVE = {
    "MIT", "MIT-0", "BSD-2-Clause", "BSD-3-Clause", "BSD-3-Clause-Clear", "0BSD", "ISC",
    "Apache-2.0", "Unlicense", "Zlib", "BSL-1.0", "CC0-1.0", "PSF-2.0", "Python-2.0",
    "WTFPL", "X11", "NCSA", "UPL-1.0", "BlueOak-1.0.0", "Artistic-2.0", "PostgreSQL",
    "HPND", "CC-BY-4.0", "AFL-3.0", "MS-PL",
}
WEAK_COPYLEFT = {
    "LGPL-2.0", "LGPL-2.1", "LGPL-3.0", "LGPL-2.0-only", "LGPL-2.1-only", "LGPL-3.0-only",
    "LGPL-2.0-or-later", "LGPL-2.1-or-later", "LGPL-3.0-or-later",
    "MPL-1.1", "MPL-2.0", "EPL-1.0", "EPL-2.0", "CDDL-1.0", "CDDL-1.1", "OSL-3.0", "EUPL-1.2",
    "CC-BY-SA-4.0", "MS-RL",
}
STRONG_COPYLEFT = {
    "GPL-2.0", "GPL-3.0", "GPL-2.0-only", "GPL-3.0-only", "GPL-2.0-or-later", "GPL-3.0-or-later",
}
NETWORK_COPYLEFT = {"AGPL-3.0", "AGPL-3.0-only", "AGPL-3.0-or-later", "SSPL-1.0", "AGPL-1.0"}


def classify_spdx(spdx: str | None) -> LicenseClass:
    if spdx is None or spdx == "" or spdx.upper() == "NONE":
        return LicenseClass.NONE
    if spdx in ("NOASSERTION", "OTHER", "UNKNOWN"):
        return LicenseClass.UNKNOWN
    # SPDX expressions: "MIT OR Apache-2.0" -> most permissive option; "AND" -> most restrictive
    if " OR " in spdx:
        classes = [classify_spdx(p.strip("() ")) for p in spdx.split(" OR ")]
        return min(classes, key=_rank)
    if " AND " in spdx:
        classes = [classify_spdx(p.strip("() ")) for p in spdx.split(" AND ")]
        return max(classes, key=_rank)
    s = spdx.strip()
    if s in PERMISSIVE:
        return LicenseClass.PERMISSIVE
    if s in WEAK_COPYLEFT or s.startswith(("LGPL", "MPL", "EPL")):
        return LicenseClass.WEAK_COPYLEFT
    if s in NETWORK_COPYLEFT or s.startswith(("AGPL", "SSPL")):
        return LicenseClass.NETWORK_COPYLEFT
    if s in STRONG_COPYLEFT or s.startswith("GPL"):
        return LicenseClass.STRONG_COPYLEFT
    return LicenseClass.UNKNOWN


_ORDER = [LicenseClass.PERMISSIVE, LicenseClass.WEAK_COPYLEFT, LicenseClass.UNKNOWN,
          LicenseClass.STRONG_COPYLEFT, LicenseClass.NETWORK_COPYLEFT, LicenseClass.NONE]


def _rank(c: LicenseClass) -> int:
    return _ORDER.index(c)


def license_modes(lc: LicenseClass, policy: dict) -> tuple[list[Mode], str]:
    """Which modes a license allows for the target project, and why.

    policy: {project_license, distribution: public|private, allow_gpl_dependencies, allow_agpl}
    """
    public = policy.get("distribution", "public") == "public"
    all_modes = [Mode.DEPEND, Mode.COPY, Mode.ADAPT, Mode.REFERENCE]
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
    return [Mode.REFERENCE], "No license: all rights reserved. Reference only (learn the approach, write our own)."


def obligations(spdx: str | None, mode: Mode) -> list[str]:
    """What the project must do if it uses this piece in this mode."""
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
    return out


# ---------------------------------------------------------------------------
# Text detection (used by read.py)
# ---------------------------------------------------------------------------

SPDX_HEADER = re.compile(r"SPDX-License-Identifier:\s*([A-Za-z0-9.\-+ ()]+?)\s*(?:\*/|-->|$)", re.M)
COPYRIGHT_LINE = re.compile(r"^\s*(?:[#*/;-]+\s*)?(Copyright\s*(?:\(c\)|©)?\s*.{3,120})$", re.I | re.M)

# Fingerprints: distinctive phrases -> SPDX id. Order matters (most specific first).
FINGERPRINTS: list[tuple[str, list[str]]] = [
    ("AGPL-3.0", ["gnu affero general public license", "version 3"]),
    ("LGPL-3.0", ["gnu lesser general public license", "version 3"]),
    ("LGPL-2.1", ["gnu lesser general public license", "version 2.1"]),
    ("LGPL-2.0", ["gnu library general public license", "version 2"]),
    ("GPL-3.0", ["gnu general public license", "version 3"]),
    ("GPL-2.0", ["gnu general public license", "version 2"]),
    ("MPL-2.0", ["mozilla public license", "2.0"]),
    ("EPL-2.0", ["eclipse public license", "2.0"]),
    ("Apache-2.0", ["apache license", "version 2.0"]),
    ("BSD-3-Clause", ["redistribution and use in source and binary forms",
                      "neither the name"]),
    ("BSD-2-Clause", ["redistribution and use in source and binary forms",
                      "this list of conditions and the following disclaimer"]),
    ("ISC", ["permission to use, copy, modify, and/or distribute this software for any purpose"]),
    ("MIT", ["permission is hereby granted, free of charge", "the above copyright notice"]),
    ("Unlicense", ["this is free and unencumbered software released into the public domain"]),
    ("0BSD", ["permission to use, copy, modify, and/or distribute this software", "without fee"]),
    ("Zlib", ["this software is provided 'as-is'", "altered source versions must be plainly marked"]),
    ("BSL-1.0", ["boost software license"]),
    ("CC0-1.0", ["creative commons", "cc0"]),
    ("PSF-2.0", ["python software foundation license"]),
]


def match_license_text(text: str) -> tuple[str | None, float]:
    """Identify a license from its text by fingerprint phrases. Returns (spdx, confidence)."""
    if not text:
        return None, 0.0
    t = re.sub(r"\s+", " ", text.lower())
    for spdx, phrases in FINGERPRINTS:
        if all(p in t for p in phrases):
            # BSD-3 vs BSD-2: "neither the name" distinguishes; checked first
            return spdx, 0.9 if len(phrases) > 1 else 0.75
    return None, 0.0


def spdx_headers(text: str) -> list[str]:
    return sorted({m.group(1).strip() for m in SPDX_HEADER.finditer(text or "")})


def copyright_lines(text: str, limit: int = 5) -> list[str]:
    out = []
    for m in COPYRIGHT_LINE.finditer(text or ""):
        line = m.group(1).strip()
        if "copyright notice" in line.lower() or "copyright holders" in line.lower():
            continue
        if line not in out:
            out.append(line)
        if len(out) >= limit:
            break
    return out
