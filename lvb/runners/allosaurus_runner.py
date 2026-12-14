"""Allosaurus: an open, universal phone recogniser (CMU). Outputs IPA phones directly (Tracks 2 and 3)."""

from __future__ import annotations

import os
import tempfile
from pathlib import Path

from lvb.runners.base import SAMPLE_RATE, Runner, load_audio_16k

LANGUAGE_ID = {"en": "eng", "hi": "hin", "te": "tel"}


class AllosaurusRunner(Runner):
    languages = frozenset(LANGUAGE_ID)
    output = "phones"

    def __init__(self, **_):
        import soundfile
        from allosaurus.app import read_recognizer

        self.model_id = "allosaurus (uni2005)"
        self._soundfile = soundfile
        self._model = read_recognizer()

    def transcribe(self, audio_path: Path, language: str) -> str:
        # Give every model the same 16 kHz mono audio.
        fd, tmp = tempfile.mkstemp(suffix=".wav")
        os.close(fd)
        try:
            self._soundfile.write(tmp, load_audio_16k(audio_path), SAMPLE_RATE, subtype="PCM_16")
            return self._model.recognize(tmp, LANGUAGE_ID[language])
        finally:
            os.remove(tmp)
