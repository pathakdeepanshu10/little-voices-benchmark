"""Track 3: did the model hear exactly which sounds the child made?"""

import unittest

from lvb.scorers import score_phonetic
from lvb.scorers.phonetic import edit_distance
from tests.helpers import clip, pred


class TestEditDistance(unittest.TestCase):
    def test_identical(self):
        self.assertEqual(edit_distance("w æ b ɪ t".split(), "w æ b ɪ t".split()), 0)

    def test_one_substitution(self):
        self.assertEqual(edit_distance("w æ b ɪ t".split(), "r æ b ɪ t".split()), 1)

    def test_deletion_and_insertion(self):
        self.assertEqual(edit_distance("s p uː n".split(), "p uː n".split()), 1)
        self.assertEqual(edit_distance("p uː n".split(), "s p uː n".split()), 1)

    def test_empty(self):
        self.assertEqual(edit_distance("a b c".split(), []), 3)

    def test_multi_character_ipa_phone_is_one_unit(self):
        # 't̪ː' (dental, long) vs 't' is one substitution, not several.
        self.assertEqual(edit_distance(["t̪ː", "aː"], ["t", "aː"]), 1)


class TestPhoneticScore(unittest.TestCase):
    def test_spot_on(self):
        r = score_phonetic([(clip(), pred(phones="w æ b ɪ t", source="model"))], n_resamples=50)
        self.assertEqual(r.value, 0.0)
        self.assertFalse(r.baseline)

    def test_rabbit_vs_wabbit_is_one_in_five(self):
        # The running example in METHODOLOGY.md: therapist /wæbɪt/, model /ræbɪt/ -> 1 sound wrong out of 5.
        r = score_phonetic([(clip(), pred(phones="r æ b ɪ t", source="model"))], n_resamples=50)
        self.assertAlmostEqual(r.value, 0.2)

    def test_text_converted_to_phones_is_labelled_baseline(self):
        r = score_phonetic([(clip(), pred("rabbit", phones="r æ b ɪ t", source="g2p_baseline"))], n_resamples=50)
        self.assertTrue(r.baseline)

    def test_text_only_model_does_not_enter_track_3(self):
        self.assertIsNone(score_phonetic([(clip(), pred("rabbit"))]))

    def test_missing_phones_count_as_every_sound_missed(self):
        pairs = [
            (clip(clip_id="a"), pred(phones="w æ b ɪ t", clip_id="a")),
            (clip(clip_id="b"), None),
        ]
        r = score_phonetic(pairs, n_resamples=20)
        self.assertEqual((r.edits, r.ref_phones), (5, 10))

    def test_corpus_level_rate(self):
        pairs = [
            (clip(clip_id="a"), pred(phones="r æ b ɪ t", source="model", clip_id="a")),  # 1 of 5 wrong
            (clip(clip_id="b", word="sun", phones="θ ʌ n"), pred(phones="θ ʌ n", source="model", clip_id="b")),
        ]
        r = score_phonetic(pairs, n_resamples=50)
        self.assertEqual((r.edits, r.ref_phones), (1, 8))


if __name__ == "__main__":
    unittest.main()
