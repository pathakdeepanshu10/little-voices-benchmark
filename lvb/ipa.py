"""IPA helpers: split a transcription into phones, and harmonise notation.

Annotators and phone-recognition models write the same sound in slightly
different ways: 'ɡ' vs 'g', 'tʃ' vs 'ʧ', 'ɹ' vs 'r', with or without length
marks. Before Track 3 compares phones, the reference and the model output
both pass through the *same* harmonisation, so notation habits are not
counted as hearing errors. The table is deliberately small and public.
"""

from __future__ import annotations

import unicodedata
from collections.abc import Iterable

# Applied to both the reference and the model output, before splitting.
_SEQUENCE_EQUIVALENTS = [
    ("t͡ʃ", "ʧ"), ("d͡ʒ", "ʤ"), ("tʃ", "ʧ"), ("dʒ", "ʤ"),
    ("ɝ", "ɚ"), ("ɜ˞", "ɚ"), ("ə˞", "ɚ"),
]
_CHAR_EQUIVALENTS = {
    "ɡ": "g",  # script g vs Latin g
    "ɹ": "r", "ɾ": "r", "ɻ": "r",  # one 'r' category (Indian English uses several)
    ":": "ː",  # ASCII colon used as a length mark
}
# Always dropped: stress marks, syllable breaks, tie bars, and digits (tone
# numbers that some phone models emit; never an IPA phone).
_DROP = set("ˈˌ.\u0361\u035c0123456789")
# Length is phonemic in Telugu and Hindi (aː vs a, kː vs k) but not in the
# English transcriptions, so it is only dropped for English.
_LENGTH = set("ːˑ")
_LENGTH_NOT_PHONEMIC = {"en"}

# Characters that attach to the previous phone (aspiration, dental, nasal, length, ...).
_ATTACHING_CATEGORIES = {"Mn", "Mc", "Me", "Lm"}


def harmonise(ipa: str) -> str:
    s = unicodedata.normalize("NFC", ipa)
    for a, b in _SEQUENCE_EQUIVALENTS:
        s = s.replace(a, b)
    return "".join(_CHAR_EQUIVALENTS.get(ch, ch) for ch in s)


def split_ipa(ipa: str, language: str = "") -> list[str]:
    """'bɑt̪tʌb' -> ['b', 'ɑ', 't̪', 't', 'ʌ', 'b'].

    Diacritics and modifier letters (ʰ, ̪, ̃, ː) stay with their phone.
    Spaces are ignored, so already-split input is re-split the same way.
    Diphthongs are split into their vowels, identically on both sides of
    every comparison.
    """
    drop = _DROP | (_LENGTH if language in _LENGTH_NOT_PHONEMIC else set())
    phones: list[str] = []
    for ch in harmonise(ipa):
        if ch in drop or ch.isspace():
            continue
        if phones and unicodedata.category(ch) in _ATTACHING_CATEGORIES:
            phones[-1] += ch
        else:
            phones.append(ch)
    return phones


def harmonise_phones(phones: Iterable[str], language: str = "") -> tuple[str, ...]:
    return tuple(split_ipa("".join(phones), language))

