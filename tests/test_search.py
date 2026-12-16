"""Search stage: fusion, fork replacement, query shapes, awesome-list parsing, recorded runs."""

from pathlib import Path

import pytest

from puzzle.models import Piece, PieceSet, QuerySet, Repo, SizeClass
from puzzle.search import STRATEGY_SETS, resolve_set, search, search_piece
from puzzle.search import awesome as aw
from puzzle.search.fusion import RunHits, fuse
from puzzle.search.queries import piece_keywords, split_qualifiers, with_language
from puzzle.search.strategies import STRATEGIES, repo_from_url, strategy_weight


def R(i, name=None, **kw):
    return Repo(id=i, full_name=name or f"o/r{i}", **kw)


def piece(size=SizeClass.SMALL_FOCUSED, short="fuzzy matching", lang="python", strict=True, **q):
    return Piece(id="p", title="Fuzzy-match artist and track names", size=size, language=lang,
                 queries=QuerySet(short=short, language=lang, language_strict=strict, **q))


# -- fusion ------------------------------------------------------------------


def test_rrf_math_and_dedupe_by_id():
    runs = [RunHits("D", "q", [R(1), R(2), R(3)]),
            RunHits("E", "q2", [R(3), R(1, "o/renamed")])]  # same id, new name: one candidate
    out = fuse(runs, {"D": 1.0, "E": 0.5}, k=10)
    by = {c.repo_id: c for c in out}
    assert len(out) == 3
    assert by[1].fused_score == pytest.approx(1 / 11 + 0.5 / 12, abs=1e-6)
    assert by[3].fused_score == pytest.approx(1 / 13 + 0.5 / 11, abs=1e-6)
    assert [c.repo_id for c in out] == [1, 3, 2]
    assert [c.rank for c in out] == [1, 2, 3]
    assert {(h.strategy, h.rank) for h in by[1].hits} == {("D", 1), ("E", 2)}


def test_single_strategy_keeps_its_order_and_keep_top():
    out = fuse([RunHits("D", "q", [R(i) for i in range(1, 8)])], {"D": 1.0}, keep_top=5)
    assert [c.repo_id for c in out] == [1, 2, 3, 4, 5]


def test_fork_replaced_by_parent_and_merged():
    fork = R(9, "someone/dejavu-fork", is_fork=True)
    runs = [RunHits("D", "q", [fork, R(2)]), RunHits("E", "q2", [R(5, "worldveil/dejavu")])]
    out = fuse(runs, {}, k=10, parent_of=lambda r: (5, "worldveil/dejavu"))
    live = [c for c in out if not c.dropped]
    dead = [c for c in out if c.dropped]
    assert [c.repo_id for c in live] == [5, 2]  # parent inherits the fork's #1 and its own #1
    parent = live[0]
    assert {(h.strategy, h.rank, h.via) for h in parent.hits} == {("D", 1, 9), ("E", 1, None)}
    assert dead and dead[0].repo_id == 9 and dead[0].dropped == "fork of worldveil/dejavu"
    assert out[-1].dropped and out[-1].rank == 0  # dropped kept at the end, unranked


def test_fork_with_new_parent_and_unknown_parent():
    runs = [RunHits("D", "q", [R(9, is_fork=True), R(8, is_fork=True)])]
    out = fuse(runs, {}, parent_of=lambda r: (100, "orig/x") if r.id == 9 else None)
    assert [c.repo_id for c in out if not c.dropped] == [100]
    assert {c.repo_id: c.dropped for c in out if c.dropped} == {9: "fork of orig/x", 8: "fork (parent unknown)"}


def test_forks_kept_when_drop_disabled():
    out = fuse([RunHits("D", "q", [R(9, is_fork=True)])], {}, drop_forks=False)
    assert out[0].dropped is None and out[0].rank == 1


# -- queries -----------------------------------------------------------------


def test_language_qualifier():
    p = piece()
    assert with_language("fuzzy matching", p) == "fuzzy matching language:python"
    assert with_language("fuzzy matching language:python", p) == "fuzzy matching language:python"
    assert with_language("x", piece(strict=False)) == "x"
    assert with_language("x", piece(lang=None)) == "x"
    assert split_qualifiers("bpm language:python stars:>=5") == (["bpm"], ["language:python", "stars:>=5"])


class FakeGH:
    def __init__(self):
        self.calls = []

    def search_repos(self, q, sort=None, per_page=None):
        self.calls.append((q, sort))
        return [R(len(self.calls), f"o/r{len(self.calls)}")], 1


def test_strategy_query_shapes(ctx):
    fake = FakeGH()
    ctx.gh = fake
    p = piece(long="fuzzy string matching language:python", short="fuzzy matching language:python",
              alternates=["string similarity", "name matching", "third one"], topics=["fuzzy-matching", "b", "c"])
    for s in ("A", "B", "C", "D", "E", "E-scaled", "alt", "topic", "readme"):
        STRATEGIES[s](ctx, p)
    assert fake.calls == [
        ("fuzzy string matching language:python", None),
        ("fuzzy string matching language:python stars:>=5000", None),
        ("fuzzy string matching language:python", "stars"),
        ("fuzzy matching language:python", None),
        ("fuzzy matching language:python stars:>=5000", "stars"),
        ("fuzzy matching language:python stars:>=500", "stars"),  # small piece: scaled floor
        ("string similarity language:python", None),  # alternates_by_size.small_focused = 2
        ("name matching language:python", None),
        ("topic:fuzzy-matching language:python", "stars"),  # max_topics = 2
        ("topic:b language:python", "stars"),
        ("fuzzy matching in:readme language:python", None),
    ]


def test_big_piece_uses_5000_floor_and_npm_skips_python(ctx):
    fake = FakeGH()
    ctx.gh = fake
    p = piece(size=SizeClass.BIG_STANDARD, short="vector database", strict=False)
    STRATEGIES["E-scaled"](ctx, p)
    assert fake.calls == [("vector database stars:>=5000", "stars")]
    assert STRATEGIES["npm"](ctx, p) == []  # python piece: no npm lookup
    assert STRATEGIES["web"](ctx, p) == []  # stub hook


def test_sets_and_weights(ctx):
    for name in ("A", "B", "C", "D", "E", "DE", "DE-scaled", "DE+topic", "DE+awesome", "puzzle"):
        assert name in STRATEGY_SETS
        assert all(s in STRATEGIES for s in STRATEGY_SETS[name])
    assert resolve_set(ctx, None)[0] == ctx.cfg.get_path("search.default_strategy_set")
    assert resolve_set(ctx, "D+E-scaled+topic")[1] == ["D", "E-scaled", "topic"]
    with pytest.raises(ValueError):
        resolve_set(ctx, "nope")
    assert strategy_weight(ctx, "A") == ctx.cfg.get_path("search.strategy_weights.long")
    assert strategy_weight(ctx, "E-scaled") == ctx.cfg.get_path("search.strategy_weights.E")


def test_repo_from_url():
    assert repo_from_url("git+https://github.com/taskforcesh/bullmq.git") == "taskforcesh/bullmq"
    assert repo_from_url("https://github.com/bee-queue/bee-queue#readme") == "bee-queue/bee-queue"
    assert repo_from_url("git@github.com:a/b.git") == "a/b"
    assert repo_from_url("https://gitlab.com/a/b") is None


# -- awesome lists -------------------------------------------------------------

AWESOME_MD = """# Awesome Python [![Awesome](https://awesome.re/badge.svg)](https://github.com/sindresorhus/awesome)

## Contents
- [Audio](#audio)

## Audio

*Libraries for manipulating audio and its metadata.*

- Audio
    - [librosa](https://github.com/librosa/librosa) - Python library for audio and music analysis.
    - [dejavu](https://github.com/worldveil/dejavu) - Audio fingerprinting and recognition.
- Metadata
    - [mutagen](https://github.com/quodlibet/mutagen) - A Python module to handle audio metadata.

## Text Processing

- [thefuzz](https://github.com/seatgeek/thefuzz) - Fuzzy String Matching in Python.
- [RapidFuzz](https://github.com/rapidfuzz/RapidFuzz/) - Rapid fuzzy string matching.

```
- [not](https://github.com/in/codeblock)
```
"""


def test_awesome_parse_lines_and_headings():
    lines = aw.parse_lines(AWESOME_MD, self_repo="vinta/awesome-python")
    repos = [ln.repo for ln in lines]
    # the badge sits on a heading line, the code block is skipped, trailing / stripped
    assert repos == ["librosa/librosa", "worldveil/dejavu", "quodlibet/mutagen",
                     "seatgeek/thefuzz", "rapidfuzz/RapidFuzz"]
    dejavu = lines[1]
    assert dejavu.headings == ["Awesome Python", "Audio"]
    assert dejavu.text.startswith("dejavu - Audio fingerprinting")
    assert lines[-1].headings == ["Awesome Python", "Text Processing"]


def test_awesome_best_lines_scoring():
    p = piece(size=SizeClass.SMALL_FOCUSED, short="fuzzy matching language:python",
              alternates=["string similarity"], topics=["fuzzy-matching"])
    kw = piece_keywords(p)
    assert kw["fuzzy"] == 2.0 and "python" not in kw
    best = aw.best_lines(aw.parse_lines(AWESOME_MD), kw, min_score=2.0, limit=3)
    assert [b.repo for b in best] == ["seatgeek/thefuzz", "rapidfuzz/RapidFuzz"]
    # heading alone does not qualify a line
    ln = aw.ListLine(repo="a/b", text="something else", headings=["Fuzzy Matching"])
    assert aw.score_line(ln, kw) == 0.0
    ln2 = aw.ListLine(repo="a/b", text="fuzzy names", headings=["String matching"])
    assert aw.score_line(ln2, kw) == pytest.approx(2.0 + 1.0 + 0.5 * (1.5 + 2.0))  # fuzzy + name (title); heading: string, matching


def test_awesome_first_repo_link_skips_non_repos():
    assert aw.first_repo_link("see https://github.com/sponsors/x and https://github.com/a/b.git") == "a/b"
    assert aw.first_repo_link("no links here") is None
    assert aw.is_awesome_list("sindresorhus/awesome-nodejs")


# -- recorded end-to-end (tests/fixtures/http) --------------------------------

FIX = Path(__file__).parent / "fixtures"


def _test_pieces():
    from puzzle.evaluate import fixture_pieces, load_fixture

    items = {p.id: p for p, _ in fixture_pieces(load_fixture(FIX / "testset.yaml"))}
    return items


def test_recorded_search_piece_puzzle_set(ctx):
    items = _test_pieces()
    ps = search_piece(ctx, items["2d"], "puzzle")
    names = [c.full_name for c in ps.candidates if not c.dropped]
    assert names[0] == "worldveil/dejavu"
    # top keep_top by fused score, plus at most one nominee per query run
    assert len(names) <= ctx.cfg.get_path("search.keep_top") + len({(h.strategy, h.query) for c in ps.candidates for h in c.hits})
    assert ps.strategies == STRATEGY_SETS["puzzle"]
    assert all(c.hits for c in ps.candidates)
    assert ps.stats.search_calls >= 2  # recorded responses still count as calls (no cache in tmp DB)
    assert ps.stats.trimmed_bytes > 0


def test_recorded_search_ts_piece_uses_npm_and_awesome(ctx):
    items = _test_pieces()
    ps = search_piece(ctx, items["4d"], "puzzle")
    strategies = {h.strategy for c in ps.candidates for h in c.hits}
    assert {"D", "npm", "awesome"} <= strategies
    sr = search(ctx, PieceSet(plan_title="t", pieces=[items["4d"], items["2d"]]), "DE", only=["2d"])
    assert [p.piece_id for p in sr.pieces] == ["2d"] and sr.strategy_set == "DE"
    assert sr.stats.search_calls == 2 or sr.stats.cached_calls >= 1


@pytest.mark.live
def test_live_search_piece_de(live_ctx):
    items = _test_pieces()
    ps = search_piece(live_ctx, items["2d"], "DE")
    assert any(c.full_name == "worldveil/dejavu" and c.rank <= 3 for c in ps.candidates)


def test_split_multi_query_weight():
    # alt ran 2 queries that both rank repo 2 first; D ranks repo 1 first
    runs = [RunHits("D", "q", [R(1)]), RunHits("alt", "a1", [R(2)]), RunHits("alt", "a2", [R(2)])]
    plain = fuse(runs, {"D": 1.0, "alt": 0.7}, k=5)
    split = fuse(runs, {"D": 1.0, "alt": 0.7}, k=5, split_multi_query=True)
    assert plain[0].repo_id == 2  # 2 x 0.7/6 beats 1/6: more queries outvote
    assert split[0].repo_id == 1 and split[1].fused_score == pytest.approx(0.7 / 6, abs=1e-6)


def test_fusion_nominates_each_querys_top_hit():
    from puzzle.models import Repo
    from puzzle.search.fusion import RunHits, fuse

    def r(i):
        return Repo(id=i, full_name=f"o/r{i}")
    main = RunHits("D", "app updater", [r(i) for i in range(1, 13)])
    alts = [RunHits("alt", "macos updater", [r(99)] + [r(i) for i in range(1, 4)]),
            RunHits("alt", "auto update", [r(i) for i in range(1, 4)]),
            RunHits("alt", "software update", [r(i) for i in range(2, 5)])]
    weights = {"D": 1.0, "alt": 0.7}
    plain = fuse([main, *alts], weights, 5, keep_top=10, split_multi_query=True)
    assert 99 not in [c.repo_id for c in plain if not c.dropped]  # 0.7/3/6 = 0.039 < D's rank 10
    nom = fuse([main, *alts], weights, 5, keep_top=10, split_multi_query=True, nominate_top=1)
    live = [c for c in nom if not c.dropped]
    assert live[-1].repo_id == 99 and live[-1].rank == 11 and len(live) == 11


def test_fusion_one_hit_per_query_per_repo_forks_dont_inflate_parent():
    from puzzle.models import Repo
    from puzzle.search.fusion import RunHits, fuse

    parent = Repo(id=1, full_name="o/parent")
    forks = [Repo(id=10 + i, full_name=f"f{i}/parent", is_fork=True) for i in range(3)]
    star = Repo(id=2, full_name="o/star")
    q1 = RunHits("D", "q", [star, *forks, parent])
    q2 = RunHits("E", "q2", [star])
    out = fuse([q1, q2], {"D": 1.0, "E": 1.0}, 5, parent_of=lambda r: (1, "o/parent"), keep_top=10)
    live = [c for c in out if not c.dropped]
    assert live[0].full_name == "o/star"
    p = next(c for c in live if c.repo_id == 1)
    assert len([h for h in p.hits if h.strategy == "D"]) == 1 and p.hits[0].rank == 2
