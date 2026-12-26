"""Task hint words that are a keyword in one language and an ordinary word in the other (FR-26).

Some keywords of the table are spelled like a common word of the other language, so finding the letters proves nothing:
- `in ấn` (print) typed without diacritics is `in an`, also English "in an order screen". English writes `an` only before
  a vowel sound, so `in an` followed by one is English; any other `in an` ("in an hoa don") is the keyword.
- `ai` (artificial intelligence) is also Vietnamese "ai" (who): "Hiển thị ai đã sửa đơn". In capitals it is the
  abbreviation; in small letters it is the pronoun when the next word is an auxiliary verb a person takes ("ai đã",
  "ai có") or the word before asks for a person ("là ai", "biết ai").
- `chat`, `select`, `date`, `focus`, `keyboard`, `mobile`, `phone` name a part of a screen when they are the whole hint
  (`--task select`), and anything in a longer one ("store the chat history", "a slow SELECT query"): they count only in a hint made of
  such words (alpha.13). Phrases of the table ("select field", "chat panel") count anywhere.
The accented form `in ấn` and every other keyword are never affected. The test is on neighbouring words only: a hint
that stays unclear keeps the keyword. This lives in the matcher, not in the table: the table travels in the Runtime, and
CLIs already released refuse a table with a field they do not know.
"""
from __future__ import annotations

from collections.abc import Sequence

from .hint_text import HintWord

PRINT_UNACCENTED = ("in", "an")
AI_WORD = "ai"
# Folded, so `dien thoai` typed without diacritics is `điện thoại`.
_EVERYDAY = frozenset({("chat",), ("select",), ("date",), ("focus",), ("keyboard",), ("mobile",), ("phone",), ("di", "dong"),
                       ("dien", "thoai")})
_EVERYDAY_WORDS = frozenset(word for phrase in _EVERYDAY for word in phrase)
_VOWELS = frozenset("aeiou")
# English words after `an` whose first letter is a silent consonant.
_SILENT_H = frozenset({"hour", "hours", "hourly", "honest", "honor", "honour", "heir"})
# Letters whose English name starts with a vowel sound: `an HTML email`, `an SVG icon`.
_VOWEL_SOUND_LETTERS = frozenset("AEFHILMNORSX")
# Vietnamese words after `in ấn` that start with a vowel and are no English word: ảnh, áo, áp phích, ấn phẩm.
_VIETNAMESE_AFTER_PRINT = frozenset({"anh", "ao", "ap", "an"})
# Auxiliaries and copula after the pronoun `ai`: accented form -> read the same without diacritics.
_AFTER_PRONOUN = frozenset({"đã", "đang", "sẽ", "là", "có", "được", "cũng", "không", "chưa", "vừa", "phải", "muốn", "cần", "mới"})
_AFTER_PRONOUN_UNACCENTED = frozenset({"da", "dang", "se", "la", "co", "duoc", "cung", "khong", "chua", "vua", "phai",
                                       "muon", "can", "moi"})
# `ai co-pilot`, `ai co-author` and English `ai can` are not the pronoun with `có` / `cần`.
_ENGLISH_AFTER_CO = frozenset({"pilot", "author", "worker", "writer", "creator", "design"})
_ENGLISH_AUXILIARIES = frozenset({"can"})
_BEFORE_PRONOUN = frozenset({"là", "biết"})
_BEFORE_PRONOUN_UNACCENTED = frozenset({"biet"})


def _all_capitals(hint: Sequence[HintWord]) -> bool:
    """A hint typed in capitals throughout: capitals then mark no abbreviation."""
    return len(hint) > 1 and all(w.written == w.written.upper() for w in hint)


def _vowel_sound(word: HintWord, *, capitals_mean_letters: bool) -> bool:
    if capitals_mean_letters and len(word.written) > 1 and word.written.isupper():
        return word.written[0] in _VOWEL_SOUND_LETTERS
    return word.folded[0] in _VOWELS or word.folded in _SILENT_H


def _english_in_an(hint: Sequence[HintWord], span: range) -> bool:
    if tuple(hint[i].text for i in span) != PRINT_UNACCENTED or span.stop >= len(hint):
        return False
    after = hint[span.stop]
    return after.unaccented and after.folded not in _VIETNAMESE_AFTER_PRINT and _vowel_sound(
        after, capitals_mean_letters=not _all_capitals(hint))


def _vietnamese_who(hint: Sequence[HintWord], at: int) -> bool:
    if hint[at].written.isupper() and not _all_capitals(hint):
        return False
    before = hint[at - 1] if at else None
    if before is not None and (before.text in _BEFORE_PRONOUN or before.text in _BEFORE_PRONOUN_UNACCENTED):
        return True
    if at + 1 >= len(hint):
        return False
    after = hint[at + 1].text
    if after in _AFTER_PRONOUN:
        return True
    if after not in _AFTER_PRONOUN_UNACCENTED or after in _ENGLISH_AUXILIARIES:
        return False
    return not (after == "co" and at + 2 < len(hint) and hint[at + 2].text in _ENGLISH_AFTER_CO)


def is_other_word(hint: Sequence[HintWord], span: range) -> bool:
    """Whether the words of `hint` at `span`, spelled like a keyword, are an ordinary word here."""
    if len(span) == 1 and hint[span.start].text == AI_WORD:
        return _vietnamese_who(hint, span.start)
    if tuple(hint[i].folded for i in span) in _EVERYDAY:
        return not all(w.folded in _EVERYDAY_WORDS for w in hint)
    return _english_in_an(hint, span)
