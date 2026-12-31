import json

import pytest

from puzzle.db import Database
from puzzle.licenses import classify_spdx, copyright_lines, license_modes, match_license_text, spdx_headers
from puzzle.models import LicenseClass, Mode, Repo
from puzzle.net import Fetcher, RecordedTransport, Response, fixture_key, fixture_name


def test_db_repo_roundtrip_and_rename(tmp_path):
    db = Database(tmp_path / "x.sqlite")
    db.upsert_repo(Repo(id=1, full_name="prisma/prisma", stars=10, topics=["orm"]))
    db.upsert_repo(Repo(id=1, full_name="prisma/orm", stars=12, topics=["orm"]))
    r = db.find_repo("prisma/prisma")  # old name still resolves by id
    assert r and r.full_name == "prisma/orm" and r.stars == 12 and r.topics == ["orm"]
    assert [h["full_name"] for h in db.name_history(1)] == ["prisma/prisma", "prisma/orm"]


def test_db_facts_documents_export(tmp_path):
    db = Database(tmp_path / "x.sqlite")
    db.upsert_repo(Repo(id=2, full_name="a/b", private=False))
    db.put_fact(2, "contributors", 42, "github:contributors")
    db.put_document(2, "readme", "README.md", "hello", "github:readme")
    assert db.get_fact(2, "contributors") == 42
    assert db.get_document(2, "readme", "README.md")["content"] == "hello"
    n, _ = db.export("facts", "csv", tmp_path / "facts.csv")
    assert n == 1 and "contributors" in (tmp_path / "facts.csv").read_text()


class CountingTransport:
    def __init__(self):
        self.calls = 0

    def request(self, method, url, headers, body):
        self.calls += 1
        return Response(200, {}, json.dumps({"n": self.calls}), url, raw_bytes=10)


def test_fetcher_caches(tmp_path):
    db = Database(tmp_path / "x.sqlite")
    t = CountingTransport()
    f = Fetcher(db, t, None)
    with f.track() as s:
        a = f.get_json("https://api.github.com/search/repositories?q=x", cache_kind="search")
        b = f.get_json("https://api.github.com/search/repositories?q=x", cache_kind="search")
    assert a == b == {"n": 1} and t.calls == 1
    assert s.search_calls == 1 and s.cached_calls == 1


def test_nested_tracking_removes_its_own_counter(tmp_path):
    """Two counters that both read zero are equal, so removing by value could take the caller's."""
    f = Fetcher(Database(tmp_path / "x.sqlite"), CountingTransport(), None)
    for _ in range(300):
        with f.track() as outer:
            with f.track():
                pass
            assert f._trackers.stack[0] is outer and len(f._trackers.stack) == 1
        assert not f._trackers.stack


def test_recorded_transport_replays(tmp_path):
    url = "https://api.github.com/repos/a/b"
    key = fixture_key("GET", url, {}, None)
    (tmp_path / fixture_name(key)).write_text(json.dumps({"status": 200, "body": '{"id": 5}'}))
    r = RecordedTransport(tmp_path).request("GET", url, {}, None)
    assert r.json() == {"id": 5}


def test_recording_a_registry_hides_maintainers_emails(tmp_path):
    class Registry:
        def request(self, method, url, headers, body):
            return Response(200, {}, '{"maintainers": [{"email": "a.person+npm@mail.co.uk"}], '
                                     '"repository": "git+ssh://git@github.com/a/b.git"}', url)

    r = RecordedTransport(tmp_path, inner=Registry())
    url = "https://registry.npmjs.org/x/latest"
    r.request("GET", url, {}, None)
    saved = r.request("GET", url, {}, None).json()
    assert saved == {"maintainers": [{"email": "hidden@example.com"}], "repository": "git+ssh://git@github.com/a/b.git"}


def test_license_classes():
    assert classify_spdx("MIT") == LicenseClass.PERMISSIVE
    assert classify_spdx("GPL-2.0") == LicenseClass.STRONG_COPYLEFT
    assert classify_spdx("AGPL-3.0") == LicenseClass.NETWORK_COPYLEFT
    assert classify_spdx("NOASSERTION") == LicenseClass.UNKNOWN
    assert classify_spdx(None) == LicenseClass.NONE
    assert classify_spdx("MIT OR Apache-2.0") == LicenseClass.PERMISSIVE
    assert classify_spdx("LGPL-2.1-or-later") == LicenseClass.WEAK_COPYLEFT


@pytest.mark.parametrize("expr,expected", [
    # AND binds tighter than OR; parentheses group; OR -> most permissive, AND -> most restrictive
    ("GPL-3.0-only AND (MIT OR Apache-2.0)", LicenseClass.STRONG_COPYLEFT),
    ("(MIT OR Apache-2.0) AND GPL-3.0-only", LicenseClass.STRONG_COPYLEFT),
    ("MIT OR Apache-2.0 AND GPL-2.0", LicenseClass.PERMISSIVE),  # MIT OR (Apache AND GPL)
    ("(MIT OR GPL-2.0) AND (LGPL-2.1 OR GPL-3.0)", LicenseClass.WEAK_COPYLEFT),
    ("((MIT))", LicenseClass.PERMISSIVE),
    ("GPL-2.0-or-later WITH Classpath-exception-2.0", LicenseClass.STRONG_COPYLEFT),  # X WITH Y -> X
    ("Apache-2.0 WITH LLVM-exception OR GPL-3.0", LicenseClass.PERMISSIVE),
    ("Apache-2.0 WITH Commons-Clause", LicenseClass.SOURCE_AVAILABLE),  # takes rights away
    ("MIT AND (", LicenseClass.UNKNOWN),  # malformed: a license exists but cannot be read
    ("MIT", LicenseClass.PERMISSIVE),
    ("Apache-2.0", LicenseClass.PERMISSIVE),
    ("MPL-2.0", LicenseClass.WEAK_COPYLEFT),
    ("GPL-3.0-or-later", LicenseClass.STRONG_COPYLEFT),
    ("AGPL-3.0-only", LicenseClass.NETWORK_COPYLEFT),
    ("BUSL-1.1", LicenseClass.SOURCE_AVAILABLE),
    ("Elastic-2.0", LicenseClass.SOURCE_AVAILABLE),
    ("SSPL-1.0", LicenseClass.SOURCE_AVAILABLE),
    ("PolyForm-Noncommercial-1.0.0", LicenseClass.SOURCE_AVAILABLE),
    ("LicenseRef-Commons-Clause", LicenseClass.SOURCE_AVAILABLE),
    ("BUSL-1.1 OR MIT", LicenseClass.PERMISSIVE),
    ("OTHER", LicenseClass.UNKNOWN),
    ("", LicenseClass.NONE),
])
def test_classify_spdx_expressions(expr, expected):
    assert classify_spdx(expr) == expected


def test_source_available_is_reference_only():
    from puzzle.licenses import license_from_name, obligations
    for dist in ("public", "private"):
        modes, why = license_modes(LicenseClass.SOURCE_AVAILABLE, {"distribution": dist})
        assert modes == [Mode.REFERENCE] and "Source-available" in why
    assert any("commercial license" in o for o in obligations("BUSL-1.1", Mode.DEPEND))
    assert license_from_name("Business Source License 1.1") == "BUSL-1.1"
    assert license_from_name("Elastic License 2.0") == "Elastic-2.0"
    assert classify_spdx(license_from_name("Apache 2.0 with Commons Clause")) == LicenseClass.SOURCE_AVAILABLE


def test_license_modes_policy():
    pub = {"distribution": "public"}
    assert license_modes(LicenseClass.STRONG_COPYLEFT, pub)[0] == [Mode.REFERENCE]
    assert Mode.COPY in license_modes(LicenseClass.STRONG_COPYLEFT, {"distribution": "private"})[0]
    assert license_modes(LicenseClass.NONE, pub)[0] == [Mode.REFERENCE]


MIT_0 = ("MIT No Attribution\n\nCopyright 2020 Jane Doe\n\nPermission is hereby granted, free of charge, to any person obtaining a copy of "
         "this\nsoftware and associated documentation files (the \"Software\"), to deal in the Software\nwithout restriction, including "
         "without limitation the rights to use, copy, modify,\nmerge, publish, distribute, sublicense, and/or sell copies of the Software, "
         "and to\npermit persons to whom the Software is furnished to do so.\n\nTHE SOFTWARE IS PROVIDED \"AS IS\"")


def test_mit_0_needs_the_whole_grant():
    assert match_license_text(MIT_0)[0] == "MIT-0"
    # how paid licenses borrow the first words (remotion-dev/remotion does this)
    for grant in ("to any person eligible for the Free License obtaining a copy", "to individuals and small teams"):
        assert match_license_text(MIT_0.replace("to any person obtaining a copy", grant))[0] is None
    assert match_license_text(MIT_0.replace("to do so.", "to do so, subject to the following conditions: pay us."))[0] is None


def test_license_text_detection():
    mit = "MIT License\n\nCopyright (c) 2020 Jane Doe\n\nPermission is hereby granted, free of charge, to any person obtaining a copy of this software... The above copyright notice and this permission notice..."
    assert match_license_text(mit)[0] == "MIT"
    assert copyright_lines(mit) == ["Copyright (c) 2020 Jane Doe"]
    assert spdx_headers("# SPDX-License-Identifier: Apache-2.0\nimport x") == ["Apache-2.0"]


@pytest.mark.live
def test_live_search(live_ctx):
    repos, total = live_ctx.gh.search_repos("audio fingerprinting")
    assert total > 0 and any(r.full_name == "worldveil/dejavu" for r in repos)


def test_cached_llm(tmp_path):
    from puzzle.llm import CachedLLM
    from puzzle.models import CallStats

    class Fake:
        name = "fake"

        def __init__(self):
            self.stats = CallStats()
            self.n = 0

        def complete_json(self, prompt, schema, **kw):
            self.n += 1
            return {"n": self.n}

    db = Database(tmp_path / "x.sqlite")
    inner = Fake()
    llm = CachedLLM(inner, db)
    assert llm.complete_json("p", {}) == {"n": 1}
    assert llm.complete_json("p", {}) == {"n": 1}  # cached
    assert llm.complete_json("q", {}) == {"n": 2}  # new prompt, new key
    assert inner.n == 2 and llm.stats.cached_calls == 1


def test_network_error_is_retried(tmp_path):
    from puzzle.net import Fetcher, Response

    class Flaky:
        def __init__(self):
            self.n = 0

        def request(self, method, url, headers, body):
            self.n += 1
            if self.n == 1:
                return Response(599, {}, "network error", url)
            return Response(200, {}, '{"ok": 1}', url)

    f = Fetcher(Database(tmp_path / "x.sqlite"), Flaky(), None, backoff=0.01)
    assert f.get_json("https://api.github.com/repos/a/b") == {"ok": 1}


def test_cached_llm_skips_malformed(tmp_path):
    from puzzle.llm import CachedLLM
    from puzzle.models import CallStats

    class Fake:
        name = "fake"
        stats = CallStats()
        n = 0

        def complete_json(self, prompt, schema, **kw):
            Fake.n += 1
            return {"wrong": True}

    llm = CachedLLM(Fake(), Database(tmp_path / "x.sqlite"))
    schema = {"type": "object", "required": ["mode"]}
    llm.complete_json("p", schema)
    llm.complete_json("p", schema)
    assert Fake.n == 2  # malformed answer was not cached


def test_data_dir_env_moves_only_the_store(monkeypatch, tmp_path):
    from puzzle.config import PROJECT_ROOT, load_config

    monkeypatch.setenv("PUZZLE_DATA_DIR", str(tmp_path / "shared"))
    cfg = load_config()
    assert cfg.path("db") == tmp_path / "shared" / "puzzle.sqlite"
    assert cfg.path("runs") == PROJECT_ROOT / "runs", "outputs stay in the worktree that made them"
    absolute = load_config(overrides={"paths": {"db": str(tmp_path / "x.sqlite")}})
    assert absolute.path("db") == tmp_path / "x.sqlite", "an absolute path in config wins"


def test_linked_worktree_finds_the_main_checkouts_store(tmp_path):
    from puzzle.config import main_checkout

    main, wt = tmp_path / "main", tmp_path / "wt"
    (main / ".git" / "worktrees" / "wt").mkdir(parents=True)
    wt.mkdir()
    (wt / ".git").write_text(f"gitdir: {main}/.git/worktrees/wt\n")
    assert main_checkout(wt) == main.resolve()
    (wt / ".git").write_text("gitdir: ../main/.git/worktrees/wt\n")
    assert main_checkout(wt) == main.resolve(), "relative gitdir is relative to the worktree"
    assert main_checkout(main) == main, "the main checkout is its own"
    assert main_checkout(tmp_path / "nowhere") == tmp_path / "nowhere", "not a git checkout: stay put"
    (wt / ".git").write_text("gitdir: /gone/.git/worktrees/wt\n")
    assert main_checkout(wt) == wt, "a main checkout that no longer exists is ignored"
    (wt / ".git").write_text(f"gitdir: {main}/.git/modules/sub\n")
    assert main_checkout(wt) == wt, "a submodule is not a worktree"


def test_an_older_store_learns_which_repos_are_private(tmp_path):
    """Opened twice at once, too: both processes may try to add the column."""
    path = tmp_path / "old.sqlite"
    db = Database(path)
    db.upsert_repo(Repo(id=1, full_name="a/b"))
    db.execute("ALTER TABLE repos DROP COLUMN private")
    db.close()
    one, two = Database(path), Database(path)
    assert one.get_repo(1).private is None  # not known, which is not the same as public
    one.upsert_repo(Repo(id=1, full_name="a/b", private=False))
    assert two.get_repo(1).private is False
    two.upsert_repo(Repo(id=1, full_name="a/b"))  # a writer that doesn't know changes nothing
    assert one.get_repo(1).private is False
