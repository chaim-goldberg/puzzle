"""File trees and repo maps.

- `classify_tree`: counts, source size by language, top-level summary, entry
  points, manifests and license/notice files, from GitHub's recursive tree
  (no clone needed).
- `rank_files`: which source files are most worth mapping for a piece.
- `file_symbols`: aider-style signatures (classes, functions, methods) per file,
  with tree-sitter when its grammar wheel is installed, else a regex fallback.

Nothing here executes repository code; files are only read as text.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import PurePosixPath

from .licenses import is_license_path, is_notice_path
from .manifests import is_manifest_path

# extension -> language
SOURCE_EXT = {
    ".py": "python", ".pyx": "python", ".js": "javascript", ".mjs": "javascript", ".cjs": "javascript",
    ".jsx": "javascript", ".ts": "typescript", ".tsx": "tsx", ".mts": "typescript", ".cts": "typescript",
    ".swift": "swift", ".go": "go", ".rs": "rust", ".java": "java", ".kt": "kotlin", ".kts": "kotlin",
    ".c": "c", ".h": "c", ".cc": "cpp", ".cpp": "cpp", ".cxx": "cpp", ".hpp": "cpp", ".hh": "cpp", ".hxx": "cpp",
    ".m": "objc", ".mm": "objc", ".rb": "ruby", ".php": "php", ".cs": "csharp", ".scala": "scala",
    ".dart": "dart", ".lua": "lua", ".zig": "zig", ".ex": "elixir", ".exs": "elixir", ".jl": "julia",
    ".r": "r", ".R": "r", ".vue": "vue", ".svelte": "svelte",
}

# directories that are not the library itself
TEST_DIRS = {"test", "tests", "__tests__", "spec", "specs", "testing", "testdata", "test_data", "fixtures",
             "e2e", "integration_tests", "unittests", "unit_tests", "fuzz", "fuzzing"}
DOC_DIRS = {"doc", "docs", "documentation", "site", "website", "man"}
EXAMPLE_DIRS = {"example", "examples", "sample", "samples", "demo", "demos", "playground", "tutorial",
                "tutorials", "notebooks"}
VENDOR_DIRS = {"vendor", "vendors", "vendored", "third_party", "thirdparty", "third-party", "3rdparty",
               "external", "extern", "deps", "node_modules", "bower_components", "pods", "carthage",
               "_vendor", "contrib"}
BUILD_DIRS = {"dist", "build", "out", "target", "lib-cov", "coverage", ".build", "bin", "obj", "__pycache__",
              ".venv", "venv", "site-packages", ".tox", ".next", ".nuxt"}
MISC_DIRS = {".github", ".gitlab", ".circleci", ".vscode", ".idea", "benchmarks", "benchmark", "bench",
             "scripts", "tools", "ci", ".devcontainer", "assets", "static", "images", "img", "media", "benches"}
EXCLUDED_DIRS = TEST_DIRS | DOC_DIRS | EXAMPLE_DIRS | VENDOR_DIRS | BUILD_DIRS | MISC_DIRS

TEST_FILE = re.compile(r"(^test_.*\.py$|.*_test\.(py|go)$|.*\.(test|spec)\.[cm]?[jt]sx?$|.*Tests?\.(swift|java|kt)$|^conftest\.py$)")
MINIFIED = re.compile(r"\.min\.[cm]?js$|\.bundle\.js$|\.d\.ts$|_pb2\.py$|\.pb\.go$|\.generated\.")


def _parts(path: str) -> list[str]:
    return path.split("/")


def excluded_dir(path: str) -> str | None:
    """Return the reason a file is outside the library proper, or None."""
    for d in _parts(path)[:-1]:
        dl = d.lower()
        if dl in TEST_DIRS:
            return "test"
        if dl in VENDOR_DIRS:
            return "vendor"
        if dl in DOC_DIRS:
            return "docs"
        if dl in EXAMPLE_DIRS:
            return "example"
        if dl in BUILD_DIRS or dl in MISC_DIRS or (dl.startswith(".") and dl not in (".",)):
            return "other"
    return None


def language_of(path: str) -> str | None:
    return SOURCE_EXT.get(PurePosixPath(path).suffix)


def is_source(path: str) -> bool:
    """A library source file: known language, not in tests/docs/examples/vendor/build, not generated."""
    name = path.rsplit("/", 1)[-1]
    if not language_of(path) or excluded_dir(path):
        return False
    if TEST_FILE.match(name) or MINIFIED.search(name) or name in ("setup.py", "conftest.py", "noxfile.py",
                                                                   "Package.swift", "build.rs"):
        return False
    return True


@dataclass
class TreeInfo:
    file_count: int = 0
    total_bytes: int = 0
    source_files: list[str] = field(default_factory=list)
    source_bytes: int = 0
    bytes_by_language: dict[str, int] = field(default_factory=dict)
    summary: list[str] = field(default_factory=list)
    entry_points: list[str] = field(default_factory=list)
    manifests: list[str] = field(default_factory=list)
    license_files: list[str] = field(default_factory=list)
    notice_files: list[str] = field(default_factory=list)
    vendored: dict[str, int] = field(default_factory=dict)  # vendored dir -> file count
    sizes: dict[str, int] = field(default_factory=dict)  # path -> bytes for blobs
    truncated: bool = False


_ENTRY_NAMES = {"__main__.py", "main.py", "cli.py", "app.py", "index.ts", "index.js", "index.mjs", "index.tsx",
                "main.ts", "main.js", "lib.rs", "main.rs", "main.go", "mod.rs", "main.swift", "App.swift",
                "Main.java", "Main.kt"}


def classify_tree(items: list[dict], truncated: bool = False, max_summary: int = 14) -> TreeInfo:
    """items: [{path, type: blob|tree|commit, size}] from GitHub's recursive tree (or git ls-tree)."""
    info = TreeInfo(truncated=truncated)
    blobs = [it for it in items if it.get("type") == "blob"]
    info.file_count = len(blobs)
    top_counts: dict[str, int] = {}
    top_files: list[str] = []
    for it in blobs:
        p, size = it["path"], int(it.get("size") or 0)
        info.sizes[p] = size
        info.total_bytes += size
        parts = _parts(p)
        if len(parts) == 1:
            top_files.append(p)
        else:
            top_counts[parts[0]] = top_counts.get(parts[0], 0) + 1
        for i, d in enumerate(parts[:-1]):
            if d.lower() in VENDOR_DIRS:
                key = "/".join(parts[: i + 1])
                info.vendored[key] = info.vendored.get(key, 0) + 1
                break
        if is_source(p):
            info.source_files.append(p)
            info.source_bytes += size
            lang = language_of(p) or "other"
            info.bytes_by_language[lang] = info.bytes_by_language.get(lang, 0) + size
        if len(parts) <= 2 and is_manifest_path(p) and not excluded_dir(p):
            info.manifests.append(p)
        if len(parts) == 1 and is_license_path(p):
            info.license_files.append(p)
        if len(parts) <= 2 and is_notice_path(p) and not excluded_dir(p):
            info.notice_files.append(p)

    # top-level summary: biggest dirs first, then notable root files
    dirs = sorted(top_counts.items(), key=lambda kv: -kv[1])
    info.summary = [f"{d}/ ({n})" for d, n in dirs[:max_summary]]
    if len(dirs) > max_summary:
        info.summary.append(f"... +{len(dirs) - max_summary} dirs")
    notable = [f for f in top_files if not f.startswith(".")][:8]
    if notable:
        info.summary.append("files: " + ", ".join(notable) + (" ..." if len(top_files) > 8 else ""))
    if info.vendored:
        info.summary.append("vendored: " + ", ".join(f"{d}/ ({n})" for d, n in sorted(info.vendored.items())[:5]))
    if truncated:
        info.summary.append("(tree truncated by GitHub: counts are partial)")
    info.entry_points = entry_points(info, items)
    return info


def entry_points(info: TreeInfo, items: list[dict], limit: int = 12) -> list[str]:
    """Likely places to start reading: package roots, main modules, Sources/*, examples/, tests/."""
    out: list[str] = []

    def add(p: str) -> None:
        if p not in out:
            out.append(p)

    blobs = [it["path"] for it in items if it.get("type") == "blob"]
    trees = {it["path"] for it in items if it.get("type") == "tree"}
    for p in sorted(info.source_files, key=lambda x: (x.count("/"), x)):
        name = p.rsplit("/", 1)[-1]
        depth = p.count("/")
        if name in _ENTRY_NAMES and depth <= 3:
            add(p)
        elif name == "__init__.py" and depth <= 2:  # package root: pkg/__init__.py or src/pkg/__init__.py
            if depth == 1 or p.startswith(("src/", "lib/")):
                add(p)
        if len(out) >= limit - 3:
            break
    for p in sorted(trees | {b.rsplit("/", 1)[0] for b in blobs if "/" in b}):
        parts = p.split("/")
        if len(parts) == 2 and parts[0] == "Sources":
            add(p + "/")
        if len(parts) == 2 and parts[0] == "cmd":
            add(p + "/")
    roots = {p.split("/", 1)[0] for p in blobs if "/" in p}
    for d in sorted(roots):
        dl = d.lower()
        if dl in EXAMPLE_DIRS or dl in TEST_DIRS or dl in ("tests", "test", "Tests"):
            add(d + "/")
    return out[:limit]


# ---------------------------------------------------------------------------
# Ranking files for the repo map
# ---------------------------------------------------------------------------

_STOP = {"the", "and", "for", "with", "from", "into", "that", "this", "library", "python", "swift", "rust",
         "javascript", "typescript", "golang", "java", "kotlin", "implementation", "using", "based", "simple",
         "fast", "small", "tool", "app", "code", "use", "a", "an", "of", "to", "in", "on", "by", "or"}


def focus_terms(*texts: str) -> set[str]:
    words: set[str] = set()
    for t in texts:
        for w in re.findall(r"[a-zA-Z][a-zA-Z0-9]+", t or ""):
            w = w.lower()
            if len(w) >= 3 and w not in _STOP:
                words.add(w)
                if w.endswith("s") and len(w) > 4:
                    words.add(w[:-1])
    return words


def rank_files(paths: list[str], sizes: dict[str, int], terms: set[str], entry: list[str] | None = None) -> list[str]:
    """Most relevant source files first: name matches the piece, entry points, shallow, mid-sized."""
    entry_set = set(entry or [])

    def score(p: str) -> float:
        low = p.lower()
        toks = set(re.split(r"[/_.\-]+", low)) | set(re.findall(r"[a-z]+", re.sub(r"([a-z])([A-Z])", r"\1 \2", p).lower()))
        s = 3.0 * sum(1 for t in terms if t in toks) + 1.0 * sum(1 for t in terms if t in low and t not in toks)
        if p in entry_set:
            s += 2.5
        name = p.rsplit("/", 1)[-1]
        if name in ("__init__.py", "index.ts", "index.js", "lib.rs", "mod.rs"):
            s += 1.0
        s -= 0.35 * p.count("/")
        size = sizes.get(p, 0)
        if size < 200:
            s -= 1.5
        elif 1500 <= size <= 60000:
            s += 1.0
        elif size > 200000:
            s -= 1.0
        return s

    return sorted(paths, key=lambda p: (-score(p), p))


# ---------------------------------------------------------------------------
# Symbols: tree-sitter
# ---------------------------------------------------------------------------

_TS_MODULES = {
    "python": ("tree_sitter_python", "language"),
    "javascript": ("tree_sitter_javascript", "language"),
    "typescript": ("tree_sitter_typescript", "language_typescript"),
    "tsx": ("tree_sitter_typescript", "language_tsx"),
    "go": ("tree_sitter_go", "language"),
    "rust": ("tree_sitter_rust", "language"),
    "java": ("tree_sitter_java", "language"),
}
_TS_CACHE: dict[str, object] = {}

# node types that are definitions; containers are descended into with extra indent
_TS_CONTAINERS = {"class_definition", "class_declaration", "abstract_class_declaration", "interface_declaration",
                  "impl_item", "trait_item", "enum_declaration", "record_declaration", "class", "mod_item"}
_TS_FUNCS = {"function_definition", "function_declaration", "generator_function_declaration", "method_definition",
             "method_declaration", "constructor_declaration", "function_item", "function_signature_item"}
_TS_TYPES = {"type_alias_declaration", "struct_item", "enum_item", "type_spec", "union_item", "const_item",
             "macro_definition"}
_TS_PASSTHRU = {"program", "module", "source_file", "export_statement", "declaration_list", "class_body",
                "interface_body", "enum_body"}


def ts_parser(lang: str):
    """A tree-sitter parser for the language, or None if its grammar wheel is missing."""
    if lang in _TS_CACHE:
        return _TS_CACHE[lang]
    parser = None
    spec = _TS_MODULES.get(lang)
    if spec:
        try:
            import importlib

            import tree_sitter

            mod = importlib.import_module(spec[0])
            parser = tree_sitter.Parser(tree_sitter.Language(getattr(mod, spec[1])()))
        except Exception:
            parser = None
    _TS_CACHE[lang] = parser
    return parser


def tree_sitter_available() -> bool:
    return ts_parser("python") is not None


def _sig(src: bytes, node, body) -> str:
    end = body.start_byte if body is not None else node.end_byte
    text = src[node.start_byte:end].decode("utf-8", "replace")
    if body is None:
        text = text.split("\n", 1)[0].split("{", 1)[0]
    text = re.sub(r"\s+", " ", text).strip().rstrip("{:=").strip()
    return text[:140] + ("…" if len(text) > 140 else "")


def _name(src: bytes, node) -> str:
    n = node.child_by_field_name("name")
    return src[n.start_byte:n.end_byte].decode("utf-8", "replace") if n is not None else ""


def _private(name: str, lang: str) -> bool:
    if lang == "python":
        return name.startswith("_") and name not in ("__init__", "__call__")
    return name.startswith("#")


def ts_symbols(text: str, lang: str, max_symbols: int = 25) -> list[str] | None:
    parser = ts_parser(lang)
    if parser is None:
        return None
    src = text.encode("utf-8", "replace")
    tree = parser.parse(src)
    out: list[str] = []

    def emit(s: str, depth: int) -> None:
        if s and len(out) < max_symbols:
            out.append("  " * depth + s)

    def visit(node, depth: int) -> None:
        for ch in node.children:
            if len(out) >= max_symbols:
                return
            if ch.type == "decorated_definition":
                inner = ch.child_by_field_name("definition")
                if inner is not None:
                    visit_def(inner, depth)
            elif ch.type in _TS_PASSTHRU:
                visit(ch, depth)
            else:
                visit_def(ch, depth)

    def visit_def(ch, depth: int) -> None:
        t = ch.type
        if t in _TS_CONTAINERS:
            name = _name(src, ch)
            if _private(name, lang):
                return
            emit(_sig(src, ch, ch.child_by_field_name("body")), depth)
            body = ch.child_by_field_name("body")
            if body is not None:
                visit(body, depth + 1)
        elif t in _TS_FUNCS:
            name = _name(src, ch)
            if _private(name, lang):
                return
            emit(_sig(src, ch, ch.child_by_field_name("body")), depth)
        elif t in _TS_TYPES:
            if not _private(_name(src, ch), lang):
                emit(_sig(src, ch, None), depth)
        elif t == "type_declaration":  # go: type X struct {...}
            for spec in ch.children:
                if spec.type == "type_spec":
                    emit("type " + _sig(src, spec, None), depth)
        elif t in ("lexical_declaration", "variable_declaration") and depth == 0:
            # export const f = (a, b) => ...
            for decl in ch.children:
                if decl.type == "variable_declarator":
                    val = decl.child_by_field_name("value")
                    if val is not None and val.type in ("arrow_function", "function_expression", "function"):
                        emit(_sig(src, ch, val.child_by_field_name("body")), depth)

    visit(tree.root_node, 0)
    return out


# ---------------------------------------------------------------------------
# Symbols: regex fallback
# ---------------------------------------------------------------------------

_KW = {"if", "for", "while", "switch", "catch", "return", "function", "else", "do", "try", "typeof",
       "sizeof", "elif", "guard", "defer", "throw", "await", "yield", "super", "this", "foreach"}
_P = r"\((?:[^()]|\([^()]*\))*\)"  # a parameter list with one level of nested parens

_RX: dict[str, list[tuple[re.Pattern, int]]] = {}  # lang -> [(pattern, indent-group or 0)]


def _rx(lang: str) -> list[re.Pattern]:
    if lang in _RX:
        return _RX[lang]  # type: ignore[return-value]
    M = re.M
    pats = {
        "python": [r"^([ \t]*)(class[ \t]+\w+[ \t]*(?:" + _P + r")?)[ \t]*:",
                   r"^([ \t]*)((?:async[ \t]+)?def[ \t]+\w+[ \t]*" + _P + r"(?:[ \t]*->[ \t]*[^:\n]+)?)[ \t]*:"],
        "javascript": [r"^([ \t]*)((?:export[ \t]+)?(?:default[ \t]+)?(?:abstract[ \t]+)?class[ \t]+\w+(?:<[^>{]*>)?(?:[ \t]+extends[ \t]+[\w.]+(?:<[^>{]*>)?)?(?:[ \t]+implements[ \t]+[\w., <>]+?)?)[ \t]*\{",
                       r"^([ \t]*)((?:export[ \t]+)?(?:default[ \t]+)?(?:async[ \t]+)?function\*?[ \t]*\w+[ \t]*" + _P + r")",
                       r"^()((?:export[ \t]+)?(?:const|let|var)[ \t]+\w+[ \t]*=[ \t]*(?:async[ \t]+)?(?:" + _P + r"|\w+)[ \t]*=>)",
                       r"^([ \t]+)((?:static[ \t]+|async[ \t]+|get[ \t]+|set[ \t]+|public[ \t]+|private[ \t]+|protected[ \t]+)*[A-Za-z_$][\w$]*[ \t]*" + _P + r")[ \t]*(?::[^{\n]+)?\{",
                       r"^()((?:export[ \t]+)?(?:interface|type|enum)[ \t]+\w+)"],
        "swift": [r"^([ \t]*)((?:@\w+[ \t]+)*(?:(?:public|open|internal|private|fileprivate|final)[ \t]+)*(?:class|struct|enum|protocol|extension|actor)[ \t]+[\w.]+(?:[ \t]*:[ \t]*[\w., ]+)?)",
                  r"^([ \t]*)((?:@\w+[ \t]+)*(?:(?:public|open|internal|private|fileprivate|static|class|override|final|mutating|nonisolated)[ \t]+)*(?:func[ \t]+\w+|init\??)[ \t]*(?:<[^>]*>)?[ \t]*" + _P + r"(?:[ \t]*(?:async|throws|rethrows))*(?:[ \t]*->[ \t]*[^{\n]+)?)"],
        "go": [r"^()(func[ \t]+(?:" + _P + r"[ \t]*)?\w+[ \t]*(?:\[[^\]]*\])?" + _P + r"[^{\n]*)",
               r"^()(type[ \t]+\w+[ \t]+(?:struct|interface|func[^\n{]*|[\w.\[\]]+))"],
        "rust": [r"^([ \t]*)((?:pub(?:" + _P + r")?[ \t]+)?(?:const[ \t]+)?(?:async[ \t]+)?(?:unsafe[ \t]+)?(?:extern[ \t]+\"\w+\"[ \t]+)?fn[ \t]+\w+[ \t]*(?:<[^{(]*>)?[ \t]*" + _P + r"(?:[ \t]*->[ \t]*[^{\n;]+)?)",
                 r"^([ \t]*)((?:pub(?:" + _P + r")?[ \t]+)?(?:struct|enum|trait|union|type|mod)[ \t]+\w+(?:<[^>{]*>)?)",
                 r"^([ \t]*)(impl(?:<[^>]*>)?[ \t]+[^{\n]+)"],
        "java": [r"^([ \t]*)((?:(?:public|protected|private|static|final|abstract|sealed|data|open|internal|inline)[ \t]+)*(?:class|interface|enum|record|object)[ \t]+\w+[^{\n]*)",
                 r"^([ \t]+)((?:(?:public|protected|private|static|final|abstract|synchronized|native|default)[ \t]+)+(?:[\w<>\[\], ?.]+[ \t]+)?\w+[ \t]*" + _P + r")",
                 r"^([ \t]*)((?:(?:public|protected|private|internal|override|suspend|inline|open|abstract|private)[ \t]+)*fun[ \t]+(?:<[^>]*>[ \t]*)?[\w.]+[ \t]*" + _P + r"(?:[ \t]*:[ \t]*[^{=\n]+)?)"],
        "c": [r"^()((?:class|struct|enum|union|namespace)[ \t]+\w+[^;{\n]*)(?=[ \t]*(?:\{|:|$))",
              r"^()((?:[\w:*&<>,]+[ \t]+)+\**[\w:~]+[ \t]*\([^;{)]*\)(?:[ \t]*const)?)[ \t]*(?:\{|;|$)",
              r"^([ \t]+)((?:virtual[ \t]+|static[ \t]+|inline[ \t]+)*(?:[\w:*&<>,]+[ \t]+)+\**[\w~]+[ \t]*\([^;{)]*\)(?:[ \t]*const)?(?:[ \t]*override)?)[ \t]*(?:\{|;)"],
    }
    pats["typescript"] = pats["tsx"] = pats["javascript"]
    pats["kotlin"] = pats["java"]
    pats["cpp"] = pats["objc"] = pats["c"]
    compiled = [re.compile(p, M) for p in pats.get(lang, [])]
    _RX[lang] = compiled  # type: ignore[assignment]
    return compiled


def regex_symbols(text: str, lang: str, max_symbols: int = 25) -> list[str]:
    hits: list[tuple[int, int, str]] = []
    for rx in _rx(lang):
        for m in rx.finditer(text):
            sig = re.sub(r"\s+", " ", m.group(2)).strip().rstrip("{:").strip()
            name_m = re.search(r"(?:def|class|func|fn|function|fun|struct|enum|trait|interface|type|protocol|extension|actor|record|object|mod|impl|const|let|var)\s+([\w.~]+)", sig)
            name = name_m.group(1) if name_m else (re.findall(r"([\w~]+)\s*\(", sig) or [""])[-1]
            if sig.startswith("impl"):
                name = "impl"
            if name in _KW or not name:
                continue
            if lang == "python" and _private(name, lang):
                continue
            indent = len(m.group(1).expandtabs(4))
            hits.append((m.start(), indent, sig[:140]))
    hits.sort()
    out: list[str] = []
    seen: set[int] = set()
    stack: list[tuple[int, bool]] = []  # (indent, is_function) of enclosing definitions
    for pos, indent, sig in hits:
        if pos in seen:
            continue
        seen.add(pos)
        while stack and stack[-1][0] >= indent:
            stack.pop()
        is_func = not re.match(r"(?:\w+\s+)*(?:class|struct|enum|protocol|extension|actor|interface|trait|impl|record|object|namespace)\b", sig)
        if any(f for _, f in stack):
            continue  # nested function inside a function: an implementation detail
        out.append("  " * min(len(stack), 2) + sig)
        stack.append((indent, is_func))
        if len(out) >= max_symbols:
            break
    return out


def file_symbols(path: str, text: str, max_symbols: int = 25, use_tree_sitter: bool = True) -> tuple[list[str], str]:
    """(signatures, method) for one file. method is "tree-sitter", "regex" or "none"."""
    lang = language_of(path)
    if not lang:
        return [], "none"
    if use_tree_sitter:
        try:
            syms = ts_symbols(text, lang, max_symbols)
        except Exception:
            syms = None
        if syms is not None:
            return syms, "tree-sitter"
    if _rx(lang):
        return regex_symbols(text, lang, max_symbols), "regex"
    return [], "none"


def render_map(entries: list[tuple[str, list[str]]]) -> str:
    lines = []
    for path, syms in entries:
        lines.append(f"{path}:")
        lines.extend("  " + s for s in syms)
    return "\n".join(lines)
