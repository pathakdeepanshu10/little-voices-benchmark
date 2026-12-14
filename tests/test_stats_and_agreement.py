"""Margins of error and therapist-vs-therapist agreement."""

import math
import unittest

from lvb.agreement import therapist_agreement
from lvb.stats import bootstrap_interval, cohen_kappa, wilson_interval
from tests.helpers import clip


class TestWilson(unittest.TestCase):
    def test_known_value(self):
        # 8 of 10: Wilson 95% interval is about [0.490, 0.943].
        lo, hi = wilson_interval(8, 10)
        self.assertAlmostEqual(lo, 0.4902, places=3)
        self.assertAlmostEqual(hi, 0.9433, places=3)

    def test_zero_successes_has_nonzero_upper_bound(self):
        lo, hi = wilson_interval(0, 10)
        self.assertEqual(lo, 0.0)
        self.assertGreater(hi, 0.2)

    def test_empty(self):
        self.assertTrue(all(math.isnan(x) for x in wilson_interval(0, 0)))


class TestKappa(unittest.TestCase):
    def test_perfect(self):
        self.assertAlmostEqual(cohen_kappa("aabb", "aabb"), 1.0)

    def test_hand_computed_example(self):
        a = ["y"] * 25 + ["y"] * 10 + ["n"] * 5 + ["n"] * 10
        b = ["y"] * 25 + ["n"] * 10 + ["y"] * 5 + ["n"] * 10
        # po = 35/50 = 0.7; pa(y)=0.7, pb(y)=0.6 -> pe = 0.42 + 0.12 = 0.54
        self.assertAlmostEqual(cohen_kappa(a, b), (0.7 - 0.54) / (1 - 0.54))

    def test_undefined_when_one_category(self):
        self.assertTrue(math.isnan(cohen_kappa("aaa", "aaa")))


class TestBootstrap(unittest.TestCase):
    def test_reproducible_with_seed(self):
        items = list(range(20))
        mean = lambda xs: sum(xs) / len(xs)  # noqa: E731
        self.assertEqual(bootstrap_interval(items, mean, seed=1), bootstrap_interval(items, mean, seed=1))

    def test_interval_contains_estimate(self):
        items = [0, 1] * 20
        lo, hi = bootstrap_interval(items, lambda xs: sum(xs) / len(xs))
        self.assertLess(lo, 0.5)
        self.assertGreater(hi, 0.5)


class TestTherapistAgreement(unittest.TestCase):
    def test_counts_disagreements_sent_to_third_therapist(self):
        clips = [
            clip(clip_id="a", judgement="error"),
            clip(clip_id="b", judgement="close", rater1="close", rater2="error"),
            clip(clip_id="c", judgement="correct", phones="r æ b ɪ t"),
        ]
        a = therapist_agreement(clips, n_resamples=50)
        self.assertEqual(a.adjudicated, 1)
        self.assertEqual((a.raw.k, a.raw.n), (2, 3))
        # On the error-vs-correct question, close and error are the same: full agreement.
        self.assertAlmostEqual(a.kappa_error, 1.0)

    def test_sound_disagreement_also_goes_to_a_third_therapist(self):
        clips = [
            clip(clip_id="a", phones="w æ b ɪ t", rater2_phones="r æ b ɪ t"),  # same judgement, other sounds
            clip(clip_id="b", word="sun", phones="θ ʌ n", judgement="close"),
        ]
        a = therapist_agreement(clips, n_resamples=50)
        self.assertEqual(a.adjudicated, 1)
        # 1 edit over (5 + 5) / 2 + (3 + 3) / 2 = 8 phones.
        self.assertAlmostEqual(a.sound_error_rate, 1 / 8)

    def test_notation_differences_are_not_disagreements(self):
        c = clip(word="green", phones="g r iː n", judgement="correct", rater2_phones="ɡ ɹ iː n")
        self.assertFalse(c.adjudicated)
        self.assertEqual(therapist_agreement([c], n_resamples=20).sound_error_rate, 0.0)

    def test_no_response_clips_are_left_out_of_the_references(self):
        clips = [clip(clip_id="a"), clip(clip_id="b", judgement="no_response", phones="")]
        a = therapist_agreement(clips, n_resamples=20)
        self.assertEqual((a.raw.n, a.kappa_error_n, a.sound_error_rate_n), (2, 1, 1))


if __name__ == "__main__":
    unittest.main()
