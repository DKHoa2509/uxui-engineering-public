"""Task hint normalization (FR-26; AD-15; Story 9.1): NFC, lower case, Unicode words, unaccented key.

A Task hint and every keyword of the table go through `normalize_task_hint`, so both sides of a match
are compared in the same form. Each word carries a secondary key without Vietnamese diacritics
(`đ` → `d`), so `bang du lieu` finds the keyword `bảng dữ liệu`.
"""
from __future__ import annotations

import unicodedata
from dataclasses import dataclass, field

# Unicode general categories that belong to a word: letters, marks, numbers. Every other character
# (space, punctuation, symbol, `_`) is a word boundary.
WORD_CATEGORIES = ("L", "M", "N")
# Letters whose base form is not reached by removing combining marks (Vietnamese `đ`, after lower case).
FOLD_LETTERS = {"đ": "d"}
# Category of the combining marks removed by the unaccented key (tone marks, breve, circumflex, horn).
COMBINING_MARK = "Mn"


@dataclass(frozen=True)
class HintWord:
    """One word of a normalized hint: `text` (NFC, lower case) and `folded` (no diacritics)."""

    text: str
    folded: str
    # The word as typed (NFC): capitals tell the abbreviation `AI` from the Vietnamese `ai` (who).
    written: str = field(default="", compare=False)

    @property
    def unaccented(self) -> bool:
        """True when the word was written without diacritics (its text is its own folded key)."""
        return self.text == self.folded


def fold_diacritics(word: str) -> str:
    """`word` without combining marks and with `đ` → `d` (NFC result)."""
    decomposed = unicodedata.normalize("NFD", word)
    kept = "".join(FOLD_LETTERS.get(ch, ch) for ch in decomposed if unicodedata.category(ch) != COMBINING_MARK)
    return unicodedata.normalize("NFC", kept)


def _words(text: str) -> list[str]:
    out: list[str] = []
    current: list[str] = []
    for ch in text:
        if unicodedata.category(ch)[0] in WORD_CATEGORIES:
            current.append(ch)
        elif current:
            out.append("".join(current))
            current = []
    if current:
        out.append("".join(current))
    return out


def normalize_task_hint(text: str) -> tuple[HintWord, ...]:
    """Words of `text` after NFC and lower case, split at Unicode word boundaries, each with its unaccented key."""
    written = _words(unicodedata.normalize("NFC", text))
    lowered = [unicodedata.normalize("NFC", w.lower()) for w in written]
    return tuple(HintWord(low, fold_diacritics(low), w) for low, w in zip(lowered, written))
