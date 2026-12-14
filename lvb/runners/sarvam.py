"""Sarvam AI speech-to-text (paid API).

Needs SARVAM_API_KEY in the environment or in a local, git-ignored `.env`.
Note: this sends each clip's audio to Sarvam's servers. In the real
benchmark only the custodian runs it, under an agreement that the provider
does not keep the clips or use them for training (see CONSENT.md).
"""

from __future__ import annotations

from pathlib import Path

from lvb.runners.base import Runner, env_setting, wav_16k_bytes

API_URL = "https://api.sarvam.ai/speech-to-text"
LANGUAGE_CODE = {"te": "te-IN", "hi": "hi-IN", "en": "en-IN"}


class SarvamRunner(Runner):
    languages = frozenset(LANGUAGE_CODE)

    def __init__(self, model_id: str = "saaras:v4", **_):
        import requests

        self._requests = requests
        self._key = env_setting("SARVAM_API_KEY")
        if not self._key:
            raise RuntimeError("Set SARVAM_API_KEY (environment or .env) to run the Sarvam runner.")
        self.model_id = model_id

    def transcribe(self, audio_path: Path, language: str) -> str:
        # Give every model the same 16 kHz mono audio, under a neutral file name.
        response = self._requests.post(
            API_URL,
            headers={"api-subscription-key": self._key},
            files={"file": ("clip.wav", wav_16k_bytes(audio_path), "audio/wav")},
            # mode "transcribe" (the default): text in the original language and script, no translation.
            data={"model": self.model_id, "mode": "transcribe", "language_code": LANGUAGE_CODE[language]},
            timeout=60,
        )
        if response.status_code != 200:
            raise RuntimeError(f"Sarvam API error {response.status_code}: {response.text[:300]}")
        return (response.json().get("transcript") or "").strip()
