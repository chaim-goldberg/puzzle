"""Is a LICENSE file one of the permissive licenses, and nothing more?

Paid and restricted licenses borrow the words of open ones: BSD plus a branding clause, MIT plus
"non-commercial use only", a license that turns into Apache-2.0 after two years. Looking for the
known tricks never ends. So this compares the file with the published text, word by word: every
word must come from the license, a copyright line, the holder's name where the license leaves room
for one, or a plain title. Anything else, or a part that is missing, and the file isn't proven.

`license_texts/` holds the texts from the SPDX License List 3.27, with `<holder>` where a name goes,
`[[...]]` round parts a file may leave out, and `-----` between wordings that count as the same license.
Copyright lines are left out there and here.
"""

from __future__ import annotations

import re
import unicodedata
from functools import cache, lru_cache
from importlib.resources import files
from typing import NamedTuple

_HOLDER = "\x02"
_MAX_NAME = 15  # words where a holder's name goes
_MAX_TITLE = 40
_TOO_LONG = "it is far longer than the license"
_MAX_CHARS = 200_000  # a longer file is a collection, not a license

# With list marks, the only words of a license that may be missing or added. Even "or" counts: "with or
# without modification" is not "without modification". test_license_text.py tries every other word.
_ARTICLES = {"a", "an", "the", "any", "those"}
_BULLET = re.compile(r"1?\d|[a-z]|[ivx]{1,4}")

# Plain titles and pointers: "The MIT License (MIT)", "BSD 3-Clause", "Released under the MIT license", a link to the text.
# The leftover words must be made of these phrases, whole; loose words like "software" or "version" don't count.
_NAME = r"(?:mit|x11|expat|iscl?|0bsd|bsd|apache|zlib|boost|unlicense|cc0|wtfpl|psf|zero clause bsd|bsd zero clause)"
_TITLES = [re.compile(p + r"(?= |$)") for p in (
    rf"(?:the )?{_NAME}", rf"(?:the )?{_NAME} (?:software )?license(?: agreement)?", rf"license {_NAME}", "license", "licenseurl",
    r"(?:version |v)?2 0", "january 2004", "(?:2|3|two|three) clause(?: license)?", r"(?:the )?(?:new|modified|revised|simplified) bsd(?: license)?",
    "mit no attribution", "copyright notice", "all rights reserved", "end of terms and conditions", "spdx license identifier",
    r"(?:this (?:project|software|package|library|repository|work|code) is )?(?:licensed|released|distributed) under(?: the)?(?: terms of the)?")]
_URL = re.compile(r"https?://(?:www\.)?(?:opensource\.org/licenses?/(?:mit|isc|0bsd|zlib|bsd[\w-]*|apache-2\.0)(?:-license)?"
                  r"|apache\.org/licenses(?:/license-2\.0)?|mit-license\.org)(?:\.(?:php|html|txt))?/?(?=[\s>)\].,;\"']|$)")

# A name with one of these in it is a condition, not a name
_TERMS = re.compile(r"\b(?:us(?:e|es|ed|ing|age)|only|non|not|no|must|shall|cannot|without|except|unless|provided|commercial\w*|noncommercial\w*"
                    r"|licen[cs]\w*|permi(?:t|ssi)\w*|prohibit\w*|forbid\w*|restrict\w*|terms|conditions?|fees?|pay(?:ing|ment|able)?|paid|revenue"
                    r"|exclu\w*|expir\w*|sell(?:ing)?|resell\w*|train(?:ing|ed)?|compet(?:e|it)\w*|allow\w*|limit(?!ed\b)\w*|agree\w*|terminat\w*|evaluation|personal"
                    r"|internal|educational|purposes?|trial)\b")
# "Copyright 2020 Ann", "Based on Spectacle, Copyright (c) 2017 Bo"; not a line of the license that starts with the word
_COPYRIGHT = re.compile(r"^[^\w\n©(]{0,20}(?:copyright\b(?![ \t]*$|\s+(?:notice|holders?|owners?|licen|interests?|laws?|and|or|is|in)\b)|\(c\)|©|(?:\w[\w'.-]{0,40},? ){1,8}copyright (?:\(c\)|©|\d{4}))[^\n]*$", re.I | re.M)
_MAIL = re.compile(r"\S+@\S+|https?://\S+", re.I)
_NOT_NAMES = re.compile(r"<[^>\n]*>|[\[{](?:yyyy|xxxx|name of copyright owner|owner organization)[\]}]|\([^)\n]*[@/][^)\n]*\)|\S+@\S+|https?://\S+|all rights reserved", re.I)
_ACCOUNT = re.compile(r"\(rather uses (?=(?:bitbucket|github|gitlab)/\w{1,40}\))")  # pluggy's owner line; the account is still read for terms
# Lower-case words found in names: "van den Berg", "the librosa development team", "Acme and its affiliates"
_JOINERS = set("copyright c by and the of contributors contributor authors author other others inc llc ltd co corp gmbh ag ab as oy bv sa srl plc sp o.o present to portions based on et al"
               " developers developer development maintainers team project projects group foundation community core company affiliates licensors subsidiaries individual respective or its see file app"
               " van von vom zu der den dem de da das del della di do dos du la le las los el al bin ibn ben ten ter af av y e und och".split())
# What no owner line and no holder's name says, in any case: words that lead into a condition, and names of licenses
_NO_NAME = re.compile(r"\b(?:for|with|if|when|while|until|after|before|who|whose|which|this|these|those|your?|they|their|is|are|been|was|have|should|would|could"
                      r"|free|proprietary|confidential|commons|clause|nc|nd|a?gpl\w*|lgpl\w*|bu?sl|sspl|fsl|fcl|mpl|epl|cddl|eupl|osl|elastic|polyform|eula|tos|copyleft|closed|un\w*licen\w*)\b"
                      r"|\b(?:source.available|fair.(?:source|code)|creative.commons)\b")
# The same, but only in lower case: Will McGugan, May Lee and Schibsted AS are names
_NO_NAME_LOWER = re.compile(r"\b(?:in|at|it|its|our|we|be|has|had|does|as|from|than|or|but|so|because|under|over|per|via|see|will|may|can|might|that)\b")
_FAMILIAR = re.compile(r"\b(?:and|or|and/or) its (?:affiliates|contributors|licensors|subsidiaries|suppliers|authors)\b|\(see (?:the )?AUTHORS(?: file)?\)", re.I)
_MAX_LINE = 300
_CJK_TERMS = re.compile("[仅僅禁]|不得|非商|商[业業用]|[许許]可|授[权權]|[転转轉]載|無断")
# One lower-case word that is part of a name: "(mathiascode)", "the attrs contributors", "Ingy döt Net", "tt-a1i"
_PART = re.compile(r"\([\w.-]+\)|\b[\w-]+(?= (?:contributors|authors|developers|team)\b)|(?<=[^\W\d_] )[^\W\d_]+(?= [A-Z])|\b\w+(?:[.-]\w+)+")
_MAX_LOWER = 2  # such words in one line; without a capitalised name they needn't be part of one: "holger krekel"
_ABBREVIATED = r"(?<!\binc)(?<!\bltd)(?<!\bllc)(?<!\bco)(?<!\bcorp)(?<!\bal)(?<!\b\w)(?<!\bdr)(?<!\bjr)(?<!\bsp)"
_SENTENCE_END = re.compile(_ABBREVIATED + r"[.;!?][ \t]+(?=\S)", re.I)
_LIST_MARK = re.compile(r"^[ \t#*/;>|-]*(?:\(?(?:\d{1,2}|[a-z]|[ivx]{1,4})[.)]|[\u2022\u00b7])[ \t]", re.I | re.M)


class Version(NamedTuple):
    words: list[str]  # with _HOLDER where a name goes
    skip: list[int]  # where an optional part starts: the place after it. 0 elsewhere


def _owner(m: re.Match) -> str:
    """Nothing for a line that names an owner. A line that says more keeps what comes after the name."""
    if len(m.group(0)) > _MAX_LINE:
        return m.group(0)
    end = _SENTENCE_END.search(m.group(0))
    line, rest = (m.group(0)[:end.start()], m.group(0)[end.end():]) if end else (m.group(0), "")
    words = [w for w in re.findall(r"[^\W\d_][\w'.-]*", _NOT_NAMES.sub(" ", line)) if w.lower().strip(".") not in _JOINERS]
    lower = [w for w in words if not w[0].isupper()]  # a script without capitals (Chinese, Hebrew) counts too
    part = {p.group(0).strip("()") for p in _PART.finditer(line)}
    named = len(words) <= 25 and len(lower) <= _MAX_LOWER and (lower == words or part.issuperset(lower))
    said = _ACCOUNT.sub("(", re.sub(r"all rights reserved|based on", "", _FAMILIAR.sub("", _MAIL.sub(" ", line)), flags=re.I))
    if not named or _NO_NAME_LOWER.search(said) or _TERMS.search(said.lower()) or _NO_NAME.search(said.lower()) or _CJK_TERMS.search(said):
        return m.group(0)
    return re.sub(r"^all rights reserved\.?", "", rest, flags=re.I)


@lru_cache(maxsize=8)
def _words(text: str) -> list[str]:
    t = _LIST_MARK.sub("", _COPYRIGHT.sub(_owner, unicodedata.normalize("NFKC", text)))
    t = _URL.sub(" licenseurl ", t.lower()).replace("licence", "license").replace("sub-license", "sublicense")
    t = re.sub(r"non-?\s?infring", "noninfring", t).replace("disclaims", "disclaim")
    return re.findall(rf"{_HOLDER}|[^\W_]+", t)


@cache
def _versions(spdx: str) -> tuple[Version, ...]:
    try:
        raw = (files("puzzle") / "license_texts" / f"{spdx}.txt").read_text(encoding="utf-8")
    except FileNotFoundError:
        return ()
    out = []
    for text in raw.split("\n-----\n"):
        words: list[str] = []
        skip: list[int] = []
        for i, part in enumerate(re.split(r"\[\[|\]\]", text)):
            w = _words(part.replace("<holder>", _HOLDER))
            words += w
            skip += [len(words) if i % 2 and not n else 0 for n in range(len(w))]
        out.append(Version(words, skip))
    return tuple(out)


def _is_title(phrase: str) -> bool:
    reached = {0}
    for at in range(len(phrase)):
        if at in reached:
            reached |= {m.end() + 1 for p in _TITLES if (m := p.match(phrase, at))}
    return len(phrase) + 1 in reached


def _idle(word: str) -> bool:
    return word in _ARTICLES or bool(_BULLET.fullmatch(word))


@lru_cache(maxsize=4096)
def _namelike(word: str) -> bool:
    """Whether a word may stand where the holder's name goes, as in "the copyright holders or its contributors"."""
    return word in ("or", "its") or not (_TERMS.search(word) or _NO_NAME.search(word) or _NO_NAME_LOWER.search(word) or _CJK_TERMS.search(word))


def _titled(words: list[str]) -> bool:
    """Nothing but titles, so these words may stand before or after a license."""
    said = [w for w in words if not _idle(w)]
    return not said or len(words) <= _MAX_TITLE and (_is_title(" ".join(words)) or _is_title(" ".join(said)))


@lru_cache(maxsize=8)
def _starts(first: tuple[str, ...]) -> frozenset[int]:
    """Where the license itself may begin: at the top, or after nothing but titles."""
    return frozenset(i for i in range(len(first) + 1) if _titled(list(first[:i])))


def surplus(text: str, spdx: str) -> str | None:
    """None when `text` is the license `spdx` and nothing more. Otherwise what is extra or missing, for a
    person to look at. A license without a stored text can't be compared: that is an answer too."""
    versions = _versions(spdx)
    if not versions:
        return f"no {spdx} text to compare with"
    if len(text) > _MAX_CHARS:
        return _TOO_LONG
    words = [w for w in _words(text) if w != _HOLDER]
    problems = [_compare(words, v) for v in versions]
    return None if None in problems else min((p for p in problems if p), key=lambda p: (p == _TOO_LONG, len(p)))


def _compare(words: list[str], version: Version) -> str | None:
    """Read `words` along the license, in order. `at` holds every place in the license the words so far can
    have reached: (position, words of a name read there)."""
    if len(words) > 3 * len(version.words) + 300:
        return _TOO_LONG
    end = len(version.words)
    name = [_namelike(w) for w in words]

    def onward(pos: int) -> list[int]:
        """`pos`, and where the license goes on when what may be missing is missing."""
        out = [pos]
        while pos < end:
            if version.skip[pos]:  # an optional part is left out whole
                out += onward(version.skip[pos])
            if version.words[pos] != _HOLDER and not _idle(version.words[pos]):
                break
            pos += 1
            out.append(pos)
        return out

    at: set[tuple[int, int]] = set()
    furthest, starts = 0, _starts(tuple(words[:_MAX_TITLE]))
    for i in range(len(words) + 1):
        if i in starts:
            at |= {(p, 0) for p in onward(0)}
        if any(p == end for p, _ in at) and _titled(words[i:]):
            return None
        if i == len(words):
            break
        word, ahead = words[i], set()
        for pos, named in at:
            if _idle(word):
                ahead.add((pos, named))
            if pos == end:
                continue
            if version.words[pos] == word:
                ahead |= {(p, 0) for p in onward(pos + 1)}
            elif version.words[pos] == _HOLDER and named < _MAX_NAME and name[i]:
                ahead |= {(pos, named + 1), *((p, 0) for p in onward(pos + 1))}
        if ahead:
            furthest = i + 1
        elif i > _MAX_TITLE:
            break
        at = ahead
    if furthest >= len(words):
        return "it stops too early, after: " + " ".join(words[-8:])
    return "other text: " + " ".join(words[max(0, furthest - 1):furthest + 14])[:80]
