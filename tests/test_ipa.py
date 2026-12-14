"""IPA splitting and notation harmonisation (used by Track 3)."""

import unittest

from lvb.ipa import split_ipa
from lvb.scorers import score_phonetic
from tests.helpers import clip, pred


class TestSplit(unittest.TestCase):
    def test_diacritics_stay_with_their_phone(self):
        self.assertEqual(split_ipa("bɑt̪tʌb"), ["b", "ɑ", "t̪", "t", "ʌ", "b"])

    def test_aspiration_and_affricate(self):
        self.assertEqual(split_ipa("tʃʰa"), ["ʧʰ", "a"])

    def test_notation_variants_are_equal(self):
        self.assertEqual(split_ipa("ˈɡɹiːn", "en"), split_ipa("grin", "en"))

    def test_length_kept_for_telugu_and_hindi(self):
        self.assertEqual(split_ipa("kukːa", "te"), ["k", "u", "kː", "a"])
        self.assertEqual(split_ipa("kukːa", "en"), ["k", "u", "k", "a"])

    def test_already_split_input(self):
        self.assertEqual(split_ipa("w æ b ɪ t"), ["w", "æ", "b", "ɪ", "t"])


class TestHarmonisedScoring(unittest.TestCase):
    def test_notation_difference_is_not_an_error(self):
        c = clip(word="green", phones="g r i n", judgement="correct")
        r = score_phonetic([(c, pred(phones="ɡ ɹ iː n"))], n_resamples=20)
        self.assertEqual(r.value, 0.0)


if __name__ == "__main__":
    unittest.main()
