"""Root pytest guard: never collect (= import = execute) anything from cloned repos.

sandbox/ holds shallow clones of third-party repos for reading only. pyproject's
norecursedirs already skips it; this also refuses explicit paths like `pytest sandbox/x`.
"""


def pytest_ignore_collect(collection_path, config):
    return "sandbox" in collection_path.parts
