"""End to end: the sample data loads, scores and renders."""

import contextlib
import csv
import io
import shutil
import tempfile
import unittest
from pathlib import Path

from lvb.data import DataError, load_labels, load_predictions
from lvb.report import evaluate, is_synthetic, main
from tests.helpers import clip, pred

ROOT = Path(__file__).resolve().parent.parent
LABELS = ROOT / "data" / "sample" / "labels.csv"
PREDICTIONS = ROOT / "data" / "sample" / "predictions"


class TestSampleData(unittest.TestCase):
    def test_sample_files_are_valid(self):
        clips = load_labels(LABELS)
        preds = load_predictions(PREDICTIONS)
        self.assertEqual(len(clips), 45)
        self.assertTrue(all(c.clip_id.startswith("syn-") for c in clips), "sample rows must be marked synthetic")
        for model, p in preds.items():
            self.assertEqual(set(p), {c.clip_id for c in clips}, model)

    def test_unsupported_language_is_na_not_zero(self):
        results = evaluate(load_labels(LABELS), load_predictions(PREDICTIONS), n_resamples=20)
        english_b = next(
            r for r in results if r.model == "model-b-literal" and r.slice_kind == "language" and r.slice_value == "en"
        )
        self.assertEqual(english_b.n, 0)

    def test_each_sample_model_enters_the_tracks_it_can_answer(self):
        results = evaluate(load_labels(LABELS), load_predictions(PREDICTIONS), n_resamples=20)
        overall = {r.model: r for r in results if r.slice_kind == "overall"}
        for word_model in ("model-a-autocorrects", "model-b-literal", "model-c-mixed"):
            r = overall[word_model]
            self.assertIsNotNone(r.recognition)
            self.assertEqual(r.error_detection.source, "words")
            self.assertIsNone(r.phonetic, "word models do not enter Track 3 in the sample")
        phones = overall["model-d-phones"]
        self.assertIsNone(phones.recognition)
        self.assertEqual(phones.error_detection.source, "sounds")
        self.assertFalse(phones.phonetic.baseline)
        checker = overall["model-e-checker"]
        self.assertIsNone(checker.recognition)
        self.assertEqual(checker.error_detection.source, "own")
        self.assertIsNone(checker.phonetic)

    def test_report_writes_markdown_and_csv(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "r.md"
            with contextlib.redirect_stdout(io.StringIO()):
                code = main(["--labels", str(LABELS), "--predictions", str(PREDICTIONS), "--out", str(out),
                             "--resamples", "20"])
            self.assertEqual(code, 0)
            text = out.read_text(encoding="utf-8")
            self.assertIn("SYNTHETIC DATA", text)
            self.assertIn("Therapist agreement", text)
            self.assertTrue(out.with_suffix(".csv").exists())

    def test_synthetic_data_is_flagged_in_every_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "r.md"
            err = io.StringIO()
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(err):
                main(["--labels", str(LABELS), "--predictions", str(PREDICTIONS), "--out", str(out),
                      "--resamples", "20"])
            self.assertIn("not real results", err.getvalue())
            with out.with_suffix(".csv").open(encoding="utf-8", newline="") as f:
                rows = list(csv.DictReader(f))
            self.assertTrue(all(r["note"].startswith("synthetic sample data") for r in rows))
            self.assertIn("calls derived from sounds", {r["note"].split("; ")[-1] for r in rows})

    def test_model_runs_are_listed_when_recorded(self):
        with tempfile.TemporaryDirectory() as tmp:
            preds = Path(tmp) / "predictions"
            preds.mkdir()
            shutil.copy(PREDICTIONS / "model-c-mixed.csv", preds / "model-c-mixed.csv")
            (preds / "model-c-mixed.run.json").write_text(
                '{"model_id": "example/model-v2", "run_started_utc": "2027-12-01T10:00:00Z", "lvb_version": "1.0"}',
                encoding="utf-8")
            out = Path(tmp) / "r.md"
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                main(["--labels", str(LABELS), "--predictions", str(preds), "--out", str(out), "--resamples", "20"])
            text = out.read_text(encoding="utf-8")
            self.assertIn("## Model runs", text)
            self.assertIn("| model-c-mixed | example/model-v2 | 2027-12-01T10:00:00Z | 1.0 |", text)

    def test_missing_answers_are_reported(self):
        with tempfile.TemporaryDirectory() as tmp:
            preds = Path(tmp) / "predictions"
            preds.mkdir()
            lines = (PREDICTIONS / "model-c-mixed.csv").read_text(encoding="utf-8").splitlines()
            (preds / "short.csv").write_text("\n".join(lines[:-2]) + "\n", encoding="utf-8")
            err = io.StringIO()
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(err):
                code = main(["--labels", str(LABELS), "--predictions", str(preds), "--out", str(Path(tmp) / "r.md"),
                             "--resamples", "20"])
            self.assertEqual(code, 0)
            self.assertIn("short has no answer for 2 clip(s)", err.getvalue())

    def test_bad_label_value_is_reported_with_line_number(self):
        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp) / "labels.csv"
            bad.write_text(LABELS.read_text(encoding="utf-8").replace(",error,r>w,", ",wrong,r>w,", 1),
                           encoding="utf-8")
            with self.assertRaisesRegex(DataError, r"labels\.csv:2: judgement"):
                load_labels(bad)

    def test_final_label_must_follow_agreeing_therapists(self):
        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp) / "labels.csv"
            # syn-en-01: both therapists said "error", so the final judgement cannot be "correct".
            bad.write_text(LABELS.read_text(encoding="utf-8").replace(",error,r>w,error,error,", ",correct,r>w,error,error,", 1),
                           encoding="utf-8")
            with self.assertRaisesRegex(DataError, r"labels\.csv:2: both therapists said 'error'"):
                load_labels(bad)

    def test_each_therapist_transcription_is_required(self):
        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp) / "labels.csv"
            bad.write_text(LABELS.read_text(encoding="utf-8").replace(",w æ b ɪ t,w æ b ɪ t\n", ",,w æ b ɪ t\n", 1),
                           encoding="utf-8")
            with self.assertRaisesRegex(DataError, r"labels\.csv:2: rater1_phones is required"):
                load_labels(bad)

    def test_adult_pronunciation_is_required(self):
        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp) / "labels.csv"
            bad.write_text(LABELS.read_text(encoding="utf-8").replace(",rabbit,,r æ b ɪ t,", ",rabbit,,,", 1),
                           encoding="utf-8")
            with self.assertRaisesRegex(DataError, r"labels\.csv:2: adult_phones is required"):
                load_labels(bad)

    def test_word_level_labels_are_the_same_for_every_clip_of_a_word(self):
        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp) / "labels.csv"
            text = LABELS.read_text(encoding="utf-8")
            # A second clip of "rabbit" with a different adult pronunciation.
            extra = "syn-en-99,en,4-5,rabbit,,ɹ æ b ɪ t,r æ b ɪ t,correct,,correct,correct,r æ b ɪ t,r æ b ɪ t\n"
            bad.write_text(text + extra, encoding="utf-8")
            with self.assertRaisesRegex(DataError, r"'rabbit' has different ones on line 2"):
                load_labels(bad)


class TestEvaluation(unittest.TestCase):
    def test_track_entry_is_decided_per_model_not_per_group(self):
        # A word model that wrote nothing for every 2-3 year old scores 0% there, not n/a.
        clips = [clip(clip_id="a", age_group="2-3"), clip(clip_id="b", age_group="4-5")]
        preds = {"m": {"a": pred("", clip_id="a"), "b": pred("rabbit", clip_id="b")}}
        results = evaluate(clips, preds, n_resamples=20)
        toddlers = next(r for r in results if r.slice_kind == "age_group" and r.slice_value == "2-3")
        self.assertEqual((toddlers.recognition.k, toddlers.recognition.n), (0, 1))

    def test_mixing_synthetic_and_real_clips_is_refused(self):
        self.assertTrue(is_synthetic([clip(clip_id="syn-1")]))
        self.assertFalse(is_synthetic([clip(clip_id="real-1")]))
        with self.assertRaises(DataError):
            is_synthetic([clip(clip_id="syn-1"), clip(clip_id="real-1")])


if __name__ == "__main__":
    unittest.main()
