"""Stage 4: filter + score.

For every candidate of every piece:

  gates   hard ones remove the candidate (archived, fork, template, not software,
          dropped by search); soft ones only restrict modes (no license -> reference
          only; far below the size-class star floor -> no depend; superseded -> no depend).
  parts   fit, health, popularity, adoption, license, authenticity; each 0..1 with a
          weight from `score.weights`, a human detail and the raw evidence used.
  total   weighted mean of the parts.

Flow (cheap first, so the API budget goes to the few repos that matter):
  1. cheap pass: gates + lexical fit + popularity + license + push recency (no calls)
  2. optional LLM fit: one batched call per piece rates the top candidates 0-3
     (LEGO's "the candidate judges its own relevance", here a judge rates each one)
  3. preliminary total -> top `finalists_for_deep_checks` eligible per piece
  4. deep checks for finalists only (contributors, releases, closed issues, stargazer
     sample + ghost accounts, deps.dev), each stored as a fact with its source so
     reruns are free and `puzzle db repo X` shows provenance
  5. final parts, totals, ordering (eligible best first, ineligible last)

Pure math lives in signals.py, fake-star logic in fakestars.py, deps.dev in depsdev.py.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

from . import depsdev, fakestars, signals
from .context import Context
from .llm import available as llm_available
from .llm import clean_error
from .models import (
    Candidate,
    CandidateScore,
    Gate,
    LicenseClass,
    Mode,
    Piece,
    PieceScores,
    PieceSet,
    QuerySet,
    Repo,
    ScorePart,
    ScoreResult,
    SearchResult,
    SizeClass,
)

DEFAULT_WEIGHTS = {"fit": 0.35, "health": 0.20, "popularity": 0.15, "adoption": 0.10,
                   "license": 0.10, "authenticity": 0.10}


@dataclass
class _State:
    piece: Piece
    cand: Candidate
    repo: Repo
    gates: list[Gate] = field(default_factory=list)
    flags: list[str] = field(default_factory=list)
    modes: list[Mode] = field(default_factory=list)
    license_class: LicenseClass = LicenseClass.UNKNOWN
    parts: dict[str, ScorePart] = field(default_factory=dict)
    fit_lex: float = 0.0
    fit_ev: dict = field(default_factory=dict)
    llm: tuple[int, str] | None = None
    prelim: float = 0.0
    finalist: bool = False

    @property
    def eligible(self) -> bool:
        return all(g.passed for g in self.gates if g.hard)

    def flag(self, f: str) -> None:
        if f not in self.flags:
            self.flags.append(f)


# ---------------------------------------------------------------------------
# entry point
# ---------------------------------------------------------------------------


def score(ctx: Context, pieces: PieceSet, search: SearchResult) -> ScoreResult:
    scfg: dict = dict(ctx.cfg.get("score", {}))
    weights = {k: float(v) for k, v in (scfg.get("weights") or DEFAULT_WEIGHTS).items()}
    _COMBINE.update(mode=scfg.get("combine", "gated"), fit_power=float(scfg.get("fit_power", 1.5)))
    now = datetime.now(UTC)
    by_id = {p.id: p for p in pieces.pieces}

    with ctx.fetcher.track() as stats:
        before_llm = ctx.llm.stats.model_copy()
        groups: list[tuple[str, list[_State]]] = []
        for ps in search.pieces:
            piece = by_id.get(ps.piece_id) or Piece(id=ps.piece_id, title=ps.piece_id,
                                                     size=SizeClass.SMALL_FOCUSED,
                                                     queries=QuerySet(short=ps.piece_id))
            live = [c for c in ps.candidates if not c.dropped]
            max_fused = max((c.fused_score for c in live), default=0.0)
            loaded = {c.repo_id: _load_repo(ctx, c) for c in ps.candidates}
            pool_w = signals.pool_term_weights(piece, [loaded[c.repo_id][0] for c in live],
                                               float(scfg.get("pool_term_floor", 0.4))) \
                if scfg.get("pool_term_weights", True) else {}
            states = [_cheap_pass(ctx, piece, c, scfg, now, max_fused, len(live), pool_w, loaded[c.repo_id])
                      for c in ps.candidates]
            groups.append((ps.piece_id, states))

        _llm_fit_all(ctx, groups, scfg)

        for _, states in groups:
            for st in states:
                _set_fit(st, scfg)
                st.prelim = _total(st.parts, weights)
            n = int(scfg.get("finalists_for_deep_checks", 3))
            for st in sorted((s for s in states if s.eligible), key=lambda s: -s.prelim)[:n]:
                st.finalist = True

        deep = _deep_checks(ctx, [st for _, sts in groups for st in sts if st.finalist], scfg)

        out: list[PieceScores] = []
        for pid, states in groups:
            scores = [_finish(st, deep.get(st.repo.id), scfg, weights, now) for st in states]
            scores.sort(key=lambda s: (not s.eligible, -s.total))
            out.append(PieceScores(piece_id=pid, scores=scores))

    s = ctx.llm.stats
    stats.llm_calls += s.llm_calls - before_llm.llm_calls
    stats.llm_input_tokens += s.llm_input_tokens - before_llm.llm_input_tokens
    stats.llm_output_tokens += s.llm_output_tokens - before_llm.llm_output_tokens
    return ScoreResult(pieces=out, weights=weights, formula=formula(), stats=stats)


# ---------------------------------------------------------------------------
# 1. cheap pass: gates, lexical fit, popularity, license, recency
# ---------------------------------------------------------------------------


def rescope(ctx: Context, piece: Piece, base: CandidateScore) -> CandidateScore:
    """The same repo for another piece: gates, star floor, license and language are worked out again, what was
    measured about the repo itself is kept. It has no fit part: whether it does this piece is not known here."""
    scfg, now = ctx.cfg.get("score", {}), datetime.now(UTC)
    st = _cheap_pass(ctx, piece, Candidate(repo_id=base.repo_id, full_name=base.full_name, rank=1), scfg, now, 0.0, 1)
    st.parts |= {p.name: p.model_copy(deep=True) for p in base.parts if p.name in ("health", "adoption", "authenticity")}
    for f in base.flags:
        if f not in ("below-floor", "other-language"):
            st.flag(f)
    return _finish(st, None, scfg, {p.name: p.weight for p in base.parts if p.name != "fit"}, now)


def _load_repo(ctx: Context, c: Candidate) -> tuple[Repo, str | None]:
    repo = ctx.db.get_repo(c.repo_id)
    if repo:
        return repo, None
    try:  # search should have stored it; one cheap call if not
        repo = ctx.gh.get_repo(c.repo_id)
    except Exception:
        repo = None
    if repo:
        return repo, "repo facts fetched at score time"
    return Repo(id=c.repo_id, full_name=c.full_name, source="candidate-only"), "no repo facts in the data store"




def _cheap_pass(ctx: Context, piece: Piece, c: Candidate, scfg: dict, now: datetime,
                max_fused: float, n_live: int, pool_w: dict[str, float] | None = None,
                loaded: tuple[Repo, str | None] | None = None) -> _State:
    repo, repo_note = loaded or _load_repo(ctx, c)
    st = _State(piece=piece, cand=c, repo=repo)
    policy = ctx.cfg.get("policy", {})
    floor = int((ctx.cfg.get_path("search.star_floor") or {}).get(piece.size.value, 500))

    # -- hard gates ----------------------------------------------------------
    if c.dropped:
        st.gates.append(Gate(name="search_drop", passed=False, detail=f"dropped by search: {c.dropped}"))
    st.gates.append(Gate(name="archived", passed=not repo.archived,
                         detail="archived (read-only, unmaintained)" if repo.archived else "not archived"))
    st.gates.append(Gate(name="fork", passed=not repo.is_fork,
                         detail="a fork; use the upstream repo" if repo.is_fork else "original repo"))
    st.gates.append(Gate(name="template", passed=not repo.is_template,
                         detail="a template repo, not a library" if repo.is_template else "not a template"))
    ns = signals.not_software(repo)
    st.gates.append(Gate(name="is_software", passed=ns is None, detail=ns or "looks like software"))

    # -- license (soft) ------------------------------------------------------
    lv, ldetail, lev, lc, modes = signals.license_part(repo.license_spdx, policy)
    st.license_class = lc
    st.modes = list(modes)
    st.parts["license"] = ScorePart(name="license", value=round(lv, 4), weight=0, detail=ldetail, evidence=lev)
    st.gates.append(Gate(name="license", hard=False, passed=lc != LicenseClass.NONE,
                         detail="no license: reference only" if lc == LicenseClass.NONE else f"{repo.license_spdx} ({lc.value})"))
    if lc == LicenseClass.NONE:
        st.flag("no-license")
    elif lc == LicenseClass.UNKNOWN:
        st.flag("license-unclear")
    if lc in (LicenseClass.STRONG_COPYLEFT, LicenseClass.NETWORK_COPYLEFT):
        st.flag("gpl")
        if lc == LicenseClass.NETWORK_COPYLEFT:
            st.flag("agpl")
    if lc == LicenseClass.SOURCE_AVAILABLE:
        st.flag("source-available")  # BUSL / Elastic / SSPL / Commons Clause: not open source

    # -- star floor (soft) ---------------------------------------------------
    ratio = float(scfg.get("floor_mode_ratio", 0.25))
    below = repo.stars < floor
    far_below = repo.stars < floor * ratio
    st.gates.append(Gate(name="star_floor", hard=False, passed=not below,
                         detail=(f"{repo.stars:,} stars vs {floor:,} floor for {piece.size.value}"
                                 + (f"; under {ratio:g}x the floor, so not as a dependency" if far_below else ""))))
    if below:
        st.flag("below-floor")
    if far_below and Mode.DEPEND in st.modes:
        st.modes.remove(Mode.DEPEND)

    # -- superseded (soft) ---------------------------------------------------
    # description only: the README is stored later by the read stage, so checking it here
    # made scores depend on DB state (a rerun could fire the gate a fresh run didn't)
    sup = signals.superseded(repo.description)
    sup_src = "description"
    if sup:
        st.flag("superseded")
        if Mode.DEPEND in st.modes:
            st.modes.remove(Mode.DEPEND)
    st.gates.append(Gate(name="superseded", hard=False, passed=not sup,
                         detail=f"{sup_src} says '{sup}': no new dependency" if sup else "no deprecation notice seen"))

    # -- popularity ----------------------------------------------------------
    pv, pdetail, pev = signals.popularity_part(repo.stars, floor)
    st.parts["popularity"] = ScorePart(name="popularity", value=round(pv, 4), weight=0, detail=pdetail, evidence=pev)

    # -- lexical fit + rank ----------------------------------------------------
    lex, fev = signals.lexical_fit(piece, repo, float(scfg.get("fit_lexical_power", 0.6)), pool_w)
    if c.dropped or n_live == 0:
        rank_score = 0.0
    elif max_fused > 0:
        rank_score = c.fused_score / max_fused
    else:
        rank_score = 1.0 / (1.0 + 0.3 * max(0, c.rank - 1))
    fev["rank"] = c.rank
    fev["fused_score"] = round(c.fused_score, 4)
    fev["rank_score"] = round(rank_score, 3)
    fev["strategies"] = sorted({h.strategy for h in c.hits})
    q = piece.queries
    want = (q.language or piece.language) if q.language_strict else None
    if want and repo.language and repo.language.lower() != want.lower():
        fev["language_mismatch"] = f"piece wants {want}, repo is {repo.language}"
        st.flag("other-language")
        if Mode.COPY in st.modes:  # source in another language can be ported (adapt) or studied, not pasted
            st.modes.remove(Mode.COPY)
    if repo_note:
        fev["repo_note"] = repo_note
    st.fit_lex = lex
    st.fit_ev = fev

    # -- health (recency only for now) ----------------------------------------
    hv, hdetail, hev = signals.health_part(repo, piece.size, now, scfg, None)
    st.parts["health"] = ScorePart(name="health", value=round(hv, 4), weight=0, detail=hdetail, evidence=hev)
    neutral = float(scfg.get("neutral", 0.5))
    st.parts["adoption"] = ScorePart(name="adoption", value=neutral, weight=0, detail="deps.dev not checked (neutral)")
    unchecked = float((scfg.get("fake_star") or {}).get("unchecked_value", 0.8))
    st.parts["authenticity"] = ScorePart(name="authenticity", value=unchecked, weight=0,
                                         detail="stargazers not checked (not a finalist); presumed fine")
    return st


def _set_fit(st: _State, scfg: dict) -> None:
    blend = scfg.get("fit_blend") or {"lexical": 0.6, "rank": 0.4}
    wl, wr = float(blend.get("lexical", 0.6)), float(blend.get("rank", 0.4))
    lexical_blend = (wl * st.fit_lex + wr * st.fit_ev.get("rank_score", 0.0)) / (wl + wr)
    ev = dict(st.fit_ev)
    ev["lexical"] = round(st.fit_lex, 3)
    bits = [f"lexical {st.fit_lex:.2f} (matched {', '.join(ev.get('matched', {})) or 'nothing'})",
            f"search rank #{ev.get('rank')} -> {ev.get('rank_score', 0):.2f}"]
    value = lexical_blend
    if st.llm is not None:
        lw = float(scfg.get("llm_fit_weight", 0.65))
        r, why = st.llm
        ev["llm_rating"] = r
        ev["llm_why"] = why
        value = (1 - lw) * lexical_blend + lw * (r / 3.0)
        bits.append(f"LLM {r:g}/3: {why}")
    if "language_mismatch" in ev:
        value *= 0.8
        bits.append(ev["language_mismatch"] + " (x0.8)")
    st.parts["fit"] = ScorePart(name="fit", value=round(max(0.0, min(1.0, value)), 4), weight=0,
                                detail="; ".join(bits), evidence=ev)


# ---------------------------------------------------------------------------
# 2. LLM fit: one batched call per piece, pieces in parallel
# ---------------------------------------------------------------------------

FIT_SCHEMA = {
    "type": "object",
    "properties": {
        "ratings": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "repo": {"type": "string"},
                    "score": {"type": "integer", "minimum": 0, "maximum": 3},
                    "why": {"type": "string"},
                },
                "required": ["repo", "score", "why"],
            },
        }
    },
    "required": ["ratings"],
}

FIT_SYSTEM = (
    "You rate how well GitHub repositories fit one piece of a software project. "
    "Judge only from the facts given. Answer only with JSON matching the schema."
)


def fit_prompt(piece: Piece, states: list[_State]) -> str:
    lines = [
        f"Piece: {piece.title}",
        f"Details: {piece.description or '-'}",
        f"Size: {piece.size.value}; project language: {piece.language or 'any'}",
        "",
        "Rate each candidate repo 0-3 for doing THIS piece:",
        "3 = does exactly this job; 2 = does most of it or is a strong base; "
        "1 = related or does a small part; 0 = unrelated or not usable code.",
        "Give a why of at most 15 words. Use the repo names exactly as given.",
        "",
    ]
    # fixed order (by name): the same candidate set always gives the same prompt, so cached
    # answers survive changes to lexical scoring, and list position can't bias the rating
    for st in sorted(states, key=lambda s: s.repo.full_name.lower()):
        r = st.repo
        topics = ", ".join(r.topics[:8])
        lines.append(f"- {r.full_name} ({r.language or '?'}, {r.stars:,} stars): "
                     f"{(r.description or 'no description')[:200]}" + (f" [topics: {topics}]" if topics else ""))
    return "\n".join(lines)


def _llm_fit_all(ctx: Context, groups: list[tuple[str, list[_State]]], scfg: dict) -> None:
    if not scfg.get("llm_fit", False) or not llm_available(ctx.llm):
        reason = "llm_fit off" if not scfg.get("llm_fit", False) else f"no LLM backend ({ctx.llm.name})"
        for _, states in groups:
            for st in states:
                st.fit_ev["llm"] = reason
        return
    top = int(scfg.get("llm_fit_top", 8))
    model = ctx.cfg.get_path("llm.fast_model")
    jobs = []
    for pid, states in groups:
        ranked = sorted((s for s in states if s.eligible),
                        key=lambda s: -(0.6 * s.fit_lex + 0.4 * s.fit_ev.get("rank_score", 0)))[:top]
        if ranked:
            jobs.append((pid, states, ranked))

    samples = max(1, int(scfg.get("llm_fit_samples", 1)))

    def run(job):
        pid, states, ranked = job
        try:
            base = fit_prompt(ranked[0].piece, ranked)
            votes: dict[str, list[int]] = {}
            whys: dict[str, str] = {}
            for i in range(samples):
                # pass 1 keeps the plain prompt (and its cached answer); later passes are
                # independent asks, averaged to damp the judge's run-to-run noise
                prompt = base if i == 0 else f"{base}\n\n(independent rating pass {i + 1})"
                try:
                    ans = ctx.ask(prompt, FIT_SCHEMA, about=pid, system=FIT_SYSTEM, model=model,
                                  tag=f"fit-{pid}" + (f"-s{i + 1}" if i else ""))
                except Exception:
                    if i == 0:
                        raise
                    break  # a failed extra pass keeps the passes already answered
                for item in (ans or {}).get("ratings", []):
                    try:
                        key = str(item["repo"]).strip().lower()
                        votes.setdefault(key, []).append(max(0, min(3, int(item["score"]))))
                        whys.setdefault(key, str(item.get("why", ""))[:200])
                    except (KeyError, TypeError, ValueError):
                        continue
            for st in ranked:
                key = st.repo.full_name.lower()
                if key in votes:
                    v = votes[key]
                    st.llm = (round(sum(v) / len(v), 2), whys[key])
                    st.fit_ev["llm"] = f"rated by {ctx.llm.name}" + (f" ({len(v)} passes: {v})" if samples > 1 else "")
                else:
                    st.fit_ev["llm"] = "LLM gave no rating for this repo; lexical only"
        except Exception as e:  # any failure: fall back to lexical, and say so (run notes, evidence)
            msg = f"LLM fit failed, lexical only: {clean_error(e)}"
            for st in states:
                st.fit_ev["llm"] = msg
        for st in states:
            st.fit_ev.setdefault("llm", "not among the top candidates sent to the LLM")

    workers = max(1, int(ctx.cfg.get_path("llm.max_parallel", 4)))
    if len(jobs) <= 1 or workers == 1:
        for j in jobs:
            run(j)
    else:
        with ThreadPoolExecutor(max_workers=workers) as ex:
            list(ex.map(run, jobs))


# ---------------------------------------------------------------------------
# 4. deep checks (finalists only), stored as facts with provenance
# ---------------------------------------------------------------------------


def _fresh_fact(ctx: Context, repo_id: int, key: str, ttl_hours: float) -> tuple[bool, Any]:
    rows = ctx.db.query("SELECT value, fetched_at FROM facts WHERE repo_id=? AND key=?", (repo_id, key))
    if not rows:
        return False, None
    if ttl_hours:
        when = signals.parse_dt(rows[0]["fetched_at"])
        if when is None or (datetime.now(UTC) - when).total_seconds() > ttl_hours * 3600:
            return False, None
    return True, json.loads(rows[0]["value"])


def _fact(ctx: Context, repo_id: int, key: str, source: str, ttl: float, fn: Callable[[], Any],
          errors: list[str]) -> Any:
    ok, val = _fresh_fact(ctx, repo_id, key, ttl)
    if ok:
        return val
    try:
        val = fn()
    except Exception as e:
        errors.append(f"{key}: {type(e).__name__}: {str(e)[:120]}")
        return None
    # don't persist failures for the fact TTL: a transient 403/5xx would degrade health or
    # adoption for days. None = no answer; dicts carrying "error" = failed lookup.
    if val is not None and not (isinstance(val, dict) and val.get("error")):
        ctx.db.put_fact(repo_id, key, val, source)
    elif val is not None:
        errors.append(f"{key}: {str(val.get('error'))[:120]}")
    return val


def _inherit_trackers(ctx: Context) -> Callable[[], None]:
    """Worker threads add their calls to the caller's CallStats trackers (they are thread-local)."""
    stack = list(getattr(ctx.fetcher._trackers, "stack", []))

    def init() -> None:
        ctx.fetcher._trackers.stack = list(stack)

    return init


def deep_check_repo(ctx: Context, repo: Repo, scfg: dict) -> dict:
    """Fetch (or reuse stored) expensive signals for one repo."""
    ttl = float(scfg.get("facts_ttl_hours", 72))
    fs = scfg.get("fake_star") or {}
    errors: list[str] = []
    fn = repo.full_name
    out: dict[str, Any] = {}
    out["contributors"] = _fact(ctx, repo.id, "contributors", "github:contributors", ttl,
                                lambda: ctx.gh.contributors_count(fn), errors)
    out["latest_release"] = _fact(ctx, repo.id, "latest_release", "github:releases", ttl,
                                  lambda: ctx.gh.latest_release(fn) or {"tag": None, "published_at": None}, errors)

    def issues():
        med, n = signals.median_days_to_close(ctx.gh.closed_issues_sample(fn))
        return {"median_days": None if med is None else round(med, 2), "n": n}

    out["issue_close"] = _fact(ctx, repo.id, "issue_close", "github:issues", ttl, issues, errors)

    if fs.get("enabled", True) and repo.stars >= int(fs.get("min_stars", 300)):
        def stars():
            pages, last, capped, errs = fakestars.sample_stargazers(
                lambda p: ctx.gh.stargazer_page(fn, p), int(fs.get("sample_pages", 4)),
                int(fs.get("max_page", 400)))
            if not pages:  # GitHub hides stargazer lists (REST 404, GraphQL empty): use the events feed
                if not fs.get("recent_events", True):
                    return fakestars.BurstReport(checked=False, reason="stargazer list unavailable from GitHub").to_dict()
                feed = ctx.gh.recent_stars(fn, int(fs.get("event_pages", 2)))
                return fakestars.recent_star_report(
                    feed, ctx.gh.user, int(fs.get("sample_accounts", 8)), float(fs.get("throwaway_ratio", 0.5)),
                    int(fs.get("min_recent_stars", 15))).to_dict()
            rep = fakestars.detect_bursts(pages, float(fs.get("burst_ratio", 8.0)), int(fs.get("window", 25)))
            rep.last_page, rep.capped = last, capped
            if errs:
                rep.reason = "; ".join(errs)[:200]
            rep = fakestars.check_ghosts(rep, ctx.gh.user, int(fs.get("ghost_sample", 5)),
                                         float(fs.get("ghost_ratio", 0.5)))
            d = rep.to_dict()
            for b in d["bursts"]:
                b["logins"] = b["logins"][:5]
            d["bursts"] = d["bursts"][:10]
            return d

        out["stargazers"] = _fact(ctx, repo.id, "star_sample_v2", "github:stargazers+events", ttl, stars, errors)
    elif not fs.get("enabled", True):
        out["stargazers"] = {"checked": False, "reason": "fake-star check disabled"}
    else:
        out["stargazers"] = {"checked": False, "reason": f"under {fs.get('min_stars', 300)} stars"}

    if ctx.cfg.get_path("external.deps_dev", True):
        out["depsdev"] = _fact(ctx, repo.id, "depsdev", "deps.dev:v3", ttl,
                               lambda: depsdev.adoption_facts(ctx.fetcher, fn, repo.name,
                                                              int(scfg.get("dependents_mature_days", 180))), errors)
    out["errors"] = errors
    return out


def _deep_checks(ctx: Context, finalists: list[_State], scfg: dict) -> dict[int, dict]:
    repos = {st.repo.id: st.repo for st in finalists}
    if not repos:
        return {}
    workers = max(1, int(scfg.get("deep_check_parallel", 4)))
    with ThreadPoolExecutor(max_workers=workers, initializer=_inherit_trackers(ctx)) as ex:
        return dict(zip(repos, ex.map(lambda r: deep_check_repo(ctx, r, scfg), repos.values()), strict=True))


# ---------------------------------------------------------------------------
# 5. final parts and totals
# ---------------------------------------------------------------------------


def _mean(parts: dict[str, ScorePart], weights: dict[str, float], skip: tuple[str, ...] = ()) -> float:
    num = den = 0.0
    for name, w in weights.items():
        p = parts.get(name)
        if p is None or w <= 0 or name in skip:
            continue
        num += p.value * w
        den += w
    return num / den if den else 0.0


# How parts combine (score.combine):
#   gated (default): total = fit ** fit_power * weighted mean of the other parts.
#       Fit gates quality: a healthy, popular repo that does not do the job cannot outrank
#       one that does (first Music Mapper run: FunASR, fit 0.45, beat dejavu, fit 0.69,
#       for audio fingerprinting under the plain mean).
#   mean: total = weighted mean of all parts (fit is just one part).
_COMBINE = {"mode": "gated", "fit_power": 1.5}


def _total(parts: dict[str, ScorePart], weights: dict[str, float]) -> float:
    if _COMBINE["mode"] != "gated" or "fit" not in parts:
        return _mean(parts, weights)
    quality = _mean(parts, weights, skip=("fit",))
    return (max(parts["fit"].value, 0.0) ** float(_COMBINE["fit_power"])) * quality


def formula() -> str:
    if _COMBINE["mode"] == "gated":
        return f"fit^{_COMBINE['fit_power']:g} x weighted mean(other parts)"
    return "weighted mean(all parts)"


def _finish(st: _State, deep: dict | None, scfg: dict, weights: dict[str, float],
            now: datetime) -> CandidateScore:
    repo, piece = st.repo, st.piece
    stale, dead = float(scfg.get("stale_days", 540)), float(scfg.get("dead_days", 1095))
    if deep is not None:
        hv, hd, hev = signals.health_part(repo, piece.size, now, scfg, deep)
        if deep.get("errors"):
            hev["errors"] = deep["errors"]
        st.parts["health"] = ScorePart(name="health", value=round(hv, 4), weight=0, detail=hd, evidence=hev)
        av, ad, aev = signals.adoption_part(deep.get("depsdev"), float(scfg.get("neutral", 0.5)))
        st.parts["adoption"] = ScorePart(name="adoption", value=round(av, 4), weight=0, detail=ad, evidence=aev)
        sg = deep.get("stargazers") or {}
        fcfg = scfg.get("fake_star") or {}
        uv = float(fcfg.get("unchecked_value", 0.8))
        proxy: dict = {}
        if sg.get("source") == "events":
            recent = fakestars.RecentStars(**{k: v for k, v in sg.items()
                                              if k in fakestars.RecentStars.__dataclass_fields__})
            if recent.checked:
                tv, td = fakestars.recent_value(recent, float(fcfg.get("throwaway_ratio", 0.5)))
            else:
                tv, td, proxy = fakestars.fork_ratio_proxy(repo.stars, repo.forks, uv)
                td += f" ({recent.reason})"
            rep = recent
            ev = {k: v for k, v in sg.items() if k != "checked"}
        else:
            rep = fakestars.BurstReport(**{k: v for k, v in sg.items()
                                           if k in fakestars.BurstReport.__dataclass_fields__}) if sg else None
            tv, td = fakestars.authenticity_value(rep, uv)
            if rep is not None and not rep.checked and "unavailable" in rep.reason:
                tv, td, proxy = fakestars.fork_ratio_proxy(repo.stars, repo.forks, uv)
            ev = {k: sg.get(k) for k in ("pages", "last_page", "capped", "stars_sampled", "median_rate",
                                         "max_rate", "ratio", "launch_only", "ghosts_checked", "ghosts",
                                         "ghost_ratio", "suspicious", "reason") if k in sg}
            ev["bursts"] = [{k: b[k] for k in ("page", "start", "end", "rate", "x_median")}
                            for b in sg.get("bursts", [])[:5]]
        ev.update(proxy)
        st.parts["authenticity"] = ScorePart(name="authenticity", value=round(tv, 4), weight=0, detail=td, evidence=ev)
        if rep is not None and rep.suspicious:
            st.flag("star-burst")
    # health flags (shared by finalists and the rest)
    pd = signals.days_since(repo.pushed_at, now)
    if pd is not None and pd > dead:
        st.flag("dead")
    elif pd is not None and pd > stale:
        st.flag("stale")
    if "superseded" in st.flags and "health" in st.parts:
        h = st.parts["health"]
        h.value = round(h.value * 0.6, 4)
        h.detail += "; superseded notice (x0.6)"

    parts = []
    for name, w in weights.items():
        p = st.parts.get(name)
        if p is None:
            continue
        p.weight = w
        parts.append(p)
    total = _total(st.parts, weights)
    eligible = st.eligible
    modes = list(st.modes) if eligible else []
    if eligible and Mode.REFERENCE not in modes:
        modes.append(Mode.REFERENCE)
    order = [Mode.DEPEND, Mode.COPY, Mode.ADAPT, Mode.REFERENCE]
    modes.sort(key=order.index)
    if st.finalist and "fit" in st.parts:
        st.parts["fit"].evidence["deep_checked"] = True
    return CandidateScore(piece_id=piece.id, repo_id=repo.id, full_name=repo.full_name, gates=st.gates,
                          parts=parts, total=round(total, 4), eligible=eligible, allowed_modes=modes,
                          license_class=st.license_class, flags=st.flags)
