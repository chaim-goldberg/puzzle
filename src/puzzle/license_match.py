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
from collections import Counter
from functools import cache, lru_cache
from importlib.resources import files
from typing import NamedTuple

_N = 4  # words in a row that must match for a word to count as the license's own
_HOLDER = "\x02"
_MAX_NAME = 15  # words where a holder's name goes
_MAX_TITLE = 40
_TOO_LONG = "it is far longer than the license"
_MAX_CHARS = 200_000  # a longer file is a collection, not a license

# Words that change nothing when added or left out. "not", "no", "only", "but" and "if" are not here.
_SMALL = set("a an the of or and to in on by for with as is are be its it this that these those any such which".split())
_BULLET = re.compile(r"\d{1,2}|[a-z]|[ivx]{1,4}")

# Plain titles and pointers: "The MIT License (MIT)", "BSD 3-Clause", "Released under the MIT license", a link to the text.
# The leftover words must be made of these phrases, whole; loose words like "software" or "version" don't count.
_NAME = r"(?:mit|x11|expat|iscl?|0bsd|bsd|apache|zlib|boost|unlicense|cc0|wtfpl|psf|zero clause bsd|bsd zero clause)"
_TITLES = [re.compile(p + r"(?= |$)") for p in (
    rf"(?:the )?{_NAME}", rf"(?:the )?{_NAME} (?:software )?license(?: agreement)?", rf"license {_NAME}", "license", "licenseurl",
    r"(?:version |v)?2 0", "january 2004", "(?:2|3|two|three) clause(?: license)?", r"(?:the )?(?:new|modified|revised|simplified) bsd(?: license)?",
    "mit no attribution", "copyright notice", "all rights reserved", "end of terms and conditions", "spdx license identifier",
    r"(?:this (?:project|software|package|library|repository|work|code) is )?(?:licensed|released|distributed) under(?: the)?(?: terms of the)?",
    r"for (?:\w+ ){1,3}software(?= all rights reserved)")]
_URL = re.compile(r"https?://(?:www\.)?(?:opensource\.org/licenses?/(?:mit|isc|0bsd|zlib|bsd[\w-]*|apache-2\.0)(?:-license)?"
                  r"|apache\.org/licenses(?:/license-2\.0)?|mit-license\.org)(?:\.(?:php|html|txt))?/?(?=[\s>)\].,;\"']|$)")

# A name with one of these in it is a condition, not a name
_TERMS = re.compile(r"\b(?:us(?:e|es|ed|ing|age)|only|non|not|no|must|shall|cannot|without|except|unless|provided|commercial\w*|noncommercial\w*"
                    r"|licen[cs]\w*|permi(?:t|ssi)\w*|prohibit\w*|forbid\w*|restrict\w*|terms|conditions?|fees?|pay(?:ing|ment|able)?|paid|revenue"
                    r"|sell(?:ing)?|resell\w*|train(?:ing|ed)?|compet(?:e|it)\w*|allow\w*|limit(?!ed\b)\w*|agree\w*|terminat\w*|evaluation|personal"
                    r"|internal|educational|purposes?|trial)\b")
# "Copyright 2020 Ann", "Based on Spectacle, Copyright (c) 2017 Bo"; not a line of the license that starts with the word
_COPYRIGHT = re.compile(r"^[^\w\n©(]{0,20}(?:copyright\b(?![ \t]*$|\s+(?:notice|holders?|owners?|licen|interests?|laws?|and|or|is|in)\b)|\(c\)|©|(?:\w[\w'.-]{0,40},? ){1,8}copyright (?:\(c\)|©|\d{4}))[^\n]*$", re.I | re.M)
_NOT_NAMES = re.compile(r"<[^>\n]*>|\([^)\n]*[@/][^)\n]*\)|\S+@\S+|https?://\S+|all rights reserved", re.I)
_ACCOUNT = re.compile(r"\(rather uses (?=(?:bitbucket|github|gitlab)/\w{1,40}\))")  # pluggy's owner line; the account is still read for terms
_JOINERS = set("copyright c by and the of contributors contributor authors author other others inc llc ltd present to portions".split())
_MAX_LINE = 300
_MAX_PLAIN = 3  # lower-case words an owner line may have besides those: "van den Berg", "the librosa development team"
_ABBREVIATED = r"(?<!\binc)(?<!\bltd)(?<!\bllc)(?<!\bco)(?<!\bcorp)(?<!\bal)(?<!\b\w)(?<!\bdr)(?<!\bjr)(?<!\bsp)"
_SENTENCE_END = re.compile(_ABBREVIATED + r"[.;!?][ \t]+(?=\S)", re.I)
_LIST_MARK = re.compile(r"^[ \t#*/;>|-]*(?:\(?(?:\d{1,2}|[a-z]|[ivx]{1,4})[.)]|[\u2022\u00b7])[ \t]", re.I | re.M)


class Version(NamedTuple):
    words: list[str]  # with _HOLDER where a name goes
    optional: list[bool]


def _owner(m: re.Match) -> str:
    """Nothing for a line that names an owner. A line that says more keeps what comes after the name."""
    if len(m.group(0)) > _MAX_LINE:
        return m.group(0)
    end = _SENTENCE_END.search(m.group(0))
    line, rest = (m.group(0)[:end.start()], m.group(0)[end.end():]) if end else (m.group(0), "")
    words = re.findall(r"[^\W\d_][\w'.-]*", _NOT_NAMES.sub(" ", line))
    plain = [w for w in words if not w[0].isupper() and w.lower().strip(".") not in _JOINERS]
    named = len(words) <= 25 and len(plain) <= _MAX_PLAIN and all(w.isascii() or w[0].lower() != w[0].upper() or len(w) <= 12 for w in plain)
    return re.sub(r"^all rights reserved\.?", "", rest, flags=re.I) if named and not _TERMS.search(_ACCOUNT.sub("(", line.lower().replace("all rights reserved", ""))) else m.group(0)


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
        optional: list[bool] = []
        for i, part in enumerate(re.split(r"\[\[|\]\]", text)):
            w = _words(part.replace("<holder>", _HOLDER))
            words += w
            optional += [i % 2 == 1] * len(w)
        out.append(Version(words, optional))
    return tuple(out)


def _shingles(words: list[str]) -> Counter[tuple[str, ...]]:
    return Counter(tuple(words[i:i + _N]) for i in range(len(words) - _N + 1))


def _uncovered(words: list[str], known: Counter[tuple[str, ...]]) -> list[tuple[int, int]]:
    """Runs of `words` that are in no stretch of _N words found in `known`."""
    seen = [False] * len(words)
    for i in range(len(words) - _N + 1):
        if tuple(words[i:i + _N]) in known:
            seen[i:i + _N] = [True] * _N
    runs, start = [], None
    for i, s in enumerate([*seen, True]):
        if not s and start is None:
            start = i
        elif s and start is not None:
            runs.append((start, i))
            start = None
    return runs


def _is_title(phrase: str) -> bool:
    reached = {0}
    for at in range(len(phrase)):
        if at in reached:
            reached |= {m.end() + 1 for p in _TITLES if (m := p.match(phrase, at))}
    return len(phrase) + 1 in reached


def _trivial(words: list[str]) -> bool:
    return all(w in _SMALL or _BULLET.fullmatch(w) for w in words)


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
    if len(words) > 3 * len(version.words) + 300:
        return _TOO_LONG
    known, here = _shingles(version.words), _shingles(words)
    slots = {(tuple(version.words[max(0, i - 2):i]), tuple(version.words[i + 1:i + 3]))
             for i, w in enumerate(version.words) if w == _HOLDER}

    def is_name(a: int, b: int) -> bool:
        """The run is what stands between the words before and after a <holder>."""
        for s in range(max(0, a - 2), a + 1):
            for e in range(max(s, b - 2), b + 1):
                name = words[s + 2:e]
                if len(name) <= _MAX_NAME and (tuple(words[s:s + 2]), tuple(words[e:e + 2])) in slots:
                    return not _TERMS.search(" ".join(name))
        return False

    extra = []
    for a, b in _uncovered(words, known):
        phrase = " ".join(words[a:b])
        if _trivial(words[a:b]) or (b - a <= _MAX_TITLE and _is_title(phrase)) or is_name(a, b):
            continue
        extra.append(phrase)
    if extra:
        return "other text: " + max(extra, key=len)[:80]
    twice = next((s for s, n in here.items() if s in known and n > known[s]), None)
    if twice:
        return "says more than once: " + " ".join(twice)
    for a, b in _uncovered(version.words, here):
        gone = [w for w, optional in zip(version.words[a:b], version.optional[a:b], strict=True) if not optional and w != _HOLDER]
        if not _trivial(gone):
            return "missing: " + " ".join(gone)[:80]
    return None
