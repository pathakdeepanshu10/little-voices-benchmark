"""Text-to-phones conversion for the optional Track 3 *G2P baseline* (``lvb-run --g2p``).

Word-only models (Whisper, MMS, IndicConformer, Sarvam, ...) output words,
not sounds, so they do not enter Track 3. Optionally, their text can be
converted to IPA phones by a separate open grapheme-to-phoneme (G2P) tool.

This does not measure what the model heard. If the model wrote "rabbit" for
a child who said "wabbit", the tool returns the dictionary form /r æ b ɪ t/,
and the score mostly shows how far the child was from the adult word. It only
shows how much of the child's actual sounds survive in the model's words.
The result is labelled 'g2p_baseline' everywhere, and conversion errors
belong to the tool, not to the model.

- English: g2p_en (CMU Pronouncing Dictionary plus a neural model for
  unknown words), mapped from ARPAbet to IPA.
- Telugu, Hindi: Epitran.
"""

from __future__ import annotations

EPITRAN_CODES = {"te": "tel-Telu", "hi": "hin-Deva"}

ARPABET_TO_IPA = {
    "AA": "ɑ", "AE": "æ", "AH": "ʌ", "AO": "ɔ", "AW": "aʊ", "AY": "aɪ", "EH": "ɛ", "ER": "ɚ",
    "EY": "eɪ", "IH": "ɪ", "IY": "i", "OW": "oʊ", "OY": "ɔɪ", "UH": "ʊ", "UW": "u",
    "B": "b", "CH": "ʧ", "D": "d", "DH": "ð", "F": "f", "G": "g", "HH": "h", "JH": "ʤ",
    "K": "k", "L": "l", "M": "m", "N": "n", "NG": "ŋ", "P": "p", "R": "r", "S": "s",
    "SH": "ʃ", "T": "t", "TH": "θ", "V": "v", "W": "w", "Y": "j", "Z": "z", "ZH": "ʒ",
}


def arpabet_to_ipa(symbols: list[str]) -> str:
    out = []
    for sym in symbols:
        base = sym.rstrip("012")
        if base == "AH" and sym.endswith("0"):
            out.append("ə")  # unstressed schwa
        elif base in ARPABET_TO_IPA:
            out.append(ARPABET_TO_IPA[base])
    return "".join(out)


class G2P:
    def __init__(self):
        self._english = None
        self._epitran: dict[str, object] = {}

    def _english_g2p(self):
        if self._english is None:
            from g2p_en import G2p  # optional extra

            self._english = G2p()
        return self._english

    def ipa(self, text: str, language: str) -> str | None:
        """IPA string for ``text``, or None if it cannot be converted here."""
        if not text.strip():
            return None
        try:
            if language == "en":
                return arpabet_to_ipa([s for s in self._english_g2p()(text) if s.strip()])
            code = EPITRAN_CODES.get(language)
            if code is None:
                return None
            if code not in self._epitran:
                import epitran

                self._epitran[code] = epitran.Epitran(code)
            return self._epitran[code].transliterate(text)
        except ImportError:
            raise
        except Exception:
            return None
