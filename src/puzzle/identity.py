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

npm, PyPI and crates.io are checked. Swift packages install by the repo's own URL and Go modules
by path, so there is no registry name to steal. Maven, RubyGems and the rest are not checked.

The result is stored on the ReadReport (`identities`). Everything downstream takes names from
`primary` / `install_target` and nothing else; manifests are never consulted again.
"""

from __future__ import annotations

import html
import json
import re
import unicodedata
import urllib.parse
from collections.abc import Iterable

from .context import Context
from .depsdev import _norm, _related
from .manifests import MANIFEST_FILES, install_hint, parse_manifest, repo_url, valid_full_name, valid_package_name
from .models import Decision, Manifest, Mode, PackageIdentity, PackageStatus, ReadReport, ReadResult
from .repomap import excluded_dir

GITHUB_API = "https://api.github.com"
DEPS_DEV = "https://api.deps.dev/v3/systems"
DEPS_DEV_SYSTEM = {"pypi": "PYPI", "npm": "NPM", "cargo": "CARGO", "go": "GO"}
REGISTRY = {"npm": "npm", "pypi": "PyPI", "cargo": "crates.io"}  # the ones we check, by display name
PARSED = {"pypi", "npm", "cargo", "go", "swiftpm"}  # ecosystems whose manifests the read stage understands
NOT_CHECKED = {"rubygems", "maven"}  # installable, but no manifest parser: absence proves nothing

# piece language -> package ecosystem
ECOSYSTEM_BY_LANGUAGE = {
    "python": "pypi", "javascript": "npm", "typescript": "npm", "js": "npm", "ts": "npm",
    "swift": "swiftpm", "objective-c": "swiftpm", "rust": "cargo", "go": "go", "ruby": "rubygems",
    "java": "maven", "kotlin": "maven",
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
            return False if resp.status == 404 else None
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


def _deps_dev(ctx: Context, ecosystem: str, name: str, version: str | None) -> dict | None:
    """deps.dev's record of the current version, or of its newest known one when it lags behind
    the registry. {} when it knows nothing; None when it couldn't be asked."""
    base = f"{DEPS_DEV}/{DEPS_DEV_SYSTEM[ecosystem]}/packages/{_q(name)}"
    try:
        if version:
            resp = ctx.fetcher.request(f"{base}/versions/{_q(version)}", cache_kind="other")
            if resp.ok:
                return resp.json() or {}
            if resp.status != 404:
                return None
        resp = ctx.fetcher.request(base, cache_kind="other")
        if not resp.ok:
            return {} if resp.status == 404 else None
        versions = (resp.json() or {}).get("versions") or []
        known = next((v for v in versions if v.get("isDefault")), versions[-1] if versions else {})
        known_version = (known.get("versionKey") or {}).get("version")
        if not known_version or known_version == version:
            return {}
        resp = ctx.fetcher.request(f"{base}/versions/{_q(known_version)}", cache_kind="other")
        return (resp.json() or {}) if resp.ok else ({} if resp.status == 404 else None)
    except Exception:  # noqa: BLE001
        return None


def _provenance(ctx: Context, ecosystem: str, name: str, version: str | None, read: ReadReport
                ) -> tuple[tuple[str, str], bool]:
    """((verdict, repo) of verified build attestations, does deps.dev relate the package to this
    repo on the publisher's word alone)."""
    if not (ctx.cfg.get_path("identity.attestations", True) and ctx.cfg.get_path("external.deps_dev", True)):
        return ("none", ""), False
    data = _deps_dev(ctx, ecosystem, name, version)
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
    return _match(ctx, read, signed), _match(ctx, read, claimed)[0] == "this"


# ---------------------------------------------------------------------------
# identify: one name
# ---------------------------------------------------------------------------


def _declaring(read: ReadReport, ecosystem: str, name: str) -> list[Manifest]:
    want = normalize(ecosystem, name)
    found = [m for m in read.manifests if m.ecosystem == ecosystem and m.package_name
             and normalize(ecosystem, m.package_name) == want]
    return sorted(found, key=lambda m: (m.path.count("/"), m.path))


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
        if signed == "other" and builder.split("/")[1].lower() != read.full_name.split("/")[0].lower():
            return result(WRONG, "attestation", f"a verified build attestation names {builder}", says, declares)
        return result(CONFIRMED, "registry+manifest", says, declares,
                      *(["its signed build record could not be checked"] if signed == "error" else []))
    if signed == "this":
        return result(CONFIRMED, "attestation", "a verified build attestation names this repo", says, declares)
    if signed == "other":
        return result(WRONG, "attestation", f"a verified build attestation names {builder}", says, declares)
    if link == "other":
        return result(WRONG, "registry", says, declares)
    if link == "error" or signed == "error" and not public:
        return result(UNKNOWN, "none", says, declares, *(["deps.dev could not be asked"] if signed == "error" else []))
    if public:  # the registry page names no repo
        if claimed:
            return result(CONFIRMED, "registry+manifest", "deps.dev relates it to this repo", declares)
        return result(UNCONFIRMED, "manifest", says, declares)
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
        return any(i.ecosystem == eco and i.status == UNKNOWN for i in out.values())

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
        if any(i.ecosystem == eco and i.status == UNCONFIRMED and _at_root(i) for i in out.values()):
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
    """Names that may be printed. An unconfirmed name buried in a subfolder must at least resemble
    the repo: `server/package.json` saying "server" is not evidence that npm's `server` is theirs."""
    out = []
    for i in (read.identities if read else None) or []:
        if not valid_package_name(i.ecosystem, i.name):
            continue
        if i.status == UNCONFIRMED:
            owner, repo = read.full_name.split("/", 1)
            scope = i.name.split("/", 1)[0] if i.name.startswith("@") else ""
            if not (_at_root(i) or i.ecosystem == "go" or _related(i.name, [repo]) or (scope and _related(scope, [owner, repo]))):
                continue
        if i.status in (CONFIRMED, UNCONFIRMED):
            out.append(i)
    return out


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


def can_depend(language: str | None, full_name: str | None, read: ReadReport | None) -> bool:
    """Is there a proven package to depend on? RubyGems and Maven pass without a command: their
    manifests aren't parsed, so finding no name says nothing."""
    return (install_target(language, full_name, read) is not None or bool(usable(read))
            or (read is not None and ECOSYSTEM_BY_LANGUAGE.get((language or "").lower()) in NOT_CHECKED))


def status_note(target: PackageIdentity | None) -> str | None:
    """The warning that goes next to an unconfirmed install command."""
    if target is None or target.status != UNCONFIRMED:
        return None
    if target.ecosystem == "go":
        return "unconfirmed: go.mod uses a custom module path that was not looked up; check it before installing"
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
        return (f"it publishes several packages and none is clearly the main one ({', '.join(several[:6])}"
                + (", ..." if len(several) > 6 else "") + "): choose the one you need")
    eco = ECOSYSTEM_BY_LANGUAGE.get((language or "").lower())
    if eco in NOT_CHECKED:
        return f"Puzzle does not check {eco} packages: find the name on the repo's own page"
    unknown = sorted({REGISTRY.get(i.ecosystem, i.ecosystem) for i in read.identities if i.status == UNKNOWN})
    if unknown:
        return f"its package was not checked ({', '.join(unknown)} could not be asked); rerun from read"
    named = sorted({REGISTRY.get(i.ecosystem, i.ecosystem) for i in read.identities})
    if named:
        return (f"no installable package was found for it: the name(s) it uses are private, unpublished or "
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
# Text written by a model, a registry or a repo's owner
# ---------------------------------------------------------------------------

# Listing the ways to spell a bad command never ends (quotes, flags, aliases, a second package), so
# this looks for the good ones: the exact commands Puzzle writes for proven names. A sentence with
# any other sign of an install is dropped whole. That can cost a harmless sentence; the real
# command is always shown on its own line anyway.
_FLAGS = r"(?:\s+-\S{1,80}(?:\s+(?!-)\S{1,80})?){0,12}?"  # options before the verb; bounded, or hostile text hangs it
_INSTALL = re.compile(
    r"(?<![a-z0-9])(?:"
    # runners fetch whatever word comes next
    r"(?:npx|pnpx|bunx|uvx)"
    rf"|(?:npm|pnpm|yarn|bun|deno|pip[\d.]*|pipx|uv|poetry|pdm|rye|pixi|hatch|conda|mamba|micromamba|cargo|gem|bundle"
    rf"|brew|apt|apt-get|dnf|pacman|apk|choco|scoop|winget|composer|nuget|dotnet|luarocks|cpan){_FLAGS}"
    rf"(?:\s+(?:global|pip|tool|dep|self){_FLAGS})?\s+(?:i|in|ins|inst|install|add|exec|x|dlx|create|init|binstall|tap|get|inject)"
    r"|(?:uv|pipx|deno|pixi|hatch)\s+run"
    rf"|(?:docker|podman){_FLAGS}(?:\s+image)?\s+(?:run|pull)"
    r"|go\s+(?:-\S{1,80}\s+){0,6}(?:get|install|run)"
    r")(?![a-z0-9-])(?!\s*[.!?)]+(?:\s|\Z)|\W*\Z)"  # "not a plain npm install." names nothing
    r"|(?<![a-z0-9])(?:curl|wget)\s[^|]{1,300}\|\s*(?:sudo\s+)?(?:ba|z|da)?sh(?![a-z0-9])"
    r"|(?<![a-z0-9])(?:npm|jsr|pypi|crates|cargo|gem):[@a-z0-9]"  # registry spec: npm:evil
    r"|\.package\s*\(", re.I)
_SENTENCE = re.compile(r"(?:`[^`\n]*`|.)+?(?:[.!?;](?=\s)|\Z)\s*", re.S)
_WITHHELD = "[sentence removed: it held an install command Puzzle did not write]"


def _plain(text: str) -> str:
    """`text` as a reader's eye or shell takes it: no invisible characters, markup or quotes."""
    text = unicodedata.normalize("NFKC", html.unescape(text))
    text = "".join(c for c in text if unicodedata.category(c) != "Cf")
    return re.sub(r"</?\w[^<>]{0,100}>|[`*\"'\\\u2018-\u201f]", "", text)


def _ours(allowed: Iterable[tuple[str, str]]) -> re.Pattern | None:
    """What Puzzle itself writes about these packages: `npm:name` anywhere, and its exact install
    command when nothing follows but the end of the code span or sentence (`npm i ours theirs` is not ours)."""
    names, commands = [], []
    for eco, name in sorted(allowed, key=lambda p: -len(p[1])):
        names.append(re.escape(f"{eco}:{name}"))
        command = install_hint(eco, name)
        if command:
            commands.append(re.escape(command.partition(", from:")[0]) + (r', from: "[\w.+<> -]*"\)' if eco == "swiftpm" else ""))
    if not names:
        return None
    return re.compile(rf"(?<![A-Za-z0-9])(?:(?:{'|'.join(names)})(?![\w@/-]|\.\w)"
                      rf"|(?:{'|'.join(commands) or '(?!)'})(?=[`),;:]|\s\(|[.!?](?:\s|\Z)|\s*\Z))")


def scrub(text: str, allowed: set[tuple[str, str]]) -> str:
    """Drop every sentence holding an install command, except the ones Puzzle writes itself for the
    proven `allowed` packages ((ecosystem, name) pairs). For text by an LLM (it reads READMEs and
    can repeat them), a registry or a repo's owner. A package merely mentioned in prose stays."""
    ours = _ours(allowed)

    def bad(part: str) -> bool:
        return bool(_INSTALL.search(_plain(ours.sub(" ", part) if ours else part)))

    if not bad(text):
        return text
    out: list[str] = []
    for m in _SENTENCE.finditer(text):
        sentence = m.group(0)
        if not bad(sentence):
            out.append(sentence)
        elif not out or not out[-1].startswith(_WITHHELD):
            out.append(_WITHHELD + sentence[len(sentence.rstrip()):])
    kept = "".join(out)
    return _WITHHELD if bad(kept) else kept  # a command cut in two by the sentence split


def printable(decision: Decision, language: str | None, reads: dict[int, ReadReport]) -> Decision:
    """The decision as report, assembly plan and board may show it. The command is worked out again
    and prose is scrubbed (the rule trace quotes models and registries too), so an old or hand-edited
    decisions.json can't bring a name back."""
    read = reads.get(decision.pick_repo_id) if decision.pick_repo_id is not None else None
    command, note = shown_install(decision, language, read)
    proven = {(i.ecosystem, i.name) for r in reads.values() for i in usable(r)}
    target = install_target(language, decision.pick, read)
    if target is not None:  # a Go or Swift pick installs from the repo's own path without being read
        proven.add((target.ecosystem, target.name))
    return decision.model_copy(update={"install_hint": command, "install_note": note,
                                       "reason": scrub(decision.reason, proven),
                                       "risks": [scrub(r, proven) for r in decision.risks],
                                       "rule_trace": [t.model_copy(update={"effect": scrub(t.effect, proven)})
                                                      for t in decision.rule_trace]})
