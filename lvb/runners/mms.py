"""MMS (Meta, Massively Multilingual Speech), open weights, one adapter per language."""

from __future__ import annotations

from pathlib import Path

from lvb.runners.base import SAMPLE_RATE, Runner, load_audio_16k, pick_device

ADAPTER = {"te": "tel", "hi": "hin", "en": "eng"}


class MMSRunner(Runner):
    languages = frozenset(ADAPTER)

    def __init__(self, model_id: str = "facebook/mms-1b-all", device: str | None = None):
        import torch
        from transformers import AutoProcessor, Wav2Vec2ForCTC

        self.model_id = model_id
        self._torch = torch
        self._device = pick_device(device)
        self._processor = AutoProcessor.from_pretrained(model_id)
        self._model = Wav2Vec2ForCTC.from_pretrained(model_id).to(self._device).eval()
        self._loaded: str | None = None

    def _use_language(self, language: str) -> None:
        code = ADAPTER[language]
        if self._loaded != code:
            self._processor.tokenizer.set_target_lang(code)
            self._model.load_adapter(code)
            self._loaded = code

    def transcribe(self, audio_path: Path, language: str) -> str:
        self._use_language(language)
        audio = load_audio_16k(audio_path)
        inputs = self._processor(audio, sampling_rate=SAMPLE_RATE, return_tensors="pt")
        with self._torch.no_grad():
            logits = self._model(inputs.input_values.to(self._device)).logits
        ids = self._torch.argmax(logits, dim=-1)[0].cpu()
        return self._processor.decode(ids).strip()
