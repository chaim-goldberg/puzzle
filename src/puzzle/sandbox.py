"""Shallow, blob-filtered clones into sandbox/ for deep reads.

Safety rules (binding):
- cloned code is never executed and its dependencies are never installed;
- hooks are disabled (core.hooksPath=/dev/null), no credential helper or prompt,
  no submodules, no LFS smudge, symlinks are checked out as plain files;
- only blobs <= 1 MB are downloaded (--filter=blob:limit=1m) and only those are
  checked out (pathspec), so no lazy fetch of big files happens at checkout;
- everything lives under cfg.path("sandbox")/<owner>__<name>.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

GIT_SAFE_CONFIG = [
    "-c", "core.hooksPath=/dev/null",
    "-c", "core.symlinks=false",
    "-c", "core.fsmonitor=false",
    "-c", "credential.helper=",
    "-c", "submodule.recurse=false",
    "-c", "protocol.ext.allow=never",
    "-c", "filter.lfs.smudge=",
    "-c", "filter.lfs.process=",
    "-c", "filter.lfs.required=false",
    "-c", "advice.detachedHead=false",
]
MAX_BLOB = 1024 * 1024


def _env() -> dict[str, str]:
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update({"GIT_TERMINAL_PROMPT": "0", "GIT_LFS_SKIP_SMUDGE": "1", "GIT_CONFIG_NOSYSTEM": "1",
                "GIT_ASKPASS": "/usr/bin/true", "SSH_ASKPASS": "/usr/bin/true"})
    return env


def _git(args: list[str], cwd: Path | None = None, timeout: int = 180, input: bytes | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *GIT_SAFE_CONFIG, *args], cwd=cwd, env=_env(), capture_output=True,
                          timeout=timeout, input=input)


def sandbox_dir(root: Path, full_name: str) -> Path:
    safe = re.sub(r"[^A-Za-z0-9._-]", "_", full_name.replace("/", "__"))
    return Path(root) / safe


@dataclass
class Clone:
    path: Path
    head_sha: str | None
    files: list[dict] = field(default_factory=list)  # [{path, type, size, mode}] from ls-tree
    checked_out: list[str] = field(default_factory=list)
    reused: bool = False


def _ls_tree(dest: Path) -> list[dict]:
    p = _git(["ls-tree", "-r", "-l", "-z", "HEAD"], cwd=dest, timeout=60)
    if p.returncode != 0:
        raise RuntimeError(p.stderr.decode("utf-8", "replace")[:300])
    out = []
    for rec in p.stdout.split(b"\0"):
        if not rec:
            continue
        meta, _, path = rec.partition(b"\t")
        parts = meta.split()
        if len(parts) < 4:
            continue
        mode, typ, _sha, size = parts[0].decode(), parts[1].decode(), parts[2].decode(), parts[3].decode()
        out.append({"path": path.decode("utf-8", "replace"), "type": typ, "mode": mode,
                    "size": int(size) if size.isdigit() else 0})
    return out


def shallow_clone(url: str, root: Path, full_name: str, branch: str | None = None,
                  expected_sha: str | None = None, timeout: int = 240) -> Clone:
    """Clone `url` into root/<owner>__<name> (depth 1, blobs <= 1 MB), check out small regular files.

    Reuses an existing clone if its HEAD equals expected_sha. Raises RuntimeError on failure.
    """
    root = Path(root)
    root.mkdir(parents=True, exist_ok=True)
    dest = sandbox_dir(root, full_name)
    if dest.resolve().parent != root.resolve():
        raise RuntimeError(f"refusing to clone outside the sandbox: {dest}")
    if dest.exists():
        head = _git(["rev-parse", "HEAD"], cwd=dest, timeout=30)
        sha = head.stdout.decode().strip() if head.returncode == 0 else None
        if sha and expected_sha and sha == expected_sha:
            files = _ls_tree(dest)
            return Clone(dest, sha, files, [f["path"] for f in files if (dest / f["path"]).is_file()], reused=True)
        shutil.rmtree(dest)
    args = ["clone", "--depth", "1", "--filter=blob:limit=1m", "--no-recurse-submodules", "--no-checkout",
            "--single-branch", "--quiet"]
    if branch:
        args += ["--branch", branch]
    p = _git(args + ["--", url, str(dest)], timeout=timeout)
    if p.returncode != 0:
        shutil.rmtree(dest, ignore_errors=True)
        raise RuntimeError("git clone failed: " + p.stderr.decode("utf-8", "replace").strip()[:300])
    head = _git(["rev-parse", "HEAD"], cwd=dest, timeout=30)
    sha = head.stdout.decode().strip() if head.returncode == 0 else None
    files = _ls_tree(dest)
    # regular files only (100644/100755): no symlinks (120000), no submodules (160000)
    wanted = [f["path"] for f in files if f["type"] == "blob" and f["mode"] in ("100644", "100755")
              and f["size"] <= MAX_BLOB]
    if wanted:
        spec = b"\0".join(w.encode() for w in wanted) + b"\0"
        co = _git(["checkout", "--quiet", "HEAD", "--pathspec-from-file=-", "--pathspec-file-nul"],
                  cwd=dest, timeout=timeout, input=spec)
        if co.returncode != 0:
            raise RuntimeError("git checkout failed: " + co.stderr.decode("utf-8", "replace").strip()[:300])
    return Clone(dest, sha, files, wanted)


def read_text(clone: Clone, rel: str, max_bytes: int = 400_000) -> str | None:
    """Read a checked-out file as text, refusing anything that resolves outside the clone."""
    p = (clone.path / rel)
    try:
        if p.is_symlink() or not p.is_file():
            return None
        if clone.path.resolve() not in p.resolve().parents:
            return None
        data = p.read_bytes()[:max_bytes]
    except OSError:
        return None
    if b"\0" in data[:2048]:
        return None  # binary
    return data.decode("utf-8", "replace")
