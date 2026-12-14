"""Track 1: did the model understand the word the child meant?"""

import unittest

from lvb.normalize import matches_intended, normalize_text
from lvb.scorers import score_recognition
from tests.helpers import clip, pred


class TestNormalize(unittest.TestCase):
    def test_case_and_punctuation(self):
        self.assertEqual(normalize_text("  Rabbit. "), "rabbit")

    def test_devanagari_danda_is_punctuation(self):
        self.assertEqual(normalize_text("पानी।"), "पानी")

    def test_nfc_makes_nukta_forms_equal(self):
        precomposed = "ड़"  # ड़ as one code point
        decomposed = "ड़"  # ड + nukta
        self.assertEqual(normalize_text(precomposed), normalize_text(decomposed))

    def test_zero_width_joiners_are_ignored(self):
        self.assertEqual(normalize_text("ర‌ొట్టె"), normalize_text("రొట్టె"))


class TestMatching(unittest.TestCase):
    def test_whole_word_inside_sentence(self):
        self.assertTrue(matches_intended("It's a rabbit!", "rabbit"))

    def test_not_a_substring_match(self):
        self.assertFalse(matches_intended("rabbits", "rabbit"))

    def test_accepted_variant(self):
        self.assertTrue(matches_intended("Kukka", "కుక్క", ("kukka",)))


class TestRecognitionScore(unittest.TestCase):
    def test_wabbit_heard_as_rabbit_passes(self):
        # The running example in METHODOLOGY.md: child says "wabbit", model writes "rabbit" -> pass.
        result = score_recognition([(clip(), pred("Rabbit."))])
        self.assertEqual((result.k, result.n), (1, 1))

    def test_literal_wabbit_fails(self):
        result = score_recognition([(clip(), pred("wabbit"))])
        self.assertEqual((result.k, result.n), (0, 1))

    def test_no_response_and_unsupported_are_excluded(self):
        pairs = [
            (clip(judgement="no_response", phones=""), pred("Thank you.")),
            (clip(), pred(status="unsupported")),
            (clip(), pred("rabbit")),
        ]
        result = score_recognition(pairs)
        self.assertEqual((result.k, result.n), (1, 1))

    def test_missing_prediction_counts_as_wrong(self):
        result = score_recognition([(clip(clip_id="a"), pred("rabbit")), (clip(clip_id="b"), None)])
        self.assertEqual((result.k, result.n), (1, 2))

    def test_phone_only_model_does_not_enter_track_1(self):
        self.assertIsNone(score_recognition([(clip(), pred(phones="w æ b ɪ t"))]))

    def test_pronunciation_checker_does_not_enter_track_1(self):
        # It is told the picture's word, so writing it back would prove nothing.
        self.assertIsNone(score_recognition([(clip(), pred(call="mispronounced"))]))


if __name__ == "__main__":
    unittest.main()
