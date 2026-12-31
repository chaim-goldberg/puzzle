"""Shared data model for every Puzzle stage.

Every stage reads and writes these models as plain JSON files in a run
folder (see runstore.py), so any stage can be rerun on its own from the
previous stage's output. Keep these models boring: plain fields, no logic
beyond small helpers. Changing a field here is the one place that ripples.
"""

from __future__ import annotations

from datetime import UTC, datetime
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, Field


def now_iso() -> str:
    return datetime.now(UTC).replace(microsecond=0).isoformat()


# ---------------------------------------------------------------------------
# Enums
# ---------------------------------------------------------------------------


class SizeClass(StrEnum):
    """How big a piece is. Drives search budget, star floor and default mode."""

    BIG_STANDARD = "big_standard"  # an obvious leader exists
    BIG_UNUSUAL = "big_unusual"  # few direct matches; often the core idea
    SMALL_FOCUSED = "small_focused"  # one job, readable in full
    COMMODITY = "commodity"  # a standard package does it

    @property
    def is_big(self) -> bool:
        return self in (SizeClass.BIG_STANDARD, SizeClass.BIG_UNUSUAL)


class Mode(StrEnum):
    """What Puzzle recommends doing with a piece."""

    DEPEND = "depend"  # install it as a package
    COPY = "copy"  # copy code in unchanged, keep notices
    ADAPT = "adapt"  # copy then change it to fit, mark changes
    REFERENCE = "reference"  # learn the approach, write our own
    BUILD = "build"  # nothing fits


class LicenseClass(StrEnum):
    PERMISSIVE = "permissive"  # MIT, BSD, ISC, Apache-2.0, Unlicense, 0BSD, Zlib...
    WEAK_COPYLEFT = "weak_copyleft"  # LGPL, MPL, EPL
    STRONG_COPYLEFT = "strong_copyleft"  # GPL
    NETWORK_COPYLEFT = "network_copyleft"  # AGPL
    SOURCE_AVAILABLE = "source_available"  # BUSL, Elastic, SSPL, Commons Clause, PolyForm: not open source
    NONE = "none"  # no license found: all rights reserved
    UNKNOWN = "unknown"  # a license exists but we could not identify it (NOASSERTION)


# ---------------------------------------------------------------------------
# Stage 1: plan -> pieces
# ---------------------------------------------------------------------------


class QuerySet(BaseModel):
    """Search phrasings for one piece.

    search-run-1 showed short queries (1-3 words) win, and that trying a
    couple of plain phrasings beats one precise sentence.
    """

    short: str  # 1-3 words, may include qualifiers like language:python
    alternates: list[str] = Field(default_factory=list)  # other short phrasings / synonyms
    long: str | None = None  # 4-6 word precise query (kept for eval comparison)
    topics: list[str] = Field(default_factory=list)  # GitHub topic slugs to try
    language: str | None = None  # GitHub language qualifier, applied only if strict
    language_strict: bool = False


class Piece(BaseModel):
    id: str  # stable within a plan, e.g. "2c" or "tempo-detection"
    title: str  # what the agent is told, one line
    description: str = ""
    size: SizeClass
    language: str | None = None  # target language of the project for this piece
    queries: QuerySet
    why: str = ""  # why this piece matters to the plan
    depends_on: list[str] = Field(default_factory=list)  # other piece ids
    central: bool = False  # is this the core/novel part of the idea?
    notes: str = ""


class PlanFile(BaseModel):
    """A file pieces were made from, and which text it held then."""

    path: str  # relative to Puzzle's folder when inside it
    sha256: str


class PieceSet(BaseModel):
    plan_title: str
    plan_path: str | None = None
    made_from: list[PlanFile] = Field(default_factory=list)  # the plan first; empty: not known
    pieces: list[Piece]
    source: str = "yaml"  # "yaml" | "llm:<backend>"
    created_at: str = Field(default_factory=now_iso)
    skipped: list[str] = Field(default_factory=list)  # plan parts not worth searching, with why


# ---------------------------------------------------------------------------
# Repos (data layer view)
# ---------------------------------------------------------------------------


class Repo(BaseModel):
    """A GitHub repo, identified by numeric id (names change: prisma/prisma -> prisma/orm)."""

    id: int
    full_name: str
    description: str | None = None
    stars: int = 0
    forks: int = 0
    open_issues: int = 0
    license_spdx: str | None = None  # GitHub's detected SPDX id, may be NOASSERTION
    archived: bool = False
    is_fork: bool = False
    is_template: bool = False
    private: bool | None = None  # None: stored before this was kept, so not known to be public
    pushed_at: str | None = None
    created_at: str | None = None
    default_branch: str | None = None
    topics: list[str] = Field(default_factory=list)
    language: str | None = None
    homepage: str | None = None
    html_url: str | None = None
    fetched_at: str = Field(default_factory=now_iso)
    source: str = "github:search"  # where these facts came from

    @property
    def owner(self) -> str:
        return self.full_name.split("/", 1)[0]

    @property
    def name(self) -> str:
        return self.full_name.split("/", 1)[1]


# ---------------------------------------------------------------------------
# Stage 2: search
# ---------------------------------------------------------------------------


class StrategyHit(BaseModel):
    strategy: str  # e.g. "D", "E", "topic", "readme", "awesome", "npm"
    query: str
    rank: int  # 1-based rank inside that strategy's results
    via: int | None = None  # repo id of the fork this hit was found through (fork -> parent merge)


class Candidate(BaseModel):
    repo_id: int
    full_name: str
    hits: list[StrategyHit] = Field(default_factory=list)
    fused_score: float = 0.0  # reciprocal rank fusion across strategies
    rank: int = 0  # final 1-based rank after fusion and drops
    dropped: str | None = None  # reason if removed before ranking (fork, mirror...)


class CallStats(BaseModel):
    search_calls: int = 0
    code_search_calls: int = 0
    failed_searches: int = 0  # searches GitHub refused, never answered or cut short
    core_calls: int = 0
    other_calls: int = 0  # deps.dev, osv, npm...
    cached_calls: int = 0
    raw_bytes: int = 0  # size of responses as received
    trimmed_bytes: int = 0  # size after trimming to what we keep
    llm_calls: int = 0
    llm_input_tokens: int = 0
    llm_output_tokens: int = 0
    seconds: float = 0.0

    def add(self, other: CallStats) -> CallStats:
        data = {k: getattr(self, k) + getattr(other, k) for k in type(self).model_fields}
        return CallStats(**data)


class PieceSearch(BaseModel):
    piece_id: str
    strategies: list[str]
    candidates: list[Candidate]  # ranked, dropped ones at the end
    stats: CallStats = Field(default_factory=CallStats)
    unfinished: list[str] = Field(default_factory=list)  # strategies that ended in an error: what they would have found is not known


class SearchResult(BaseModel):
    pieces: list[PieceSearch]
    strategy_set: str
    created_at: str = Field(default_factory=now_iso)
    stats: CallStats = Field(default_factory=CallStats)


# ---------------------------------------------------------------------------
# Stage 4: filter + score
# ---------------------------------------------------------------------------


class Gate(BaseModel):
    name: str  # "archived", "fork", "license_for_copy", "star_floor", ...
    passed: bool
    hard: bool = True  # hard gates remove a candidate; soft gates only restrict modes
    detail: str = ""


class ScorePart(BaseModel):
    name: str  # "fit", "health", "popularity", "license", "authenticity", "adoption"
    value: float  # 0..1
    weight: float
    detail: str = ""  # human-readable why
    evidence: dict[str, Any] = Field(default_factory=dict)  # raw numbers used


class CandidateScore(BaseModel):
    piece_id: str
    repo_id: int
    full_name: str
    gates: list[Gate] = Field(default_factory=list)
    parts: list[ScorePart] = Field(default_factory=list)
    total: float = 0.0  # weighted sum of parts, 0..1
    eligible: bool = True  # passed all hard gates
    allowed_modes: list[Mode] = Field(default_factory=list)  # after soft gates
    license_class: LicenseClass = LicenseClass.UNKNOWN
    flags: list[str] = Field(default_factory=list)  # e.g. "star-burst", "stale", "superseded"

    def explain(self) -> str:
        bits = [f"{p.name}={p.value:.2f}(w{p.weight:g})" for p in self.parts]
        return f"{self.total:.3f} from " + ", ".join(bits)


class PieceScores(BaseModel):
    piece_id: str
    scores: list[CandidateScore]  # sorted best first; ineligible last


class ScoreResult(BaseModel):
    pieces: list[PieceScores]
    weights: dict[str, float]
    formula: str = ""  # how parts combine into total, e.g. "fit^1.5 x weighted mean(other parts)"
    created_at: str = Field(default_factory=now_iso)
    stats: CallStats = Field(default_factory=CallStats)


# ---------------------------------------------------------------------------
# Stage 5: read
# ---------------------------------------------------------------------------


class LicenseFinding(BaseModel):
    spdx: str | None  # best SPDX id, None if no license
    license_class: LicenseClass
    source: str  # "github-api", "license-file-match", "spdx-header", "manifest", "scancode"
    confidence: float = 1.0
    copyright_lines: list[str] = Field(default_factory=list)
    file_path: str | None = None
    notes: str = ""


class Manifest(BaseModel):
    path: str  # pyproject.toml, package.json, Package.swift, Cargo.toml...
    ecosystem: str  # pypi, npm, swiftpm, cargo, go, maven...
    package_name: str | None = None
    version: str | None = None
    dependencies: list[str] = Field(default_factory=list)
    license_field: str | None = None
    # the manifest says it is never published ("private": true, publish = false...);
    # None: not recorded (runs saved before identity checks)
    private: bool | None = None


class PackageStatus(StrEnum):
    """Does this registry package belong to the repo? (identity.py)"""

    CONFIRMED = "confirmed"  # registry page and repo manifest name each other, or a signed attestation
    UNCONFIRMED = "unconfirmed"  # only the repo's public manifest claims it; the registry names no repo
    WRONG = "wrong"  # another project's package, a private name, or unpublished: never printed
    UNKNOWN = "unknown"  # the registry could not be asked

    @property
    def label(self) -> str:
        return "not checked" if self is PackageStatus.UNKNOWN else self.value


class PackageIdentity(BaseModel):
    ecosystem: str
    name: str
    status: PackageStatus
    evidence: list[str] = Field(default_factory=list)  # what was seen; may name other repos, so not for reports
    source: str = "none"  # "attestation" | "registry+manifest" | "manifest" | "registry" | "repo url" | "none"
    manifest_path: str | None = None  # shallowest public manifest declaring the name
    version: str | None = None  # the registry's current version


class RepoMapEntry(BaseModel):
    path: str
    symbols: list[str]  # "class Foo", "def bar(x, y)", "func baz()"


class ReadReport(BaseModel):
    repo_id: int
    full_name: str
    head_sha: str | None = None  # commit we read at; goes in the ledger
    default_branch: str | None = None
    readme_excerpt: str = ""  # trimmed
    licenses: list[LicenseFinding] = Field(default_factory=list)  # all findings, agreeing or not
    license: LicenseFinding | None = None  # resolved verdict
    manifests: list[Manifest] = Field(default_factory=list)
    # every package name looked at, with proof; None: never checked (run saved before identity checks).
    # The one source for install names: read it through identity.primary / identity.install_target
    identities: list[PackageIdentity] | None = None
    package_names: dict[str, str] = Field(default_factory=dict)  # ecosystem -> name, copied from `identities`
    file_count: int = 0
    source_file_count: int = 0
    approx_source_kb: int = 0
    tree_summary: list[str] = Field(default_factory=list)  # top-level dirs/files
    entry_points: list[str] = Field(default_factory=list)  # likely main modules / examples / tests
    repo_map: list[RepoMapEntry] = Field(default_factory=list)
    repo_map_method: str = "none"  # "tree-sitter" | "regex" | "none"
    files_read: list[str] = Field(default_factory=list)
    depth: str = "shallow"  # "shallow" (API only) | "deep" (sparse clone in sandbox/)
    tokens_estimate: int = 0  # rough tokens of everything we pulled into context
    vulns: list[str] = Field(default_factory=list)  # OSV advisories for the package: "ID: summary"
    vulns_checked: list[str] = Field(default_factory=list)  # "npm:name" of each package OSV answered for: no line in `vulns` means none known
    registry: dict[str, str] = Field(default_factory=dict)  # "npm:request" -> "deprecated: ..." (registry says so)
    fetched_at: str = Field(default_factory=now_iso)
    errors: list[str] = Field(default_factory=list)


class ReadResult(BaseModel):
    reports: list[ReadReport]
    created_at: str = Field(default_factory=now_iso)
    stats: CallStats = Field(default_factory=CallStats)


# ---------------------------------------------------------------------------
# Stage 6: decide
# ---------------------------------------------------------------------------


class RuleStep(BaseModel):
    rule: str
    effect: str


class Decision(BaseModel):
    piece_id: str
    mode: Mode
    pick: str | None = None  # full_name of chosen repo (None for build)
    pick_repo_id: int | None = None
    runner_up: str | None = None
    runner_up_repo_id: int | None = None
    reason: str  # one paragraph
    license_consequence: str  # what this means for the project's license
    risks: list[str] = Field(default_factory=list)
    install_hint: str | None = None  # e.g. "uv add librosa": a bare command, safe to paste
    install_note: str | None = None  # when the package is unconfirmed, or why there is no command
    confidence: float = 0.5
    rule_trace: list[RuleStep] = Field(default_factory=list)  # how rules narrowed it
    allowed_modes: list[Mode] = Field(default_factory=list)
    decided_by: str = "rules"  # "rules" | "rules+llm:<backend>"


# Said once near the top of every output: no filter on free text can be complete
TRUST_NOTE = ("Puzzle only checks the Install line. Other text comes from repo owners or an AI model, "
              "so don't install a package just because it's named there.")


class DecisionResult(BaseModel):
    note: str = TRUST_NOTE
    decisions: list[Decision]
    merge: str = ""  # MergeResult.id of the merge these decisions went through; empty = none
    policy: dict[str, Any] = Field(default_factory=dict)
    created_at: str = Field(default_factory=now_iso)
    stats: CallStats = Field(default_factory=CallStats)


# ---------------------------------------------------------------------------
# Stage 7: ledger
# ---------------------------------------------------------------------------


class LedgerEntry(BaseModel):
    """Per-piece provenance record (fields from research-notes.md section 3)."""

    component: str  # piece title
    piece_id: str
    mode: Mode
    source_repo_url: str | None = None
    source_repo_id: int | None = None
    commit_sha: str | None = None
    file_paths: list[str] = Field(default_factory=list)  # filled at assembly time for copy/adapt
    line_ranges: list[str] = Field(default_factory=list)
    spdx_root: str | None = None
    spdx_files: dict[str, str] = Field(default_factory=dict)
    license_source: str | None = None  # which tool established the license
    copyright: list[str] = Field(default_factory=list)
    modified: bool = False
    package: str | None = None  # for depend: ecosystem:name
    obligations: list[str] = Field(default_factory=list)  # keep notice, NOTICE file, mark changes...
    date: str = Field(default_factory=now_iso)
    # added by the report stage (additive): how the source relates to our code, and caveats
    source_role: str | None = None  # "depends on" | "copied from" | "adapted from" | "learned from"
    notes: list[str] = Field(default_factory=list)  # e.g. "file paths empty until assembly"


class Ledger(BaseModel):
    note: str = TRUST_NOTE
    project: str
    generated_at: str = Field(default_factory=now_iso)
    generator: str = "puzzle"
    entries: list[LedgerEntry]


# ---------------------------------------------------------------------------
# Run metadata
# ---------------------------------------------------------------------------


class LLMUse(BaseModel):
    """What a stage asked the LLM and what its saved result rests on (see llm.llm_warnings)."""

    asked: int = 0
    failed: int = 0
    reason: str = ""  # of the last failure
    rules_only: list[str] = Field(default_factory=list)  # asked about, but the saved result has no LLM answer
    from_scores: list[str] = Field(default_factory=list)  # decide: pieces whose scores were rules-only back then


class RunMeta(BaseModel):
    run_id: str
    plan_title: str
    plan_path: str | None = None
    created_at: str = Field(default_factory=now_iso)
    stages_done: list[str] = Field(default_factory=list)
    config_snapshot: dict[str, Any] = Field(default_factory=dict)
    stats: dict[str, CallStats] = Field(default_factory=dict)  # per stage
    llm: dict[str, LLMUse] = Field(default_factory=dict)  # per stage
    notes: list[str] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# Stage 6b: verify (metadata-only assembly check)
# ---------------------------------------------------------------------------


class ResolveCheck(BaseModel):
    ecosystem: str
    requirements: list[str] = Field(default_factory=list)
    ok: bool | None = None  # None: not checked
    resolved: list[str] = Field(default_factory=list)
    error: str = ""


class PackageCheck(BaseModel):
    piece_id: str
    ecosystem: str
    package: str
    version: str | None = None
    transitive: int = 0
    flagged: list[str] = Field(default_factory=list)  # "dep ver: GPL-3.0 (strong_copyleft)"
    unknown: list[str] = Field(default_factory=list)  # deps with no license data
    error: str | None = None
    published: bool | None = None  # False: the registry answered 404 for this name
    identity: str | None = None  # PackageStatus of the name
    piece_ids: list[str] = Field(default_factory=list)  # every piece this package is the pick for


class VerifyChange(BaseModel):
    piece_id: str
    before: str
    after: str
    why: str


class VerifyResult(BaseModel):
    resolves: list[ResolveCheck] = Field(default_factory=list)
    packages: list[PackageCheck] = Field(default_factory=list)
    unproven: dict[str, str] = Field(default_factory=dict)  # depend piece id -> why no package is proven
    notes: list[str] = Field(default_factory=list)
    changes: list[VerifyChange] = Field(default_factory=list)  # what verify did to decisions
    created_at: str = Field(default_factory=now_iso)
    stats: CallStats = Field(default_factory=CallStats)


# ---------------------------------------------------------------------------
# Stage 6c: merge (one dependency for several pieces; off by default)
# ---------------------------------------------------------------------------


class CoverRating(BaseModel):
    """How well a repo picked for one piece does another piece's whole job."""

    piece_id: str
    repo_id: int
    full_name: str
    passes: list[int] = Field(default_factory=list)  # each rating as answered, 0..3
    rating: float = 0.0  # their mean, a pass without a real quote counting as 0
    quote: str = ""  # from the repo's README
    rejected: str = ""  # why it was not used


class MergeChange(BaseModel):
    piece_id: str
    before: str
    after: str
    shared_with: list[str]  # the pieces `after` was already picked for
    rating: float
    quote: str


class MergeResult(BaseModel):
    id: str = ""  # a hash of the decisions it started from. It counts only while decisions.json names it (RunStore.merge)
    dependencies_before: int = 0
    dependencies_after: int = 0
    ratings: list[CoverRating] = Field(default_factory=list)
    changes: list[MergeChange] = Field(default_factory=list)
    originals: list[Decision] = Field(default_factory=list)  # every decision it touched, as it was
    notes: list[str] = Field(default_factory=list)
    created_at: str = Field(default_factory=now_iso)
    stats: CallStats = Field(default_factory=CallStats)


# ---------------------------------------------------------------------------
# Prove (run the picks; by hand, see prove.py). The rules for a spec and a result are in
# prover/schema.json and are checked there: these are only shapes.
# ---------------------------------------------------------------------------


class ProveCase(BaseModel):
    input: str
    expected: str
    tolerance: float | None = None


class ProveJob(BaseModel):
    """One job for prover/run_one.py. Public: it is pushed to a branch."""

    piece_id: str
    pick: str
    sha: str
    runner: str
    template: str
    name: str | None = None
    version: str | None = None
    constraints: list[str] = Field(default_factory=list)
    product: str | None = None
    import_name: str | None = None
    code: str | None = None
    cases: list[ProveCase] = Field(default_factory=list)
    expected_from: str | None = None
    cannot: str | None = None
    own: str = "none"
    key: str = ""


class ProveSpec(BaseModel):
    schema_version: int = 1
    run_id: str
    images: dict[str, str]
    limits: dict[str, int]
    jobs: list[ProveJob]


class StepResult(BaseModel):
    outcome: str  # "pass" | "fail" | "couldnt-run"
    reason: str | None = None
    reached: str = "none"
    exit_code: int | None = None
    seconds: float = 0
    evidence: str = ""  # output of the tested code: untrusted


class ProveRow(BaseModel):
    """What is known about one decision's pick. It counts only while nothing it was about has changed (prove.stands)."""

    piece_id: str
    pick: str | None = None
    about: str = ""  # hash of the piece's text and of what there was to run for it. Empty: not known, so it never counts
    job: ProveJob | None = None  # what was run; None: there was nothing a spec could hold
    note: str = ""  # why no smoke test can run, in words
    smoke: StepResult
    own: StepResult
    isolation: str = "none"
    actions_run: str | None = None  # the GitHub Actions run it came from
    repairs: list[StepResult] = Field(default_factory=list)  # outcomes of earlier versions of our test


class ProveResult(BaseModel):
    rows: list[ProveRow] = Field(default_factory=list)
    collected_at: str | None = None  # None: planned, but no results read yet
    created_at: str = Field(default_factory=now_iso)
    stats: CallStats = Field(default_factory=CallStats)
