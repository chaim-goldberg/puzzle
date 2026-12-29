"""Stage 7c: self-contained HTML board.

One file that opens from disk: no server, no CDN, no external fonts. The run is
embedded as JSON in a <script type="application/json"> tag and rendered with
vanilla JS that only ever uses textContent / createElement (never innerHTML), so
untrusted strings from GitHub (repo descriptions, names) cannot inject markup.
The JSON itself is escaped so it cannot close its <script> tag.

Each piece is a jigsaw tile (SVG path) colored by decision; neighbours interlock
(a tab on one tile's right edge is a blank on the next tile's left edge), border
edges are flat, and "build" pieces render as hatched holes in the puzzle.

To keep a 30-piece run well under ~150 KB, repeated strings (part details,
search queries) are interned into a string table and candidates are capped per
piece (the full list stays in scores.json).
"""

from __future__ import annotations

import html
import json
from typing import Any

from .identity import presentable
from .models import (
    TRUST_NOTE,
    CallStats,
    DecisionResult,
    Mode,
    PieceSet,
    ReadResult,
    Repo,
    RunMeta,
    ScoreResult,
    SearchResult,
)
from .report import PART_ORDER, repo_facts, resolved_license

MAX_CANDIDATES = 8
DESC_CHARS = 160
DETAIL_CHARS = 120


def _clip(text: str | None, n: int) -> str:
    if not text:
        return ""
    t = " ".join(str(text).split())
    return t if len(t) <= n else t[: n - 1].rstrip() + "…"


class _Strings:
    """Interns repeated strings; the board refers to them by index."""

    def __init__(self) -> None:
        self.items: list[str] = []
        self._ix: dict[str, int] = {}

    def __call__(self, s: str | None) -> int:
        s = s or ""
        if s not in self._ix:
            self._ix[s] = len(self.items)
            self.items.append(s)
        return self._ix[s]


def board_data(pieces: PieceSet, search: SearchResult, scores: ScoreResult, reads: ReadResult,
               decisions: DecisionResult, meta: RunMeta,
               repos: dict[int, Repo] | None = None, warnings: list[str] | None = None) -> dict[str, Any]:
    """The JSON blob the page renders. Plain data; exposed for tests and other front ends."""
    pieces, reads, decisions, search, scores, meta, repos = presentable(
        pieces, reads, decisions, search, scores, meta, repos=repos)
    S = _Strings()
    reads_by = {r.repo_id: r for r in reads.reports}
    dec_by = {d.piece_id: d for d in decisions.decisions}
    scores_by = {p.piece_id: p.scores for p in scores.pieces}
    search_by = {p.piece_id: p for p in search.pieces}
    out_pieces = []
    for p in pieces.pieces:
        d = dec_by.get(p.id)
        ps = search_by.get(p.id)
        hits_by = {c.repo_id: c for c in (ps.candidates if ps else [])}
        cands = []
        scored = list(scores_by.get(p.id, []))
        keep_ids = {i for i in ((d.pick_repo_id, d.runner_up_repo_id) if d else ()) if i}
        shown = [s for s in scored if s.repo_id in keep_ids]
        for s in scored:
            if len(shown) >= MAX_CANDIDATES:
                break
            if s not in shown:
                shown.append(s)
        shown.sort(key=lambda s: scored.index(s))
        for s in shown:
            f = repo_facts(s.repo_id, repos, s)
            rr = reads_by.get(s.repo_id)
            c = hits_by.get(s.repo_id)
            role = None
            if d and s.repo_id == d.pick_repo_id:
                role = "pick"
            elif d and s.repo_id == d.runner_up_repo_id:
                role = "runner"
            parts = sorted(s.parts, key=lambda x: PART_ORDER.index(x.name) if x.name in PART_ORDER else 99)
            cands.append({
                "id": s.repo_id, "name": s.full_name, "role": role,
                "stars": f["stars"], "license": resolved_license(s.repo_id, reads_by, f),
                "lc": s.license_class.value, "desc": _clip(f["description"], DESC_CHARS),
                "total": round(s.total, 3), "eligible": s.eligible,
                "modes": [m.value for m in s.allowed_modes],
                "parts": [[x.name, round(x.value, 3), x.weight, S(_clip(x.detail, DETAIL_CHARS))] for x in parts],
                "gates": [[g.name, g.hard, S(_clip(g.detail, DETAIL_CHARS))] for g in s.gates if not g.passed],
                "flags": s.flags,
                "hits": [[h.strategy, S(h.query), h.rank] for h in (c.hits if c else [])],
                "read": ({"sha": rr.head_sha, "depth": rr.depth, "entry": rr.entry_points[:4],
                          "lic_src": rr.license.source if rr.license else None} if rr else None),
            })
        more = max(0, len(scored) - len(shown))
        dropped = [[c.full_name, _clip(c.dropped, DETAIL_CHARS)] for c in (ps.candidates if ps else []) if c.dropped]
        pick = next((c for c in cands if c["role"] == "pick"), None)
        if d and d.pick and pick is None:  # pick not in scores (e.g. chosen by hand): still show facts
            f = repo_facts(d.pick_repo_id, repos)
            pick = {"name": d.pick, "stars": f["stars"], "license": resolved_license(d.pick_repo_id, reads_by, f),
                    "lc": None}
        out_pieces.append({
            "id": p.id, "title": p.title, "desc": p.description, "why": p.why, "size": p.size.value,
            "lang": p.language, "central": p.central, "deps": p.depends_on,
            "query": p.queries.short,
            "d": ({
                "mode": d.mode.value, "pick": d.pick, "runner": d.runner_up, "reason": d.reason,
                "lic": d.license_consequence, "risks": d.risks, "install": d.install_hint, "installNote": d.install_note,
                "conf": d.confidence, "by": d.decided_by,
                "trace": [[r.rule, r.effect] for r in d.rule_trace],
                "allowed": [m.value for m in d.allowed_modes],
            } if d else None),
            "pick": ({"name": pick["name"], "stars": pick["stars"], "license": pick["license"],
                      "lc": pick.get("lc")} if pick else None),
            "cands": cands, "more": more, "dropped": dropped,
        })
    total = CallStats()
    stages = []
    for name, st in meta.stats.items():
        total = total.add(st)
        if any(getattr(st, k) for k in CallStats.model_fields):
            stages.append({"name": name, "search": st.search_calls + st.code_search_calls, "core": st.core_calls,
                           "other": st.other_calls, "cached": st.cached_calls, "llm": st.llm_calls,
                           "tin": st.llm_input_tokens, "tout": st.llm_output_tokens, "sec": round(st.seconds, 1)})
    return {
        "v": 1,
        "plan": {"title": meta.plan_title or pieces.plan_title, "run": meta.run_id,
                 "date": (meta.created_at or "")[:10], "path": meta.plan_path or pieces.plan_path,
                 "warnings": warnings or [],
                 "strategy": search.strategy_set, "policy": decisions.policy,
                 "weights": scores.weights},
        "cost": {"search": total.search_calls + total.code_search_calls, "core": total.core_calls,
                 "other": total.other_calls, "cached": total.cached_calls, "llm": total.llm_calls,
                 "tin": total.llm_input_tokens, "tout": total.llm_output_tokens,
                 "sec": round(total.seconds, 1), "stages": stages},
        "pieces": out_pieces,
        "strings": S.items,
    }


def _json_for_script(data: Any) -> str:
    """JSON that is safe inside <script type="application/json">: no '<', '>', '&' or line separators."""
    s = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    return (s.replace("&", "\\u0026").replace("<", "\\u003c").replace(">", "\\u003e")
            .replace("\u2028", "\\u2028").replace("\u2029", "\\u2029"))


def board_html(pieces: PieceSet, search: SearchResult, scores: ScoreResult, reads: ReadResult,
               decisions: DecisionResult, meta: RunMeta, *, repos: dict[int, Repo] | None = None,
               warnings: list[str] | None = None) -> str:
    data = board_data(pieces, search, scores, reads, decisions, meta, repos, warnings)
    title = html.escape(f"{data['plan']['title']} · Puzzle board", quote=True)
    return (_TEMPLATE.replace("__TITLE__", title)
            .replace("__NOTE__", html.escape(TRUST_NOTE, quote=False))
            .replace("__CSS__", _CSS)
            .replace("__JS__", _JS)
            .replace("__DATA__", _json_for_script(data)))


# Mode is part of the public vocabulary; keep the CSS class names in sync with it.
assert {m.value for m in Mode} == {"depend", "copy", "adapt", "reference", "build"}

_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light dark">
<meta name="generator" content="puzzle">
<title>__TITLE__</title>
<style>__CSS__</style>
</head>
<body>
<a class="skip" href="#board">Skip to the board</a>
<header class="masthead">
  <div class="masthead-main">
    <p class="eyebrow">Puzzle <span aria-hidden="true">·</span> run board</p>
    <h1 id="plan-title"></h1>
    <p class="runmeta" id="runmeta"></p>
    <p class="summary" id="summary"></p>
    <p class="runmeta">__NOTE__</p>
    <ul class="risks notice" id="notice" aria-label="Warnings about this run" hidden></ul>
  </div>
  <section class="cost" id="cost" aria-label="Cost of this run"></section>
</header>
<nav class="toolbar" aria-label="Filters">
  <div class="chips" id="mode-filters" role="group" aria-label="Show decisions"></div>
  <div class="toolbar-right">
    <label class="field"><span class="sr">Size class</span>
      <select id="size-filter"></select></label>
    <label class="field search"><span class="sr">Filter pieces by text</span>
      <input id="text-filter" type="search" placeholder="Filter pieces…" autocomplete="off"></label>
    <button type="button" class="linkish" id="reset">Reset</button>
  </div>
</nav>
<main>
  <p class="showing" id="showing" aria-live="polite"></p>
  <section id="board" class="board" aria-label="Puzzle board: one piece per part of the plan" tabindex="-1"></section>
  <p class="empty" id="empty" hidden>No pieces match these filters.</p>
  <details class="tableview">
    <summary>Table view</summary>
    <div class="tablewrap"><table id="table"><thead><tr><th scope="col">Piece</th><th scope="col">Size</th>
    <th scope="col">Decision</th><th scope="col">Pick</th><th scope="col">License</th><th scope="col">Runner-up</th></tr></thead>
    <tbody></tbody></table></div>
  </details>
  <section class="howto" aria-label="How to read this board">
    <h2>How to read this</h2>
    <p>Each tile is one piece of the plan, cut like a jigsaw piece and colored by what Puzzle recommends.
    <strong>Hatched holes</strong> are pieces nothing on GitHub fits: we build them. Click a tile (or focus it and press
    Enter) to see the reason, the license consequence, the rule trace and every candidate with its score parts.
    Scores are weighted sums of parts between 0 and 1; licenses come from tools, never from a model's guess. Not legal advice.</p>
  </section>
</main>
<aside id="panel" class="panel" aria-labelledby="panel-title" hidden>
  <div class="panel-inner" id="panel-inner"></div>
</aside>
<svg width="0" height="0" class="defs" aria-hidden="true" focusable="false">
  <defs>
    <pattern id="hatch" width="9" height="9" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
      <rect class="hatch-bg" width="9" height="9"></rect>
      <line class="hatch-line" x1="0" y1="0" x2="0" y2="9"></line>
    </pattern>
  </defs>
</svg>
<noscript><p class="noscript">This board needs JavaScript to render. REPORT.md has the same content as text.</p></noscript>
<script type="application/json" id="puzzle-data">__DATA__</script>
<script>__JS__</script>
</body>
</html>
"""

_CSS = r"""
:root{
  --font: ui-sans-serif, system-ui, -apple-system, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
  --mono: ui-monospace, "SF Mono", SFMono-Regular, Menlo, Consolas, "Liberation Mono", monospace;
  --bg:#f5f2eb; --surface:#fffdf9; --surface-2:#f0ece3; --table:#e6e0d3; --line:#d9d2c3;
  --ink:#1f1c17; --ink-2:#4d483e; --muted:#6b6558; --focus:#1a56db; --link:#1d4fbf;
  --shadow: 0 1px 2px rgba(40,30,10,.06), 0 8px 24px rgba(40,30,10,.08);
  --depend:#257de0; --depend-bg:#dfeafb; --depend-ink:#123a73;
  --copy:#008a17;   --copy-bg:#dcf1df;   --copy-ink:#0c4417;
  --adapt:#6a4ce2;  --adapt-bg:#e9e3fb;  --adapt-ink:#33207a;
  --reference:#f47230; --reference-bg:#fde6d8; --reference-ink:#6b2a07;
  --build:#857d6e;  --build-bg:#efebe2;  --build-ink:#3f3a31; --hatch:#d3cbbb;
  --ok:#17733a; --ok-bg:#e1f3e7; --warn:#8a5a00; --warn-bg:#fbf0d6; --bad:#b42318; --bad-bg:#fde7e4;
  --neutral-bg:#ece8df; --bar:#3f6fd1; --bar-track:#e7e2d7;
}
@media (prefers-color-scheme: dark){
  :root{
    --bg:#131519; --surface:#1b1e23; --surface-2:#22262c; --table:#0d0f12; --line:#30353d;
    --ink:#ece9e2; --ink-2:#c9c4ba; --muted:#a19b90; --focus:#7aa7ff; --link:#8db4ff;
    --shadow: 0 1px 2px rgba(0,0,0,.4), 0 10px 30px rgba(0,0,0,.35);
    --depend:#338ced; --depend-bg:#1a2e4d; --depend-ink:#dce8ff;
    --copy:#0aac23;   --copy-bg:#14361d;   --copy-ink:#d3f5da;
    --adapt:#9887ef;  --adapt-bg:#2c2452;  --adapt-ink:#e9e3ff;
    --reference:#e76624; --reference-bg:#47250f; --reference-ink:#ffe3d1;
    --build:#8d8679;  --build-bg:#1c1f24;  --build-ink:#d8d3c8; --hatch:#2f343c;
    --ok:#5fd08a; --ok-bg:#16301f; --warn:#f0b955; --warn-bg:#3a2c10; --bad:#ff8a7a; --bad-bg:#3d1714;
    --neutral-bg:#2a2e35; --bar:#6f9cf5; --bar-track:#2c3138;
  }
}
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.5 var(--font);font-feature-settings:"tnum" 1}
a{color:var(--link)}
code,.mono{font-family:var(--mono);font-size:.9em}
:focus-visible{outline:3px solid var(--focus);outline-offset:2px;border-radius:4px}
.sr{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}
.skip{position:absolute;left:-999px;top:8px;background:var(--surface);padding:8px 12px;z-index:50}
.skip:focus{left:8px}
.defs{position:absolute}
.hatch-bg{fill:var(--build-bg)} .hatch-line{stroke:var(--hatch);stroke-width:3}

.masthead{display:flex;flex-wrap:wrap;gap:24px 40px;align-items:flex-end;justify-content:space-between;
  max-width:1360px;margin:0 auto;padding:36px 32px 20px}
.eyebrow{margin:0 0 6px;font-size:12px;letter-spacing:.12em;text-transform:uppercase;color:var(--muted);font-weight:600}
h1{margin:0;font-size:clamp(26px,3.2vw,38px);line-height:1.1;letter-spacing:-.02em;font-weight:700}
.runmeta{margin:10px 0 0;color:var(--muted);font-size:13.5px}
.runmeta code{color:var(--ink-2)}
.summary{margin:14px 0 0;display:flex;flex-wrap:wrap;gap:6px 18px;font-size:14px;color:var(--ink-2)}
.summary b{color:var(--ink);font-size:15px}
.notice{margin-top:14px;max-width:80ch}
.cost{background:var(--surface);border:1px solid var(--line);border-radius:14px;padding:14px 18px;min-width:280px;box-shadow:var(--shadow)}
.cost h2{margin:0 0 8px;font-size:12px;letter-spacing:.1em;text-transform:uppercase;color:var(--muted)}
.cost dl{display:grid;grid-template-columns:repeat(3,auto);gap:8px 22px;margin:0}
.cost dt{font-size:12px;color:var(--muted)} .cost dd{margin:0;font-size:18px;font-weight:650;letter-spacing:-.01em}
.cost details{margin-top:10px;font-size:13px} .cost summary{cursor:pointer;color:var(--link)}
.cost table{border-collapse:collapse;margin-top:8px;font-size:12.5px}
.cost th,.cost td{padding:3px 8px;text-align:right;border-bottom:1px solid var(--line)} .cost th:first-child,.cost td:first-child{text-align:left}

.toolbar{position:sticky;top:0;z-index:20;display:flex;flex-wrap:wrap;gap:10px 24px;align-items:center;justify-content:space-between;
  max-width:1360px;margin:0 auto;padding:12px 32px;background:color-mix(in srgb,var(--bg) 88%,transparent);
  backdrop-filter:blur(8px);-webkit-backdrop-filter:blur(8px);border-bottom:1px solid var(--line)}
.chips{display:flex;flex-wrap:wrap;gap:8px}
.chip{display:inline-flex;align-items:center;gap:8px;padding:6px 12px 6px 8px;border-radius:999px;border:1px solid var(--line);
  background:var(--surface);color:var(--ink);font:inherit;font-size:13.5px;cursor:pointer;transition:opacity .15s, background .15s}
.chip[aria-pressed="false"]{opacity:.5;background:transparent}
.chip[aria-pressed="false"] .swatch{filter:grayscale(1)}
.chip .n{font-variant-numeric:tabular-nums;color:var(--muted);font-weight:600}
.chip .hint{color:var(--muted);font-size:12px}
.swatch{width:18px;height:18px;flex:none}
.toolbar-right{display:flex;gap:10px;align-items:center;flex-wrap:wrap}
.field select,.field input{font:inherit;font-size:13.5px;color:var(--ink);background:var(--surface);border:1px solid var(--line);
  border-radius:8px;padding:6px 10px;min-height:34px}
.field.search input{width:200px}
.linkish{background:none;border:0;color:var(--link);font:inherit;font-size:13.5px;cursor:pointer;padding:6px}

main{max-width:1360px;margin:0 auto;padding:8px 32px 60px}
.showing{color:var(--muted);font-size:13px;margin:10px 0 14px}
.board{display:grid;justify-content:center;background:var(--table);border-radius:18px;padding:34px;
  box-shadow:inset 0 2px 10px rgba(0,0,0,.08);min-height:120px;outline:none}
.empty{text-align:center;color:var(--muted);padding:30px}

.tile{position:relative;display:block;width:var(--w);height:var(--h);padding:0;margin:0;border:0;background:none;
  color:inherit;font:inherit;text-align:left;cursor:pointer;-webkit-tap-highlight-color:transparent;z-index:1}
.tile:hover,.tile:focus-visible,.tile.selected{z-index:5}
.tile:focus-visible{outline:none}
.shape{filter:drop-shadow(0 1px 1.5px rgba(40,30,10,.14));position:absolute;left:calc(-1 * var(--k));top:calc(-1 * var(--k));width:calc(var(--w) + 2 * var(--k));
  height:calc(var(--h) + 2 * var(--k));overflow:visible;pointer-events:none;transition:transform .18s ease, filter .18s ease}
.shape .fill{stroke:var(--table);stroke-width:3.5;stroke-linejoin:round}
.shape .ring{fill:none;stroke:transparent;stroke-width:3.5;stroke-linejoin:round}
.tile:hover .shape,.tile:focus-visible .shape,.tile.selected .shape{transform:translateY(-3px);filter:drop-shadow(0 6px 10px rgba(0,0,0,.18))}
.tile:focus-visible .ring,.tile.selected .ring{stroke:var(--focus)}
.tile .dash{fill:none;stroke:var(--build);stroke-width:1.6;stroke-dasharray:6 5;stroke-linejoin:round}
.m-depend .fill{fill:var(--depend-bg)} .m-copy .fill{fill:var(--copy-bg)} .m-adapt .fill{fill:var(--adapt-bg)}
.m-reference .fill{fill:var(--reference-bg)} .m-build .fill{fill:url(#hatch)} .m-none .fill{fill:var(--neutral-bg)}
.m-depend{--ink-m:var(--depend-ink);--solid:var(--depend)} .m-copy{--ink-m:var(--copy-ink);--solid:var(--copy)}
.m-adapt{--ink-m:var(--adapt-ink);--solid:var(--adapt)} .m-reference{--ink-m:var(--reference-ink);--solid:var(--reference)}
.m-build{--ink-m:var(--build-ink);--solid:var(--build)} .m-none{--ink-m:var(--ink);--solid:var(--muted)}
.tile-body{position:absolute;inset:var(--pad);display:flex;flex-direction:column;gap:6px;color:var(--ink-m);
  transition:transform .18s ease;pointer-events:none}
.tile:hover .tile-body,.tile:focus-visible .tile-body,.tile.selected .tile-body{transform:translateY(-3px)}
.tile-top{display:flex;align-items:center;gap:8px;font-size:11px;letter-spacing:.05em;white-space:nowrap;flex:none;text-transform:uppercase;font-weight:700}
.mode-pill{display:inline-flex;align-items:center;gap:6px}
.mode-pill::before{content:"";width:9px;height:9px;border-radius:3px;background:var(--solid)}
.m-build .mode-pill::before{background:none;border:1.5px dashed var(--solid)}
.tile-size{font-weight:600;opacity:.78;letter-spacing:.04em}
.core{margin-left:auto;font-size:10.5px;padding:1px 6px;border-radius:6px;border:1px solid currentColor;opacity:.85}
.tile-title{font-size:15px;line-height:1.28;font-weight:650;letter-spacing:-.005em;min-height:0;flex:0 1 auto;display:-webkit-box;-webkit-line-clamp:3;-webkit-box-orient:vertical;overflow:hidden}
.tile-foot{margin-top:auto;flex:none;display:flex;flex-direction:column;gap:3px;min-width:0}
.tile-pick{font-family:var(--mono);font-size:12.5px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.tile-meta{display:flex;align-items:center;gap:8px;font-size:12.5px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;min-width:0}
.tile-meta > span:first-child{overflow:hidden;text-overflow:ellipsis}
.m-build .tile-pick{font-family:var(--font);font-style:italic;opacity:.85}

.lic{display:inline-block;font-size:11.5px;font-weight:650;padding:1px 7px;border-radius:6px;border:1px solid;line-height:1.5;white-space:nowrap;
  max-width:150px;overflow:hidden;text-overflow:ellipsis;vertical-align:middle}
.lc-permissive{color:var(--ok);background:var(--ok-bg);border-color:color-mix(in srgb,var(--ok) 35%,transparent)}
.lc-weak_copyleft,.lc-unknown{color:var(--warn);background:var(--warn-bg);border-color:color-mix(in srgb,var(--warn) 35%,transparent)}
.lc-strong_copyleft,.lc-network_copyleft,.lc-source_available,.lc-none{color:var(--bad);background:var(--bad-bg);border-color:color-mix(in srgb,var(--bad) 35%,transparent)}
.stars{font-variant-numeric:tabular-nums}

.tableview{margin-top:28px;background:var(--surface);border:1px solid var(--line);border-radius:12px;padding:10px 16px}
.tableview summary{cursor:pointer;font-weight:600}
.tablewrap{overflow-x:auto}
.tableview table{width:100%;border-collapse:collapse;margin:12px 0 4px;font-size:13.5px}
.tableview th,.tableview td{padding:7px 10px;border-bottom:1px solid var(--line);text-align:left;vertical-align:top}
.tableview th{font-size:12px;text-transform:uppercase;letter-spacing:.06em;color:var(--muted)}
.howto{margin-top:28px;color:var(--ink-2);max-width:820px}
.howto h2{font-size:15px;margin:0 0 6px;color:var(--ink)} .howto p{margin:0;font-size:14px}

.panel{position:fixed;top:0;right:0;bottom:0;width:min(520px,100vw);background:var(--surface);border-left:1px solid var(--line);
  box-shadow:-20px 0 50px rgba(0,0,0,.18);z-index:40;overflow-y:auto;overscroll-behavior:contain;transform:translateX(0);animation:slidein .2s ease}
@keyframes slidein{from{transform:translateX(30px);opacity:0}to{transform:none;opacity:1}}
@media (prefers-reduced-motion: reduce){*{transition:none!important;animation:none!important}}
.panel-inner{padding:22px 26px 40px}
.panel-head{display:flex;align-items:flex-start;gap:12px}
.panel-head .tile-top{color:var(--ink-m)}
.close{margin-left:auto;flex:none;width:34px;height:34px;border-radius:8px;border:1px solid var(--line);background:var(--surface-2);
  color:var(--ink);font-size:18px;line-height:1;cursor:pointer}
.panel h2{margin:8px 0 6px;font-size:22px;line-height:1.2;letter-spacing:-.015em}
.panel h3{margin:26px 0 10px;font-size:12px;letter-spacing:.1em;text-transform:uppercase;color:var(--muted)}
.panel p{margin:0 0 10px}
.muted{color:var(--muted)}
.why{color:var(--ink-2)}
.deps{display:flex;flex-wrap:wrap;gap:6px;align-items:center;font-size:13px;color:var(--muted)}
.dep{font:inherit;font-family:var(--mono);font-size:12.5px;padding:2px 8px;border-radius:6px;border:1px solid var(--line);background:var(--surface-2);color:var(--ink);cursor:pointer}
.verdict{border-radius:14px;padding:14px 16px;background:color-mix(in srgb,var(--solid) 10%,var(--surface));border:1px solid color-mix(in srgb,var(--solid) 35%,transparent)}
.verdict-line{display:flex;flex-wrap:wrap;gap:8px 10px;align-items:center;margin-bottom:8px;font-size:14px}
.verdict-line .mode-pill{font-size:12px;letter-spacing:.08em;text-transform:uppercase;font-weight:750;color:var(--ink)}
.verdict .reason{font-size:14.5px;margin:0}
.kv{display:flex;flex-wrap:wrap;gap:4px 14px;font-size:12.5px;color:var(--muted);margin-top:10px}
.install{display:flex;flex-wrap:wrap;align-items:center;gap:8px;margin-top:10px;font-size:13px}
.install code{background:var(--surface-2);border:1px solid var(--line);padding:3px 8px;border-radius:6px}
.callout{border-left:3px solid var(--line);padding:4px 0 4px 12px;color:var(--ink-2);font-size:14px}
.risks{margin:0;padding:0;list-style:none}
.risks li{position:relative;padding:6px 10px 6px 30px;margin-bottom:6px;border-radius:8px;background:var(--warn-bg);font-size:13.5px}
.risks li::before{content:"!";position:absolute;left:10px;top:6px;width:14px;height:14px;border-radius:50%;background:var(--warn);color:var(--surface);
  font-size:10px;font-weight:800;text-align:center;line-height:14px}
.trace{margin:0;padding:0;list-style:none;counter-reset:t}
.trace li{counter-increment:t;display:grid;grid-template-columns:22px 1fr;gap:2px 8px;font-size:13px;padding:5px 0;border-bottom:1px dashed var(--line)}
.trace li::before{content:counter(t);grid-row:span 2;width:20px;height:20px;border-radius:50%;background:var(--surface-2);border:1px solid var(--line);
  font-size:11px;text-align:center;line-height:18px;color:var(--muted)}
.trace .eff{color:var(--muted)} .trace .eff::before{content:"→ "}
.cand{border:1px solid var(--line);border-radius:12px;margin-bottom:10px;background:var(--surface)}
.cand[open]{box-shadow:var(--shadow)}
.cand summary{list-style:none;cursor:pointer;padding:11px 14px;display:grid;grid-template-columns:1fr auto;gap:4px 10px;align-items:center}
.cand summary::-webkit-details-marker{display:none}
.cand-name{font-family:var(--mono);font-size:13.5px;font-weight:600;overflow-wrap:anywhere}
.cand-total{font-size:20px;font-weight:700;letter-spacing:-.02em;font-variant-numeric:tabular-nums;text-align:right}
.cand-total small{display:block;font-size:10.5px;font-weight:600;color:var(--muted);letter-spacing:.06em;text-transform:uppercase}
.cand-sub{display:flex;flex-wrap:wrap;gap:6px 10px;align-items:center;font-size:12.5px;color:var(--muted)}
.role{font-size:10.5px;font-weight:750;letter-spacing:.08em;text-transform:uppercase;padding:1px 7px;border-radius:6px;background:var(--ink);color:var(--surface)}
.role.runner{background:var(--surface-2);color:var(--ink);border:1px solid var(--line)}
.cand-body{padding:0 14px 14px}
.cand-desc{font-size:13px;color:var(--ink-2);margin:0 0 12px}
.parts{display:grid;grid-template-columns:92px 1fr 74px;gap:7px 10px;align-items:center;font-size:12.5px}
.part-name{color:var(--ink-2)}
.bar{height:8px;border-radius:4px;background:var(--bar-track);overflow:hidden}
.bar > span{display:block;height:100%;border-radius:4px;background:var(--bar)}
.part-val{font-variant-numeric:tabular-nums;text-align:right;color:var(--ink)}
.part-val small{color:var(--muted)}
.part-detail{grid-column:2 / 4;margin-top:-5px;font-size:11.5px;color:var(--muted)}
.tags{display:flex;flex-wrap:wrap;gap:6px;margin-top:12px;font-size:12px}
.tag{padding:2px 8px;border-radius:6px;background:var(--surface-2);border:1px solid var(--line);color:var(--ink-2)}
.tag.bad{background:var(--bad-bg);color:var(--bad);border-color:transparent}
.tag.warn{background:var(--warn-bg);color:var(--warn);border-color:transparent}
.tag.hit{font-family:var(--mono);font-size:11.5px}
.sublabel{font-size:11px;letter-spacing:.08em;text-transform:uppercase;color:var(--muted);margin:12px 0 0;font-weight:650}
.readinfo{font-size:12px;color:var(--muted);margin-top:10px}
.noscript{max-width:600px;margin:40px auto;padding:16px;background:var(--surface);border-radius:10px}
@media (min-width:1100px){body.panel-open .masthead,body.panel-open .toolbar,body.panel-open main{margin-right:min(520px,100vw)}}
@media (max-width:720px){
  .masthead,.toolbar,main{padding-left:16px;padding-right:16px}
  .toolbar{position:static}
  .board{padding:18px;border-radius:12px}
  .field.search input{width:150px}
  .chip .hint{display:none}
}
@media (forced-colors: active){
  .shape .fill{stroke:CanvasText} .tile:focus-visible .ring,.tile.selected .ring{stroke:Highlight}
}
@media print{.toolbar,.panel{display:none}.board{box-shadow:none}}
"""

_JS = r"""
(function(){
'use strict';
var DATA = JSON.parse(document.getElementById('puzzle-data').textContent);
var STR = DATA.strings || [];
var MODES = ['depend','copy','adapt','reference','build'];
var MODE_LABEL = {depend:'Depend', copy:'Copy', adapt:'Adapt', reference:'Reference', build:'Build', none:'Undecided'};
var MODE_HINT = {depend:'install it', copy:'vendor unchanged', adapt:'copy, then change', reference:'learn, write our own', build:'a hole: we write it'};
var SIZE_LABEL = {big_standard:'Big · standard', big_unusual:'Big · unusual', small_focused:'Small · focused', commodity:'Commodity'};
var SIZE_SHORT = {big_standard:'Big', big_unusual:'Big · unusual', small_focused:'Small', commodity:'Commodity'};
var LC_LABEL = {permissive:'permissive', weak_copyleft:'weak copyleft', strong_copyleft:'copyleft', network_copyleft:'network copyleft', source_available:'source-available', none:'no license', unknown:'not identified'};
var PART_LABEL = {fit:'Fit', health:'Health', popularity:'Popularity', adoption:'Adoption', license:'License', authenticity:'Authenticity'};
var STRAT_LABEL = {D:'best match', E:'by stars, floored', alt:'alternate phrasing', topic:'topic', readme:'in README', awesome:'awesome list', npm:'npm registry', long:'long query'};
var REPO_RE = /^[A-Za-z0-9_.-]+\/[A-Za-z0-9_.-]+$/;
var TW = 260, TH = 196, K = 34, PAD = 30, KNOB = 112;
var state = {modes: new Set(MODES.concat(['none'])), size: 'all', q: '', selected: null};
var lastFocus = null;

function h(tag, attrs){
  var el = document.createElement(tag);
  if (attrs) for (var k in attrs){
    var v = attrs[k];
    if (v === null || v === undefined || v === false) continue;
    if (k === 'class') el.className = v;
    else if (k === 'text') el.textContent = v;
    else if (k.slice(0,2) === 'on') el.addEventListener(k.slice(2), v);
    else el.setAttribute(k, v === true ? '' : String(v));
  }
  for (var i = 2; i < arguments.length; i++) add(el, arguments[i]);
  return el;
}
function add(el, c){
  if (c === null || c === undefined || c === false) return;
  if (Array.isArray(c)) { c.forEach(function(x){ add(el, x); }); return; }
  el.appendChild(typeof c === 'object' ? c : document.createTextNode(String(c)));
}
var SVGNS = 'http://www.w3.org/2000/svg';
function s(tag, attrs){
  var el = document.createElementNS(SVGNS, tag);
  for (var k in attrs || {}) el.setAttribute(k, attrs[k]);
  return el;
}
function str(i){ return typeof i === 'number' ? (STR[i] || '') : (i || ''); }
function fmtStars(n){ if (n === null || n === undefined) return '?'; if (n >= 10000) return Math.round(n/1000) + 'k'; if (n >= 1000) return (n/1000).toFixed(1) + 'k'; return String(n); }
function fmtNum(n){ return (n || 0).toLocaleString('en-US'); }
function fmtSec(sec){ sec = Math.round(sec || 0); if (sec < 90) return sec + 's'; var m = Math.floor(sec/60); return m + 'm ' + (sec % 60) + 's'; }
function fmtTok(n){ n = n || 0; return n >= 1000 ? (n/1000).toFixed(n >= 100000 ? 0 : 1) + 'k' : String(n); }
function modeOf(p){ return p.d ? p.d.mode : 'none'; }
function lcClass(lc, lic){ if (lc) return 'lc-' + lc; return lic ? 'lc-unknown' : 'lc-none'; }
function licBadge(lic, lc){
  var label = lic || 'no license';
  return h('span', {class: 'lic ' + lcClass(lc, lic), title: (LC_LABEL[lc] || '') ? label + ' (' + LC_LABEL[lc] + ')' : label}, label);
}
function repoLink(name){
  if (name && REPO_RE.test(name)) return h('a', {href: 'https://github.com/' + name, target: '_blank', rel: 'noopener noreferrer'}, name);
  return h('span', null, name || '');
}

/* ---- jigsaw geometry ------------------------------------------------- */
function pt(x, y){ return x.toFixed(1) + ' ' + y.toFixed(1); }
function edge(x0, y0, x1, y1, sign){
  if (!sign) return ' L' + pt(x1, y1);
  var L = Math.hypot(x1 - x0, y1 - y0), dx = (x1 - x0)/L, dy = (y1 - y0)/L, nx = dy, ny = -dx;
  var mx = (x0 + x1)/2, my = (y0 + y1)/2;
  function P(u, v){ return pt(mx + dx*(u - .5)*KNOB + nx*v*KNOB*sign, my + dy*(u - .5)*KNOB + ny*v*KNOB*sign); }
  return ' L' + P(.38, 0) + ' C' + P(.43, 0) + ' ' + P(.45, .04) + ' ' + P(.41, .085) +
         ' C' + P(.35, .15) + ' ' + P(.39, .235) + ' ' + P(.5, .235) +
         ' C' + P(.61, .235) + ' ' + P(.65, .15) + ' ' + P(.59, .085) +
         ' C' + P(.55, .04) + ' ' + P(.57, 0) + ' ' + P(.62, 0) + ' L' + pt(x1, y1);
}
function piecePath(w, h, e){
  return 'M0 0' + edge(0, 0, w, 0, e.t) + edge(w, 0, w, h, e.r) + edge(w, h, 0, h, e.b) + edge(0, h, 0, 0, e.l) + ' Z';
}
function sgn(r, c, dir){ return ((r * 3 + c * 5 + (dir === 'h' ? 1 : 2)) % 2) ? 1 : -1; }
function edgesFor(i, n, cols){
  var r = Math.floor(i / cols), c = i % cols;
  return {
    t: r > 0 ? -sgn(r - 1, c, 'v') : 0,
    l: c > 0 ? -sgn(r, c - 1, 'h') : 0,
    r: (c < cols - 1 && i + 1 < n) ? sgn(r, c, 'h') : 0,
    b: (i + cols < n) ? sgn(r, c, 'v') : 0
  };
}

/* ---- header ----------------------------------------------------------- */
function renderHeader(){
  var P = DATA.plan;
  document.getElementById('plan-title').textContent = P.title || 'Untitled plan';
  var meta = document.getElementById('runmeta');
  add(meta, ['Run ', h('code', null, P.run || '?'), ' · ', P.date || '']);
  if (P.strategy) add(meta, [' · strategy set ', h('code', null, P.strategy)]);
  if (P.policy && P.policy.project_license) add(meta, [' · policy: ', P.policy.project_license + ', ' + (P.policy.distribution || '?')]);
  var counts = {}; DATA.pieces.forEach(function(p){ var m = modeOf(p); counts[m] = (counts[m] || 0) + 1; });
  var sum = document.getElementById('summary');
  add(sum, h('span', null, h('b', null, String(DATA.pieces.length)), ' pieces'));
  MODES.forEach(function(m){ if (counts[m]) add(sum, h('span', null, h('b', null, String(counts[m])), ' ' + m)); });

  var notice = document.getElementById('notice');
  (P.warnings || []).forEach(function(w){ notice.hidden = false; add(notice, h('li', null, w)); });

  var C = DATA.cost, cost = document.getElementById('cost');
  add(cost, h('h2', null, 'Cost of this run'));
  add(cost, h('dl', null,
    h('div', null, h('dt', null, 'Searches'), h('dd', null, fmtNum(C.search))),
    h('div', null, h('dt', null, 'API calls'), h('dd', null, fmtNum(C.core + C.other))),
    h('div', null, h('dt', null, 'Cached'), h('dd', null, fmtNum(C.cached))),
    h('div', null, h('dt', null, 'LLM calls'), h('dd', null, fmtNum(C.llm))),
    h('div', null, h('dt', null, 'LLM tokens'), h('dd', {title: fmtNum(C.tin) + ' in / ' + fmtNum(C.tout) + ' out'}, fmtTok(C.tin + C.tout))),
    h('div', null, h('dt', null, 'Time'), h('dd', null, fmtSec(C.sec)))));
  if (C.stages && C.stages.length){
    var tb = h('tbody');
    C.stages.forEach(function(st){
      add(tb, h('tr', null, h('td', null, st.name), h('td', null, fmtNum(st.search)), h('td', null, fmtNum(st.core + st.other)),
        h('td', null, fmtNum(st.cached)), h('td', null, fmtNum(st.llm)), h('td', null, fmtTok(st.tin + st.tout)), h('td', null, fmtSec(st.sec))));
    });
    add(cost, h('details', null, h('summary', null, 'By stage'),
      h('table', null, h('thead', null, h('tr', null, h('th', null, 'Stage'), h('th', null, 'Search'), h('th', null, 'API'),
        h('th', null, 'Cached'), h('th', null, 'LLM'), h('th', null, 'Tokens'), h('th', null, 'Time'))), tb)));
  }
}

function swatch(mode){
  var svg = s('svg', {viewBox: '-4 -4 32 32', class: 'swatch', 'aria-hidden': 'true'});
  var g = s('g', {class: 'm-' + mode});
  var p = s('path', {d: piecePathSmall(), class: 'fill'});
  p.setAttribute('style', 'stroke:var(--solid);stroke-width:1.6' + (mode === 'build' ? ';stroke-dasharray:3 2' : ''));
  g.appendChild(p); svg.appendChild(g); return svg;
}
function piecePathSmall(){ var save = KNOB; KNOB = 20; var d = piecePath(22, 22, {t: 0, l: 0, r: 1, b: 1}); KNOB = save; return d; }

function renderFilters(){
  var box = document.getElementById('mode-filters');
  var counts = {}; DATA.pieces.forEach(function(p){ var m = modeOf(p); counts[m] = (counts[m] || 0) + 1; });
  MODES.forEach(function(m){
    var b = h('button', {type: 'button', class: 'chip m-' + m, 'aria-pressed': 'true', 'data-mode': m,
      title: MODE_LABEL[m] + ': ' + MODE_HINT[m] + ' (click to toggle)'},
      swatch(m), h('span', null, MODE_LABEL[m]), h('span', {class: 'n'}, String(counts[m] || 0)), h('span', {class: 'hint'}, MODE_HINT[m]));
    b.addEventListener('click', function(){
      if (state.modes.has(m)) state.modes.delete(m); else state.modes.add(m);
      b.setAttribute('aria-pressed', state.modes.has(m) ? 'true' : 'false');
      renderBoard();
    });
    box.appendChild(b);
  });
  var sel = document.getElementById('size-filter');
  add(sel, h('option', {value: 'all'}, 'All sizes'));
  Object.keys(SIZE_LABEL).forEach(function(k){
    var n = DATA.pieces.filter(function(p){ return p.size === k; }).length;
    if (n) add(sel, h('option', {value: k}, SIZE_LABEL[k] + ' (' + n + ')'));
  });
  sel.addEventListener('change', function(){ state.size = sel.value; renderBoard(); });
  var q = document.getElementById('text-filter');
  q.addEventListener('input', function(){ state.q = q.value.trim().toLowerCase(); renderBoard(); });
  document.getElementById('reset').addEventListener('click', function(){
    state.modes = new Set(MODES.concat(['none'])); state.size = 'all'; state.q = '';
    sel.value = 'all'; q.value = '';
    box.querySelectorAll('.chip').forEach(function(c){ c.setAttribute('aria-pressed', 'true'); });
    renderBoard();
  });
}

function visible(){
  return DATA.pieces.filter(function(p){
    if (!state.modes.has(modeOf(p))) return false;
    if (state.size !== 'all' && p.size !== state.size) return false;
    if (state.q){
      var hay = [p.id, p.title, p.why, p.d && p.d.pick, p.d && p.d.reason, p.pick && p.pick.license].join(' ').toLowerCase();
      if (hay.indexOf(state.q) < 0) return false;
    }
    return true;
  });
}

/* ---- board ------------------------------------------------------------ */
var boardEl = document.getElementById('board');
function columns(){
  var cs = getComputedStyle(boardEl);
  var avail = boardEl.clientWidth - parseFloat(cs.paddingLeft) - parseFloat(cs.paddingRight);
  return Math.max(1, Math.floor(avail / TW));
}
function tile(p, i, n, cols){
  var mode = modeOf(p);
  var e = edgesFor(i, n, cols);
  var d = piecePath(TW, TH, e);
  var svg = s('svg', {class: 'shape', viewBox: (-K) + ' ' + (-K) + ' ' + (TW + 2*K) + ' ' + (TH + 2*K), 'aria-hidden': 'true', focusable: 'false'});
  svg.appendChild(s('path', {d: d, class: 'fill'}));
  if (mode === 'build') svg.appendChild(s('path', {d: d, class: 'dash', transform: 'translate(5 5) scale(' + ((TW - 10)/TW).toFixed(4) + ' ' + ((TH - 10)/TH).toFixed(4) + ')'}));
  svg.appendChild(s('path', {d: d, class: 'ring'}));
  var foot;
  if (mode === 'build'){
    foot = h('span', {class: 'tile-foot'}, h('span', {class: 'tile-pick'}, 'Nothing fit: build it'),
      h('span', {class: 'tile-meta'}, p.d && p.d.runner ? 'closest: ' + p.d.runner : ''));
  } else if (p.pick){
    foot = h('span', {class: 'tile-foot'}, h('span', {class: 'tile-pick', title: p.pick.name}, p.pick.name),
      h('span', {class: 'tile-meta'}, h('span', {class: 'stars'}, '★ ' + fmtStars(p.pick.stars)), licBadge(p.pick.license, p.pick.lc)));
  } else {
    foot = h('span', {class: 'tile-foot'}, h('span', {class: 'tile-pick'}, 'No decision yet'));
  }
  var label = p.title + '. ' + MODE_LABEL[mode] + (p.pick && mode !== 'build' ? ' ' + p.pick.name + ', ' + (p.pick.license || 'no license') : '') + '. ' + (SIZE_LABEL[p.size] || p.size);
  var b = h('button', {type: 'button', class: 'tile m-' + mode + (state.selected === p.id ? ' selected' : ''), 'data-id': p.id,
      'aria-label': label, 'aria-controls': 'panel', 'aria-expanded': state.selected === p.id ? 'true' : 'false'},
    svg,
    h('span', {class: 'tile-body'},
      h('span', {class: 'tile-top'}, h('span', {class: 'mode-pill'}, MODE_LABEL[mode]), h('span', {class: 'tile-size', title: SIZE_LABEL[p.size] || p.size}, SIZE_SHORT[p.size] || p.size),
        p.central ? h('span', {class: 'core', title: 'Central piece: the novel part of the plan'}, 'core') : null),
      h('span', {class: 'tile-title'}, p.title),
      foot));
  b.addEventListener('click', function(){ openPanel(p.id, b); });
  return b;
}
function renderBoard(){
  var list = visible();
  var cols = Math.min(columns(), Math.max(1, list.length));
  boardEl.style.gridTemplateColumns = 'repeat(' + cols + ', ' + TW + 'px)';
  boardEl.style.setProperty('--w', TW + 'px'); boardEl.style.setProperty('--h', TH + 'px');
  boardEl.style.setProperty('--k', K + 'px'); boardEl.style.setProperty('--pad', PAD + 'px');
  boardEl.textContent = '';
  list.forEach(function(p, i){ boardEl.appendChild(tile(p, i, list.length, cols)); });
  document.getElementById('empty').hidden = list.length > 0;
  boardEl.hidden = list.length === 0;
  document.getElementById('showing').textContent = list.length === DATA.pieces.length
    ? 'Showing all ' + list.length + ' pieces. Select a piece for its decision and candidates.'
    : 'Showing ' + list.length + ' of ' + DATA.pieces.length + ' pieces.';
  renderTable(list);
}
function renderTable(list){
  var tb = document.querySelector('#table tbody'); tb.textContent = '';
  list.forEach(function(p){
    var mode = modeOf(p);
    var openBtn = h('button', {type: 'button', class: 'linkish', onclick: function(){ openPanel(p.id, openBtn); }}, p.title);
    add(tb, h('tr', null, h('td', null, openBtn), h('td', null, SIZE_LABEL[p.size] || p.size), h('td', null, MODE_LABEL[mode]),
      h('td', {class: 'mono'}, mode === 'build' ? '—' : (p.pick ? p.pick.name + ' ★' + fmtStars(p.pick.stars) : '—')),
      h('td', null, mode === 'build' || !p.pick ? '—' : (p.pick.license || 'no license')),
      h('td', {class: 'mono'}, (p.d && p.d.runner) || '—')));
  });
}

/* ---- side panel ------------------------------------------------------- */
var panel = document.getElementById('panel'), inner = document.getElementById('panel-inner');
function byId(id){ for (var i = 0; i < DATA.pieces.length; i++) if (DATA.pieces[i].id === id) return DATA.pieces[i]; return null; }
function candidate(c, open){
  var sum = h('summary', null,
    h('span', null, h('span', {class: 'cand-name'}, c.name)),
    h('span', {class: 'cand-total'}, c.total.toFixed(2), h('small', null, 'score')),
    h('span', {class: 'cand-sub'},
      c.role === 'pick' ? h('span', {class: 'role'}, 'Pick') : (c.role === 'runner' ? h('span', {class: 'role runner'}, 'Runner-up') : null),
      h('span', {class: 'stars'}, '★ ' + fmtStars(c.stars)), licBadge(c.license, c.lc),
      c.eligible ? null : h('span', {class: 'tag bad'}, 'ineligible')));
  var body = h('div', {class: 'cand-body'});
  if (c.desc) add(body, h('p', {class: 'cand-desc'}, c.desc));
  add(body, h('p', {class: 'cand-desc'}, repoLink(c.name)));
  var parts = h('div', {class: 'parts', role: 'list', 'aria-label': 'Score parts'});
  c.parts.forEach(function(pp){
    var v = Math.max(0, Math.min(1, pp[1]));
    var detail = str(pp[3]);
    add(parts, [
      h('span', {class: 'part-name', role: 'listitem'}, PART_LABEL[pp[0]] || pp[0]),
      h('span', {class: 'bar', 'aria-hidden': 'true', title: detail}, h('span', {style: 'width:' + (v * 100).toFixed(1) + '%'})),
      h('span', {class: 'part-val'}, v.toFixed(2), h('small', null, ' ×' + pp[2])),
      detail ? h('span', {class: 'part-detail'}, detail) : null
    ]);
  });
  add(body, parts);
  if (c.gates.length || c.flags.length){
    add(body, h('p', {class: 'sublabel'}, 'Gates failed and flags'));
    add(body, h('div', {class: 'tags'},
      c.gates.map(function(g){ return h('span', {class: 'tag ' + (g[1] ? 'bad' : 'warn'), title: g[1] ? 'hard gate: removes the candidate' : 'soft gate: restricts modes'},
        '✕ ' + g[0] + (str(g[2]) ? ': ' + str(g[2]) : '')); }),
      c.flags.map(function(f){ return h('span', {class: 'tag warn'}, '⚑ ' + f); })));
  }
  if (c.hits.length){
    add(body, h('p', {class: 'sublabel'}, 'Found by'));
    add(body, h('div', {class: 'tags'}, c.hits.map(function(x){
      return h('span', {class: 'tag hit', title: (STRAT_LABEL[x[0]] || x[0]) + ' search, rank ' + x[2]}, x[0] + ' #' + x[2] + ' · ' + str(x[1]));
    })));
  }
  if (c.modes && c.modes.length) add(body, h('p', {class: 'readinfo'}, 'Allowed modes for this license: ' + c.modes.join(', ') + '.'));
  if (c.read){
    var bits = ['Read ' + (c.read.depth || 'shallow')];
    if (c.read.sha) bits.push('at ' + c.read.sha.slice(0, 12));
    if (c.read.lic_src) bits.push('license via ' + c.read.lic_src);
    add(body, h('p', {class: 'readinfo'}, bits.join(' · ') + '.', c.read.entry && c.read.entry.length ? [' Entry points: ', c.read.entry.map(function(x, i){ return [i ? ', ' : '', h('code', null, x)]; })] : null));
  }
  return h('details', {class: 'cand', open: open ? true : null}, sum, body);
}
function openPanel(id, from){
  var p = byId(id); if (!p) return;
  if (from) lastFocus = from;
  state.selected = id;
  document.querySelectorAll('.tile').forEach(function(t){
    var on = t.getAttribute('data-id') === id;
    t.classList.toggle('selected', on); t.setAttribute('aria-expanded', on ? 'true' : 'false');
  });
  var mode = modeOf(p), D = p.d;
  inner.textContent = '';
  inner.className = 'panel-inner m-' + mode;
  var close = h('button', {type: 'button', class: 'close', 'aria-label': 'Close details', onclick: closePanel}, '×');
  add(inner, h('div', {class: 'panel-head'},
    h('div', {class: 'tile-top'}, h('span', {class: 'mode-pill'}, MODE_LABEL[mode]), h('span', {class: 'tile-size'}, SIZE_LABEL[p.size] || p.size),
      h('span', {class: 'tile-size mono'}, p.id), p.central ? h('span', {class: 'core'}, 'core') : null),
    close));
  add(inner, h('h2', {id: 'panel-title', tabindex: '-1'}, p.title));
  if (p.why) add(inner, h('p', {class: 'why'}, p.why));
  if (p.desc && p.desc !== p.why) add(inner, h('p', {class: 'muted'}, p.desc));
  if (p.deps && p.deps.length){
    add(inner, h('div', {class: 'deps'}, 'Needs ', p.deps.map(function(dep){
      var known = byId(dep);
      return known ? h('button', {type: 'button', class: 'dep', title: known.title, onclick: function(){ openPanel(dep); }}, dep) : h('span', {class: 'dep'}, dep);
    })));
  }
  add(inner, h('h3', null, 'Decision'));
  if (!D){ add(inner, h('p', {class: 'muted'}, 'No decision was recorded for this piece.')); }
  else {
    var line = h('div', {class: 'verdict-line'}, h('span', {class: 'mode-pill'}, MODE_LABEL[mode]));
    if (D.pick && mode !== 'build'){
      add(line, [repoLink(D.pick), p.pick ? h('span', {class: 'stars muted'}, '★ ' + fmtStars(p.pick.stars)) : null, p.pick ? licBadge(p.pick.license, p.pick.lc) : null]);
    }
    var v = h('div', {class: 'verdict'}, line, h('p', {class: 'reason'}, D.reason || 'No reason recorded.'));
    if (mode === 'depend' && (D.install || D.installNote)) add(v, h('div', {class: 'install'}, 'Install',
      D.install ? h('code', null, D.install) : null, D.installNote ? h('span', null, D.installNote) : null));
    add(v, h('div', {class: 'kv'}, h('span', null, 'confidence ' + (D.conf || 0).toFixed(2)), h('span', null, 'decided by ' + (D.by || '?')),
      D.runner ? h('span', null, 'runner-up ', h('span', {class: 'mono'}, D.runner)) : null));
    add(inner, v);
    if (D.lic){ add(inner, h('h3', null, 'License consequence')); add(inner, h('p', {class: 'callout'}, D.lic)); }
    if (D.risks && D.risks.length){ add(inner, h('h3', null, 'Risks')); add(inner, h('ul', {class: 'risks'}, D.risks.map(function(r){ return h('li', null, r); }))); }
    if (D.trace && D.trace.length){
      add(inner, h('h3', null, 'Rule trace'));
      add(inner, h('ol', {class: 'trace'}, D.trace.map(function(t){ return h('li', null, h('span', null, t[0]), h('span', {class: 'eff'}, t[1])); })));
      if (D.allowed && D.allowed.length) add(inner, h('p', {class: 'readinfo'}, 'Modes the rules allowed: ' + D.allowed.join(', ') + '.'));
    }
  }
  add(inner, h('h3', null, 'Candidates (' + p.cands.length + (p.more ? ' of ' + (p.cands.length + p.more) : '') + ')'));
  if (!p.cands.length) add(inner, h('p', {class: 'muted'}, 'Search found no candidates for "' + (p.query || '') + '".'));
  p.cands.forEach(function(c){ add(inner, candidate(c, c.role === 'pick' || (c.role === 'runner' && mode === 'build'))); });
  if (p.more) add(inner, h('p', {class: 'muted'}, p.more + ' more in scores.json.'));
  if (p.dropped && p.dropped.length){
    add(inner, h('p', {class: 'sublabel'}, 'Dropped before scoring'));
    add(inner, h('div', {class: 'tags'}, p.dropped.map(function(x){ return h('span', {class: 'tag'}, x[0] + ': ' + x[1]); })));
  }
  panel.hidden = false;
  panel.scrollTop = 0;
  reflow(true);
  document.getElementById('panel-title').focus({preventScroll: true});
  if (history.replaceState) history.replaceState(null, '', '#' + encodeURIComponent(id));
}
function reflow(open){
  var was = document.body.classList.contains('panel-open');
  document.body.classList.toggle('panel-open', open);
  if (was !== open && window.innerWidth >= 1100) renderBoard();
}
function closePanel(){
  var sel = state.selected;
  panel.hidden = true; state.selected = null;
  reflow(false);
  document.querySelectorAll('.tile.selected').forEach(function(t){ t.classList.remove('selected'); t.setAttribute('aria-expanded', 'false'); });
  if (history.replaceState) history.replaceState(null, '', location.pathname + location.search);
  if (lastFocus && document.body.contains(lastFocus)) lastFocus.focus();
  else if (sel){ var t = boardEl.querySelector('.tile[data-id="' + CSS.escape(sel) + '"]'); if (t) t.focus(); }
}
document.addEventListener('keydown', function(ev){
  if (ev.key === 'Escape' && !panel.hidden){ closePanel(); return; }
  var t = ev.target;
  if (!t.classList || !t.classList.contains('tile')) return;
  var tiles = Array.prototype.slice.call(boardEl.querySelectorAll('.tile'));
  var i = tiles.indexOf(t), cols = Math.max(1, getComputedStyle(boardEl).gridTemplateColumns.split(' ').length), j = -1;
  if (ev.key === 'ArrowRight') j = i + 1; else if (ev.key === 'ArrowLeft') j = i - 1;
  else if (ev.key === 'ArrowDown') j = i + cols; else if (ev.key === 'ArrowUp') j = i - cols;
  if (j >= 0 && j < tiles.length){ ev.preventDefault(); tiles[j].focus(); }
});
document.addEventListener('click', function(ev){
  if (panel.hidden) return;
  if (panel.contains(ev.target) || (ev.target.closest && (ev.target.closest('.tile') || ev.target.closest('#table')))) return;
  closePanel();
});
var rt;
window.addEventListener('resize', function(){ clearTimeout(rt); rt = setTimeout(renderBoard, 80); });

renderHeader();
renderFilters();
renderBoard();
if (location.hash){ var id = decodeURIComponent(location.hash.slice(1)); if (byId(id)) openPanel(id); }
})();
"""
