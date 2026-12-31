"""Whose package is it? Prove a registry name belongs to the repo before printing it.

A manifest name is not an install name: a monorepo's root is usually `"private": true`, and the
same word on npm is often a stranger's package (antvis/G6's root says `g6`; npm's `g6` is an
unrelated project and the real package is `@antv/g6`). Printing it sends people to someone
else's code, so every name goes through `identify`:

  confirmed    the registry page links back to this repo AND a public manifest in the repo
               declares the name, unless a verified build attestation names someone else's repo;
               or such an attestation says this repo built it.
               Either half of the first alone is only a claim: anyone can point `repository`
               at a famous repo, and anyone can write any name in a manifest.
  unconfirmed  a public manifest declares the name and the registry names no repo at all.
               Usable, but always shown with a warning.
  wrong        the registry points elsewhere, the name is private or unpublished, or the
               registry links here but nothing in the repo declares it. Never printed.
  unknown      the registry could not be asked. Shown as "not checked", never as confirmed.

`ECOSYSTEMS` is the one list of what is checked where. Swift packages install by the repo's own URL
and Go modules by path, so there is no registry name to steal.

The result is stored on the ReadReport (`identities`). Everything downstream takes names from
`primary` / `install_target` and nothing else; manifests are never consulted again.
"""

from __future__ import annotations

import json
import re
import urllib.parse
from collections.abc import Iterable
from typing import Any, NamedTuple

from .context import Context
from .depsdev import _norm, _related
from .manifests import MANIFEST_FILES, install_hint, parse_manifest, repo_url, valid_full_name, valid_package_name
from .models import (
    Decision,
    DecisionResult,
    Manifest,
    Mode,
    PackageIdentity,
    PackageStatus,
    PieceSet,
    ReadReport,
    ReadResult,
    Repo,
)
from .prose import Prose, plan_text, repo_names
from .repomap import excluded_dir

GITHUB_API = "https://api.github.com"
DEPS_DEV = "https://api.deps.dev/v3/systems"
DEPS_DEV_SYSTEM = {"pypi": "PYPI", "npm": "NPM", "cargo": "CARGO", "go": "GO"}


class Ecosystem(NamedTuple):
    """What Puzzle asks about packages here. What isn't asked is "not known", never "nothing found"."""

    registry: str
    page: bool = False  # the registry's page is read: whose package it is, its latest version, is it deprecated
    from_repo: bool = False  # installs from the repo itself, by its URL or path
    osv: str | None = None  # the name OSV lists its advisories under


ECOSYSTEMS = {
    "npm": Ecosystem("npm", page=True, osv="npm"),
    "pypi": Ecosystem("PyPI", page=True, osv="PyPI"),
    "cargo": Ecosystem("crates.io", page=True, osv="crates.io"),
    "go": Ecosystem("the Go module proxy", from_repo=True, osv="Go"),
    "swiftpm": Ecosystem("Swift Package Manager", from_repo=True, osv="SwiftURL"),
    "maven": Ecosystem("Maven Central"), "rubygems": Ecosystem("RubyGems"), "composer": Ecosystem("Packagist"),
    "nuget": Ecosystem("NuGet"), "pub": Ecosystem("pub.dev"), "hex": Ecosystem("Hex"), "cran": Ecosystem("CRAN"),
    "clojars": Ecosystem("Clojars"), "hackage": Ecosystem("Hackage"), "cpan": Ecosystem("CPAN"), "luarocks": Ecosystem("LuaRocks"),
}
REGISTRY = {eco: e.registry for eco, e in ECOSYSTEMS.items() if e.page}
NOT_CHECKED = {eco for eco, e in ECOSYSTEMS.items() if not (e.page or e.from_repo)}  # finding no name there proves nothing

# piece language -> package ecosystem
ECOSYSTEM_BY_LANGUAGE = {
    "python": "pypi", "javascript": "npm", "typescript": "npm", "js": "npm", "ts": "npm",
    "swift": "swiftpm", "objective-c": "swiftpm", "rust": "cargo", "go": "go", "ruby": "rubygems",
    "java": "maven", "kotlin": "maven", "scala": "maven", "groovy": "maven", "clojure": "clojars", "php": "composer",
    "c#": "nuget", "f#": "nuget", "visual basic .net": "nuget", "dart": "pub", "elixir": "hex", "erlang": "hex",
    "r": "cran", "haskell": "hackage", "perl": "cpan", "lua": "luarocks",
}

CONFIRMED, UNCONFIRMED = PackageStatus.CONFIRMED, PackageStatus.UNCONFIRMED
WRONG, UNKNOWN = PackageStatus.WRONG, PackageStatus.UNKNOWN


def _q(s: str) -> str:
    return urllib.parse.quote(s, safe="")


def registry_url(ecosystem: str, name: str) -> str | None:
    """The registry's own metadata for the current version."""
    return {
        "npm": f"https://registry.npmjs.org/{urllib.parse.quote(name, safe='@')}/latest",
        "pypi": f"https://pypi.org/pypi/{urllib.parse.quote(name)}/json",
        "cargo": f"https://crates.io/api/v1/crates/{urllib.parse.quote(name)}",
    }.get(ecosystem)


def normalize(ecosystem: str, name: str) -> str:
    """Names the registry treats as one package compare equal."""
    if ecosystem == "pypi":
        return re.sub(r"[-_.]+", "-", name).lower()
    if ecosystem == "cargo":
        return name.replace("_", "-").lower()
    return name


# ---------------------------------------------------------------------------
# Links
# ---------------------------------------------------------------------------

_FORGES = {"github.com", "gitlab.com", "bitbucket.org", "codeberg.org", "gitee.com", "git.sr.ht"}
_SHORTHAND = {"github": "github.com", "gitlab": "gitlab.com", "bitbucket": "bitbucket.org"}
_NOT_OWNERS = {"sponsors", "orgs", "topics", "features", "marketplace", "settings", "apps", "about", "collections",
               "users", "login", "search", "explore", "notifications"}


def repo_link(url: object) -> tuple[str, str] | None:
    """(host, "owner/name") when `url` points at a repo on a known forge, else None."""
    if isinstance(url, dict):
        url = url.get("url")
    if not isinstance(url, str) or not url.strip() or len(url) > 500:
        return None
    u = url.strip()
    m = re.match(r"^(?:(github|gitlab|bitbucket):)?([\w.-]+/[\w.-]+?)(?:\.git)?$", u)
    if m:
        host, path = _SHORTHAND.get(m.group(1) or "github", ""), m.group(2)
    else:
        u = re.sub(r"^git\+", "", u)
        u = re.sub(r"^(?:ssh://)?git@([\w.-]+)[:/]", r"https://\1/", u)
        try:
            parts = urllib.parse.urlsplit(u)
            host, path = (parts.hostname or "").lower().removeprefix("www."), parts.path
        except ValueError:
            return None
        if parts.scheme not in ("http", "https", "git", "ssh"):
            return None
    seg = [s for s in path.split("/") if s]
    if host not in _FORGES or len(seg) < 2:
        return None
    full = f"{seg[0]}/{seg[1].removesuffix('.git')}"
    if not valid_full_name(full) or seg[0].lower() in _NOT_OWNERS:
        return None
    return host, full


def _is_this_repo(ctx: Context, read: ReadReport, link: tuple[str, str]) -> bool | None:
    """Same GitHub repo id, so renames and case don't matter. None: GitHub couldn't say."""
    host, full = link
    if host != "github.com":
        return False
    try:
        rid = ctx.gh.resolve_id(full)
        if rid is None:  # a 404 (cached, so free to ask again) means no such repo; anything else is a failure
            resp = ctx.fetcher.request(f"{GITHUB_API}/repos/{full}", cache_kind="repo")
            return False if resp.status in (200, 404) else None  # 200: a private repo, so not the one that was read
    except Exception:  # noqa: BLE001 - offline or network trouble
        return None
    return rid == read.repo_id


def _match(ctx: Context, read: ReadReport, urls: Iterable[object]) -> tuple[str, str]:
    """("this" | "other" | "error" | "none", the repo named) for one group of links."""
    links = list(dict.fromkeys(x for x in (repo_link(u) for u in urls) if x))
    if not links:
        return "none", ""
    answers = [_is_this_repo(ctx, read, x) for x in links]
    for want, verdict in ((True, "this"), (None, "error"), (False, "other")):
        if want in answers:
            host, full = links[answers.index(want)]
            return verdict, f"{host}/{full}"
    return "none", ""


# ---------------------------------------------------------------------------
# What the registry and deps.dev say
# ---------------------------------------------------------------------------

_PYPI_SOURCE = re.compile(r"^(?:source(?: ?code)?|code|repo(?:sitory)?|git(?:hub)?|scm)$", re.I)
_PYPI_HOME = re.compile(r"^home ?page$", re.I)
_PYPI_ISSUES = re.compile(r"issue|bug|tracker", re.I)


def _registry_links(ecosystem: str, data: dict) -> tuple[str | None, list[list[object]]]:
    """(current version, groups of links). Groups go from most to least authoritative: the first
    group naming any repo decides, so a homepage can't overrule an explicit source link."""
    if ecosystem == "npm":
        bugs = data.get("bugs")
        return data.get("version"), [[data.get("repository")], [data.get("homepage")], [bugs]]
    if ecosystem == "pypi":
        info = data.get("info") or {}
        urls = {str(k): v for k, v in (info.get("project_urls") or {}).items()}
        return info.get("version"), [
            [v for k, v in urls.items() if _PYPI_SOURCE.match(k.strip())],
            [info.get("home_page"), *(v for k, v in urls.items() if _PYPI_HOME.match(k.strip()))],
            [v for k, v in urls.items() if _PYPI_ISSUES.search(k)],
            list(urls.values())]
    crate = data.get("crate") or {}
    return (crate.get("max_stable_version") or crate.get("newest_version")), [[crate.get("repository")],
                                                                           [crate.get("homepage")]]


_VERIFIED = re.compile(r"ATTESTATION")  # SLSA_ATTESTATION, PYPI_PUBLISH_ATTESTATION...; not UNVERIFIED_METADATA


def _deps_dev(ctx: Context, ecosystem: str, name: str, version: str | None) -> tuple[dict | None, bool]:
    """(deps.dev's record, is it of `version` itself?). When it lags behind the registry, the record is of
    the newest version it knows. {} when it knows nothing; None when it couldn't be asked."""
    base = f"{DEPS_DEV}/{DEPS_DEV_SYSTEM[ecosystem]}/packages/{_q(name)}"
    try:
        if version:
            resp = ctx.fetcher.request(f"{base}/versions/{_q(version)}", cache_kind="other")
            if resp.ok:
                return resp.json() or {}, True
            if resp.status != 404:
                return None, True
        resp = ctx.fetcher.request(base, cache_kind="other")
        if not resp.ok:
            return ({} if resp.status == 404 else None), True
        versions = (resp.json() or {}).get("versions") or []
        known = next((v for v in versions if v.get("isDefault")), versions[-1] if versions else {})
        known_version = (known.get("versionKey") or {}).get("version")
        if not known_version or known_version == version:
            return {}, True
        resp = ctx.fetcher.request(f"{base}/versions/{_q(known_version)}", cache_kind="other")
        return ((resp.json() or {}) if resp.ok else ({} if resp.status == 404 else None)), False
    except Exception:  # noqa: BLE001
        return None, True


def _provenance(ctx: Context, ecosystem: str, name: str, version: str | None, read: ReadReport
                ) -> tuple[tuple[str, str], bool]:
    """((verdict, repo) of verified build attestations, does deps.dev relate the package to this
    repo on the publisher's word alone). An attestation covers one version. The latest is what gets installed, so when
    only an older one is known, its attestation from this repo is "older": no proof. A stranger's still counts against."""
    if not (ctx.cfg.get_path("identity.attestations", True) and ctx.cfg.get_path("external.deps_dev", True)):
        return ("none", ""), False
    data, current = _deps_dev(ctx, ecosystem, name, version)
    if data is None:
        return ("error", ""), False
    signed = [a.get("sourceRepository") for a in [*(data.get("attestations") or []), *(data.get("slsaProvenances") or [])]
              if a.get("verified") is True]
    claimed = []
    for p in data.get("relatedProjects") or []:
        if p.get("relationType") != "SOURCE_REPO":
            continue
        url = "https://" + str((p.get("projectKey") or {}).get("id") or "")
        (signed if _VERIFIED.search(str(p.get("relationProvenance"))) else claimed).append(url)
    verdict = _match(ctx, read, signed)
    if not current:
        return (("older", verdict[1]) if verdict[0] == "this" else verdict), False
    return verdict, _match(ctx, read, claimed)[0] == "this"


# ---------------------------------------------------------------------------
# identify: one name
# ---------------------------------------------------------------------------


def _declaring(read: ReadReport, ecosystem: str, name: str) -> list[Manifest]:
    want = normalize(ecosystem, name)
    found = [m for m in read.manifests if m.ecosystem == ecosystem and m.package_name
             and normalize(ecosystem, m.package_name) == want]
    return sorted(found, key=lambda m: (m.path.count("/"), m.path))


def not_answered(i: PackageIdentity) -> bool:
    """Not known because someone didn't answer. The other way: the registry did, and the proof is on an older version."""
    return i.status == UNKNOWN and i.source == "none"


def identify(ctx: Context, ecosystem: str, name: str, read: ReadReport) -> PackageIdentity:
    """Does the package `name` belong to the repo in `read`? Never raises."""
    manifests = _declaring(read, ecosystem, name)
    public = next((m for m in manifests if m.private is False), None)
    version: str | None = None

    def result(status: PackageStatus, source: str, *evidence: str) -> PackageIdentity:
        return PackageIdentity(ecosystem=ecosystem, name=name, status=status, source=source, evidence=list(evidence),
                               manifest_path=public.path if public else None, version=str(version) if version else None)

    if not valid_package_name(ecosystem, name):
        return result(WRONG, "none", f"not a well-formed {ecosystem} name")
    if ecosystem == "swiftpm":
        if name == repo_url(read.full_name):
            return result(CONFIRMED, "repo url", "installs by this repo's own URL")
        return result(WRONG, "none", "not this repo's URL")
    if ecosystem == "go":
        link = repo_link("https://" + name)
        if link:
            same = _is_this_repo(ctx, read, link)
            if same is None:
                return result(UNKNOWN, "none", f"GitHub could not be asked about {link[1]}")
            return result(CONFIRMED, "repo url", "the module path is this repo's own") if same else \
                result(WRONG, "none", f"the module path is another repo's: {link[1]}")
        return result(UNCONFIRMED if public else WRONG, "manifest" if public else "none",
                      "custom module path, not looked up")
    registry = REGISTRY.get(ecosystem)
    if registry is None:
        return result(UNKNOWN, "none", f"{ecosystem} is not a registry Puzzle checks")
    if not ctx.cfg.get_path("identity.enabled", True):
        return result(UNKNOWN, "none", "identity.enabled is off")

    try:
        resp = ctx.fetcher.request(registry_url(ecosystem, name) or "", cache_kind="other")
        data = resp.json() if resp.ok else None
    except Exception as e:  # noqa: BLE001 - offline, bad JSON
        return result(UNKNOWN, "none", f"{registry} could not be asked ({type(e).__name__})")
    if resp.status == 404:
        return result(WRONG, "registry", f"not published on {registry}")
    if not isinstance(data, dict):
        return result(UNKNOWN, "none", f"{registry} answered HTTP {resp.status}")

    version, groups = _registry_links(ecosystem, data)
    link, where = next((m for m in (_match(ctx, read, g) for g in groups) if m[0] != "none"), ("none", ""))
    says = {"this": f"the {registry} page links to this repo", "none": f"the {registry} page names no repo",
            "other": f"the {registry} page points at {where}",
            "error": f"the {registry} page names {where}, which GitHub could not resolve"}[link]
    declares = (f"{public.path} declares it" if public else
                "only a private manifest declares it" if any(m.private for m in manifests) else
                "no public manifest in the repo declares it")
    (signed, builder), claimed = _provenance(ctx, ecosystem, name, version, read)
    if link == "this" and public:
        # Anyone can link to this repo, and the name may be one it declares but never published. A
        # signature can't be faked: a stranger's build wins over the page. The same owner's is fine
        # (numpy signs its wheels from numpy/numpy-release).
        host, owner = (builder.lower().split("/") + ["", ""])[:2]
        if signed == "other" and (host, owner) != ("github.com", read.full_name.split("/")[0].lower()):
            return result(WRONG, "attestation", f"a verified build attestation names {builder}", says, declares)
        if signed == "error":  # a check that failed rules nothing out
            return result(UNCONFIRMED, "registry+manifest", says, declares, "its signed build record could not be checked")
        return result(CONFIRMED, "registry+manifest", says, declares)
    if signed == "this":
        return result(CONFIRMED, "attestation", "a verified build attestation names this repo", says, declares)
    if signed == "other":
        return result(WRONG, "attestation", f"a verified build attestation names {builder}", says, declares)
    if link == "other":
        return result(WRONG, "registry", says, declares)
    older = ["an attestation names this repo, but for an older version than the latest"] if signed == "older" else []
    if older and not public:
        return result(UNKNOWN, "registry", says, declares, *older)
    if link == "error" or signed == "error" and not public:
        return result(UNKNOWN, "none", says, declares, *(["deps.dev could not be asked"] if signed == "error" else []))
    if public:  # the registry page names no repo
        if claimed:
            return result(CONFIRMED, "registry+manifest", "deps.dev relates it to this repo", declares)
        return result(UNCONFIRMED, "manifest", says, declares, *older)
    if not any(m.private for m in manifests) and any(m.private is None for m in manifests):
        return result(UNKNOWN, "none", says, "the manifest could not be re-read to see if it is private")
    return result(WRONG, "registry", says, declares)


# ---------------------------------------------------------------------------
# published_names: every name a repo might publish
# ---------------------------------------------------------------------------


def _at_root(i: PackageIdentity) -> bool:
    return bool(i.manifest_path) and "/" not in (i.manifest_path or "")


# sigma.js publishes "sigma", node-foo publishes "foo": the language in a repo name is not part of its name
_LANG_AFFIX = re.compile(r"^(?:node|python|py|rust|go)-(?=.)|(?<=.)[.-](?:js|ts|jsx|tsx|node|py|python|rs|rust)$", re.I)


def _same_name(read: ReadReport, package: str) -> bool:
    """Only picks which proven name is the main one, so a loose match can't let a wrong name in."""
    repo = read.full_name.rsplit("/", 1)[-1]
    return bool(_norm(package)) and _norm(package) in {_norm(repo), _norm(_LANG_AFFIX.sub("", repo))}


def _resembles(read: ReadReport, i: PackageIdentity) -> bool:
    """Is an unconfirmed name at least like the repo's? A package.json saying "server" or "my-app" is not
    evidence that npm's `server` is theirs. A Go path is custom by nature and always shown as unconfirmed."""
    owner, repo = read.full_name.split("/", 1)
    scope = i.name.split("/", 1)[0] if i.name.startswith("@") else ""
    return i.ecosystem == "go" or _related(i.name, [repo]) or bool(scope and _related(scope, [owner, repo]))


def _settle_private(ctx: Context, read: ReadReport) -> None:
    """Fill in `private` where it isn't known: Cargo values inherited from the workspace root, and
    runs saved before the flag existed (their manifests are re-read at the same commit)."""
    for i, m in enumerate(read.manifests):
        if m.private is not None or m.ecosystem not in REGISTRY:
            continue
        fresh: Manifest | None = m
        if read.head_sha:
            try:
                fresh = parse_manifest(m.path, ctx.gh.file_text(read.full_name, m.path, read.head_sha) or "")
            except Exception:  # noqa: BLE001
                fresh = None
        if fresh is not None and fresh.private is not None:
            read.manifests[i] = m.model_copy(update={"private": fresh.private})
        elif fresh is not None and m.ecosystem == "cargo":
            root = next((r for r in read.manifests if r.path == "Cargo.toml" and r.private is not None), None)
            if root is not None:
                read.manifests[i] = m.model_copy(update={"private": root.private})


def _workspace_paths(ctx: Context, read: ReadReport, ecosystem: str) -> list[str]:
    """Manifests deeper in the tree the read stage already fetched, likeliest main package first."""
    doc = ctx.db.get_document(read.repo_id, "tree")
    try:
        files = [str(f[0]) for f in json.loads((doc or {}).get("content") or "{}").get("files") or []]
    except (ValueError, TypeError, IndexError):
        return []
    skip = {str(d).lower() for d in ctx.cfg.get_path("identity.skip_dirs", None) or []}
    max_depth = int(ctx.cfg.get_path("identity.max_depth", 4))
    have = {m.path for m in read.manifests} | set(read.files_read)
    out = []
    for p in files:
        parts = p.split("/")
        if (MANIFEST_FILES.get(parts[-1]) == ecosystem and p not in have and len(parts) <= max_depth
                and not excluded_dir(p) and not skip & {d.lower() for d in parts[:-1]}):
            out.append(p)

    def rank(p: str) -> tuple:
        folder = p.rsplit("/", 2)[-2] if "/" in p else ""
        main = {"cli": 1, "core": 1, "lib": 1, "sdk": 1, "main": 1}
        return (0 if not folder or _same_name(read, folder) else main.get(folder.lower(), 2), p.count("/"), p)
    return sorted(out, key=rank)


def published_names(ctx: Context, read: ReadReport) -> list[PackageIdentity]:
    """Look up the names the repo may publish, stopping once its main package is proven.

    Per ecosystem: public names in the manifests already read, then workspace packages whose folder
    is named like the repo, then the repo's own name as a guess (only an attestation can prove
    it), then other workspace packages. Bounded by identity.max_lookups / max_manifests. Workspace
    manifests that are read are added to `read.manifests`: they are the evidence.
    """
    _settle_private(ctx, read)
    lookups = int(ctx.cfg.get_path("identity.max_lookups", 8))
    fetches = int(ctx.cfg.get_path("identity.max_manifests", 8))
    out: dict[tuple[str, str], PackageIdentity] = {}
    guesses: set[tuple[str, str]] = set()

    def check(eco: str, name: str | None) -> PackageIdentity | None:
        nonlocal lookups
        if not name or not valid_package_name(eco, name):
            return None
        key = (eco, normalize(eco, name))
        if key in guesses and any((eco, normalize(eco, m.package_name)) == key for m in public(eco)):
            guesses.discard(key)  # judged before the manifest that declares it was read
            out[key] = identify(ctx, eco, name, read)  # its registry page is cached
        if key not in out:
            if eco in REGISTRY:
                if lookups <= 0:
                    return None
                lookups -= 1
            out[key] = identify(ctx, eco, name, read)
        return out[key]

    def is_main(i: PackageIdentity | None) -> bool:
        return bool(i and i.status == CONFIRMED and (_at_root(i) or _same_name(read, i.name)))

    def public(eco: str) -> list[Manifest]:
        ms = [m for m in read.manifests if m.ecosystem == eco and m.package_name and not m.private]
        return sorted(ms, key=lambda m: (m.path.count("/"), m.path))

    def fetch(eco: str, path: str) -> Manifest | None:
        nonlocal fetches
        if fetches <= 0:
            return None
        fetches -= 1
        try:
            text = ctx.gh.file_text(read.full_name, path, read.head_sha)
        except Exception:  # noqa: BLE001
            return None
        m = parse_manifest(path, text or "")
        if m is None:
            return None
        ctx.db.put_document(read.repo_id, "manifest", path, text, "github:contents", sha=read.head_sha)
        read.manifests.append(m)
        _settle_private(ctx, read)
        return next(x for x in read.manifests if x.path == path)

    def down(eco: str) -> bool:  # don't keep asking a registry that isn't answering
        return any(i.ecosystem == eco and not_answered(i) for i in out.values())

    def settle(eco: str) -> None:
        for m in public(eco):
            if is_main(check(eco, m.package_name)) or down(eco):
                return
        paths = _workspace_paths(ctx, read, eco)
        likely = [p for p in paths if "/" not in p or _same_name(read, p.rsplit("/", 2)[-2])]
        for p in likely:
            m = fetch(eco, p)
            if m and not m.private and is_main(check(eco, m.package_name)):
                return
        if any(i.ecosystem == eco and i.status == UNCONFIRMED and _at_root(i) and _resembles(read, i) for i in out.values()):
            return  # the root names its package; the registry page just doesn't link back
        guess = read.full_name.split("/", 1)[-1].lower()
        if valid_package_name(eco, guess) and (eco, normalize(eco, guess)) not in out:
            guesses.add((eco, normalize(eco, guess)))
            if is_main(check(eco, guess)):
                return
        for p in paths:
            if p in likely:
                continue
            if fetches <= 0 or lookups <= 0 or down(eco):
                return
            m = fetch(eco, p)
            if m and not m.private and is_main(check(eco, m.package_name)):
                return

    if any(m.ecosystem == "swiftpm" for m in read.manifests):
        check("swiftpm", repo_url(read.full_name))
    for m in public("go")[:1]:
        check("go", m.package_name)
    repo = ctx.db.get_repo(read.repo_id)
    if repo and repo.language == "Go" and not public("go"):
        check("go", f"github.com/{read.full_name}")  # without a go.mod it installs by the repo's own path
    seen = [e for e in REGISTRY if any(m.ecosystem == e for m in read.manifests)]
    # ecosystems declared near the root first; ones that only appear deep in the tree matter only
    # when those proved nothing
    for eco in sorted(seen, key=lambda e: min(m.path.count("/") for m in read.manifests if m.ecosystem == e)):
        settle(eco)
    if not any(i.status == CONFIRMED for i in out.values()):
        for eco in REGISTRY:
            if eco not in seen and _workspace_paths(ctx, read, eco):
                settle(eco)
    # private names: looked up last, only so the record says why there is no install command
    for eco in seen:
        if not any(i.ecosystem == eco and i.status in (CONFIRMED, UNCONFIRMED) for i in out.values()):
            for m in read.manifests:
                if m.ecosystem == eco and m.private and "/" not in m.path:
                    guesses.discard((eco, normalize(eco, m.package_name or "")))
                    check(eco, m.package_name)
    # a guess nobody declared that turned out not to be theirs says nothing about the repo
    kept = [i for k, i in out.items() if k not in guesses or i.status in (CONFIRMED, UNKNOWN)]

    def place(i: PackageIdentity) -> tuple:  # shallowest manifest first, whatever order they were checked in
        path = i.manifest_path or min((m.path for m in read.manifests if m.ecosystem == i.ecosystem),
                                      key=lambda p: (p.count("/"), p), default="~")
        return path.count("/"), path
    return sorted(kept, key=place)


def attach(ctx: Context, read: ReadReport) -> None:
    """Check the repo's names and record the result: the only writer of identities/package_names."""
    read.identities = published_names(ctx, read)
    read.package_names = {eco: i.name for eco, i in primary(read).items()}


def ensure(ctx: Context, reads: ReadResult) -> bool:
    """Check reports saved before identities existed. True if anything was added."""
    old = [r for r in reads.reports if r.identities is None]
    for r in old:
        attach(ctx, r)
    return bool(old)


# ---------------------------------------------------------------------------
# What later stages may use
# ---------------------------------------------------------------------------


def usable(read: ReadReport | None) -> list[PackageIdentity]:
    """Names that may be printed: proven ones, and unconfirmed ones that resemble the repo."""
    return [i for i in (read.identities if read else None) or [] if valid_package_name(i.ecosystem, i.name)
            and (i.status == CONFIRMED or i.status == UNCONFIRMED and _resembles(read, i))]  # type: ignore[arg-type]


def primary(read: ReadReport | None) -> dict[str, PackageIdentity]:
    """ecosystem -> the package that stands for the repo: declared at the root, named like the
    repo, or the only one. Several with no obvious main one: no entry, a human chooses."""
    out: dict[str, PackageIdentity] = {}
    names = usable(read)
    for eco in dict.fromkeys(i.ecosystem for i in names):
        mine = [i for i in names if i.ecosystem == eco]
        main = [i for status in (CONFIRMED, UNCONFIRMED) for want_root in (True, False) for i in mine
                if i.status == status and (_at_root(i) if want_root else _same_name(read, i.name))]  # type: ignore[arg-type]
        if main or len(mine) == 1:
            out[eco] = (main or mine)[0]
    return out


def install_target(language: str | None, full_name: str | None, read: ReadReport | None) -> PackageIdentity | None:
    """The package to install for a piece in `language`, or None. Every install command, ledger
    package and report line comes from here."""
    if not valid_full_name(full_name):
        return None
    want = ECOSYSTEM_BY_LANGUAGE.get((language or "").lower())
    names = primary(read)
    if want in names:
        return names[want]
    others = sorted(names.values(), key=lambda i: i.status != CONFIRMED)  # stable: keeps manifest order
    if others:
        return others[0]
    if want == "go" and not any(i.ecosystem == "go" for i in (read.identities if read else None) or []):
        return PackageIdentity(ecosystem="go", name=f"github.com/{full_name}", status=CONFIRMED, source="repo url",
                               evidence=["installs from this repo's own path"])
    if want == "swiftpm" and read is None:
        return PackageIdentity(ecosystem="swiftpm", name=repo_url(full_name) or "", status=CONFIRMED,
                               source="repo url", evidence=["installs by this repo's own URL"])
    return None


def install_command(target: PackageIdentity | None, read: ReadReport | None = None) -> str | None:
    if target is None:
        return None
    version = next((m.version for m in (read.manifests if read else []) if m.ecosystem == "swiftpm" and m.version), None)
    return install_hint(target.ecosystem, target.name, version)


def unchecked_registry(language: str | None) -> str | None:
    """The registry packages in this language come from, when Puzzle can't ask it."""
    eco = ECOSYSTEM_BY_LANGUAGE.get((language or "").lower())
    return ECOSYSTEMS[eco].registry if eco in NOT_CHECKED else None


def not_vouched_for(language: str | None, full_name: str | None, read: ReadReport) -> str | None:
    """The question about installing this repo that nobody answered, or None when each one was: whose package it is,
    which version is the latest, is it deprecated, is it malware. Without them, "depend" is neither a yes nor a no."""
    if registry := unchecked_registry(language):
        return f"Puzzle can't check {registry}, where {language} packages come from"
    target = install_target(language, full_name, read)
    if target is not None:
        return None if f"{target.ecosystem}:{target.name}" in read.vulns_checked else "nobody checked its package for advisories"
    if usable(read) or any(i.status == UNKNOWN and not not_answered(i) for i in read.identities or []):
        return why_no_package(language, read)
    if (language or "").lower() not in ECOSYSTEM_BY_LANGUAGE:
        return ("GitHub names no language for it" if not language else f"Puzzle checks no registry for {language}") + \
            ", so where its packages would be isn't known"
    return None


def can_depend(language: str | None, full_name: str | None, read: ReadReport | None) -> bool:
    """Is there a proven package to depend on? One from a registry Puzzle doesn't check passes without a command:
    finding no name there says nothing."""
    return (install_target(language, full_name, read) is not None or bool(usable(read))
            or (read is not None and unchecked_registry(language) is not None))


def status_note(target: PackageIdentity | None) -> str | None:
    """The warning that goes next to an unconfirmed install command."""
    if target is None or target.status != UNCONFIRMED:
        return None
    if target.ecosystem == "go":
        return "unconfirmed: go.mod uses a custom module path that was not looked up; check it before installing"
    if target.source == "registry+manifest":
        return (f"unconfirmed: the {REGISTRY.get(target.ecosystem, target.ecosystem)} page links to this repo, but its signed build "
                "record could not be checked, so a look-alike can't be ruled out; open the page and check it before installing")
    return (f"unconfirmed: the {REGISTRY.get(target.ecosystem, target.ecosystem)} page names no source repo, only this "
            "repo's own manifest claims the name; open the page and check it before installing")


def why_no_package(language: str | None, read: ReadReport | None) -> str:
    """Why there is no install command. Never repeats an unproven name."""
    if read is None:
        return "the repo was not read, so its package was not checked"
    if read.identities is None:
        return "its package was not checked (this run was saved before package checks; rerun from read)"
    several = [i.name + (" (unconfirmed)" if i.status == UNCONFIRMED else "") for i in usable(read)]
    if several:
        return (f"it publishes several packages and Puzzle could not tell which is the main one. It found {', '.join(several[:6])}, "
                "but this is not a full list and the main one may be missing: look on the repo's own page")
    if registry := unchecked_registry(language):
        return f"Puzzle does not check {registry} packages: find the name on the repo's own page"
    unknown = sorted({REGISTRY.get(i.ecosystem, i.ecosystem) for i in read.identities if not_answered(i)})
    if unknown:
        return f"its package was not checked ({', '.join(unknown)} could not be asked); rerun from read"
    older = sorted({REGISTRY.get(i.ecosystem, i.ecosystem) for i in read.identities if i.status == UNKNOWN})
    if older:
        return (f"nothing proves that the latest version on {', '.join(older)} is this repo's: only an older version is signed as "
                "built here. Look for the install line on the repo's own page")
    named = sorted({REGISTRY.get(i.ecosystem, i.ecosystem) for i in read.identities})
    if named:
        return (f"no installable package was found for it: the name(s) it uses are private, unpublished, too general or "
                f"someone else's on {', '.join(named)}")
    return "no installable package was found for it"


def shown_install(decision: Decision, language: str | None, read: ReadReport | None) -> tuple[str | None, str | None]:
    """(command, note), worked out from the read evidence and not from what the decision stored."""
    if decision.mode != Mode.DEPEND:
        return None, None
    target = install_target(language, decision.pick, read)
    command = install_command(target, read)
    return (command, status_note(target)) if command else (None, why_no_package(language, read))


# ---------------------------------------------------------------------------
# What a person or agent reads
# ---------------------------------------------------------------------------


def prose_for(reads: Iterable[ReadReport], decisions: Iterable[Decision] = (), languages: dict[str, str | None] | None = None,
              repos: Iterable[str] = (), plan: Iterable[str] = ()) -> Prose:
    """The filter for text by others, knowing which packages this run has proven."""
    by_id = {r.repo_id: r for r in reads}
    found = [i for r in by_id.values() for i in usable(r)]
    names = [*repos, *(r.full_name for r in by_id.values())]
    for d in decisions:
        names += [d.pick or "", d.runner_up or ""]
        # a Go or Swift pick installs from the repo's own path without being read
        target = install_target((languages or {}).get(d.piece_id), d.pick, by_id.get(d.pick_repo_id or 0))
        if d.mode == Mode.DEPEND and target is not None:
            found.append(target)
    return Prose(((i.ecosystem, i.name) for i in found if i.status == CONFIRMED),
                 ((i.ecosystem, i.name) for i in found if i.status == UNCONFIRMED), names, plan)


def printable(decision: Decision, language: str | None, reads: dict[int, ReadReport], prose: Prose | None = None,
              plan: Iterable[str] = ()) -> Decision:
    """The decision as report, assembly plan and board may show it. The command is worked out again
    and prose is filtered (the rule trace quotes models and registries too), so an old or hand-edited
    decisions.json can't bring a name back."""
    read = reads.get(decision.pick_repo_id) if decision.pick_repo_id is not None else None
    command, note = shown_install(decision, language, read)
    shown = decision.model_copy(update={"install_hint": command, "install_note": note})
    return (prose or prose_for(reads.values(), [decision], {decision.piece_id: language}, plan=plan)).clean(shown)


def presentable(pieces: PieceSet, reads: ReadResult, decisions: DecisionResult, *rest: Any,
                repos: dict[int, Repo] | None = None) -> tuple[Any, ...]:
    """(pieces, reads, decisions, *rest, repos) with every string by others safe to show. Report, assembly
    plan and board start here, so none of those can carry a command Puzzle didn't write. The plan stays as it is."""
    languages = {p.id: p.language for p in pieces.pieces}
    prose = prose_for(reads.reports, decisions.decisions, languages,
                      [n for x in rest if x is not None for n in repo_names(x)] + [r.full_name for r in (repos or {}).values()], plan_text(pieces))
    by_id = {r.repo_id: r for r in reads.reports}
    shown = decisions.model_copy(update={"decisions": [printable(d, languages.get(d.piece_id), by_id, prose) for d in decisions.decisions]})
    return (pieces, prose.clean(reads), prose.clean(shown), *(x if x is None else prose.clean(x) for x in rest),
            {i: prose.clean(r) for i, r in (repos or {}).items()})
