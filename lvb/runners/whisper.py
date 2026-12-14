"""Whisper (OpenAI), open weights, run locally through Hugging Face transformers."""

from __future__ import annotations

from pathlib import Path

from lvb.runners.base import SAMPLE_RATE, Runner, load_audio_16k, pick_device

LANGUAGE_HINT = {"te": "telugu", "hi": "hindi", "en": "english"}


class WhisperRunner(Runner):
    languages = frozenset(LANGUAGE_HINT)

    def __init__(self, model_id: str = "openai/whisper-large-v3", device: str | None = None):
        import torch
        from transformers import pipeline

        device = pick_device(device)
        self.model_id = model_id
        self._pipe = pipeline(
            "automatic-speech-recognition",
            model=model_id,
            device=device,
            dtype=torch.float16 if device == "cuda" else torch.float32,
        )

    def transcribe(self, audio_path: Path, language: str) -> str:
        audio = load_audio_16k(audio_path)
        out = self._pipe(
            {"raw": audio, "sampling_rate": SAMPLE_RATE},
            generate_kwargs={"language": LANGUAGE_HINT[language], "task": "transcribe"},
        )
        return out["text"].strip()
