"""Text normalisation for Track 1 (recognition).

Models write the same word in different ways: "Rabbit.", "rabbit", "पानी।".
Before comparing, both texts go through these steps:

1. apply Unicode NFC, so the same Telugu/Devanagari syllable has one encoding;
2. lowercase (casefold) Latin text;
3. drop invisible format characters (zero-width joiner / non-joiner);
4. turn punctuation and symbols (including the Devanagari danda '।') into spaces;
5. collapse whitespace.

There is no transliteration between scripts and no conversion to sounds.
If a word may legitimately be written in more than one way (native script,
romanised, alternative spelling), the therapists list those spellings in
``accepted_variants``.
"""

from __future__ import annotations

import unicodedata


def normalize_text(text: str) -> str:
    text = unicodedata.normalize("NFC", text).casefold()
    out = []
    for ch in text:
        category = unicodedata.category(ch)
        if category == "Cf":  # zero-width joiner/non-joiner and other format characters
            continue
        if category[0] in ("P", "S"):  # punctuation and symbols
            out.append(" ")
        else:
            out.append(ch)
    return " ".join("".join(out).split())


def _contains_sequence(tokens: list[str], target: list[str]) -> bool:
    n = len(target)
    return n > 0 and any(tokens[i : i + n] == target for i in range(len(tokens) - n + 1))


def matches_intended(text: str, intended_word: str, accepted_variants: tuple[str, ...] = ()) -> bool:
    """True if the transcript contains the intended word (or an accepted spelling) as whole word(s).

    "a rabbit" matches "rabbit"; "rabbits" and "wabbit" do not.
    """
    tokens = normalize_text(text).split()
    for candidate in (intended_word, *accepted_variants):
        if _contains_sequence(tokens, normalize_text(candidate).split()):
            return True
    return False
