"""Track 2: did the model notice the child said it wrong, without false alarms?"""

import unittest

from lvb.scorers import score_error_detection
from tests.helpers import clip, pred


class TestOwnCalls(unittest.TestCase):
    """Models that say correct / mispronounced themselves, e.g. pronunciation checkers."""

    def test_model_says_mispronounced_on_wabbit_is_caught(self):
        r = score_error_detection([(clip(), pred(call="mispronounced"))])
        self.assertEqual((r.caught.k, r.caught.n), (1, 1))
        self.assertEqual(r.source, "own")

    def test_model_says_correct_on_wabbit_is_missed(self):
        r = score_error_detection([(clip(), pred(call="correct"))])
        self.assertEqual((r.caught.k, r.caught.n), (0, 1))

    def test_false_alarm_on_a_perfect_rabbit(self):
        perfect = clip(phones="r æ b ɪ t", judgement="correct")
        r = score_error_detection([(perfect, pred(call="mispronounced"))])
        self.assertEqual((r.false_alarms.k, r.false_alarms.n), (1, 1))
        self.assertEqual(r.caught.n, 0)

    def test_close_attempt_counts_as_an_error(self):
        r = score_error_detection([(clip(judgement="close"), pred(call="mispronounced"))])
        self.assertEqual((r.caught.k, r.caught.n), (1, 1))

    def test_own_call_is_used_even_when_the_text_matches(self):
        # A model that is not told the word, writes "rabbit" AND says "mispronounced", passes both tracks.
        r = score_error_detection([(clip(), pred("rabbit", call="mispronounced"))])
        self.assertEqual((r.caught.k, r.caught.n), (1, 1))
        self.assertEqual(r.source, "own")

    def test_missing_call_counts_as_wrong_both_ways(self):
        perfect = clip(clip_id="b", phones="r æ b ɪ t", judgement="correct")
        pairs = [
            (clip(clip_id="a"), pred(call="mispronounced", clip_id="a")),
            (clip(clip_id="x"), pred(clip_id="x")),  # error clip, no call: a miss
            (perfect, pred(clip_id="b")),  # correct clip, no call: a false alarm
        ]
        r = score_error_detection(pairs, n_resamples=20)
        self.assertEqual((r.caught.k, r.caught.n), (1, 2))
        self.assertEqual((r.false_alarms.k, r.false_alarms.n), (1, 1))
        self.assertEqual(r.source, "own", "one missing call does not turn a checker into a derived model")

    def test_perfect_agreement_gives_kappa_one(self):
        pairs = [
            (clip(clip_id="a"), pred(call="mispronounced")),
            (clip(clip_id="b", judgement="correct", phones="r æ b ɪ t"), pred(call="correct")),
        ]
        r = score_error_detection(pairs, n_resamples=50)
        self.assertAlmostEqual(r.kappa, 1.0)

    def test_no_response_excluded(self):
        r = score_error_detection([(clip(judgement="no_response", phones=""), pred(call="correct"))])
        self.assertEqual(r.n, 0)


class TestCallsFromWords(unittest.TestCase):
    """Models that write words: the call is worked out from the text (†)."""

    def test_autocorrecting_recogniser_hides_the_error(self):
        # Writes "rabbit" for "wabbit": derived call = correct = missed.
        r = score_error_detection([(clip(), pred("Rabbit."))])
        self.assertEqual((r.caught.k, r.caught.n), (0, 1))
        self.assertEqual(r.source, "words")
        self.assertTrue(r.derived)

    def test_literal_recogniser_reveals_the_error(self):
        r = score_error_detection([(clip(), pred("wabbit"))])
        self.assertEqual((r.caught.k, r.caught.n), (1, 1))

    def test_empty_transcript_is_derived_as_mispronounced(self):
        # An app built on the recogniser would flag a child when it hears nothing.
        perfect = clip(phones="r æ b ɪ t", judgement="correct")
        r = score_error_detection([(perfect, pred("")), (clip(clip_id="x"), pred("rabbit", clip_id="x"))])
        self.assertEqual((r.false_alarms.k, r.false_alarms.n), (1, 1))

    def test_missing_row_counts_as_wrong_not_as_a_catch(self):
        r = score_error_detection([(clip(clip_id="a"), pred("rabbit", clip_id="a")), (clip(clip_id="b"), None)])
        self.assertEqual((r.caught.k, r.caught.n), (0, 2))

    def test_words_come_before_g2p_sounds(self):
        # A word model run with --g2p: its call comes from its words, never from the converted phones.
        r = score_error_detection([(clip(), pred("rabbit", phones="r æ b ɪ t", source="g2p_baseline"))])
        self.assertEqual(r.source, "words")
        self.assertEqual((r.caught.k, r.caught.n), (0, 1))


class TestCallsFromSounds(unittest.TestCase):
    """Models that only write sounds: the call is worked out against the adult pronunciation (‡)."""

    def test_hearing_wabbit_flags_the_error(self):
        r = score_error_detection([(clip(), pred(phones="w æ b ɪ t"))])
        self.assertEqual(r.source, "sounds")
        self.assertTrue(r.derived)
        self.assertEqual((r.caught.k, r.caught.n), (1, 1))

    def test_hearing_the_adult_form_misses_the_error(self):
        # The child said "wabbit" but the model heard "rabbit": no flag, a missed error.
        r = score_error_detection([(clip(), pred(phones="r æ b ɪ t"))])
        self.assertEqual((r.caught.k, r.caught.n), (0, 1))

    def test_one_misheard_sound_in_a_perfect_word_is_a_false_alarm(self):
        perfect = clip(phones="r æ b ɪ t", judgement="correct")
        r = score_error_detection([(perfect, pred(phones="r ɛ b ɪ t"))])
        self.assertEqual((r.false_alarms.k, r.false_alarms.n), (1, 1))

    def test_any_accepted_adult_pronunciation_counts_as_correct(self):
        apple = clip(word="apple", phones="ɛ p ə l", judgement="correct", adult="æ p ə l|ɛ p ə l")
        r = score_error_detection([(apple, pred(phones="ɛ p ə l"))])
        self.assertEqual((r.false_alarms.k, r.false_alarms.n), (0, 1))

    def test_notation_differences_are_not_errors(self):
        # 'ɹ' and 'r' are one category in lvb/ipa.py, and English length marks are ignored.
        perfect = clip(phones="r æ b ɪ t", judgement="correct")
        r = score_error_detection([(perfect, pred(phones="ɹ æː b ɪ t"))])
        self.assertEqual(r.false_alarms.k, 0)

    def test_no_sounds_on_a_clip_is_flagged(self):
        perfect = clip(clip_id="a", phones="r æ b ɪ t", judgement="correct")
        pairs = [(perfect, pred(clip_id="a")), (clip(clip_id="b"), pred(phones="w æ b ɪ t", clip_id="b"))]
        r = score_error_detection(pairs, n_resamples=20)
        self.assertEqual((r.false_alarms.k, r.false_alarms.n), (1, 1))


class TestWhoEnters(unittest.TestCase):
    def test_model_with_no_answers_of_any_kind_does_not_enter(self):
        self.assertIsNone(score_error_detection([(clip(), pred())]))

    def test_g2p_sounds_alone_never_give_a_call(self):
        self.assertIsNone(score_error_detection([(clip(), pred(phones="w æ b ɪ t", source="g2p_baseline"))]))


if __name__ == "__main__":
    unittest.main()
