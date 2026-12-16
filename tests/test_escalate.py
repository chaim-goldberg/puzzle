from puzzle.escalate import weak_pieces
from puzzle.models import CandidateScore, PieceScores, ScorePart, ScoreResult


def cs(name, fit, eligible=True):
    return CandidateScore(piece_id="p", repo_id=hash(name) % 1000, full_name=name, eligible=eligible,
                          parts=[ScorePart(name="fit", value=fit, weight=1)])


def test_weak_pieces_uses_best_eligible_fit():
    sr = ScoreResult(weights={}, pieces=[
        PieceScores(piece_id="good", scores=[cs("a/a", 0.9), cs("b/b", 0.2)]),
        PieceScores(piece_id="weak", scores=[cs("c/c", 0.45), cs("d/d", 0.95, eligible=False)]),
        PieceScores(piece_id="empty", scores=[]),
    ])
    assert weak_pieces(sr, 0.6) == {"weak": 0.45, "empty": 0.0}


def test_no_direct_fit_trigger():
    def rated(name, fit, rating):
        c = cs(name, fit)
        c.parts[0].evidence["llm_rating"] = rating
        return c
    sr = ScoreResult(weights={}, pieces=[
        PieceScores(piece_id="direct", scores=[rated("a/a", 0.9, 3)]),
        PieceScores(piece_id="related-only", scores=[rated("b/b", 0.64, 2)]),
    ])
    assert weak_pieces(sr, 0.6) == {}
    assert weak_pieces(sr, 0.6, need_direct_fit=True) == {"related-only": 0.64}
