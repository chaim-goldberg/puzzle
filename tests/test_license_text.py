"""A permissive verdict needs a LICENSE file that is the license and nothing more (review of #11, item 2)."""

import random
import re
import time
from pathlib import Path

import pytest

from puzzle.license_match import _versions, surplus
from puzzle.licenses import PERMISSIVE, classify_spdx, license_modes, read_license_text, resolve_license
from puzzle.models import LicenseClass, LicenseFinding
from puzzle.read import _text_findings

REAL = Path(__file__).parent / "fixtures" / "licenses"
OWNER = "Copyright (c) 2024 Ann Lee\n\n"


def stored(spdx: str, version: int = 0) -> str:
    raw = (Path(__file__).parents[1] / "src/puzzle/license_texts" / f"{spdx}.txt").read_text()
    return raw.split("\n-----\n")[version].replace("[[", "").replace("]]", "").replace("<holder>", "THE AUTHORS")


def permissive(text: str) -> bool:
    return classify_spdx(read_license_text(text)[0]) == LicenseClass.PERMISSIVE


def finding(source: str, spdx: str | None, **more) -> LicenseFinding:
    return LicenseFinding(spdx=spdx, license_class=classify_spdx(spdx), source=source, confidence=0.8, **more)


def verdict(text: str, *others: LicenseFinding, github: str | None = None) -> LicenseFinding:
    asked = [finding("github-api", github, file_path="LICENSE")] if github else []
    return resolve_license([*asked, *_text_findings(text, "LICENSE", [], github), *others])


@pytest.mark.parametrize("term", ["for evaluation only", "if you pay", "Acme in Europe", "who may not sell it", "the Acme Commons Clause", "schools with a fee", "Acme (仅供非商业使用)"])
def test_no_condition_hides_where_the_owners_name_goes(term):
    for spdx in ("BSD-3-Clause", "MIT", "Zlib"):
        raw = stored(spdx).replace("THE AUTHORS", "\x03")
        assert permissive(OWNER + raw.replace("\x03", "Acme Labs, Inc. or its contributors")), spdx
        for n in range(raw.count("\x03")):
            text = "THE AUTHORS".join([term.join(raw.split("\x03")[n:n + 2]) if i == n else part
                                       for i, part in enumerate(raw.split("\x03")) if i != n + 1])
            assert not permissive(OWNER + text), (spdx, n)


def test_a_license_only_file_headers_name_is_not_proven():
    """Nothing speaks for the repo but a header, and the LICENSE file holds terms nobody knows."""
    odd = finding("license-file-match", "NOASSERTION", file_path="LICENSE", notes="holds terms Puzzle doesn't know")
    v = resolve_license([odd, finding("spdx-header", "MIT"), finding("spdx-header", "MIT")])
    assert (v.spdx, v.license_class) == ("NOASSERTION", LicenseClass.UNKNOWN) and "file headers say MIT" in v.notes
    assert resolve_license([finding("spdx-header", "MIT")]).spdx == "MIT"


def test_every_permissive_id_has_a_text_to_compare_with():
    for spdx in sorted(PERMISSIVE):
        assert _versions(spdx), spdx
        assert [s for s in sorted(PERMISSIVE) if surplus(OWNER + stored(spdx), s) is None] == [spdx]


@pytest.mark.parametrize("repo", ["getsentry__sentry", "keygen-sh__keygen-api", "open-webui__open-webui"])
@pytest.mark.parametrize("github", [None, "NOASSERTION", "Apache-2.0", "BSD-3-Clause"])
def test_real_paid_licenses_that_borrow_open_words(repo, github):
    text = (REAL / f"{repo}.txt").read_text()
    v = verdict(text, finding("manifest", "Apache-2.0"), finding("readme", "BSD-3-Clause"), finding("spdx-header", "MIT"), github=github)
    assert (v.spdx, v.license_class) == ("NOASSERTION", LicenseClass.UNKNOWN)
    assert "LICENSE" in v.notes and "check it by hand" in v.notes


EXTRA = [
    '"Commons Clause" License Condition v1.0\n\nThe Software is provided to you by the Licensor under the License, as defined below, '
    "subject to the following condition. Without limiting other conditions in the License, the grant of rights under the License "
    "will not include, and the License does not grant to you, the right to Sell the Software.",
    "Not for commercial use.", "Non-commercial use only.", "Free for personal use.", "For evaluation.", "Commercial use requires a paid license.",
    "Companies with revenue above $1M must buy a license.", "This license does not cover use in medical devices.",
    "You may not use the Software to train a model.", "No AI training.", "Except for competitors.", "Expires in 2027.", "You may not remove the logo.",
    "This license is for version 1 of the software.", "The above does not apply to Acme.", "See TERMS.md", "Commons Clause", "仅供学习",
    "Licensed under the terms of the GPL.", "https://creativecommons.org/licenses/by-nc/4.0/", "Permission is hereby granted, free of charge, to any person",
    "Copyright 2024 Acme. Free for schools.", "Copyright 2024 Acme (uses for schools only, see x/y)", "Copyright 2024 Acme (rather uses acme/terms)",
    "Copyright 2024 Acme (rather uses github/acme) (uses for trial only)", "Copyright 2024 Acme (rather uses github/noncommercial)",
    "Copyright 2024 Acme (rather uses github/acme for schools)", "acme -- free for schools, a parser in Python",
    "For evaluation only software. All rights reserved.", "For internal testing software. All rights reserved.", "Copyright 2024 Acme, Commons Clause",
    "Copyright 2024 Acme for schools", "Copyright 2024 Acme, schools may copy", "Copyright 2024 Acme FOR SCHOOLS", "Copyright 2024 Acme, AGPL-3.0", "Copyright 2024 Acme, Elastic",
    "Copyright 2024 Acme, schools excluded", "Copyright 2024 Acme, ask sales first", "Copyright 2024 Acme, unlicensed", "Copyright 2024 Acme in Europe", "Copyright 2024 Acme, students welcome", "Copyright 2024 Acme, closed", "Copyright 2024 Acme (see TERMS file)", "Copyright 2024 Acme, see AUTHORS for its fees",
    "Copyright 2024 Acme (closed)", "Copyright 2024 Acme (仅供非商业使用)", "Copyright 2024 Acme, fair source", "Copyright 2024 Acme, free for schools and students to run", "COPYRIGHT 2024 ACME. NONCOMMERCIAL USE ONLY",
]


@pytest.mark.parametrize("spdx", ["MIT", "Apache-2.0", "BSD-2-Clause", "BSD-3-Clause", "ISC"])
@pytest.mark.parametrize("extra", EXTRA, ids=lambda x: x[:30])
def test_one_more_condition_is_not_that_license(spdx, extra):
    base = OWNER + stored(spdx)
    for text in (f"{base}\n{extra}\n", f"{extra}\n\n{base}", base.replace("\n\n", f"\n\n{extra}\n\n", 2)):
        # GitHub's detection forgives a few extra words, so its answer and other claims can't lift the verdict either
        v = verdict(text, finding("github-repo-field", spdx), finding("manifest", spdx), finding("readme", spdx), github=spdx)
        assert v.spdx == "NOASSERTION", (spdx, extra)


@pytest.mark.parametrize("spdx", ["MIT", "Apache-2.0", "BSD-3-Clause"])
def test_a_license_with_a_part_cut_out_is_not_that_license(spdx):
    parts = (OWNER + stored(spdx)).split("\n\n")
    longest = max(range(len(parts)), key=lambda i: len(parts[i]))
    assert read_license_text("\n\n".join(p for i, p in enumerate(parts) if i != longest))[0] == "NOASSERTION"


HARMLESS = [
    "The MIT License (MIT)", "MIT License", "All rights reserved.", "https://opensource.org/licenses/MIT", "Released under the MIT license",
    "Copyright (c) 2020-present, Tom van den Berg and contributors (https://x.example)", "Copyright © 2013--2026, the x-ray development team.",
    "Portions Copyright 2011 Bo Li <bo@x.example>. All rights reserved.", "Based on the Dome app, Copyright (c) 2017 Di Ma di@x.example",
    "Copyright Contributors to the x.gl project.", "Copyright (c) 2023 源文雨", "Copyright (c) 2020 Will McGugan", "Copyright (c) 2016 hust.cc",
    "Copyright (c) Facebook, Inc. and its affiliates. All rights reserved.", "Copyright Amazon.com, Inc. or its affiliates.", "Copyright (c) 2020 Schibsted AS",
    "Copyright (c) 2017-2021 Ingy döt Net", "Copyright (c) 2015 Hynek Schlawack and the attrs contributors", "Copyright (c) 2026 Huashu (花叔)",
    "Copyright (c) 2014-2026 Tom Wallroth, Mat (mathiascode), et al.", "Copyright (c) 2026 tt-a1i (Archify)",
    "Copyright (c) 2006-2022 by the respective authors (see AUTHORS file).", "Copyright 2024 Donald Ray and individual contributors.",
    "Copyright (c) 2015 holger krekel (rather uses bitbucket/hpk42)",  # pluggy
]


@pytest.mark.parametrize("extra", HARMLESS)
def test_titles_and_owners_are_part_of_an_honest_license(extra):
    assert read_license_text(f"{extra}\n\n{stored('MIT')}")[0] == "MIT", surplus(f"{extra}\n\n{stored('MIT')}", "MIT")


# What may go missing and leave a license what it was, looked at one by one
HARMLESS_WORDS = {"a", "an", "the", "any", "those", "AUTHORS"}  # in capitals that is the owner's name, see stored()
LIST_MARK = re.compile(r"1?\d|[a-z]|[ivx]+")  # "1.", "(b)", "ii." and the s of "party's"
HARMLESS_PLACES = {  # (license, the words around it, with the missing one in brackets)
    ("ISC", "copy, modify, and/[or] distribute this software"),  # that is ISC's older wording
    ("BSD-3-Clause-Clear", "The [Clear] BSD License"),  # the title; the text says the rest
    ("X11", "X Window System [is] a trademark of X"),
}


def test_one_word_more_or_less_is_not_that_license():
    """Every word deleted once, and each of six words that turn a permission round put in everywhere (positions are
    sampled in the long texts). What still reads permissive must be on the lists above."""
    rnd, tried, left = random.Random(5), 0, set()
    for spdx in sorted(PERMISSIVE):
        for n in range(len(_versions(spdx))):
            text = OWNER + stored(spdx, n)
            spots = [m.span() for m in re.finditer(r"[^\W_]+", text)]
            owners = [m.span() for m in re.finditer(r"^ *Copyright (?:\(c\)|\[yyyy\]).*$", text, re.M)]  # who owns it isn't a condition
            for a, b in rnd.sample(spots, min(len(spots), 200)):
                tried += 1
                word = text[a:b]
                if not any(i <= a < j for i, j in owners) and not {word, word.lower()} & HARMLESS_WORDS and not LIST_MARK.fullmatch(word.lower()) and permissive(text[:a] + text[b:]):
                    left.add((spdx, " ".join(f"{text[max(0, a - 18):a]}[{text[a:b]}]{text[b:b + 25]}".split())))
            for a, _ in rnd.sample(spots, 30):
                for word in ("not", "no", "only", "non", "except", "without"):
                    tried += 1
                    if permissive(f"{text[:a]}{word} {text[a:]}"):
                        left.add((spdx, f"{word} added before: {text[a:a + 30]}"))
    assert {(spdx, place) for spdx, place in left if not any(spdx == s and p in place for s, p in HARMLESS_PLACES)} == set()
    assert tried > 8000


def test_the_same_license_in_other_dress():
    mit = stored("MIT")
    one_line = " ".join(mit.split())
    commented = "\n".join("# " + line for line in (OWNER + stored("ISC")).splitlines())
    named = OWNER + stored("BSD-3-Clause").replace("Neither the name of THE AUTHORS nor the names of THE AUTHORS", "Neither the name of Acme Labs, Inc. nor the names of its contributors")
    lettered = named.replace("1. ", "a. ").replace("2. ", "b. ").replace("3. ", "c. ")
    assert [read_license_text(t)[0] for t in (OWNER + one_line, mit.replace('"', "“"), commented, named, lettered, OWNER + stored("BSD-3-Clause", 1))] \
        == ["MIT", "MIT", "ISC", "BSD-3-Clause", "BSD-3-Clause", "BSD-3-Clause"]
    assert read_license_text(OWNER + stored("ISC", 1))[0] == "ISC"  # "copy, modify, and distribute", the older wording
    # Apache as most repos carry it: with the "how to apply" part, without it, or only the short notice
    apache = stored("Apache-2.0")
    assert [read_license_text(t)[0] for t in (apache, apache[:apache.index("APPENDIX")], OWNER + stored("Apache-2.0", 1))] == ["Apache-2.0"] * 3


def test_a_proven_text_beats_githubs_shrug_but_an_unread_file_does_not():
    assert verdict(OWNER + stored("MIT"), github="NOASSERTION").spdx == "MIT"
    unread = resolve_license([finding("github-api", "NOASSERTION", file_path="LICENSE"), finding("manifest", "MIT"), finding("readme", "MIT")])
    assert unread.license_class == LicenseClass.UNKNOWN
    # another license file with a clean text doesn't clear up the first one
    sdk = _text_findings(OWNER + stored("MIT"), "LICENSE-MIT", [])
    assert verdict("Ask us for terms.", *sdk, github="NOASSERTION").license_class == LicenseClass.UNKNOWN
    # two clean ones are fine, and so are files that only list names or hold code
    assert verdict(OWNER + stored("Apache-2.0"), *sdk).license_class == LicenseClass.PERMISSIVE
    names = _text_findings("The X Foundation and Contributors", "COPYRIGHT.txt", []) + _text_findings("import fs from 'fs'", "license-update.mjs", [])
    assert verdict(OWNER + stored("MIT"), *names).spdx == "MIT"


def test_unknown_terms_never_allow_copying():
    v = verdict((REAL / "open-webui__open-webui.txt").read_text(), github="NOASSERTION")
    modes, why = license_modes(v.license_class, {})
    assert not {"copy", "adapt"} & {m.value for m in modes} and "check by hand" in why


def test_other_licenses_are_named_as_before():
    gpl = "GNU GENERAL PUBLIC LICENSE\nVersion 3, 29 June 2007\n\nEveryone is permitted to copy"
    assert read_license_text(gpl)[0] == "GPL-3.0"
    assert read_license_text("", "MIT") == (None, 0.0, "")
    assert read_license_text("Microsoft Public License (Ms-PL)", "MS-PL")[0] is None  # GitHub knows it, Puzzle has nothing to add


def test_hostile_license_files_finish_fast():
    for t in ("-" * 50_000, "copyright " * 20_000, "a. " * 30_000, "mit license " * 20_000, "copyright 2020 " + "(" * 50_000, "x@" * 50_000,
              "permission is hereby granted " * 4000, "licensed under the terms of the " * 7000, "for a " * 30_000, "\n" * 50_000 + "x"):
        start = time.perf_counter()
        read_license_text(t)
        assert time.perf_counter() - start < 3, t[:30]
