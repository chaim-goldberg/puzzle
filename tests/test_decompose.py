import json
from pathlib import Path

import pytest

from puzzle.decompose import (PiecesFileError, clamp_query, decompose, load_pieces,
                              normalize_language, normalize_size)
from puzzle.llm import LLMUnavailable, NoLLM
from puzzle.models import SizeClass

ROOT = Path(__file__).resolve().parents[1]


def test_example_yaml_loads_with_testset_ids():
    ps = load_pieces(ROOT / "examples/pieces/music-mapper.yaml")
    ids = [p.id for p in ps.pieces]
    assert ids == ["1a", "1b", "1c", "1d", "2a", "2b", "2c", "2d", "2e", "2f", "3a", "3b", "3c", "3d", "3e"]
    by = {p.id: p for p in ps.pieces}
    # language qualifier moved out of the query text into the language fields
    assert by["2a"].queries.short == "musicbrainz"
    assert by["2a"].queries.language == "python" and by["2a"].queries.language_strict
    assert by["2a"].language == "python"
    assert by["3b"].queries.language_strict is False  # a Swift app's graph view can use a JS library
    assert by["2d"].central and by["2d"].size == SizeClass.BIG_UNUSUAL
    assert by["1d"].depends_on == ["1a", "1c"]
    assert all(1 <= len(p.queries.short.split()) <= 3 for p in ps.pieces)
    assert ps.plan_title == "Music Mapper" and ps.skipped


def test_yaml_defaults_and_list_form(tmp_path):
    f = tmp_path / "p.yaml"
    f.write_text("- title: Retry failed calls\n  query: retry backoff\n  size: commodity helper\n"
                 "- title: Parse dates\n  query: date parser\n")
    ps = load_pieces(f)
    a, b = ps.pieces
    assert (a.id, b.id) == ("p1", "p2")
    assert a.size == SizeClass.COMMODITY and b.size == SizeClass.SMALL_FOCUSED
    assert b.queries.alternates == [] and b.depends_on == [] and not b.central
    assert ps.plan_title == "p"


def test_yaml_defaults_block(tmp_path):
    f = tmp_path / "p.yaml"
    f.write_text("plan: X\ndefaults: {language: py, strict: true, size: big}\n"
                 "pieces:\n  - {id: a, title: T, query: thing}\n")
    p = load_pieces(f).pieces[0]
    assert p.language == "python" and p.queries.language_strict and p.size == SizeClass.BIG_STANDARD


def test_yaml_validation_collects_clear_errors(tmp_path):
    f = tmp_path / "bad.yaml"
    f.write_text(
        "plan: Bad\n"
        "pieces:\n"
        "  - id: a\n    title: One\n    querry: oops\n    size: medium\n"
        "  - id: a\n    query: two\n"
        "  - id: c\n    title: Three\n    query: three\n    depends_on: [zzz]\n    central: maybe\n")
    with pytest.raises(PiecesFileError) as e:
        load_pieces(f)
    msg = str(e.value)
    assert "unknown field 'querry' (did you mean 'query'?)" in msg
    assert "unknown size 'medium'" in msg and "small_focused" in msg
    assert "missing 'query'" in msg  # piece 1 had only 'querry'
    assert "missing 'title'" in msg
    assert "duplicate id 'a'" in msg
    assert "unknown id 'zzz'" in msg
    assert "'central' must be true or false" in msg


def test_missing_and_unparseable_files(tmp_path):
    with pytest.raises(PiecesFileError, match="not found"):
        load_pieces(tmp_path / "nope.yaml")
    bad = tmp_path / "x.yaml"
    bad.write_text("pieces: [unclosed")
    with pytest.raises(PiecesFileError, match="could not parse"):
        load_pieces(bad)


def test_pieces_json_roundtrip(tmp_path):
    ps = load_pieces(ROOT / "examples/pieces/music-mapper.yaml")
    f = tmp_path / "pieces.json"
    f.write_text(ps.model_dump_json())
    again = load_pieces(f)
    assert again.model_dump() == ps.model_dump()


def test_clamp_and_normalizers():
    assert clamp_query("python library for fuzzy string matching") == ("fuzzy string matching", {})
    q, quals = clamp_query('"screen recorder" language:swift stars:>500')
    assert q == "screen recorder" and quals == {"language": "swift", "stars": ">500"}
    assert clamp_query("audio fingerprinting")[0] == "audio fingerprinting"
    assert normalize_size("Big Standard") == SizeClass.BIG_STANDARD
    assert normalize_size("commodity-helper") == SizeClass.COMMODITY
    assert normalize_size("small") == SizeClass.SMALL_FOCUSED
    assert normalize_size("huge") is None
    assert normalize_language("JS") == "javascript" and normalize_language("any") is None


def test_decompose_post_validation(ctx):
    ps = decompose(ctx, "# Bad Plan\n\nSome plan text.", plan_title="Bad Plan", plan_path="bad.md")
    assert ps.source == "llm:fixture" and ps.plan_path == "bad.md"
    assert len(ps.pieces) == 3  # the empty-title piece is dropped
    a, b, c = ps.pieces
    # ids slugged and deduped
    assert a.id == "name-matching" and b.id == "name-matching-2" and c.id == "tags"
    assert "duplicate" in b.notes
    # enums fixed
    assert a.size == SizeClass.SMALL_FOCUSED and b.size == SizeClass.BIG_STANDARD
    assert c.size == SizeClass.SMALL_FOCUSED and "unknown size" in c.notes
    # long query clamped to 3 words, filler dropped, language qualifier moved
    assert a.queries.short == "fuzzy string matching"
    assert a.queries.language == "python" and a.queries.language_strict
    assert "clamped" in a.notes
    assert all(len(x.split()) <= 3 for x in a.queries.alternates)
    # the cut-off tail of the long query is kept as an alternate
    assert a.queries.alternates == ["string matching names", "string similarity", "fuzzy matching"]
    assert a.queries.topics == ["fuzzy-matching", "string-matching", "a"]
    assert a.queries.long and 4 <= len(a.queries.long.split()) <= 6
    # depends_on: unknown and self references dropped
    assert a.depends_on == ["tags"]
    # "any" language means not strict; empty short falls back to an alternate
    assert b.language is None and not b.queries.language_strict
    assert len(b.queries.long.split()) == 6
    assert c.queries.short == "id3 tags" and c.language == "python" and c.central
    assert ps.skipped == ["settings screen: plain UI"]


def test_decompose_without_llm_says_use_pieces(ctx):
    ctx.llm = NoLLM()
    with pytest.raises(LLMUnavailable, match="--pieces"):
        decompose(ctx, "# Plan\n\ntext")


def test_decompose_missing_fixture_says_use_pieces(ctx):
    with pytest.raises(LLMUnavailable, match="--pieces"):
        decompose(ctx, "# Some Plan Without Fixture\n\ntext")


def test_schema_is_valid_json():
    from puzzle.decompose import PIECES_SCHEMA

    json.dumps(PIECES_SCHEMA)
    item = PIECES_SCHEMA["properties"]["pieces"]["items"]
    assert set(item["required"]) <= set(item["properties"])
