from puzzle.decide import decide
from puzzle.models import (CandidateScore, LicenseClass, LicenseFinding, Manifest, Mode, Piece,
                           PieceScores, PieceSet, QuerySet, ReadReport, ReadResult, ScorePart,
                           ScoreResult, SizeClass)

_IDS: dict[str, int] = {}


def rid(name: str) -> int:
    return _IDS.setdefault(name, len(_IDS) + 1000)


def piece(pid="p", size=SizeClass.BIG_STANDARD, language="python", central=False):
    return Piece(id=pid, title=f"Piece {pid}", size=size, language=language, central=central,
                 queries=QuerySet(short="thing"))


def cand(name, total, fit=None, lc=LicenseClass.PERMISSIVE, allowed=None, flags=(), eligible=True, pid="p"):
    return CandidateScore(piece_id=pid, repo_id=rid(name), full_name=name, total=total,
                          parts=[ScorePart(name="fit", value=total if fit is None else fit, weight=0.35)],
                          license_class=lc, allowed_modes=allowed or [], flags=list(flags), eligible=eligible)


def read(name, spdx="MIT", lc=LicenseClass.PERMISSIVE, kb=200, pkgs=None, manifests=None):
    lic = LicenseFinding(spdx=spdx, license_class=lc, source="license-file-match") if lc is not None else None
    return ReadReport(repo_id=rid(name), full_name=name, approx_source_kb=kb, license=lic,
                      licenses=[lic] if lic else [], package_names=pkgs or {}, manifests=manifests or [],
                      head_sha="abcdef1234567")


def run(ctx, p, cands, reads=(), use_llm=False, policy=None):
    if policy:
        ctx.cfg["policy"] = {**ctx.cfg["policy"], **policy}
    ps = PieceSet(plan_title="T", pieces=[p])
    sr = ScoreResult(pieces=[PieceScores(piece_id=p.id, scores=list(cands))], weights={})
    rr = ReadResult(reports=list(reads))
    res = decide(ctx, ps, sr, rr, use_llm=use_llm)
    assert len(res.decisions) == 1
    return res.decisions[0]


def rules(d):
    return " | ".join(f"{s.rule}: {s.effect}" for s in d.rule_trace)


# --- rule 1: build -----------------------------------------------------------


def test_no_candidates_builds(ctx):
    d = run(ctx, piece(), [])
    assert d.mode == Mode.BUILD and d.pick is None
    assert "no candidates" in rules(d)
    assert d.license_consequence.startswith("Nothing borrowed")


def test_only_ineligible_candidates_builds(ctx):
    d = run(ctx, piece(), [cand("a/archived", 0.9, eligible=False)])
    assert d.mode == Mode.BUILD and "failed hard gates" in rules(d)


def test_low_fit_builds_and_names_closest(ctx):
    d = run(ctx, piece(), [cand("a/weak", 0.6, fit=0.2)], [read("a/weak")])
    assert d.mode == Mode.BUILD and d.pick is None
    assert d.runner_up == "a/weak"
    assert "best fit 0.20 < 0.35" in rules(d)
    assert "falls short" in d.reason


def test_low_total_builds(ctx):
    d = run(ctx, piece(), [cand("a/meh", 0.2, fit=0.5)])
    assert d.mode == Mode.BUILD and "best total 0.20 < 0.25" in rules(d)


# --- rule 2/4: license -------------------------------------------------------


def test_gpl_top_pick_public_falls_to_close_permissive_runner_up(ctx):
    cands = [cand("gpl/top", 0.80, lc=LicenseClass.STRONG_COPYLEFT),
             cand("mit/second", 0.75)]
    reads = [read("gpl/top", "GPL-3.0", LicenseClass.STRONG_COPYLEFT, pkgs={"pypi": "top"}),
             read("mit/second", pkgs={"pypi": "second"})]
    d = run(ctx, piece(), cands, reads)
    assert d.mode == Mode.DEPEND and d.pick == "mit/second" and d.runner_up == "gpl/top"
    assert "4 copyleft top pick" in rules(d) and "within" in rules(d)
    assert "gpl/top" in d.reason and "strong copyleft" in d.reason
    assert d.install_hint == "uv add second"


def test_gpl_top_pick_public_no_close_runner_up_references(ctx):
    cands = [cand("gpl/top", 0.85, lc=LicenseClass.STRONG_COPYLEFT), cand("mit/far", 0.55)]
    reads = [read("gpl/top", "GPL-2.0", LicenseClass.STRONG_COPYLEFT, kb=20)]
    d = run(ctx, piece(size=SizeClass.SMALL_FOCUSED), cands, reads)
    assert d.mode == Mode.REFERENCE and d.pick == "gpl/top" and d.runner_up == "mit/far"
    assert "no permissive runner-up" in rules(d)
    assert any("Copyleft" in r for r in d.risks)
    assert "GPL-2.0" in d.license_consequence and "Write our own code" in d.license_consequence


def test_no_license_top_pick_references(ctx):
    cands = [cand("nolic/top", 0.7, lc=LicenseClass.NONE)]
    reads = [read("nolic/top", None, LicenseClass.NONE, kb=10)]
    d = run(ctx, piece(size=SizeClass.SMALL_FOCUSED, language="swift"), cands, reads)
    assert d.mode == Mode.REFERENCE and d.allowed_modes[0] == Mode.REFERENCE
    assert any("No license" in r for r in d.risks)


def test_gpl_private_project_allows_copy(ctx):
    cands = [cand("gpl/small", 0.8, lc=LicenseClass.STRONG_COPYLEFT)]
    reads = [read("gpl/small", "GPL-3.0", LicenseClass.STRONG_COPYLEFT, kb=20)]
    d = run(ctx, piece(size=SizeClass.SMALL_FOCUSED), cands, reads, policy={"distribution": "private"})
    assert d.mode == Mode.COPY


def test_noassertion_small_piece_cannot_copy_so_depends(ctx):
    cands = [cand("na/lib", 0.8, lc=LicenseClass.UNKNOWN)]
    reads = [read("na/lib", "NOASSERTION", LicenseClass.UNKNOWN, kb=15)]
    d = run(ctx, piece(size=SizeClass.SMALL_FOCUSED), cands, reads)
    assert d.mode == Mode.DEPEND
    assert "fallback" in rules(d) and "copy not allowed" in rules(d)
    assert any("NOASSERTION" in r for r in d.risks)
    assert "4 copyleft" not in rules(d)  # unknown license is not treated as copyleft


def test_read_license_beats_score_license(ctx):
    # scorer only saw NOASSERTION (depend/reference); the read stage found an MIT LICENSE file
    cands = [cand("x/lib", 0.8, lc=LicenseClass.UNKNOWN, allowed=[Mode.DEPEND, Mode.REFERENCE])]
    reads = [read("x/lib", "MIT", LicenseClass.PERMISSIVE, kb=12)]
    d = run(ctx, piece(size=SizeClass.SMALL_FOCUSED), cands, reads)
    assert d.mode == Mode.COPY and "MIT" in d.license_consequence


def test_score_soft_gate_restriction_is_kept(ctx):
    # scorer removed copy/adapt for a non-license reason (e.g. star floor): respected
    cands = [cand("x/lib", 0.8, allowed=[Mode.DEPEND, Mode.REFERENCE])]
    reads = [read("x/lib", kb=12)]
    d = run(ctx, piece(size=SizeClass.SMALL_FOCUSED), cands, reads)
    assert d.mode == Mode.DEPEND


# --- rule 3: size class ------------------------------------------------------


def test_small_focused_small_source_copy_vs_adapt(ctx):
    d = run(ctx, piece(size=SizeClass.SMALL_FOCUSED), [cand("s/lib", 0.8, fit=0.85)], [read("s/lib", kb=20)])
    assert d.mode == Mode.COPY and d.install_hint is None
    assert "20 KB" in d.reason
    d = run(ctx, piece("q", size=SizeClass.SMALL_FOCUSED), [cand("s/lib2", 0.7, fit=0.5, pid="q")],
            [read("s/lib2", kb=20)])
    assert d.mode == Mode.ADAPT


def test_small_focused_too_big_to_copy(ctx):
    d = run(ctx, piece(size=SizeClass.SMALL_FOCUSED), [cand("b/big", 0.8)], [read("b/big", kb=900)])
    assert d.mode == Mode.REFERENCE and "too big to copy" in rules(d)
    d = run(ctx, piece("q", size=SizeClass.SMALL_FOCUSED), [cand("b/big2", 0.8, pid="q")],
            [read("b/big2", kb=900, pkgs={"pypi": "big2"})])
    assert d.mode == Mode.DEPEND and d.install_hint == "uv add big2"


def test_small_focused_maintained_package_depends(ctx):
    d = run(ctx, piece(size=SizeClass.SMALL_FOCUSED, language="swift"), [cand("sindre/Keys", 0.8)],
            [read("sindre/Keys", kb=30, manifests=[Manifest(path="Package.swift", ecosystem="swiftpm",
                                                            package_name="Keys", version="2.0.0")])])
    assert d.mode == Mode.DEPEND
    assert d.install_hint == '.package(url: "https://github.com/sindre/Keys", from: "2.0.0")'


def test_small_focused_stale_package_small_source_copies(ctx):
    d = run(ctx, piece(size=SizeClass.SMALL_FOCUSED), [cand("old/lib", 0.8, flags=["stale"])],
            [read("old/lib", kb=10, pkgs={"pypi": "oldlib"})])
    assert d.mode == Mode.COPY
    assert any("unmaintained" in r for r in d.risks)


def test_commodity_depends_on_package(ctx):
    d = run(ctx, piece(size=SizeClass.COMMODITY), [cand("tqdm/tqdm", 0.8)],
            [read("tqdm/tqdm", kb=300, pkgs={"pypi": "tqdm"})])
    assert d.mode == Mode.DEPEND and d.install_hint == "uv add tqdm"


def test_commodity_trivial_builds(ctx):
    d = run(ctx, piece(size=SizeClass.COMMODITY), [cand("tiny/helper", 0.8)], [read("tiny/helper", kb=3)])
    assert d.mode == Mode.BUILD and d.pick is None and d.runner_up == "tiny/helper"
    assert "trivial" in rules(d)


def test_big_unusual_references_two_repos(ctx):
    cands = [cand("u/one", 0.7, fit=0.6), cand("u/two", 0.65, fit=0.6)]
    d = run(ctx, piece(size=SizeClass.BIG_UNUSUAL, central=True), cands, [read("u/one"), read("u/two")])
    assert d.mode == Mode.REFERENCE and d.pick == "u/one" and d.runner_up == "u/two"
    assert "u/one and u/two" in d.reason
    assert "central" in rules(d)


def test_big_unusual_strong_direct_match_depends(ctx):
    d = run(ctx, piece(size=SizeClass.BIG_UNUSUAL, language=None), [cand("a/direct", 0.85, fit=0.9)],
            [read("a/direct", "Apache-2.0", pkgs={"npm": "direct"})])
    assert d.mode == Mode.DEPEND and d.install_hint == "npm i direct"
    assert "NOTICE" in d.license_consequence


def test_big_standard_depends_with_risks(ctx):
    rd = read("lib/rosa", "ISC", pkgs={"pypi": "rosa-audio"})
    try:
        rd.vulns = ["GHSA-1234"]  # type: ignore[attr-defined]
    except (ValueError, AttributeError):
        rd.__dict__["vulns"] = ["GHSA-1234"]
    d = run(ctx, piece(), [cand("lib/rosa", 0.8, flags=["star-burst"]), cand("other/x", 0.6)], [rd])
    assert d.mode == Mode.DEPEND and d.pick == "lib/rosa" and d.runner_up == "other/x"
    joined = " ".join(d.risks)
    assert "Star burst" in joined and "GHSA-1234" in joined
    assert "look-alike" not in joined  # rosa-audio vs rosa: one contains the other


def test_name_squatting_hint(ctx):
    d = run(ctx, piece(), [cand("acme/colorful", 0.8)], [read("acme/colorful", pkgs={"pypi": "colourpy2"})])
    assert any("look-alike" in r for r in d.risks)


# --- LLM step ----------------------------------------------------------------


def test_llm_outside_allowed_set_is_overridden(ctx):
    p = piece("llm-bad", size=SizeClass.SMALL_FOCUSED)
    cands = [cand("gpl/top", 0.85, lc=LicenseClass.STRONG_COPYLEFT, pid="llm-bad")]
    reads = [read("gpl/top", "GPL-3.0", LicenseClass.STRONG_COPYLEFT, kb=10)]
    d = run(ctx, p, cands, reads, use_llm=True)
    assert d.mode == Mode.REFERENCE and d.decided_by == "rules"
    assert "llm override" in rules(d) and "copy is not allowed" in rules(d)
    assert d.reason != "Copy it, it is the best."


def test_llm_pick_not_a_candidate_is_overridden(ctx):
    p = piece("llm-unknown-pick")
    d = run(ctx, p, [cand("mit/a", 0.8, pid=p.id)], [read("mit/a", pkgs={"pypi": "a"})], use_llm=True)
    assert d.pick == "mit/a" and d.decided_by == "rules"
    assert "not one of the candidates" in rules(d)


def test_llm_valid_answer_is_used(ctx):
    p = piece("llm-good", size=SizeClass.SMALL_FOCUSED)
    cands = [cand("perm/top", 0.8, pid=p.id), cand("perm/second", 0.75, pid=p.id)]
    reads = [read("perm/top", kb=10), read("perm/second", kb=8)]
    d = run(ctx, p, cands, reads, use_llm=True)
    assert d.mode == Mode.ADAPT and d.pick == "perm/second" and d.runner_up == "perm/top"
    assert d.decided_by == "rules+llm:fixture"
    assert d.reason.startswith("perm/second is smaller")
    assert "Needs a port of the scoring table." in d.risks
    assert d.confidence == 0.72
    assert "accepted" in rules(d)
    assert "mark the files as modified".lower() in d.license_consequence.lower()


def test_llm_build_answer(ctx):
    p = piece("llm-build")
    d = run(ctx, p, [cand("app/one", 0.6, pid=p.id)], [read("app/one")], use_llm=True)
    assert d.mode == Mode.BUILD and d.pick is None and d.runner_up == "app/one"
    assert d.decided_by == "rules+llm:fixture"


def test_llm_missing_fixture_falls_back_to_rules(ctx):
    p = piece("no-fixture-here")
    d = run(ctx, p, [cand("mit/a", 0.8, pid=p.id)], [read("mit/a", pkgs={"pypi": "a"})], use_llm=True)
    assert d.mode == Mode.DEPEND and d.decided_by == "rules"
    assert "LLM call failed" in rules(d)


def test_use_llm_none_reads_config(ctx):
    ctx.cfg["decide"]["llm"] = False
    p = piece("llm-bad", size=SizeClass.SMALL_FOCUSED)
    d = run(ctx, p, [cand("gpl/top", 0.85, lc=LicenseClass.STRONG_COPYLEFT, pid=p.id)], use_llm=None)
    assert "llm" not in rules(d).lower().replace("allowed", "")


def test_templated_reason_without_llm(ctx):
    cands = [cand("lib/main", 0.82, fit=0.9), cand("lib/alt", 0.6)]
    d = run(ctx, piece(), cands, [read("lib/main", pkgs={"pypi": "main"})], use_llm=False)
    assert d.decided_by == "rules"
    assert d.reason.startswith("Depend on lib/main (score 0.82, fit 0.90) for a big, standard piece")
    assert "Install: uv add main." in d.reason and "Runner-up: lib/alt (0.60)." in d.reason
    assert 0 < d.confidence <= 0.9
    assert [s.rule for s in d.rule_trace][:3] == ["1 reuse threshold", "2 license x policy", "3 size class"]


def test_runner_up_mode_uses_its_own_evidence(ctx):
    # GPL top pick is small (copy preferred); the permissive runner-up is too big to copy
    # but publishes a package -> depend on the runner-up, not copy 900 KB
    cands = [cand("gpl/small", 0.80, lc=LicenseClass.STRONG_COPYLEFT), cand("mit/big", 0.76)]
    reads = [read("gpl/small", "GPL-3.0", LicenseClass.STRONG_COPYLEFT, kb=20),
             read("mit/big", kb=900, pkgs={"pypi": "big"})]
    d = run(ctx, piece(size=SizeClass.SMALL_FOCUSED), cands, reads)
    assert d.pick == "mit/big" and d.mode == Mode.DEPEND and d.runner_up == "gpl/small"
