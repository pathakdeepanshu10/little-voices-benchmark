"""IndicConformer (AI4Bharat), open weights, 22 Indian languages.

It does not cover English, so Indian English clips are marked 'unsupported'
and left out of this model's scores (shown as n/a), not counted as failures.

The model offers two decoders, CTC and RNNT, and neither is a default. The
benchmark uses CTC, fixed before any data: like the other CTC models here, it
has no built-in language model. RNNT can be run as well with decoder='rnnt'.
"""

from __future__ import annotations

from pathlib import Path

from lvb.runners.base import Runner, load_audio_16k


class IndicConformerRunner(Runner):
    languages = frozenset({"te", "hi"})

    def __init__(
        self,
        model_id: str = "ai4bharat/indic-conformer-600m-multilingual",
        decoder: str = "ctc",
        device: str | None = None,
    ):
        import torch
        from transformers import AutoModel

        self.model_id = f"{model_id} ({decoder})"
        self._torch = torch
        self._decoder = decoder
        self._model = AutoModel.from_pretrained(model_id, trust_remote_code=True)
        if device:
            self._model = self._model.to(device)

    def transcribe(self, audio_path: Path, language: str) -> str:
        audio = load_audio_16k(audio_path)
        wav = self._torch.tensor(audio).unsqueeze(0)
        with self._torch.no_grad():
            return str(self._model(wav, language, self._decoder)).strip()
