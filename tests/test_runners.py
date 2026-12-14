"""Model runners, checked offline: no model is downloaded and no audio leaves the machine."""

import base64
import contextlib
import csv
import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from lvb.data import load_prediction_file
from lvb.runners import RUNNERS, Checker, get_runner_class
from lvb.runners.azure_pronunciation import assessment_header, call_from_response
from lvb.runners.base import env_setting
from lvb.runners.cli import main as run_main


class FakeChecker(Checker):
    """Stands in for a pronunciation checker. It never opens the audio."""

    languages = frozenset({"en", "hi"})
    model_id = "fake-checker"

    def __init__(self, **_):
        pass

    def judge(self, audio_path, language, intended_word):
        return "mispronounced" if intended_word == "rabbit" else "correct"


class TestRunnerRegistry(unittest.TestCase):
    def test_all_runners_import_without_heavy_dependencies(self):
        for name in RUNNERS:
            cls = get_runner_class(name)
            self.assertIn(cls.output, ("text", "phones", "call"), name)

    def test_azure_is_a_checker_without_telugu(self):
        cls = get_runner_class("azure-pronunciation")
        self.assertTrue(issubclass(cls, Checker))
        self.assertEqual(cls.languages, frozenset({"en", "hi"}))

    def test_google_is_a_placeholder(self):
        with self.assertRaises(NotImplementedError):
            get_runner_class("google")()

    def test_arpabet_to_ipa(self):
        from lvb.runners.g2p import arpabet_to_ipa

        self.assertEqual(arpabet_to_ipa(["R", "AE1", "B", "AH0", "T"]), "ræbət")

    def test_settings_come_from_the_environment_or_a_local_env_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            env_file = Path(tmp) / ".env"
            env_file.write_text('LVB_TEST_KEY="from-file"\n', encoding="utf-8")
            with mock.patch.dict(os.environ, {}, clear=False):
                os.environ.pop("LVB_TEST_KEY", None)
                self.assertEqual(env_setting("LVB_TEST_KEY", env_file), "from-file")
                os.environ["LVB_TEST_KEY"] = "from-env"
                self.assertEqual(env_setting("LVB_TEST_KEY", env_file), "from-env")
            self.assertIsNone(env_setting("LVB_TEST_MISSING", env_file))


class TestRunCommand(unittest.TestCase):
    """lvb-run with a pronunciation checker writes the `call` column."""

    def _run(self, manifest_text):
        with tempfile.TemporaryDirectory() as tmp:
            manifest = Path(tmp) / "clips.csv"
            manifest.write_text(manifest_text, encoding="utf-8")
            out = Path(tmp) / "predictions" / "fake.csv"
            err = io.StringIO()
            with mock.patch.dict(RUNNERS, {"fake-checker": ("tests.test_runners:FakeChecker", {}, "fake")}), \
                    contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(err):
                code = run_main(["--model", "fake-checker", "--manifest", str(manifest), "--out", str(out)])
            rows, preds, run = [], {}, None
            if out.exists():
                with out.open(encoding="utf-8", newline="") as f:
                    rows = list(csv.DictReader(f))
                preds = load_prediction_file(out)
                run = json.loads(out.with_suffix(".run.json").read_text(encoding="utf-8"))
            self.run_info = run
            return code, rows, preds, err.getvalue()

    def test_model_version_and_run_date_are_recorded(self):
        code, _, _, _ = self._run("clip_id,language,audio_path,intended_word\na,en,a.wav,rabbit\n")
        self.assertEqual(code, 0)
        self.assertEqual(self.run_info["model_id"], "fake-checker")
        self.assertRegex(self.run_info["run_started_utc"], r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")
        self.assertEqual(self.run_info["clips"], 1)

    def test_checker_is_told_the_word_and_fills_call(self):
        code, rows, preds, _ = self._run(
            "clip_id,language,audio_path,intended_word\n"
            "a,en,a.wav,rabbit\n"
            "b,en,b.wav,ball\n"
            "c,te,c.wav,కుక్క\n"
        )
        self.assertEqual(code, 0)
        self.assertEqual([r["call"] for r in rows], ["mispronounced", "correct", ""])
        self.assertEqual(preds["c"].status, "unsupported")
        self.assertEqual(preds["a"].text, "", "a checker writes no text, so it does not enter Track 1")

    def test_checker_needs_the_intended_word_in_the_manifest(self):
        code, _, _, err = self._run("clip_id,language,audio_path\na,en,a.wav\n")
        self.assertEqual(code, 2)
        self.assertIn("intended_word is required", err)


def _rest_response(*words, status="Success"):
    """The shape of a REST response (format=detailed): ErrorType sits on each word."""
    return {"RecognitionStatus": status, "NBest": [{"Words": [{"Word": w, "AccuracyScore": s, "ErrorType": e}
                                                              for w, s, e in words]}]}


class TestAzureCall(unittest.TestCase):
    """Azure's own word-level verdict, read with one fixed rule."""

    def test_no_error_is_correct(self):
        self.assertEqual(call_from_response(_rest_response(("rabbit", 92.0, "None"))), "correct")

    def test_mispronunciation_is_mispronounced(self):
        self.assertEqual(call_from_response(_rest_response(("rabbit", 41.0, "Mispronunciation"))), "mispronounced")

    def test_a_different_word_is_mispronounced(self):
        # The child said "bunny": the reference word is omitted and another word is inserted.
        response = _rest_response(("rabbit", 0.0, "Omission"), ("bunny", 0.0, "Insertion"))
        self.assertEqual(call_from_response(response), "mispronounced")

    def test_extra_words_around_a_good_word_are_ignored(self):
        response = _rest_response(("a", 0.0, "Insertion"), ("rabbit", 95.0, "None"))
        self.assertEqual(call_from_response(response), "correct")

    def test_sdk_shape_with_nested_error_type(self):
        response = {"RecognitionStatus": "Success", "NBest": [{"Words": [
            {"Word": "rabbit", "PronunciationAssessment": {"AccuracyScore": 38.0, "ErrorType": "Mispronunciation"}}
        ]}]}
        self.assertEqual(call_from_response(response), "mispronounced")

    def test_no_speech_recognised_is_mispronounced(self):
        for status in ("NoMatch", "InitialSilenceTimeout", "BabbleTimeout"):
            self.assertEqual(call_from_response({"RecognitionStatus": status}), "mispronounced", status)

    def test_service_error_stops_the_run(self):
        with self.assertRaises(RuntimeError):
            call_from_response({"RecognitionStatus": "Error"})

    def test_missing_error_type_stops_the_run(self):
        response = {"RecognitionStatus": "Success", "NBest": [{"Words": [{"Word": "rabbit", "AccuracyScore": 90}]}]}
        with self.assertRaises(ValueError):
            call_from_response(response)

    def test_assessment_header_is_base64_json_with_the_word(self):
        settings = json.loads(base64.b64decode(assessment_header("चिड़िया")).decode("utf-8"))
        self.assertEqual(settings["ReferenceText"], "चिड़िया")
        self.assertEqual(settings["Dimension"], "Comprehensive")
        self.assertEqual(settings["EnableMiscue"], "True")


if __name__ == "__main__":
    unittest.main()
