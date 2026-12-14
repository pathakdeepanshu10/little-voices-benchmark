"""Model runners: play each clip to each model and record its answer.

Free, open models run locally. Paid APIs need a key.
"""

from __future__ import annotations

from lvb.runners.base import Checker, Runner

# name -> (module:Class, keyword arguments, short description)
RUNNERS: dict[str, tuple[str, dict, str]] = {
    # Speech recognisers (words): Tracks 1 and 2 (Track 2 by a derived call).
    "whisper-large-v3": ("lvb.runners.whisper:WhisperRunner", {"model_id": "openai/whisper-large-v3"},
                         "OpenAI Whisper large-v3, open weights"),
    "whisper-large-v3-turbo": ("lvb.runners.whisper:WhisperRunner", {"model_id": "openai/whisper-large-v3-turbo"},
                               "OpenAI Whisper large-v3-turbo, open weights"),
    "whisper-small": ("lvb.runners.whisper:WhisperRunner", {"model_id": "openai/whisper-small"},
                      "OpenAI Whisper small, open weights"),
    "mms": ("lvb.runners.mms:MMSRunner", {}, "Meta MMS-1B-all, open weights"),
    "indicconformer": ("lvb.runners.indicconformer:IndicConformerRunner", {},
                       "AI4Bharat IndicConformer, open weights (no English)"),
    "wav2vec2-en": ("lvb.runners.ctc:CTCRunner",
                    {"model_id": "facebook/wav2vec2-large-960h-lv60-self", "languages": ("en",)},
                    "Meta wav2vec2 large, English, open weights"),
    # Phone recognisers (sounds, IPA): Track 3, and Track 2 by a call derived from the sounds.
    "xlsr-phones": ("lvb.runners.ctc:CTCRunner",
                    {"model_id": "facebook/wav2vec2-xlsr-53-espeak-cv-ft", "languages": ("en", "hi", "te"),
                     "output": "phones"},
                    "Meta wav2vec2 XLSR-53 phone recogniser, open weights"),
    "allosaurus": ("lvb.runners.allosaurus_runner:AllosaurusRunner", {}, "Allosaurus universal phone recogniser"),
    # Paid speech recognisers (words).
    "sarvam": ("lvb.runners.sarvam:SarvamRunner", {}, "Sarvam AI speech-to-text (paid API)"),
    "google": ("lvb.runners.google:GoogleRunner", {}, "Google Speech-to-Text (paid API, placeholder)"),
    # Pronunciation checkers: told the intended word, they say correct / mispronounced (Track 2).
    "azure-pronunciation": ("lvb.runners.azure_pronunciation:AzurePronunciationRunner", {},
                            "Microsoft Azure pronunciation assessment (paid API; Hindi and English only)"),
}


def get_runner_class(name: str) -> type[Runner]:
    import importlib

    try:
        target = RUNNERS[name][0]
    except KeyError:
        raise ValueError(f"unknown model {name!r}; choose from {', '.join(RUNNERS)}") from None
    module_name, class_name = target.split(":")
    return getattr(importlib.import_module(module_name), class_name)


def create_runner(name: str, **overrides) -> Runner:
    kwargs = {**RUNNERS[name][1], **overrides}
    return get_runner_class(name)(**kwargs)


__all__ = ["RUNNERS", "Checker", "Runner", "create_runner", "get_runner_class"]
