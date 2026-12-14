"""Wav2vec2-style CTC models from Hugging Face: word recognisers and phone recognisers.

- English word recogniser, e.g. facebook/wav2vec2-large-960h-lv60-self. It
  spells out what it hears letter by letter, without a language model, so it
  auto-corrects less than Whisper.
- Phone recogniser, e.g. facebook/wav2vec2-xlsr-53-espeak-cv-ft. It outputs
  IPA phones directly, so it enters Track 3 as a real model, not a baseline,
  and Track 2 through a call derived from its sounds.
"""

from __future__ import annotations

from pathlib import Path

from lvb.runners.base import SAMPLE_RATE, Runner, load_audio_16k, pick_device


class CTCRunner(Runner):
    def __init__(
        self,
        model_id: str,
        languages: tuple[str, ...] = ("en",),
        output: str = "text",
        device: str | None = None,
    ):
        import torch
        from transformers import AutoModelForCTC, AutoProcessor

        self.model_id = model_id
        self.languages = frozenset(languages)
        self.output = output
        self._torch = torch
        self._device = pick_device(device)
        self._processor = AutoProcessor.from_pretrained(model_id)
        self._model = AutoModelForCTC.from_pretrained(model_id).to(self._device).eval()

    def transcribe(self, audio_path: Path, language: str) -> str:
        audio = load_audio_16k(audio_path)
        inputs = self._processor(audio, sampling_rate=SAMPLE_RATE, return_tensors="pt")
        with self._torch.no_grad():
            logits = self._model(inputs.input_values.to(self._device)).logits
        ids = self._torch.argmax(logits, dim=-1)[0].cpu()
        text = self._processor.batch_decode(ids.unsqueeze(0))[0]
        return text.strip().lower() if self.output == "text" else text.strip()
