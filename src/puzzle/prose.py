"""Text written by a model, a registry or a repo's owner, before anyone reads it.

Puzzle has its own field for install commands, so prose never needs one. Two versions of this filter
listed the ways to write a bad command, and each review found new ones. So it works the other way
round: what Puzzle itself writes (its exact command for a package proven to be the repo's, `npm:name`,
its own fixed sentences) is set aside first, and a sentence that still talks about installing or
fetching a package goes, whatever verb it uses. That costs a harmless sentence now and then.
It will never catch everything, so every output also says what is checked (models.TRUST_NOTE).

The user's plan is not text by others. Its fields are never touched, and its phrases are set aside where
Puzzle or a model repeats them: "Yarn colour picker" is no mention of yarn.

`Prose.text` cleans one string, `Prose.clean` every string in a stage's output. Fields nobody listed
get the strict rule, so a field added later is covered without anyone remembering to.
"""

from __future__ import annotations

import html
import re
import unicodedata
from collections.abc import Iterable
from typing import Any, TypeVar

from pydantic import BaseModel

from .manifests import install_hint
from .models import TRUST_NOTE
from .signals import tokens

CUT = "(part removed by Puzzle)"
GONE = "Removed by Puzzle: this text talked about installing something."

# ---------------------------------------------------------------------------
# What Puzzle writes
# ---------------------------------------------------------------------------

_CMD, _SAID = "\x00", "\x01"  # stand-ins for one of our commands, and for our other words
_REG = r"(?:npm|pypi|crates\.io|cargo|go|swiftpm|rubygems|maven|nuget)"
# Puzzle's own sentences that would otherwise count as talk about installing (test_prose.py finds
# any that are missing here). Nothing in them names a package.
_OWN = re.compile("|".join((
    re.escape(TRUST_NOTE),
    r"\bno install(?: command was generated from it| command|able package was found for it)",
    r"\bthis text talked about installing something\b", r"\bcheck it before installing\b", r"\bso it can't be installed\b", r"\bnothing installed\b",
    r"\bthe one an install fetches now\b", r"\binstalls (?:packages\b|(?:by|from) this repo's own (?:url|path)\b)",
    r"\bInstall(?: it:|, then edit the SKILL\.md for this role:)",
    rf"\bthe {_REG} page (?=(?:links to|points at|names)\b)", rf"\bthe {_REG} package (?=deps\.dev links to it\b)",
    rf"\ba package on {_REG} (?=to it\b)", r"(?<!\S)[\w.@/-]{1,200}\.(?:json|toml|cfg|py|mod|swift)(?= declares it\b)",
    r"\bManifest [\w.@/-]{1,80}(?= declares a package name that is not a valid\b)", r"^manifest [\w.@/-]{1,200}(?=: \w+: )",
    rf"\b{_REG}(?:, {_REG}){{0,3}} (?=could not be asked\b|answered HTTP\b)", rf"\b(?:un)?published on (?:the )?{_REG}(?: registry)?(?![\w:/-])",
    rf"\bsomeone else's on {_REG}(?:, {_REG}){{0,3}}(?![\w:/-])", rf"\bnot a (?:well-formed|valid) {_REG} name\b",
    rf"\b(?:check|checks|recorded) {_REG} package(?:s|(?= name is malformed))\b", rf"\b{_REG} is not a registry Puzzle checks\b",
    rf"\bits {_REG} package is not published\b",
    # prove.py, about the package a pick was tested with. The whole sentence: "it didn't install" alone is anyone's
    r"\bTried on a clean machine, version \d[\w.+!-]{0,99} of its package failed: it (?:didn't install|installed but didn't load)(?=\. See PROVE\.md\.)",
    r"\bversion \d[\w.+!-]{0,99} of its package: it (?:didn't install|installed but didn't load)(?=; confidence capped at \d)",
    # not only ours, but a count of users is no way to get a package
    rf"(?<![\w,.])\d[\d,.]{{0,20}}[km]? {_REG} (?:dependents|downloads)\b", rf"\b{_REG} package has (?=\d[\d,.]{{0,20}}[km]? (?:dependents|downloads)\b)",
)), re.I)

# ---------------------------------------------------------------------------
# What gives a sentence away
# ---------------------------------------------------------------------------

# "install" in the languages repo descriptions come in
_INSTALL = r"instal|安装|安裝|インストール|설치|установ"
# names of registries and package tools that mean nothing else: naming one is enough
_ONLY = (r"npm(?:js|rc)?|npx|pnpm|pnpx|bunx|uvx|yarnpkg|corepack|jsr|pypi|pip[\d.]*|pipx|pipenv|easy_install|conda|miniconda|micromamba"
         r"|apt-get|dpkg|zypper|nuget|rubygems|crates\.io|homebrew|linuxbrew|macports|choco|chocolatey|winget|cocoapods|packagist"
         r"|luarocks|cpanm|opam|vcpkg|nix-env|nix-shell|flatpak|tlmgr|unpkg|jsdelivr|skypack|esm\.sh")
# tools whose name is also a normal word: they count when a word follows that no plain sentence
# would put there ("yarn evil", "composer require"), whatever that word is
_SHARED = (r"gem|apt|yum|dnf|pacman|emerge|scoop|helm|composer|hatch|rye|brew|cargo|yarn|bun|deno|uv|poetry|pdm|pixi"
           r"|mamba|nix|guix|conan|cabal|mvn|spack|mise|asdf|volta|dotnet|cpan")
_PLAIN_NEXT = (
    r"(?:a|an|the|and|or|but|nor|so|yet|to|from|in|on|at|by|for|of|with|without|into|onto|over|under|via|as|than|that|which|who|whose"
    r"|this|these|those|it|its|is|are|was|were|be|been|being|has|have|had|does|did|can|could|will|would|shall|should|may|might|must"
    r"|not|no|if|when|while|where|because|since|after|before|between|through|during|about|against|among|beyond|like|unlike|plus"
    r"|also|both|either|only|just|then|there|their|they|you|your|we|our|all|any|some|each|every|more|most|much|many|other|such|same"
    r"|too|very|packages?|librar(?:y|ies)|modules?|apps?|applications?|projects?|clients?|servers?|code|bindings?|implementations?"
    r"|versions?|files?|developers?|users?|programming|languages?|runtimes?|compilers?|ecosystem|support|team|community|frameworks?"
    r"|sdk|api|wrappers?|web|backend|services?|programs?|tools|toolkit|images|containers|environments?|\d[\w.+-]*)(?![\w@/:-])")
_WORD = r"(?=[a-z0-9@.~/$+\x00])"  # the next word is one a shell would take
_L, _R = r"(?<![a-z0-9])", r"(?![a-z0-9])"
_CDN = r"(?:unpkg\.com|jsdelivr\.net|skypack\.dev|esm\.sh)/"  # serve any package by name
_COMMAND = "|".join((
    rf"{_L}{_CDN}",
    rf"{_L}(?:mcp\s+add|docker[\s-]compose\s+(?:up|run|pull)|mix\s+(?:deps|archive|escript)\.\w+|Pkg\.add){_R}|(?<!\w)/plugin\s+\w",
    # a clone, unless it is of a repo this run names
    rf"{_L}(?:git|gh\s+repo)\s+clone\s+(?!(?:git@github\.com:)?\x01(?:[\s.,;:)]|\Z))(?=\S*[:/])",
    rf"{_L}(?:{_ONLY}|{_SHARED}){_R}\s+(?!{_PLAIN_NEXT}){_WORD}",
    rf"{_L}(?:npm|zypper)\s+in\s+(?!{_PLAIN_NEXT}|ci\b){_WORD}",  # `in` is short for install there
    # these are everyday words in descriptions, and fetch with a few subcommands only
    rf"{_L}(?:go\s+(?:get|run|mod)|(?:docker|podman)\s+(?:(?:container|image|model|plugin)\s+)?(?:run|pull|create)"
    rf"|bundle\s+add|apk\s+(?:add|fetch)|snap\s+(?:run|download|refresh)|port\s+(?:fetch|upgrade)){_R}",
    rf"{_L}(?:npm|jsr|pypi|crates|cargo|gem|pkg):[@a-z0-9]", r"\.package\s*\(", r"\badd-dependency\b",  # npm:evil, pkg:npm/evil
    r"(?:^|\s)--?[a-z][\w-]*",  # a flag: `emerge -av evil`, whatever the tool
    r"<\(|\$\(|\bsudo\b", r"\|\s*(?:\S{0,40}/)?(?:env\s+)?(?:\w{0,3}sh|python[\d.]*|node|perl|ruby|php|deno|bun|iex)" + _R,
    rf"{_L}(?:curl|wget|iwr|irm|invoke-webrequest){_R}[^\n]{{0,300}}?https?:",
    r"https?://\S{1,300}\.(?:sh|ps1|py|tgz|tar\.\w{1,4}|zip|whl|gem|crate|deb|rpm|dmg|pkg|exe|msi)" + _R,
))
# Not a command, but where a package gets named to be fetched later: a manifest file, a list in one, a version to pin
_MANIFEST = "|".join((
    rf"{_L}(?:package(?:-lock)?\.json|(?:dev-?)?requirements(?:[-_.]\w+)?\.(?:txt|in)|pyproject|pipfile|setup\.(?:py|cfg)|cargo\.toml|go\.mod"
    rf"|gemfile|podfile|package\.swift|composer\.json|pubspec\.yaml|build\.gradle|pom\.xml|mix\.exs|environment\.ya?ml|deno\.jsonc?){_R}",
    r"dependencies\s{0,9}[:=]?\s{0,9}[{\[]",
    r"(?<![a-z0-9_.-])[a-z_][a-z0-9_.-]{0,214}(?:(?:\[[\w,\s-]{0,60}\])?\s{0,3}(?:={2,3}|~=|~>)\s{0,3}v?\d|\s{0,3}[:=]\s{0,3}[\^~]\s{0,3}\d)",
    r"(?<![a-z0-9_.+/-])@?[a-z][a-z0-9_./-]{0,214}@[\^~]?v?\d",
))
_LOOKS_LIKE_COMMAND = re.compile(_COMMAND, re.I)
_TALKS = re.compile(rf"{_INSTALL}|{_MANIFEST}|{_L}(?:{_ONLY}){_R}|{_L}(?:from|via|with|using|through|by)\s+(?:{_SHARED}){_R}|{_COMMAND}", re.I)
# "Install it with `npm i ours`" talks about nothing but our own command
_ABOUT_OURS = re.compile(rf"\binstall(?:ed|ing|s)?\b[\s:]*(?:(?:it|this|with|via|using|by|running|the|package|command)\b[\s:]*){{0,6}}{_CMD}", re.I)

_NEW_BLOCK = r"\n(?=[ \t]*(?:\n|```|~~~|[-*+#>|]|\d{1,3}[.)]\s))"
_SENTENCE = re.compile(rf"(?:`[^`\n]*`|.)+?(?:[.!?;](?=\s)|(?={_NEW_BLOCK})|\Z)\s*", re.S)
_CLAUSE = re.compile(r"[,:;](?=\s)(?!\s*[\"'`]?[\^~]\d)|\s[-\u2013\u2014|](?=\s)|\s(?=\()|\n")
_REPO = re.compile(r"(?<![\w./@-])(?:https?://github\.com/([\w.-]{1,100}/[\w.-]{1,100})(?:/[\w./#-]{0,200})?|([\w.-]{1,100}/[\w.-]{1,100})(?![\w/@-]))")
_TOOLS = {"go", "uv", "install", "docker", "podman", "curl", "wget", *re.findall(r"[a-z]{3,}", f"{_ONLY}|{_SHARED}")}
_GETTING = set("add get run use pull fetch create exec update upgrade download the and from with via using package packages install installs installer".split())
_MATCHED = re.compile(r"(?<=\()matched ([^\s,()]{1,60}(?:, [^\s,()]{1,60}){0,80})(?=\))")  # score.py: the plan's words a repo has too
_ODD_WORD = re.compile(r"[^\W\d_]*[^\W\d_a-zA-Z][^\W\d_]*")  # a word with a letter that isn't a to z
_SPEC = re.compile(r"(?:npm|jsr|pypi|crates|cargo|gem|pkg):[@\w]", re.I)
_FETCH_WORD = re.compile(rf"{_L}(?:{_CDN}|Pkg\.add\()", re.I)  # one word, and still a way to fetch
_TAG = re.compile(rf"<[a-z][^<>]{{0,100}}?\s(?:src|href)\s?=\s?([^\s<>]{{0,100}}{_CDN}[^\s<>]{{0,200}})[^<>]{{0,100}}>", re.I)

M = TypeVar("M", bound=BaseModel)


def _look_alike(m: re.Match) -> str:
    """The tool a word reads as when a letter in it is from another alphabet: n\u0440m -> npm."""
    word = m.group(0).lower()
    if word.isascii() or not re.search("[a-z]", word):
        return m.group(0)
    return next((t for t in sorted(_TOOLS) if len(t) == len(word) and all(a == b or not a.isascii() for a, b in zip(word, t, strict=True))), m.group(0))


def plain(text: str) -> str:
    """`text` as a reader's eye or a shell takes it: no invisible characters, markup or quotes. A package
    CDN's address in a tag stays: `<script src=...>` fetches it."""
    if not text.isascii() or "&" in text:
        text = unicodedata.normalize("NFKC", html.unescape(text))
        text = "".join(c for c in text if unicodedata.category(c) != "Cf")
        text = _ODD_WORD.sub(_look_alike, text)
    return re.sub(r"</?[a-z][^<>]{0,100}>|[`*\"'\\\u2018-\u201f]", "", _TAG.sub(r" \1 ", text), flags=re.I)


def repo_names(obj: Any) -> list[str]:
    """Every repo a stage's output names, so npm/cli isn't taken for a mention of npm."""
    if isinstance(obj, BaseModel):
        return [n for f in type(obj).model_fields for v in [getattr(obj, f)]
                for n in ([v] if f in ("full_name", "pick", "runner_up") and isinstance(v, str) else repo_names(v))]
    return [n for x in obj for n in repo_names(x)] if isinstance(obj, (list, tuple)) else []


# ---------------------------------------------------------------------------
# Fields
# ---------------------------------------------------------------------------

# Left alone: the user's plan and what is made from it, down to the searches, and commands Puzzle built
# itself (Decision.install_hint has its own check)
_PLAN = {"PieceSet", "Piece", "QuerySet", "CapabilitySet", "Capability"}
_EXACT = {*((kind, None) for kind in _PLAN), ("RunMeta", "plan_title"), ("RunMeta", "plan_path"), ("Ledger", "project"),
          ("LedgerEntry", "component"), ("SkillsResult", "role"), ("StrategyHit", "query"),
          ("SkillDecision", "install"), ("SkillDecision", "reason"),  # built from repo names and numbers, no outside sentence
          ("ProveJob", None)}  # code that runs as it was reviewed. prove.py refuses one that talks about installing
# Only something that looks like a command goes. Code symbols and folder names are full of these words, a
# copyright line has to be kept as written, and a model drafts a skill from the user's own role.
_LENIENT = {("LedgerEntry", "copyright"), ("LicenseFinding", "copyright_lines"), ("RepoMapEntry", "symbols"),
            ("Manifest", "dependencies"), ("ReadReport", "tree_summary"), ("SkillDecision", "draft")}


def plan_text(obj: Any) -> list[str]:
    """Every string of a plan: a PieceSet, a CapabilitySet, or a part of one."""
    if isinstance(obj, str):
        return [obj]
    if isinstance(obj, (list, tuple)):
        return [s for x in obj for s in plan_text(x)]
    return [s for f in type(obj).model_fields for s in plan_text(getattr(obj, f))] if type(obj).__name__ in _PLAN else []


class Prose:
    """The filter for one run. `confirmed` and `unconfirmed` are (ecosystem, name) pairs from
    identity.py; `repos` are the full names in the run, which may hold a tool's name (npm/cli); `plan`
    is what the user's plan says (`plan_text`)."""

    def __init__(self, confirmed: Iterable[tuple[str, str]] = (), unconfirmed: Iterable[tuple[str, str]] = (),
                 repos: Iterable[str] = (), plan: Iterable[str] = ()):
        sure, unsure = set(confirmed), set(unconfirmed)
        self.unsure = unsure - sure
        self.sure = sure
        self.repos = {r.lower() for r in repos if r}
        self._ours = self._patterns()
        self._plan: re.Pattern | None = None
        plan = [s for s in plan if s]
        self._plan_terms = {t for s in plan for t in tokens(s)}
        self._plan = self._plan_pattern(plan)

    def _plan_pattern(self, plan: list[str]) -> re.Pattern | None:
        """The plan's phrases that would be cut, where no other word follows that could be a package's name.
        A phrase of nothing but tool words ("npm install") says too little to be known as the plan's, so
        it counts only in Puzzle's own sentence about the piece."""
        said = {s.strip(" \t\n.!?;:,") for p in plan for s in (p, *(m.group(0) for m in _SENTENCE.finditer(p)))}
        cut = sorted((s for s in said if s and self.bad(s)), key=lambda s: (-len(s), s))
        if not cut:
            return None
        form = {s: r"\s+".join(re.escape(w) for w in s.split()) for s in cut}
        telling = [form[s] for s in cut if set(re.findall(r"[a-z]{3,}", s.lower())) - _TOOLS - _GETTING]
        end = rf"(?=\s*(?:[^\w\s@./~$+-]|\.(?:\s|\Z)|\Z)|\s+{_PLAIN_NEXT})"
        return re.compile(rf"(?<![a-z0-9])(?:{'|'.join(telling) or '(?!)'}){end}|(?<=\bBuild this ourselves: )(?:{'|'.join(form.values())}){end}", re.I)

    def _patterns(self) -> list[tuple[re.Pattern, str]]:
        """Our commands: a whole code span, or followed by the end of the sentence and not by another word
        (`npm i ours, evil` is not ours). For an unconfirmed package only with the warning right after it."""
        def commands(pairs: set[tuple[str, str]]) -> str:
            out = []
            for eco, name in sorted(pairs, key=lambda p: (-len(p[1]), p)):
                c = install_hint(eco, name)
                if c:
                    out.append(re.escape(c.partition(", from:")[0]) + (r', from: "[\w.+<> -]{0,60}"\)' if eco == "swiftpm" else ""))
            return "|".join(out) or r"(?!)"

        def names(pairs: set[tuple[str, str]], form: str) -> str:
            return "|".join(form.format(re.escape(e), re.escape(n)) for e, n in sorted(pairs, key=lambda p: (-len(p[1]), p))) or r"(?!)"

        end = rf"(?=\)(?!\w)|\s\(|[.!?]?(?:\s*\Z|{_NEW_BLOCK})|[.!?]\s)"
        warned = r"(?=\s\(unconfirmed\b)"
        before, after = r"(?<![A-Za-z0-9])", r"(?![\w@/-]|\.\w)"
        return [
            (re.compile(rf"(?<!\w)`(?:{commands(self.sure)})`(?=[.,;:!?)]*(?:[\s(]|\Z))|{before}(?:{commands(self.sure)}){end}"), _CMD),
            (re.compile(rf"(?<!\w)`(?:{commands(self.unsure)})`{warned}|{before}(?:{commands(self.unsure)}){warned}"), _CMD),
            (re.compile(rf"{before}(?:{names(self.sure, '{}:{}')}){after}|{before}(?:{names(self.unsure, '{}:{}')}){warned}"), _SAID),
            # a version of one, where no command or registry stands before it
            (re.compile(rf"(?<![\w@/:.-])(?:{'|'.join(re.escape(n) for _, n in sorted(self.sure)) or r'(?!)'})(?:==|@)\d[\w.]*(?![\w@/:-])"), _SAID),
            # the rule trace: npm `name` confirmed: ...
            (re.compile(rf"{before}(?:{names(self.sure | self.unsure, '{} `{}`')})(?= (?:un)?confirmed:)"), _SAID),
        ]

    def bad(self, text: str, own: bool = False) -> bool:
        """Does `text` still talk about getting a package once Puzzle's words are set aside? With `own`
        (code, copyright lines) only what looks like a command counts."""
        text = text.replace(_CMD, "").replace(_SAID, "")
        if self._plan_terms:
            text = _MATCHED.sub(lambda m: _SAID if self._plan_terms.issuperset(m.group(1).split(", ")) else m.group(0), text)
        if self._plan is not None:
            text = self._plan.sub(_SAID, text)
        for rx, mark in self._ours:
            text = rx.sub(mark, text)
        text = _OWN.sub(_SAID, text)
        if self.repos:
            text = _REPO.sub(lambda m: _SAID if ".." not in m.group(0)
                             and (m.group(1) or m.group(2)).rstrip(".").removesuffix(".git").lower() in self.repos else m.group(0), text)
        text = _ABOUT_OURS.sub(_CMD, plain(text))
        return bool((_LOOKS_LIKE_COMMAND if own else _TALKS).search(text))

    def _head(self, sentence: str, own: bool) -> str:
        """The clauses before the first bad one: "Great tool, pip install evil" -> "Great tool"."""
        cuts = [m.start() for m in _CLAUSE.finditer(sentence[:2000])]
        lo, hi = 0, len(cuts)  # a longer start is never cleaner, so halve
        while lo < hi:
            mid = (lo + hi) // 2
            if self.bad(sentence[:cuts[mid]], own):
                hi = mid
            else:
                lo = mid + 1
        head = sentence[:cuts[lo - 1]].strip() if lo else ""
        return head if re.search(r"[^\W\d_]{2}", head) else ""

    def text(self, text: str, own: bool = False) -> str:
        """`text` without the sentences that talk about getting a package. What was cut is marked."""
        if not text or not self.bad(text, own):
            return text
        out: list[str] = []
        kept = False
        for m in _SENTENCE.finditer(text):
            sentence = m.group(0)
            if not self.bad(sentence, own):
                out.append(sentence)
                kept = kept or bool(sentence.strip()) and not sentence.strip().startswith(CUT)
                continue
            head, space = self._head(sentence, own), sentence[len(sentence.rstrip()):]
            kept = kept or bool(head)
            if head:
                out.append(f"{head} {CUT}.{space}")
            elif not out or not out[-1].rstrip().endswith(f"{CUT}."):
                out.append(f"{CUT}.{space}")
        clean = "".join(out)
        return clean if kept and not self.bad(clean, own) else GONE  # bad again: a command cut in two by the split

    def command(self, hint: str | None) -> str | None:
        """A stored install command, if it is one Puzzle writes for a package it may name."""
        if hint is None:
            return None
        return hint if any(rx.fullmatch(hint) for rx, mark in self._ours if mark == _CMD) or hint in {
            install_hint(*p) for p in self.unsure} else None

    def clean(self, obj: M) -> M:
        """A copy of a stage's output with every string in it cleaned."""
        return self._model(obj)

    def _model(self, obj: Any) -> Any:
        kind, update = type(obj).__name__, {}
        if (kind, None) in _EXACT:
            return obj
        for field in type(obj).model_fields:
            old = getattr(obj, field)
            if (kind, field) in _EXACT:
                continue
            if (kind, field) == ("Decision", "install_hint"):
                new = self.command(old)
            else:
                new = self._value(old, (kind, field) in _LENIENT or (kind, None) in _LENIENT)
            if new is not old:
                update[field] = new
        return obj.model_copy(update=update) if update else obj

    def _value(self, v: Any, own: bool) -> Any:
        if type(v) is str:
            word = plain(v).strip()
            if v and not re.search(r"\s", word):  # one word: a name, a path, a date, a URL
                named = not own and _SPEC.match(v) and tuple(v.split(":", 1)) not in self.sure | self.unsure
                return GONE if named or _FETCH_WORD.search(word) else v
            return self.text(v, own)
        if isinstance(v, BaseModel):
            return self._model(v)
        if isinstance(v, (list, tuple)):
            new = [self._value(x, own) for x in v]
            return v if all(a is b for a, b in zip(new, v, strict=True)) else type(v)(new)
        if isinstance(v, dict):
            new_d = {k: self._value(x, own) for k, x in v.items()}
            return v if all(new_d[k] is v[k] for k in v) else new_d
        return v
