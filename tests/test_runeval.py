from puzzle.models import Piece, QuerySet, SizeClass
from puzzle.runeval import match_pieces


def P(pid, title):
    return Piece(id=pid, title=title, size=SizeClass.SMALL_FOCUSED, queries=QuerySet(short="x"))


def test_match_by_id_then_title():
    fx = [{"id": "2e", "title": "Fuzzy-match artist and track names across sources", "plan": "2"},
          {"id": "2c", "title": "Detect a song's tempo (BPM) from audio", "plan": "2"},
          {"id": "3d", "title": "User-set global keyboard shortcuts in a Mac app", "plan": "3"}]
    run = [P("2e", "anything"), P("tempo-detect", "Detect tempo (BPM) of a song from audio files"),
           P("hotkeys", "Global keyboard shortcuts the user can set"), P("unrelated", "Write a CSV export")]
    m = match_pieces(run, fx)
    assert m["2e"]["id"] == "2e" and m["tempo-detect"]["id"] == "2c" and m["hotkeys"]["id"] == "3d"
    assert "unrelated" not in m
