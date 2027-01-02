"""Stage 4 (filter + score) tests. Offline: synthetic repos in a temp DB, constructed
HTTP fixtures for deep checks, recorded real responses for one repo, fixture LLM."""

from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta

import pytest

from conftest import put_fixture
from puzzle import fakestars, signals
from puzzle.config import load_config
from puzzle.github import API, STAR_ACCEPT
from puzzle.models import (
    Candidate,
    LicenseClass,
    Mode,
    Piece,
    PieceSearch,
    PieceSet,
    QuerySet,
    Repo,
    SearchResult,
    SizeClass,
    StrategyHit,
)
from puzzle.score import deep_check_repo, fit_prompt, score

NOW = datetime.now(UTC)


def iso(days_ago: float = 0, base: datetime = NOW) -> str:
    return (base - timedelta(days=days_ago)).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def mk_repo(rid: int, full_name: str, **kw) -> Repo:
    d = dict(id=rid, full_name=full_name, description="", stars=2000, license_spdx="MIT",
             pushed_at=iso(10), language="Python", topics=[])
    d.update(kw)
    return Repo(**d)


def mk_piece(pid="p1", title="Fuzzy-match artist and track names", short="fuzzy matching language:python",
             size=SizeClass.SMALL_FOCUSED, **kw) -> Piece:
    return Piece(id=pid, title=title, size=size, language="python",
                 queries=QuerySet(short=short, **kw))


def mk_search(piece_id: str, repos: list[Repo], dropped: dict[int, str] | None = None) -> PieceSearch:
    cands = []
    for i, r in enumerate(repos):
        cands.append(Candidate(repo_id=r.id, full_name=r.full_name, rank=i + 1,
                               fused_score=1.0 / (10 + i), hits=[StrategyHit(strategy="D", query="q", rank=i + 1)],
                               dropped=(dropped or {}).get(r.id)))
    return PieceSearch(piece_id=piece_id, strategies=["D"], candidates=cands)


def run(ctx, pieces: list[Piece], searches: list[PieceSearch], repos: list[Repo], deep: int = 0, llm: bool = False):
    for r in repos:
        ctx.db.upsert_repo(r)
    ctx.cfg["score"]["finalists_for_deep_checks"] = deep
    ctx.cfg["score"]["llm_fit"] = llm
    return score(ctx, PieceSet(plan_title="t", pieces=pieces), SearchResult(pieces=searches, strategy_set="test"))


def by_name(result, piece_id="p1"):
    ps = next(p for p in result.pieces if p.piece_id == piece_id)
    return {s.full_name: s for s in ps.scores}, ps.scores


# ---------------------------------------------------------------------------
# text + gates
# ---------------------------------------------------------------------------


def test_tokens_stem_and_synonyms():
    assert signals.norm_token("matching") == signals.norm_token("matches") == "match"
    assert signals.norm_token("bpm") == signals.norm_token("tempo") == signals.norm_token("beats")
    assert signals.norm_token("tagger") == signals.norm_token("tags")
    assert "python" not in signals.tokens("audio metadata language:python library")
    assert signals.strip_qualifiers("bpm language:python stars:>=500 topic:audio-analysis").split() == ["bpm", "audio-analysis"]


def test_not_software_and_superseded_heuristics():
    assert signals.not_software(mk_repo(1, "vinta/awesome-python", description="An opinionated list of awesome Python frameworks"))
    assert signals.not_software(mk_repo(2, "x/py-tutorials", description="Python tutorials for beginners"))
    assert signals.not_software(mk_repo(3, "x/linux", description="Read-only mirror of the kernel tree"))
    assert signals.not_software(mk_repo(4, "a/b", description="A curated list of fuzzy matching resources"))
    assert signals.not_software(mk_repo(5, "rapidfuzz/RapidFuzz", description="Rapid fuzzy string matching in Python")) is None
    assert signals.not_software(mk_repo(6, "x/font-awesome", description="The iconic SVG, font, and CSS toolkit")) is None
    assert signals.superseded("This library is deprecated, use thefuzz instead")
    assert signals.superseded("Fuzzy String Matching in Python") is None


def test_hard_and_soft_gates(ctx):
    good = mk_repo(10, "rapidfuzz/RapidFuzz", description="Rapid fuzzy string matching", stars=4200)
    arch = mk_repo(11, "seatgeek/fuzzywuzzy", description="Fuzzy String Matching in Python", archived=True, stars=9000)
    fork = mk_repo(12, "someone/RapidFuzz", description="Rapid fuzzy string matching", is_fork=True)
    tmpl = mk_repo(13, "x/fuzzy-template", description="fuzzy matching template", is_template=True)
    awesome = mk_repo(14, "x/awesome-fuzzy", description="A curated list of fuzzy matching tools")
    nolic = mk_repo(15, "y/fuzzymatch", description="fuzzy matching of names", license_spdx=None, stars=800)
    gpl = mk_repo(16, "z/fuzzy-gpl", description="fuzzy matching", license_spdx="GPL-3.0", stars=3000)
    tiny = mk_repo(17, "t/fuzzy-tiny", description="fuzzy name matching", stars=60)
    dropped = mk_repo(18, "d/fuzzy-dropped", description="fuzzy matching")
    repos = [arch, good, fork, tmpl, awesome, nolic, gpl, tiny, dropped]
    res = run(ctx, [mk_piece()], [mk_search("p1", repos, dropped={18: "mirror"})], repos)
    s, ordered = by_name(res)

    for name in ("seatgeek/fuzzywuzzy", "someone/RapidFuzz", "x/fuzzy-template", "x/awesome-fuzzy", "d/fuzzy-dropped"):
        assert not s[name].eligible and s[name].allowed_modes == []
    assert [g.name for g in s["seatgeek/fuzzywuzzy"].gates if not g.passed] == ["archived"]
    assert any(g.name == "is_software" and not g.passed for g in s["x/awesome-fuzzy"].gates)

    assert s["y/fuzzymatch"].eligible and s["y/fuzzymatch"].allowed_modes == [Mode.REFERENCE]
    assert "no-license" in s["y/fuzzymatch"].flags and s["y/fuzzymatch"].license_class == LicenseClass.NONE
    assert s["z/fuzzy-gpl"].allowed_modes == [Mode.REFERENCE] and "gpl" in s["z/fuzzy-gpl"].flags
    assert set(s["rapidfuzz/RapidFuzz"].allowed_modes) == {Mode.DEPEND, Mode.COPY, Mode.ADAPT, Mode.REFERENCE}
    # 60 stars < 0.25 x 500 floor: below-floor and no depend, but still eligible
    assert "below-floor" in s["t/fuzzy-tiny"].flags and Mode.DEPEND not in s["t/fuzzy-tiny"].allowed_modes
    assert s["t/fuzzy-tiny"].eligible

    # ordering: eligible first by total, ineligible last
    elig = [x.eligible for x in ordered]
    assert elig == sorted(elig, reverse=True)
    totals = [x.total for x in ordered if x.eligible]
    assert totals == sorted(totals, reverse=True)
    assert ordered[0].full_name == "rapidfuzz/RapidFuzz"
    # explainable: parts carry weights, details and the total matches the weighted mean
    top = ordered[0]
    assert {p.name for p in top.parts} == {"fit", "health", "popularity", "adoption", "license", "authenticity"}
    # default combine is "gated": total = fit^1.5 x weighted mean of the other parts
    fit = next(p for p in top.parts if p.name == "fit")
    rest = [p for p in top.parts if p.name != "fit"]
    wm = sum(p.value * p.weight for p in rest) / sum(p.weight for p in rest)
    assert abs(fit.value ** 1.5 * wm - top.total) < 1e-3 and all(p.detail for p in top.parts)
    assert top.explain().startswith(f"{top.total:.3f} from fit=")


def test_superseded_flag_drops_depend(ctx):
    old = mk_repo(20, "o/oldfuzz", description="Fuzzy matching. Deprecated: use rapidfuzz instead", stars=5000)
    res = run(ctx, [mk_piece()], [mk_search("p1", [old])], [old])
    s, _ = by_name(res)
    assert "superseded" in s["o/oldfuzz"].flags and Mode.DEPEND not in s["o/oldfuzz"].allowed_modes


# ---------------------------------------------------------------------------
# part math
# ---------------------------------------------------------------------------


def test_lexical_fit_prefers_matching_repo():
    p = mk_piece()
    match = mk_repo(1, "rapidfuzz/RapidFuzz", description="Rapid fuzzy string matching in Python using Levenshtein")
    other = mk_repo(2, "a/webframework", description="A web framework for building APIs")
    vm, evm = signals.lexical_fit(p, match)
    vo, _ = signals.lexical_fit(p, other)
    assert vm > 0.4 > vo
    assert "fuzzy" in evm["matched"] and "match" in evm["matched"]
    # compound name: 'fuzzy' found inside 'thefuzz' counts partially
    v, ev = signals.lexical_fit(p, mk_repo(3, "seatgeek/thefuzz", description=""))
    assert ev["matched"].get("fuzzy") == 0.6 and v > 0


def test_popularity_scales_with_floor():
    def small(s):
        return signals.popularity_part(s, 500)[0]

    def big(s):
        return signals.popularity_part(s, 5000)[0]
    assert abs(small(500) - 0.5) < 0.01 and abs(big(5000) - 0.5) < 0.01
    assert 0.3 < small(300) < 0.5            # niche repo for a small piece is not zero
    assert big(300) < small(300)
    assert small(10) == 0.02 and small(1_000_000) == 1.0
    assert small(100) < small(1000) < small(4000)


def test_health_recency_softened_for_small_pieces():
    stale = signals.recency_value(800, SizeClass.SMALL_FOCUSED, 540, 1095)
    stale_big = signals.recency_value(800, SizeClass.BIG_STANDARD, 540, 1095)
    assert stale > stale_big
    assert signals.recency_value(30, SizeClass.BIG_STANDARD, 540, 1095) == 1.0
    assert signals.recency_value(5000, SizeClass.BIG_STANDARD, 540, 1095) == 0.05


def test_health_part_with_deep_signals():
    cfg = load_config()["score"]
    r = mk_repo(1, "a/b", pushed_at=iso(5))
    deep = {"contributors": 80, "latest_release": {"published_at": iso(30)},
            "issue_close": {"median_days": 2.0, "n": 20}}
    v, detail, ev = signals.health_part(r, SizeClass.BIG_STANDARD, NOW, cfg, deep)
    assert v > 0.95 and "80 contributors" in detail
    v2, d2, _ = signals.health_part(r, SizeClass.BIG_STANDARD, NOW, cfg, {"contributors": 1})
    assert v2 < v and "neutral" in d2
    med, n = signals.median_days_to_close([
        {"created_at": iso(10), "closed_at": iso(9)}, {"created_at": iso(10), "closed_at": iso(5)},
        {"created_at": iso(10), "closed_at": iso(0)}, {"created_at": iso(3), "closed_at": iso(2), "is_pr": True}])
    assert n == 3 and abs(med - 5) < 0.01


def test_license_part_values():
    pub = {"distribution": "public"}
    assert signals.license_part("MIT", pub)[0] == 1.0
    assert signals.license_part("LGPL-3.0", pub)[0] == 0.65
    assert signals.license_part("GPL-3.0", pub)[0] == 0.25
    assert signals.license_part("GPL-3.0", {"distribution": "private"})[0] == 0.8
    assert signals.license_part("NOASSERTION", pub)[0] == 0.5
    assert signals.license_part(None, pub)[0] == 0.1


def test_adoption_missing_is_neutral():
    assert signals.adoption_part(None)[0] == 0.5
    v, d, _ = signals.adoption_part({"found": False})
    assert v == 0.5 and "neutral" in d
    v, d, _ = signals.adoption_part({"found": True, "scorecard": 8.0, "dependents": 999,
                                     "packages": [{"system": "PYPI", "name": "x", "versions": 3}],
                                     "primary_package": "pypi:x", "dependents_version": "1.0"})
    assert v > 0.9 and "999 dependents" in d


# ---------------------------------------------------------------------------
# fake stars
# ---------------------------------------------------------------------------


def steady_page(start: datetime, n=100, every_hours=24.0, prefix="u"):
    return [{"starred_at": iso(0, start + timedelta(hours=i * every_hours)), "login": f"{prefix}{i}"} for i in range(n)]


def test_sample_pages_plan():
    assert fakestars.sample_pages(10, 4, 400) == [1, 4, 7, 10]
    assert fakestars.sample_pages(3, 4, 400) == [1, 2, 3]
    assert fakestars.sample_pages(1000, 4, 400)[-1] == 400


def test_burst_detection_synthetic():
    t0 = NOW - timedelta(days=800)
    pages = {1: steady_page(t0), 4: steady_page(t0 + timedelta(days=200)), 7: steady_page(t0 + timedelta(days=400)),
             10: steady_page(t0 + timedelta(days=600))}
    clean = fakestars.detect_bursts(pages, burst_ratio=8.0, window=25)
    assert clean.bursts == [] and fakestars.authenticity_value(clean)[0] == 1.0

    pages[7] = steady_page(t0 + timedelta(days=400), every_hours=0.02, prefix="ghost")  # 100 stars in 2 hours
    rep = fakestars.detect_bursts(pages, burst_ratio=8.0, window=25)
    assert rep.bursts and all(b["page"] == 7 for b in rep.bursts) and not rep.launch_only
    assert rep.ratio >= 8
    # burst alone dents the score; ghost accounts make it suspicious
    assert fakestars.authenticity_value(rep)[0] == 0.7
    ghosts = fakestars.check_ghosts(rep, lambda login: {"public_repos": 0, "followers": 0, "created_at": "2015-01-01T00:00:00Z"}, 5, 0.5)
    assert ghosts.suspicious and ghosts.ghosts_checked == 5
    assert fakestars.authenticity_value(ghosts)[0] < 0.3
    real = fakestars.detect_bursts(pages, 8.0, 25)
    real = fakestars.check_ghosts(real, lambda login: {"public_repos": 12, "followers": 40, "created_at": "2015-01-01T00:00:00Z"}, 5, 0.5)
    assert not real.suspicious and real.ghost_ratio == 0.0


def test_launch_spike_is_milder():
    t0 = NOW - timedelta(days=800)
    pages = {1: steady_page(t0, every_hours=0.05), 2: steady_page(t0 + timedelta(days=100)),
             3: steady_page(t0 + timedelta(days=300)), 4: steady_page(t0 + timedelta(days=500))}
    rep = fakestars.detect_bursts(pages, 8.0, 25)
    assert rep.launch_only and fakestars.authenticity_value(rep)[0] == 0.85


def test_ghost_heuristic():
    assert fakestars.is_ghost({"public_repos": 0, "followers": 0}, None)
    assert fakestars.is_ghost({"public_repos": 3, "followers": 2, "created_at": iso(3)}, iso(1))
    assert not fakestars.is_ghost({"public_repos": 3, "followers": 2, "created_at": iso(300)}, iso(1))


def test_stargazer_sampling_handles_pagination_cap():
    calls = []

    def page_fn(p):
        calls.append(p)
        if p > 400:  # GitHub refuses pages past its cap
            return [], None
        return [{"starred_at": iso(p), "login": f"u{p}"}], 900

    pages, last, capped, errs = fakestars.sample_stargazers(page_fn, 4, cap=1000)
    assert last == 900 and capped and 1 in pages and max(pages) <= 400 and errs


# ---------------------------------------------------------------------------
# LLM fit
# ---------------------------------------------------------------------------


def test_llm_fit_used_from_fixture(ctx, tmp_path):
    # fixture LLM keyed by tag fit-<piece id>; write it into the ctx's fixture dir copy
    from puzzle.llm import FixtureLLM

    ctx.llm = FixtureLLM(tmp_path / "llm")
    (tmp_path / "llm").mkdir()
    (tmp_path / "llm" / "fit-score-llm.json").write_text(json.dumps({"ratings": [
        {"repo": "a/namematch", "score": 3, "why": "exactly fuzzy name matching"},
        {"repo": "b/fuzzy-matching-everything", "score": 0, "why": "unrelated despite the name"}]}))
    a = mk_repo(30, "a/namematch", description="Compare artist names approximately")
    b = mk_repo(31, "b/fuzzy-matching-everything", description="fuzzy matching fuzzy matching")
    res = run(ctx, [mk_piece("score-llm")], [mk_search("score-llm", [b, a])], [a, b], llm=True)
    s, ordered = by_name(res, "score-llm")
    fa = next(p for p in s["a/namematch"].parts if p.name == "fit")
    fb = next(p for p in s["b/fuzzy-matching-everything"].parts if p.name == "fit")
    assert fa.evidence["llm_rating"] == 3 and fb.evidence["llm_rating"] == 0
    assert fa.value > fb.value and ordered[0].full_name == "a/namematch"
    assert "LLM 3/3" in fa.detail


def test_llm_fit_failure_falls_back_to_lexical(ctx):
    # no fixture for this piece tag -> FixtureLLM raises -> lexical only, logged in evidence
    a = mk_repo(40, "rapidfuzz/RapidFuzz", description="Rapid fuzzy string matching")
    res = run(ctx, [mk_piece("score-nofixture")], [mk_search("score-nofixture", [a])], [a], llm=True)
    s, _ = by_name(res, "score-nofixture")
    fit = next(p for p in s["rapidfuzz/RapidFuzz"].parts if p.name == "fit")
    assert "llm_rating" not in fit.evidence and "LLM fit failed" in fit.evidence["llm"]
    assert fit.value > 0


def test_fit_prompt_lists_candidates():
    p = mk_piece()
    from puzzle.score import _State

    st = _State(piece=p, cand=Candidate(repo_id=1, full_name="a/b"), repo=mk_repo(1, "a/b", description="desc"))
    txt = fit_prompt(p, [st])
    assert "a/b" in txt and "0-3" in txt and p.title in txt


# ---------------------------------------------------------------------------
# deep checks with constructed fixtures (deterministic)
# ---------------------------------------------------------------------------


def write_burst_repo_fixtures(fx, fn: str, ghosts: bool):
    t0 = NOW - timedelta(days=900)
    link = f'<{API}/repositories/1/stargazers?per_page=100&page=2>; rel="next", <{API}/repositories/1/stargazers?per_page=100&page=10>; rel="last"'
    page_start = {1: 0, 4: 200, 7: 400, 10: 600}
    for p, day in page_start.items():
        if p == 7:
            rows = steady_page(t0 + timedelta(days=day), every_hours=0.02, prefix="ghost")
        else:
            rows = steady_page(t0 + timedelta(days=day), prefix=f"p{p}u")
        body = [{"starred_at": r["starred_at"], "user": {"login": r["login"]}} for r in rows]
        put_fixture(fx, f"{API}/repos/{fn}/stargazers?per_page=100&page={p}", body, accept=STAR_ACCEPT, link=link)
    for i in range(100):
        user = {"login": f"ghost{i}", "public_repos": 0 if ghosts else 9, "followers": 0 if ghosts else 30,
                "created_at": "2016-01-01T00:00:00Z"}
        put_fixture(fx, f"{API}/users/ghost{i}", user)
    put_fixture(fx, f"{API}/repos/{fn}/contributors?per_page=1&anon=1", [{"login": "x"}],
                link=f'<{API}/x?page=2>; rel="next", <{API}/x?page=42>; rel="last"')
    put_fixture(fx, f"{API}/repos/{fn}/releases?per_page=1", [{"tag_name": "v2.0", "published_at": iso(20)}])
    issues = [{"created_at": iso(30 + i), "closed_at": iso(28 + i), "comments": 1} for i in range(10)]
    put_fixture(fx, f"{API}/repos/{fn}/issues?state=closed&per_page=30&sort=updated", issues)
    owner, name = fn.lower().split("/")
    put_fixture(fx, f"https://api.deps.dev/v3/projects/github.com%2F{owner}%2F{name}", "project not found", status=404)


def test_deep_checks_flag_star_burst_and_store_facts(synth_ctx):
    fn = "synth/burstlib"
    write_burst_repo_fixtures(synth_ctx.fx, fn, ghosts=True)
    repo = mk_repo(900, fn, description="fuzzy matching of names", stars=1000)
    other = mk_repo(901, "synth/plain", description="fuzzy matching", stars=900)  # no fixtures: errors -> neutral
    res = run(synth_ctx, [mk_piece()], [mk_search("p1", [repo, other])], [repo, other], deep=2)
    s, _ = by_name(res)
    b = s[fn]
    auth = next(p for p in b.parts if p.name == "authenticity")
    assert "star-burst" in b.flags and auth.value < 0.3 and auth.evidence["suspicious"]
    health = next(p for p in b.parts if p.name == "health")
    assert health.evidence["contributors"] == 42 and health.evidence["issue_median_days"] == 2.0
    adoption = next(p for p in b.parts if p.name == "adoption")
    assert adoption.value == 0.5 and "neutral" in adoption.detail
    # every deep signal is stored with provenance
    keys = {f["key"]: f["source"] for f in synth_ctx.db.facts(900)}
    assert keys["star_sample_v2"] == "github:stargazers+events" and keys["contributors"] == "github:contributors"
    assert keys["depsdev"] == "deps.dev:v3"
    # the repo with no fixtures degrades to neutral values and logs errors, never crashes
    p = s["synth/plain"]
    ph = next(x for x in p.parts if x.name == "health")
    assert ph.evidence.get("errors") and p.eligible

    # rerun: facts are reused, so no HTTP is needed at all (empty fixture dir would raise)
    for f in synth_ctx.fx.iterdir():
        f.unlink()
    res2 = run(synth_ctx, [mk_piece()], [mk_search("p1", [repo])], [repo], deep=1)
    s2, _ = by_name(res2)
    assert "star-burst" in s2[fn].flags


def test_deep_checks_real_accounts_no_flag(synth_ctx):
    fn = "synth/organic"
    write_burst_repo_fixtures(synth_ctx.fx, fn, ghosts=False)
    repo = mk_repo(902, fn, description="fuzzy matching", stars=1000)
    res = run(synth_ctx, [mk_piece()], [mk_search("p1", [repo])], [repo], deep=1)
    s, _ = by_name(res)
    auth = next(p for p in s[fn].parts if p.name == "authenticity")
    assert "star-burst" not in s[fn].flags and auth.value == 0.7


def test_deep_checks_only_for_finalists(synth_ctx):
    repos = [mk_repo(910 + i, f"synth/r{i}", description="fuzzy matching", stars=100) for i in range(5)]
    res = run(synth_ctx, [mk_piece()], [mk_search("p1", repos)], repos, deep=2)
    checked = [s for s in res.pieces[0].scores
               if next(p for p in s.parts if p.name == "fit").evidence.get("deep_checked")]
    assert len(checked) == 2
    assert {f["key"] for r in repos[2:] for f in synth_ctx.db.facts(r.id)} == set()


# ---------------------------------------------------------------------------
# recorded real responses (worldveil/dejavu), replayed offline
# ---------------------------------------------------------------------------

DEJAVU = Repo(id=14512299, full_name="worldveil/dejavu", description="Audio fingerprinting and recognition in Python",
              stars=6800, license_spdx="MIT", pushed_at="2024-06-01T00:00:00Z", language="Python",
              topics=["audio-fingerprinting"])


def test_recorded_deep_checks_dejavu(ctx):
    ctx.db.upsert_repo(DEJAVU)
    out = deep_check_repo(ctx, DEJAVU, ctx.cfg["score"])
    if any("OfflineMiss" in e for e in out["errors"]):
        pytest.skip("recorded dejavu fixtures missing (record with scripts in the score agent notes)")
    assert out["contributors"] and out["contributors"] > 5
    # GitHub hid stargazer lists when this was recorded (Dec 2026: REST 404), so the events feed is
    # used; dejavu is quiet (11 stars in 90 days), too few to judge -> forks-per-star fallback
    sg = out["stargazers"]
    assert sg["source"] == "events" and not sg["checked"] and "only 11 stars" in sg["reason"]
    # deps.dev lists a republished copy (pydejavu-rollong) as built from this repo; it is not dejavu's own
    assert out["depsdev"]["found"] and out["depsdev"].get("primary_package") is None
    assert ctx.db.get_fact(DEJAVU.id, "star_sample_v2") is not None
    assert {f["source"] for f in ctx.db.facts(DEJAVU.id)} >= {"github:contributors", "deps.dev:v3", "github:stargazers+events"}


# ---------------------------------------------------------------------------
# live (opt-in)
# ---------------------------------------------------------------------------


@pytest.mark.live
def test_live_score_real_repos(live_ctx):
    ids = {}
    for name in ("librosa/librosa", "worldveil/dejavu", "aubio/aubio"):
        r = live_ctx.gh.get_repo(name)
        assert r is not None
        ids[name] = r
    piece = Piece(id="live-tempo", title="Detect a song's tempo (BPM) from audio", size=SizeClass.BIG_STANDARD,
                  language="python", queries=QuerySet(short="bpm language:python", alternates=["tempo detection"]))
    ps = mk_search("live-tempo", list(ids.values()))
    live_ctx.cfg["score"]["finalists_for_deep_checks"] = 2
    res = score(live_ctx, PieceSet(plan_title="live", pieces=[piece]), SearchResult(pieces=[ps], strategy_set="live"))
    scores = res.pieces[0].scores
    assert len(scores) == 3 and all(s.parts for s in scores)
    assert scores[0].total >= scores[-1].total


def test_depsdev_primary_package_ignores_republished_copies():
    from puzzle.depsdev import primary_package

    pk = [{"system": "PYPI", "name": "pydejavu-rollong", "versions": 4}]
    assert primary_package(pk, "dejavu", "worldveil") is None
    assert primary_package([{"system": "PYPI", "name": "aubio-ledfx", "versions": 2}], "aubio") is None
    assert primary_package([{"system": "PYPI", "name": "PyDejavu", "versions": 3}], "dejavu")["name"] == "PyDejavu"
    assert primary_package([{"system": "NPM", "name": "prisma", "versions": 9}], "orm", "prisma")["name"] == "prisma"
    assert primary_package([{"system": "GO", "name": "github.com/a/b", "versions": 9}], "b") is None


def test_fork_ratio_proxy_when_stargazers_hidden():
    v, d, ev = fakestars.fork_ratio_proxy(20000, 30, 0.8)
    assert v <= 0.55 and "weak" in d
    v, d, ev = fakestars.fork_ratio_proxy(10000, 1200, 0.8)
    assert v == 0.8


# --- fake stars from the events feed (stargazer lists hidden) ---

def _feed(n: int, every_hours: float = 2.0, prefix: str = "u") -> dict:
    t0 = NOW - timedelta(days=5)
    stars = [{"login": f"{prefix}{i}", "starred_at": (t0 + timedelta(hours=i * every_hours)).isoformat()}
             for i in range(n)]
    return {"stars": stars, "forks": 4, "events": n + 10}


def test_is_throwaway_needs_empty_and_young():
    starred = iso(1)
    assert fakestars.is_throwaway({"public_repos": 0, "followers": 0, "created_at": iso(5)}, starred)
    assert not fakestars.is_throwaway({"public_repos": 0, "followers": 0, "created_at": iso(400)}, starred)  # old empty: common, organic
    assert not fakestars.is_throwaway({"public_repos": 4, "followers": 0, "created_at": iso(5)}, starred)   # young but active
    assert not fakestars.is_throwaway(None, starred)


def test_recent_star_report_flags_throwaway_wave():
    def young_empty(login):
        return {"public_repos": 0, "followers": 0, "created_at": (NOW - timedelta(days=6)).isoformat()}

    rep = fakestars.recent_star_report(_feed(40), young_empty, sample_n=8)
    assert rep.checked and rep.sampled == 8 and rep.throwaway == 8 and rep.suspicious
    assert fakestars.recent_value(rep)[0] < 0.3


def test_recent_star_report_organic_and_too_few():
    def mixed(login):  # old empty accounts are normal: many real users never publish a repo
        return {"public_repos": 0, "followers": 0, "created_at": "2019-01-01T00:00:00Z"}

    rep = fakestars.recent_star_report(_feed(40), mixed, sample_n=8)
    assert rep.checked and rep.empty == 8 and rep.throwaway == 0 and not rep.suspicious
    assert fakestars.recent_value(rep)[0] == 1.0
    few = fakestars.recent_star_report(_feed(5), mixed)
    assert not few.checked and "only 5 stars" in few.reason


def test_deep_checks_fall_back_to_events_feed(synth_ctx):
    fn = "synth/eventlib"
    fx = synth_ctx.fx
    put_fixture(fx, f"{API}/repos/{fn}/stargazers?per_page=100&page=1", {"message": "Not Found"},
                accept=STAR_ACCEPT, status=404)
    feed = _feed(30, prefix="fresh")
    events = [{"type": "WatchEvent", "actor": {"login": s["login"]}, "created_at": s["starred_at"]}
              for s in feed["stars"]] + [{"type": "ForkEvent", "actor": {"login": "f"}, "created_at": iso(1)}]
    put_fixture(fx, f"{API}/repos/{fn}/events?per_page=100&page=1", events)
    for s in feed["stars"]:
        put_fixture(fx, f"{API}/users/{s['login']}", {"login": s["login"], "public_repos": 0, "followers": 0,
                                                       "created_at": (NOW - timedelta(days=6)).isoformat()})
    repo = mk_repo(903, fn, description="fuzzy matching", stars=2000)
    res = run(synth_ctx, [mk_piece()], [mk_search("p1", [repo])], [repo], deep=1)
    s, _ = by_name(res)
    auth = next(p for p in s[fn].parts if p.name == "authenticity")
    assert auth.evidence["source"] == "events" and auth.evidence["throwaway"] == 8
    assert "star-burst" in s[fn].flags and auth.value < 0.3


# --- lexical fit without an LLM: phrases, pool weighting, long descriptions ---

def _p(short, alts=(), title="t"):
    return Piece(id="x", title=title, size=SizeClass.SMALL_FOCUSED,
                 queries=QuerySet(short=short, alternates=list(alts)))


def test_phrase_joined_in_name_beats_scattered_words():
    piece = _p("now playing macos", ["now playing", "media remote"])
    cli = Repo(id=1, full_name="k/nowplaying-cli", description="macOS command-line utility for retrieving currently playing media")
    wall = Repo(id=2, full_name="e/wallpaper-engine", description="Wallpaper engine for macOS: now showing particles, playing "
                "music spectrum, sandbox, themes, uploads, rotation, transcoding and more features for every platform")
    f_cli, ev = signals.lexical_fit(piece, cli)
    f_wall, _ = signals.lexical_fit(piece, wall)
    assert ev["phrases"] == {"now play": 1.0} and f_cli > f_wall


def test_pool_weights_discount_terms_every_candidate_shares():
    piece = _p("graph visualization", ["interactive graph"])
    repos = [Repo(id=i, full_name=f"o/graph{i}", description="graph visualization") for i in range(8)]
    w = signals.pool_term_weights(piece, repos)
    assert w["graph"] == 0.4                     # every candidate has it: keeps the floor
    assert w["interactiv"] == 1.0                # nobody has it: full weight
    assert signals.pool_term_weights(piece, repos[:3]) == {}   # small pools left alone


def test_client_matches_bindings_and_long_descriptions_discounted():
    piece = _p("musicbrainz client")
    ngs = Repo(id=1, full_name="a/python-musicbrainzngs", description="Python bindings for Musicbrainz' NGS webservice")
    assert "client" in signals.lexical_fit(piece, ngs)[1]["matched"]
    assert signals.desc_strength(10) == 0.85 and signals.desc_strength(120) < 0.65


def test_llm_fit_averages_independent_passes(ctx, tmp_path):
    from puzzle.llm import FixtureLLM

    ctx.llm = FixtureLLM(tmp_path / "llm")
    (tmp_path / "llm").mkdir()
    for tag, rating in (("fit-avg", 3), ("fit-avg-s2", 2), ("fit-avg-s3", 3)):
        (tmp_path / "llm" / f"{tag}.json").write_text(json.dumps({"ratings": [
            {"repo": "a/namematch", "score": rating, "why": "fits"}]}))
    a = mk_repo(32, "a/namematch", description="Compare artist names approximately")
    res = run(ctx, [mk_piece("avg")], [mk_search("avg", [a])], [a], llm=True)
    fit = next(p for p in by_name(res, "avg")[0]["a/namematch"].parts if p.name == "fit")
    assert fit.evidence["llm_rating"] == 2.67 and "3 passes: [3, 2, 3]" in fit.evidence["llm"]
    assert "LLM 2.67/3" in fit.detail


def test_other_language_repo_cannot_be_copied(ctx):
    piece = mk_piece("lang", language_strict=True, language="python")
    py = mk_repo(50, "a/pyfuzz", description="fuzzy matching", language="Python")
    go = mk_repo(51, "b/gofuzz", description="fuzzy matching", language="Go")
    s, _ = by_name(run(ctx, [piece], [mk_search("lang", [py, go])], [py, go]), "lang")
    assert "other-language" in s["b/gofuzz"].flags and Mode.COPY not in s["b/gofuzz"].allowed_modes
    assert "other-language" not in s["a/pyfuzz"].flags and Mode.COPY in s["a/pyfuzz"].allowed_modes


def test_scoring_and_deciding_ask_our_gpl_version_too():
    """Unread candidates have only the scorer's license; for a read one, the files win, both ways."""
    from puzzle.decide import allowed_modes_for
    from puzzle.licenses import classify_spdx
    from puzzle.models import CandidateScore, LicenseFinding, Mode, ReadReport, ScorePart

    ours = {"project_license": "GPL-2.0-only", "distribution": "public"}

    def scored(spdx):
        v, detail, ev, lc, modes = signals.license_part(spdx, ours)
        return v, CandidateScore(piece_id="p", repo_id=1, full_name="a/one", total=0.5, license_class=lc, allowed_modes=modes,
                                 parts=[ScorePart(name="license", value=v, weight=1, detail=detail, evidence=ev)])

    def read(spdx):
        return ReadReport(repo_id=1, full_name="a/one", license=LicenseFinding(spdx=spdx, license_class=classify_spdx(spdx), source="file",
                                                                                         confidence=1.0))

    (low, apache), (high, mit) = scored("Apache-2.0"), scored("MIT")
    assert (low, high) == (0.25, 1.0) and apache.allowed_modes == [Mode.REFERENCE]
    assert allowed_modes_for(apache, None, ours)[0] == [Mode.REFERENCE]
    assert allowed_modes_for(mit, read("Apache-2.0"), ours)[0] == [Mode.REFERENCE]
    assert Mode.COPY in allowed_modes_for(apache, read("MIT"), ours)[0], "GitHub's label was wrong, so it isn't held against it"


def test_code_in_another_language_stays_uncopyable_when_our_gpl_version_can_take_it_after_all():
    """GitHub says Apache-2.0, the files say `Apache-2.0 OR MIT`: the license is fine then, the language still isn't."""
    from puzzle.decide import allowed_modes_for
    from puzzle.licenses import classify_spdx
    from puzzle.models import CandidateScore, LicenseFinding, Mode, ReadReport, ScorePart

    for ours, github in (("GPL-2.0-only", "Apache-2.0"), ("MIT", "LGPL-3.0")):  # the second was so before the GPL rule
        policy = {"project_license": ours, "distribution": "public"}
        v, detail, ev, lc, modes = signals.license_part(github, policy)
        s = CandidateScore(piece_id="p", repo_id=1, full_name="a/one", total=0.5, license_class=lc, flags=["other-language"],
                           allowed_modes=[m for m in modes if m != Mode.COPY],
                           parts=[ScorePart(name="license", value=v, weight=1, detail=detail, evidence=ev)])
        files = LicenseFinding(spdx="Apache-2.0 OR MIT", license_class=classify_spdx("Apache-2.0 OR MIT"), source="file", confidence=1.0)
        got, why = allowed_modes_for(s, ReadReport(repo_id=1, full_name="a/one", license=files), policy)
        assert Mode.ADAPT in got and Mode.COPY not in got, github
        assert "Copy is off" in why and "language" in why
