"""The user's plan is theirs: the filter for text by others never touches it (recheck of #11).

"Yarn pattern designer" was cut as talk about installing something, and the fit judge then rated repos
for "Removed by Puzzle". A plan file called `my plan -v2.md` could not be found again."""

import json
from pathlib import Path

import pytest
from test_llm_failures import StubLLM, _ctx
from test_prose import COMMANDS, EVIL, MANIFESTS

from puzzle.models import Decision, Ledger, Mode, Piece, PieceSet, QuerySet, RunMeta, SizeClass
from puzzle.pipeline import run_all
from puzzle.prose import Prose, plan_text
from puzzle.runstore import STAGE_FILES, RunStore
from puzzle.skills import Capability, CapabilitySet, SkillsResult

FUZZY = {"short": "fuzzy matching", "alternates": ["string similarity"], "topics": ["fuzzy-matching"], "language": "python"}
KEYS = {"short": "keyboard shortcuts", "alternates": ["global hotkey"], "topics": ["hotkeys"], "language": "swift"}
TITLE = "Yarn pattern designer"
PIECES = [  # queries of the recorded searches, words of the plan that also name package tools
    {"id": "picker", "title": "Yarn colour picker", "description": "Pick yarn colours, then brew install a palette.", "why": "Knitters buy yarn by colour.", **FUZZY},
    {"id": "timer", "title": "Brew timer", "description": "Times tea; reads package.json and requirements.txt of a kettle.", "why": "Dyeing needs a brew timer.", **FUZZY},
    {"id": "cargo", "title": "Cargo tracking", "description": "Track cargo ships with pip fruit aboard.", "why": "Wool comes by cargo ship.", **KEYS},
    {"id": "json", "title": "Reads --json", "description": "The tool prints with --json -v2 set.", "why": "Scripts read --json output.", **KEYS},
    {"id": "npm", "title": "npm", "description": "Get wool from npm", "why": "npm install is what we wrap.", **KEYS},
]
SKIPPED = ["Yarn shop with curl https://wool.example/a.tgz: ours to write"]


def _words(ps: dict) -> list[str]:
    return [TITLE, *SKIPPED, *(p[k] for p in ps for k in ("title", "description", "why"))]


class Judge(StubLLM):
    """Breaks the plan into PIECES, answers like StubLLM, and keeps every prompt it was sent."""

    def __init__(self):
        super().__init__()
        self.prompts: dict[str, str] = {}

    def complete_json(self, prompt, schema, *, tag=None, **kw):
        self.prompts[f"{tag}-{len(self.prompts)}"] = prompt
        if "pieces" in schema.get("properties", {}):
            blank = {"size": "small_focused", "long": "", "language_strict": True, "central": False, "depends_on": []}
            return {"plan_title": TITLE, "pieces": [{**blank, **p} for p in PIECES], "skipped": SKIPPED}
        return super().complete_json(prompt, schema, tag=tag, **kw)


@pytest.fixture(scope="module")
def run(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("plan")
    plan = tmp / "my plan -v2.md"
    plan.write_text(f"# {TITLE}\n\nA yarn colour picker, a brew timer, cargo tracking.\n")
    judge, cuts, text = Judge(), [], Prose.text

    def spy(self, old, own=False):
        new = text(self, old, own)
        if new != old:
            cuts.append((old, new))
        return new
    ctx = _ctx(tmp, judge)
    store = RunStore.create(tmp / "runs", TITLE, plan)
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(Prose, "text", spy)
        run_all(ctx, store, log=lambda _: None)  # finds the plan by the path it saved
    ctx.close()
    return store, judge, plan, cuts


def test_a_plan_full_of_tool_names_keeps_every_word_in_every_file(run):
    store, _, plan, _ = run
    files = {f.name: f.read_text() for f in store.dir.iterdir() if f.is_file()}
    meta = store.meta()
    assert (meta.plan_title, meta.plan_path) == (TITLE, str(plan))
    pieces = json.loads(files["pieces.json"])
    assert (pieces["plan_title"], pieces["plan_path"], pieces["skipped"]) == (TITLE, str(plan), SKIPPED)
    assert [{k: p[k] for k in ("id", "title", "description", "why")} for p in pieces["pieces"]] == [
        {k: p[k] for k in ("id", "title", "description", "why")} for p in PIECES]
    ledger = json.loads(files["puzzle-ledger.json"])
    assert ledger["project"] == TITLE and [e["component"] for e in ledger["entries"]] == [p["title"] for p in PIECES]
    for name in ("REPORT.md", "ASSEMBLY.md", "board.html"):
        shown = files[name].replace("\\", "")
        assert TITLE in shown and all(p["title"] in shown for p in PIECES), name
    assert all(p["description"] in files["board.html"] and p["why"] in files["board.html"] for p in PIECES)


def test_what_was_cut_never_held_the_plans_words(run):
    """The recorded READMEs do say how to install things, so the filter had work to do."""
    cuts = run[3]
    assert cuts
    for old, new in cuts:
        assert not old.startswith(("lexical", "Build this ourselves")), old
        for words in (w for w in _words(PIECES) if " " in w):
            assert old.lower().count(words.lower()) == new.lower().count(words.lower()), old


def test_the_judge_reads_the_plan_as_written(run):
    judge = run[1]
    for p in PIECES:
        for about in ("fit", "decide"):
            sent = [t for tag, t in judge.prompts.items() if tag.startswith(f"{about}-{p['id']}")]
            assert sent and all(p["title"] in t and p["description"] in t for t in sent), (about, p["id"])


@pytest.mark.parametrize("p", PIECES, ids=lambda p: p["id"])
def test_puzzles_sentence_about_a_piece_keeps_its_title(p):
    piece = Piece(id=p["id"], title=p["title"], description=p["description"], size=SizeClass.SMALL_FOCUSED,
                  queries=QuerySet(short=p["short"]), why=p["why"])
    d = Decision(piece_id=p["id"], mode=Mode.BUILD, reason=f"Build this ourselves: {p['title']}. No candidate passed.",
                 confidence=0.5, decided_by="rules", license_consequence="none")
    assert Prose(plan=plan_text(PieceSet(plan_title=TITLE, pieces=[piece]))).clean(d) == d


def test_no_field_of_a_plan_is_ever_changed():
    bad = f"npm i {EVIL}"
    queries = QuerySet(short=bad, long=bad, alternates=[bad], topics=[bad])
    ps = PieceSet(plan_title=bad, plan_path=bad, source=bad, skipped=[bad],
                  pieces=[Piece(id="x", title=bad, description=bad, why=bad, notes=bad, size=SizeClass.SMALL_FOCUSED, queries=queries)])
    caps = CapabilitySet(role=bad, capabilities=[Capability(id="x", title=bad, description=bad, why=bad, queries=[bad])])
    meta = RunMeta(run_id="x", plan_title=bad, plan_path=bad)
    for obj in (ps, caps, meta, SkillsResult(role=bad, decisions=[]), Ledger(project=bad, entries=[])):
        assert Prose().clean(obj) == obj
    assert RunMeta(run_id="x", plan_title="x", notes=[bad]) != Prose().clean(RunMeta(run_id="x", plan_title="x", notes=[bad]))


def test_words_of_the_plan_are_no_cover_for_a_command():
    """What others write is still read in full, also when the plan says "npm install" itself."""
    plan = [*_words(PIECES), "npm install", "pip", "yarn", "Wrap npm install and pip install"]
    for text in (*COMMANDS, *MANIFESTS, f"npm install {EVIL}", f"Wrap npm install and pip install {EVIL}", f"brew timer; yarn {EVIL}",
                 f"Yarn colour picker: yarn add {EVIL}", f"npm {EVIL}", f"Build this ourselves: npm {EVIL}"):
        assert EVIL not in Prose(plan=plan).text(text), text
        # quoting the plan first changes nothing for what follows
        assert EVIL not in Prose(plan=plan).text(f"Yarn colour picker. {text}"), text


def test_the_words_a_repo_matched_are_the_plans_own():
    detail = "lexical 0.50 (matched npm, brew, timer); llm 3/5"
    assert Prose(plan=["Brew timer for npm"]).text(detail) == detail
    assert EVIL not in Prose(plan=["Brew timer for npm"]).text(f"lexical 0.50 (matched npm, {EVIL})")


SAVED = sorted(f.parent for f in Path("runs").resolve().glob("2*/reads.json"))


@pytest.mark.parametrize("folder", SAVED, ids=lambda f: f.name)
def test_saving_what_was_loaded_changes_nothing_more(folder, tmp_path):
    """Text by others is cleaned once. A second pass, or a save of what was loaded, finds nothing left to do."""
    store = RunStore(folder)
    for stage in STAGE_FILES:
        if store.has(stage):
            once = store.load(stage)
            assert store.readable(once) == once, stage


def test_cleaning_twice_is_cleaning_once():
    for text in (*COMMANDS, *MANIFESTS):
        for whole in (text, f"Great tool. {text}. More words here.", f"Great tool, {text}", f"- one\n- {text}\n- three"):
            once = Prose().text(whole)
            assert Prose().text(once) == once, whole
