"""Google Cloud Speech-to-Text: PLACEHOLDER.

This is a paid API. During the Fellowship the custodian will run it with a
benchmark account, using the same clips, language hints (te-IN, hi-IN, en-IN)
and default settings as every other model. Not implemented yet.
"""

from __future__ import annotations

from pathlib import Path

from lvb.runners.base import Runner


class GoogleRunner(Runner):
    languages = frozenset({"te", "hi", "en"})
    model_id = "google-cloud-speech (placeholder)"

    def __init__(self, **_):
        raise NotImplementedError(
            "Google Speech-to-Text is a paid API; this runner is a placeholder until the "
            "benchmark account is set up (see METHODOLOGY.md, 'Running the models')."
        )

    def transcribe(self, audio_path: Path, language: str) -> str:  # pragma: no cover
        raise NotImplementedError
