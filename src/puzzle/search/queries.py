"""Small helpers for building GitHub search queries from a Piece."""

from __future__ import annotations

import re

from ..models import Piece

STOPWORDS = {
    "a", "an", "and", "the", "of", "for", "from", "to", "in", "on", "with", "into", "by", "as",
    "is", "it", "its", "or", "at", "be", "that", "this", "one", "what", "whats", "s", "via",
    "let", "lets", "use", "using", "your", "our", "app", "apps", "like", "set", "out", "code",
    "library", "framework", "tool", "tools", "python", "swift", "typescript", "javascript",
}


def split_qualifiers(q: str) -> tuple[list[str], list[str]]:
    """'bpm language:python' -> (['bpm'], ['language:python'])."""
    words, quals = [], []
    for tok in q.split():
        (quals if ":" in tok else words).append(tok)
    return words, quals


def plain_words(q: str) -> str:
    return " ".join(split_qualifiers(q)[0])


def piece_language(piece: Piece) -> str | None:
    lang = piece.queries.language or piece.language
    return lang.lower() if lang else None


def with_language(q: str, piece: Piece) -> str:
    """Append language:<lang> when the piece asks for strict language and q lacks it."""
    lang = piece_language(piece)
    if piece.queries.language_strict and lang and "language:" not in q:
        return f"{q} language:{lang.replace(' ', '-')}"  # GitHub reads "jupyter-notebook" as "Jupyter Notebook"
    return q


def tokens(text: str) -> list[str]:
    """Lowercase word tokens with a light plural strip; stopwords removed."""
    out = []
    for w in re.findall(r"[a-z0-9][a-z0-9+#.]*", (text or "").lower()):
        w = w.strip(".")
        if len(w) > 3 and w.endswith("s") and not w.endswith("ss"):
            w = w[:-1]
        if w and w not in STOPWORDS and len(w) > 1:
            out.append(w)
    return out


def piece_keywords(piece: Piece) -> dict[str, float]:
    """Weighted keywords: short query > alternates > topics > title."""
    kw: dict[str, float] = {}

    def add(text: str, w: float) -> None:
        for t in tokens(text):
            kw[t] = max(kw.get(t, 0.0), w)

    add(piece.title, 1.0)
    for t in piece.queries.topics:
        add(t.replace("-", " "), 1.0)
    for a in piece.queries.alternates:
        add(plain_words(a), 1.5)
    add(plain_words(piece.queries.short), 2.0)
    return kw
