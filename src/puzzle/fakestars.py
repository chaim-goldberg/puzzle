"""Cheap fake-star check from sampled stargazer dates.

Background: He et al., "Six Million (Suspected) Fake Stars on GitHub" (ICSE 2026,
arXiv 2412.13459), and their StarScout tool, flag repos whose stars arrive in bursts from low-activity
("ghost") accounts. StarScout works on the full GH Archive; Puzzle cannot afford
that, so this is a sampled approximation written from the paper's idea (no code
taken from StarScout):

1. Sample a few stargazer pages (100 stars each, with `starred_at`): the first page,
   the last reachable page and a few spaced pages between. GitHub caps stargazer
   pagination (~400 pages); beyond that the most recent stars are unreachable, which
   we record.
2. Inside each page, cut the stars into consecutive windows of `window` stars and
   compute each window's arrival rate (stars/day). A window whose rate is
   `burst_ratio` x the median window rate is a burst.
3. Optionally look up a handful of stargazer accounts from the burst windows: an
   account with 0 public repos and 0 followers, or created within a week before
   the star, looks like a ghost. Many ghosts in a burst = suspicious.

An organic launch spike (Hacker News front page) is also a burst, so a burst alone
only dents the score; it takes ghost accounts to raise the `star-burst` flag.
"""

from __future__ import annotations

import statistics
from collections.abc import Callable
from dataclasses import asdict, dataclass, field
from datetime import timedelta

from .signals import parse_dt

MIN_SPAN_DAYS = 1 / 24  # clamp: a window spanning under an hour counts as one hour


@dataclass
class Window:
    page: int
    start: str
    end: str
    n: int
    rate: float  # stars per day
    logins: list[str] = field(default_factory=list)


@dataclass
class BurstReport:
    checked: bool
    reason: str = ""
    pages: list[int] = field(default_factory=list)
    last_page: int | None = None
    capped: bool = False
    stars_sampled: int = 0
    windows: int = 0
    median_rate: float = 0.0
    max_rate: float = 0.0
    ratio: float = 0.0
    bursts: list[dict] = field(default_factory=list)
    launch_only: bool = False
    ghosts_checked: int = 0
    ghosts: int = 0
    ghost_ratio: float | None = None
    suspicious: bool = False

    def to_dict(self) -> dict:
        return asdict(self)


def sample_pages(last_page: int, n: int, cap: int) -> list[int]:
    """First page, last reachable page, and evenly spaced pages between (deduplicated)."""
    last = max(1, min(last_page, cap))
    n = max(2, n)
    if last <= n:
        return list(range(1, last + 1))
    step = (last - 1) / (n - 1)
    return sorted({1 + round(i * step) for i in range(n)})


def windows_from_pages(pages: dict[int, list[dict]], window: int) -> list[Window]:
    """Cut each page's stars (sorted by date) into consecutive windows and compute rates."""
    out: list[Window] = []
    for page in sorted(pages):
        rows = [(parse_dt(r.get("starred_at")), r.get("login")) for r in pages[page]]
        rows = sorted((d, who) for d, who in rows if d is not None)
        for i in range(0, len(rows), window):
            chunk = rows[i:i + window]
            if len(chunk) < max(5, window // 2):
                continue
            span = (chunk[-1][0] - chunk[0][0]).total_seconds() / 86400
            rate = (len(chunk) - 1) / max(span, MIN_SPAN_DAYS)
            out.append(Window(page, chunk[0][0].isoformat(), chunk[-1][0].isoformat(), len(chunk),
                              round(rate, 3), [who for _, who in chunk if who]))
    return out


def detect_bursts(pages: dict[int, list[dict]], burst_ratio: float, window: int = 25) -> BurstReport:
    wins = windows_from_pages(pages, window)
    rep = BurstReport(checked=True, pages=sorted(pages), stars_sampled=sum(len(v) for v in pages.values()),
                      windows=len(wins))
    if len(wins) < 3:
        rep.reason = "too few stars sampled to judge"
        return rep
    rates = [w.rate for w in wins]
    rep.median_rate = round(statistics.median(rates), 3)
    rep.max_rate = round(max(rates), 3)
    rep.ratio = round(rep.max_rate / rep.median_rate, 2) if rep.median_rate > 0 else 0.0
    bursts = [w for w in wins if rep.median_rate > 0 and w.rate >= burst_ratio * rep.median_rate]
    rep.bursts = [{"page": w.page, "start": w.start, "end": w.end, "n": w.n, "rate": w.rate,
                   "x_median": round(w.rate / rep.median_rate, 1), "logins": w.logins} for w in bursts]
    rep.launch_only = bool(bursts) and all(w.page == 1 for w in bursts)
    return rep


def is_ghost(user: dict, starred_at: str | None) -> bool:
    """Ghost-account heuristic: no repos and no followers, or account created within 7 days before the star."""
    if not user:
        return False
    if (user.get("public_repos") or 0) == 0 and (user.get("followers") or 0) == 0:
        return True
    created, starred = parse_dt(user.get("created_at")), parse_dt(starred_at)
    if created and starred and timedelta(0) <= starred - created <= timedelta(days=7):
        return True
    return False


def check_ghosts(rep: BurstReport, lookup: Callable[[str], dict | None], n: int,
                 ghost_ratio: float) -> BurstReport:
    """Look up up to n accounts spread across the burst windows and mark the report suspicious."""
    if not rep.bursts or n <= 0:
        return rep
    pool: list[tuple[str, str]] = []
    for b in rep.bursts:
        logins = b.get("logins") or []
        # starred_at per login is approximated by the window midpoint (all within the burst)
        mid = b["start"]
        pool += [(login, mid) for login in logins]
    if not pool:
        return rep
    step = max(1, len(pool) // n)
    picks = pool[::step][:n]
    ghosts = checked = 0
    for login, when in picks:
        try:
            u = lookup(login)
        except Exception:
            u = None
        if u is None:
            continue
        checked += 1
        ghosts += int(is_ghost(u, when))
    rep.ghosts_checked, rep.ghosts = checked, ghosts
    rep.ghost_ratio = round(ghosts / checked, 2) if checked else None
    rep.suspicious = bool(checked) and ghosts / checked >= ghost_ratio
    return rep


def authenticity_value(rep: BurstReport | None, unchecked: float = 0.8) -> tuple[float, str]:
    """Map a burst report to (value, detail)."""
    if rep is None or not rep.checked:
        return unchecked, f"stargazers not checked ({rep.reason if rep else 'not a finalist'}); presumed fine"
    cap = " (GitHub caps stargazer pagination; newest stars unreachable)" if rep.capped else ""
    if rep.windows < 3:
        return unchecked, f"too few stars sampled to judge{cap}"
    base = (f"{rep.stars_sampled} stars sampled on pages {rep.pages}{cap}; median "
            f"{rep.median_rate:.2f}/day, peak {rep.max_rate:.2f}/day ({rep.ratio:.1f}x)")
    if not rep.bursts:
        return 1.0, base + "; no bursts"
    gh = (f"; {rep.ghosts}/{rep.ghosts_checked} sampled burst accounts look like ghosts"
          if rep.ghosts_checked else "; burst accounts not checked")
    if rep.suspicious:
        return 0.15, base + f"; {len(rep.bursts)} burst window(s)" + gh + " -> suspicious"
    kind = "launch spike on the first page" if rep.launch_only else f"{len(rep.bursts)} burst window(s)"
    return (0.85 if rep.launch_only else 0.7), base + f"; {kind}" + gh


def is_throwaway(user: dict | None, starred_at: str | None, max_age_days: int = 30) -> bool:
    """Empty account (no public repos, at most one follower) created shortly before the star.

    Stricter than is_ghost on purpose. Measured on Dec 2026 events: "empty" alone ran from
    10% to 80% of recent stargazers on clearly organic repos (anthropics/skills draws many
    people new to GitHub); "empty and under 30 days old at star time" stayed at 0-20%.
    """
    if not user:
        return False
    empty = (user.get("public_repos") or 0) == 0 and (user.get("followers") or 0) <= 1
    created, starred = parse_dt(user.get("created_at")), parse_dt(starred_at)
    young = bool(created and starred and timedelta(0) <= starred - created <= timedelta(days=max_age_days))
    return empty and young


@dataclass
class RecentStars:
    """Fake-star check from the events feed: who starred lately, and what those accounts look like."""
    checked: bool
    source: str = "events"
    reason: str = ""
    stars: int = 0
    forks: int = 0
    events: int = 0
    span_days: float = 0.0
    rate_per_day: float = 0.0
    peak_ratio: float = 0.0
    sampled: int = 0
    empty: int = 0
    throwaway: int = 0
    throwaway_ratio: float | None = None
    suspicious: bool = False

    def to_dict(self) -> dict:
        return asdict(self)


def recent_star_report(feed: dict, lookup: Callable[[str], dict | None], sample_n: int = 8,
                       suspicious_ratio: float = 0.5, min_recent: int = 15, window: int = 10) -> RecentStars:
    rows = sorted((d, r.get("login")) for r in feed.get("stars", [])
                  if (d := parse_dt(r.get("starred_at"))) is not None)
    rep = RecentStars(checked=False, stars=len(rows), forks=int(feed.get("forks", 0)),
                      events=int(feed.get("events", 0)))
    if len(rows) < min_recent:
        rep.reason = f"only {len(rows)} stars in the recent events feed"
        return rep
    rep.checked = True
    span = max((rows[-1][0] - rows[0][0]).total_seconds() / 86400, MIN_SPAN_DAYS)
    rep.span_days, rep.rate_per_day = round(span, 2), round((len(rows) - 1) / span, 2)
    rates = []
    for i in range(0, len(rows) - window + 1, window):
        chunk = rows[i:i + window]
        s = max((chunk[-1][0] - chunk[0][0]).total_seconds() / 86400, MIN_SPAN_DAYS)
        rates.append((len(chunk) - 1) / s)
    if rates and rep.rate_per_day > 0:
        rep.peak_ratio = round(max(rates) / rep.rate_per_day, 1)
    step = max(1, len(rows) // max(1, sample_n))
    for when, login in rows[::step][:sample_n]:
        if not login:
            continue
        try:
            u = lookup(login)
        except Exception:
            u = None
        if not u:
            continue
        rep.sampled += 1
        rep.empty += int((u.get("public_repos") or 0) == 0 and (u.get("followers") or 0) <= 1)
        rep.throwaway += int(is_throwaway(u, when.isoformat()))
    if rep.sampled:
        rep.throwaway_ratio = round(rep.throwaway / rep.sampled, 2)
        rep.suspicious = rep.sampled >= max(4, sample_n // 2) and rep.throwaway_ratio >= suspicious_ratio
    return rep


def recent_value(rep: RecentStars, suspicious_ratio: float = 0.5) -> tuple[float, str]:
    base = (f"last {rep.stars} stars over {rep.span_days:g} days ({rep.rate_per_day:g}/day, "
            f"peak window {rep.peak_ratio:g}x), {rep.forks} forks in the same feed")
    if not rep.sampled:
        return 0.8, base + "; stargazer accounts not looked up"
    acc = f"; {rep.throwaway}/{rep.sampled} sampled stargazers are new empty accounts"
    if rep.suspicious:
        return 0.15, base + acc + " -> suspicious"
    if rep.throwaway_ratio is not None and rep.throwaway_ratio >= suspicious_ratio / 2:
        return 0.6, base + acc + " (some)"
    return 1.0, base + acc


def fork_ratio_proxy(stars: int, forks: int, unchecked: float) -> tuple[float, str, dict]:
    """Weak fallback when stargazer dates are unavailable: forks per star.

    Bought stars come without the forks, issues and contributors real users bring, so a
    popular repo with almost no forks is a (weak) warning sign. Never raises the
    star-burst flag on its own.
    """
    ratio = forks / stars if stars else 0.0
    ev = {"forks": forks, "stars": stars, "forks_per_star": round(ratio, 4)}
    if stars >= 1000 and ratio < 0.01:
        return min(unchecked, 0.55), f"stargazer dates unavailable; only {forks:,} forks for {stars:,} stars (weak warning)", ev
    return unchecked, f"stargazer dates unavailable; {ratio:.3f} forks per star looks normal (weak check)", ev


def sample_stargazers(page_fn: Callable[[int], tuple[list[dict], int | None]], n_pages: int,
                      cap: int = 400) -> tuple[dict[int, list[dict]], int | None, bool, list[str]]:
    """Fetch page 1, learn the last page, then fetch the planned sample.

    If the planned last page fails (pagination cap), step down by halving the distance.
    Returns (pages, last_page, capped, errors).
    """
    errors: list[str] = []
    first, last = page_fn(1)
    pages: dict[int, list[dict]] = {}
    if not first:
        return pages, last, False, ["page 1 empty or unavailable"]
    pages[1] = first
    if not last or last <= 1:
        return pages, 1, False, errors
    capped = last > cap
    plan = sample_pages(last, n_pages, cap)
    for p in plan:
        if p in pages:
            continue
        rows, _ = page_fn(p)
        tries = 0
        while not rows and p > 1 and tries < 3:  # unreachable page: step back toward the start
            errors.append(f"page {p} unavailable")
            capped = True
            p = max(2, p // 2) if p > 2 else 1
            if p in pages:
                break
            rows, _ = page_fn(p)
            tries += 1
        if rows:
            pages[p] = rows
    return pages, last, capped, errors
