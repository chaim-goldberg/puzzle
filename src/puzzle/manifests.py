"""Package manifests -> Manifest models, and install names per ecosystem.

Parsers never execute anything: TOML/JSON are parsed as data, setup.py and
Package.swift are read with regexes (running them would execute the repo's code).
"""

from __future__ import annotations

import configparser
import json
import re
import tomllib

from .licenses import license_from_name
from .models import Manifest

# file name -> ecosystem
MANIFEST_FILES = {
    "pyproject.toml": "pypi",
    "setup.cfg": "pypi",
    "setup.py": "pypi",
    "package.json": "npm",
    "Cargo.toml": "cargo",
    "go.mod": "go",
    "Package.swift": "swiftpm",
}

# OSV ecosystem names (https://ossf.github.io/osv-schema/#affectedpackage-field)
OSV_ECOSYSTEM = {"pypi": "PyPI", "npm": "npm", "cargo": "crates.io", "go": "Go", "swiftpm": "SwiftURL"}


def is_manifest_path(path: str) -> bool:
    return path.rsplit("/", 1)[-1] in MANIFEST_FILES


def _license_field(value) -> str | None:
    if value is None:
        return None
    if isinstance(value, dict):
        value = value.get("text") or value.get("type") or (f"file:{value['file']}" if value.get("file") else None)
    if isinstance(value, list):
        value = " OR ".join(str(v.get("type") if isinstance(v, dict) else v) for v in value)
    return str(value).strip()[:120] or None


def _classifier_license(classifiers: list[str]) -> str | None:
    lic = [c.split("::")[-1].strip() for c in classifiers or [] if c.startswith("License ::")]
    return " OR ".join(lic) if lic else None


def _dep_names(deps) -> list[str]:
    """Dependency specs -> bare names ("numpy>=1.2; python_version>'3'" -> numpy)."""
    out = []
    if isinstance(deps, dict):
        deps = list(deps.keys())
    for d in deps or []:
        if not isinstance(d, str):
            continue
        m = re.match(r"\s*([A-Za-z0-9][A-Za-z0-9._\-]*)", d)
        if m and m.group(1).lower() != "python" and m.group(1) not in out:
            out.append(m.group(1))
    return out


def _never_published(classifiers) -> bool:
    """PyPI refuses uploads carrying a "Private :: ..." classifier."""
    return any(str(c).strip().lower().startswith("private ::") for c in classifiers or [])


def parse_pyproject(text: str, path: str = "pyproject.toml") -> Manifest | None:
    data = tomllib.loads(text)
    proj = data.get("project") or {}
    poetry = (data.get("tool") or {}).get("poetry") or {}
    name = proj.get("name") or poetry.get("name")
    if not name and not proj and not poetry:
        return None  # build-config-only pyproject (black/ruff settings): not a package
    lic = _license_field(proj.get("license")) or _license_field(poetry.get("license"))
    if not lic:
        lic = _classifier_license(proj.get("classifiers") or poetry.get("classifiers") or [])
    deps = _dep_names(proj.get("dependencies")) or _dep_names(poetry.get("dependencies"))
    version = proj.get("version") or poetry.get("version")
    uv = (data.get("tool") or {}).get("uv") or {}
    private = (_never_published(proj.get("classifiers") or poetry.get("classifiers"))
               or uv.get("package") is False or poetry.get("package-mode") is False)
    return Manifest(path=path, ecosystem="pypi", package_name=name, version=str(version) if version else None,
                    dependencies=deps, license_field=lic, private=private)


def parse_setup_cfg(text: str, path: str = "setup.cfg") -> Manifest | None:
    cp = configparser.ConfigParser(interpolation=None)
    try:
        cp.read_string(text)
    except configparser.Error:
        return None
    if not cp.has_section("metadata"):
        return None
    md = cp["metadata"]
    deps = []
    if cp.has_section("options"):
        deps = _dep_names([ln for ln in cp["options"].get("install_requires", "").splitlines() if ln.strip()])
    lic = md.get("license") or _classifier_license(md.get("classifiers", "").splitlines())
    version = md.get("version")
    if version and version.startswith(("attr:", "file:")):
        version = None
    return Manifest(path=path, ecosystem="pypi", package_name=md.get("name"), version=version,
                    dependencies=deps, license_field=(lic or "").strip() or None,
                    private=_never_published(md.get("classifiers", "").splitlines()))


def _kw(text: str, key: str) -> str | None:
    m = re.search(rf"\b{key}\s*=\s*(['\"])(.+?)\1", text)
    return m.group(2) if m else None


def parse_setup_py(text: str, path: str = "setup.py") -> Manifest | None:
    if "setup(" not in text and "setuptools" not in text:
        return None
    deps: list[str] = []
    m = re.search(r"install_requires\s*=\s*\[(.*?)\]", text, re.S)
    if m:
        deps = _dep_names(re.findall(r"['\"]([^'\"]+)['\"]", m.group(1)))
    lic = _kw(text, "license")
    if not lic:
        lic = _classifier_license(re.findall(r"['\"](License ::[^'\"]+)['\"]", text))
    name = _kw(text, "name")
    if not (name or deps or lic):
        return None  # a bare setup() shim: metadata lives in pyproject.toml/setup.cfg
    return Manifest(path=path, ecosystem="pypi", package_name=name, version=_kw(text, "version"),
                    dependencies=deps, license_field=lic,
                    private=_never_published(re.findall(r"['\"](Private ::[^'\"]+)['\"]", text, re.I)))


def parse_package_json(text: str, path: str = "package.json") -> Manifest | None:
    data = json.loads(text)
    if not isinstance(data, dict):
        return None
    lic = _license_field(data.get("license") or data.get("licenses"))
    deps = list((data.get("dependencies") or {}).keys()) + list((data.get("peerDependencies") or {}).keys())
    name = data.get("name")
    # a "private": true package keeps its name here; identity.py never uses it as an install name
    return Manifest(path=path, ecosystem="npm", package_name=name, version=data.get("version"),
                    dependencies=deps[:40], license_field=lic, private=bool(data.get("private")))


def _cargo_private(pkg: dict) -> bool | None:
    """`publish = false` or `publish = []`; None when the value is inherited from the workspace root."""
    publish = pkg.get("publish", True)
    if isinstance(publish, dict):
        return None
    return publish is False or publish == []


def parse_cargo(text: str, path: str = "Cargo.toml") -> Manifest | None:
    data = tomllib.loads(text)
    pkg = data.get("package") or {}
    if not pkg:
        ws = data.get("workspace") or {}
        if ws:
            pkg = ws.get("package") or {}
            return Manifest(path=path, ecosystem="cargo", package_name=None,
                            version=pkg.get("version") if isinstance(pkg.get("version"), str) else None,
                            dependencies=list((ws.get("dependencies") or {}).keys())[:40],
                            license_field=pkg.get("license") if isinstance(pkg.get("license"), str) else None,
                            private=_cargo_private(pkg))
        return None
    lic = pkg.get("license") if isinstance(pkg.get("license"), str) else None
    if not lic and isinstance(pkg.get("license-file"), str):
        lic = f"file:{pkg['license-file']}"
    version = pkg.get("version") if isinstance(pkg.get("version"), str) else None
    return Manifest(path=path, ecosystem="cargo", package_name=pkg.get("name"), version=version,
                    dependencies=list((data.get("dependencies") or {}).keys())[:40], license_field=lic,
                    private=_cargo_private(pkg))


def parse_go_mod(text: str, path: str = "go.mod") -> Manifest | None:
    m = re.search(r"^module\s+(\S+)", text, re.M)
    if not m:
        return None
    deps = re.findall(r"^\s*([a-z0-9][\w.\-]*\.[a-z]{2,}/\S+)\s+v[\w.\-+]+", text, re.M)
    return Manifest(path=path, ecosystem="go", package_name=m.group(1).strip('"'),
                    dependencies=[d for d in dict.fromkeys(deps)][:40], private=False)


def parse_package_swift(text: str, path: str = "Package.swift") -> Manifest | None:
    m = re.search(r"Package\s*\(\s*name\s*:\s*\"([^\"]+)\"", text)
    if not m:
        return None
    deps = re.findall(r"\.package\s*\([^)]*?url\s*:\s*\"([^\"]+)\"", text, re.S)
    deps += [f"path:{p}" for p in re.findall(r"\.package\s*\(\s*path\s*:\s*\"([^\"]+)\"", text)]
    return Manifest(path=path, ecosystem="swiftpm", package_name=m.group(1), dependencies=deps[:40], private=False)


_PARSERS = {
    "pyproject.toml": parse_pyproject,
    "setup.cfg": parse_setup_cfg,
    "setup.py": parse_setup_py,
    "package.json": parse_package_json,
    "Cargo.toml": parse_cargo,
    "go.mod": parse_go_mod,
    "Package.swift": parse_package_swift,
}


def parse_manifest(path: str, text: str) -> Manifest | None:
    """Parse any known manifest. Returns None if unknown or unparseable (never raises)."""
    fn = _PARSERS.get(path.rsplit("/", 1)[-1])
    if not fn or not text:
        return None
    try:
        return fn(text, path)
    except Exception:
        return None


def manifest_license(manifests: list[Manifest]) -> tuple[str | None, Manifest | None]:
    """First manifest license field that maps to SPDX (root manifests first)."""
    for m in sorted(manifests, key=lambda m: m.path.count("/")):
        if m.license_field and not m.license_field.startswith("file:"):
            spdx = license_from_name(m.license_field)
            if spdx:
                return spdx, m
    return None, None


# Install names come from files in someone else's repo and end up in shell commands
# (ASSEMBLY.md: `uv add <name>`), so each must match its registry's name grammar exactly.
_NAME_RULES = {
    "pypi": re.compile(r"^[A-Za-z0-9]([A-Za-z0-9._-]*[A-Za-z0-9])?$"),  # PEP 508 name
    # capitals: banned for new names, but old ones such as JSONStream still install
    "npm": re.compile(r"^(@[a-z0-9-~][a-z0-9-._~]*/)?[A-Za-z0-9-~][A-Za-z0-9-._~]*$"),
    "cargo": re.compile(r"^[A-Za-z0-9_-]+$"),
    # Go module path: host with a dot, then path elements; no shell metacharacters
    "go": re.compile(r"^[a-z0-9][a-z0-9.-]*\.[a-z]{2,}(/[A-Za-z0-9_.-]+)+$"),
    "rubygems": re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$"),
    "maven": re.compile(r"^[A-Za-z0-9_.-]+(:[A-Za-z0-9_.-]+){1,2}$"),
}
_FULL_NAME = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")
_MAX_NAME = 214  # npm's limit; generous for the others


def valid_full_name(full_name: str | None) -> bool:
    return bool(full_name) and bool(_FULL_NAME.match(full_name or "")) and ".." not in (full_name or "")


def repo_url(full_name: str) -> str | None:
    """https://github.com/<owner>/<repo>, only for a well-formed full_name."""
    return f"https://github.com/{full_name}" if valid_full_name(full_name) else None


def valid_package_name(ecosystem: str, name: str | None) -> bool:
    """True if `name` is a well-formed install name for `ecosystem` (safe to put in a command).

    swiftpm installs by URL: only the repo's own https://github.com/<owner>/<repo> passes."""
    if not name or len(name) > _MAX_NAME:
        return False
    if ecosystem == "swiftpm":
        return name.startswith("https://github.com/") and valid_full_name(name[len("https://github.com/"):])
    rule = _NAME_RULES.get(ecosystem)
    if rule is None:
        return bool(re.match(r"^[A-Za-z0-9@][A-Za-z0-9@/._:-]*$", name))
    return bool(rule.match(name))


def invalid_package_names(manifests: list[Manifest]) -> list[tuple[str, str]]:
    """(ecosystem, manifest path) for every manifest whose package name fails validation."""
    return [(m.ecosystem, m.path) for m in manifests
            if m.package_name and m.ecosystem != "swiftpm" and not valid_package_name(m.ecosystem, m.package_name)]


def install_hint(ecosystem: str, name: str, version: str | None = None) -> str | None:
    """The command (or manifest line) that installs `name`. The only place install commands are
    built; callers take the name from identity.py, which proves whose package it is."""
    if not valid_package_name(ecosystem, name):
        return None
    if ecosystem == "swiftpm":
        if not version or not re.fullmatch(r"v?[0-9A-Za-z][0-9A-Za-z.+-]{0,40}", version):
            version = "<latest release tag>"
        return f'.package(url: "{name}", from: "{version}")'
    return {
        "pypi": f"uv add {name}",
        "npm": f"npm i {name}",
        "cargo": f"cargo add {name}",
        "go": f"go get {name}",
    }.get(ecosystem)
