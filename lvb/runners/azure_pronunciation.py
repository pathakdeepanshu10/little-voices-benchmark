"""Microsoft Azure AI Speech pronunciation assessment (paid API): a pronunciation checker.

The checker is told the intended word (the picture) and says whether the child
said it correctly. The call is Azure's own word-level verdict, ``ErrorType``,
read with one fixed rule: *correct* only if the word has no error ("None"),
otherwise *mispronounced*. Microsoft documents that a word can get
"Mispronunciation" when its accuracy score is below 60 out of 100; the
benchmark adds no threshold of its own. If Azure recognises no speech at all,
the call is *mispronounced*, as for an empty transcript from a word model.

Languages: Indian English (en-IN) and Hindi (hi-IN). Azure does not offer
pronunciation assessment for Telugu, so Telugu clips are marked unsupported.

Request: the Speech to text REST API for short audio, with the
``Pronunciation-Assessment`` header (Microsoft Learn: "Speech to text REST API
for short audio" and "Use pronunciation assessment"). The only settings are
those needed for the word-level verdict: the 0-100 scale (``HundredMark``),
the ``Comprehensive`` dimension (which adds the error type for each word) and
miscue detection (so a different or missing word is caught). Everything else
is Azure's default.

Needs AZURE_SPEECH_KEY and AZURE_SPEECH_ENDPOINT (the Speech resource's
endpoint, such as https://<resource>.cognitiveservices.azure.com) in the
environment or in a local, git-ignored `.env`. This sends each clip to
Microsoft's servers. In the real benchmark only the custodian runs it, under an
agreement that the provider does not keep the clips or use them for training
(CONSENT.md, rule 6).
"""

from __future__ import annotations

import base64
import json
from pathlib import Path

from lvb.runners.base import Checker, env_setting, wav_16k_bytes

API_PATH = "/stt/speech/recognition/conversation/cognitiveservices/v1"
LOCALE = {"en": "en-IN", "hi": "hi-IN"}  # Azure has no pronunciation assessment for Telugu (te-IN)
SETTINGS = {"GradingSystem": "HundredMark", "Dimension": "Comprehensive", "EnableMiscue": "True"}
NO_SPEECH = ("NoMatch", "InitialSilenceTimeout", "BabbleTimeout")


def assessment_header(intended_word: str) -> str:
    """The Pronunciation-Assessment header: the settings as UTF-8 JSON, Base64-encoded."""
    settings = {"ReferenceText": intended_word, **SETTINGS}
    return base64.b64encode(json.dumps(settings, ensure_ascii=False).encode("utf-8")).decode("ascii")


def _error_type(word: dict) -> str:
    # The REST API puts ErrorType on each word; the Speech SDK's JSON nests it under PronunciationAssessment.
    value = word.get("ErrorType", (word.get("PronunciationAssessment") or {}).get("ErrorType"))
    if value is None:
        raise ValueError("Azure gave no ErrorType for a word; the Comprehensive dimension is needed")
    return value


def call_from_response(result: dict) -> str:
    """'correct' only if every word of the reference has ErrorType 'None'. Extra words said are ignored."""
    status = result.get("RecognitionStatus")
    if status in NO_SPEECH:
        return "mispronounced"  # no speech recognised, as for an empty transcript
    if status != "Success":
        raise RuntimeError(f"Azure recognition failed with status {status!r}")
    best = (result.get("NBest") or [{}])[0]
    words = [w for w in best.get("Words") or [] if _error_type(w) != "Insertion"]
    return "correct" if words and all(_error_type(w) == "None" for w in words) else "mispronounced"


class AzurePronunciationRunner(Checker):
    languages = frozenset(LOCALE)

    def __init__(self, model_id: str = "azure-pronunciation-assessment (REST, short audio)", **_):
        import requests

        self._requests = requests
        self._key = env_setting("AZURE_SPEECH_KEY")
        endpoint = env_setting("AZURE_SPEECH_ENDPOINT")
        if not (self._key and endpoint):
            raise RuntimeError(
                "Set AZURE_SPEECH_KEY and AZURE_SPEECH_ENDPOINT (environment or .env) to run this runner."
            )
        self._url = endpoint.rstrip("/") + API_PATH
        self.model_id = model_id

    def judge(self, audio_path: Path, language: str, intended_word: str) -> str:
        # The same 16 kHz mono audio as every other model.
        response = self._requests.post(
            self._url,
            params={"language": LOCALE[language], "format": "detailed"},
            headers={
                "Ocp-Apim-Subscription-Key": self._key,
                "Content-Type": "audio/wav; codecs=audio/pcm; samplerate=16000",
                "Accept": "application/json",
                "Pronunciation-Assessment": assessment_header(intended_word),
            },
            data=wav_16k_bytes(audio_path),
            timeout=60,
        )
        if response.status_code != 200:
            raise RuntimeError(f"Azure API error {response.status_code}: {response.text[:300]}")
        return call_from_response(response.json())
