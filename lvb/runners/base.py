"""Common interface for model runners.

A runner plays one clip to one model and returns the model's answer. Every
model gets the same audio (16 kHz mono) and the same language hint, and is
used with its public default settings. Nothing is tuned per model. A
pronunciation checker (``Checker``) is also told the intended word, as a
screening app would know which picture it showed.

Heavy libraries (torch, transformers, ...) are imported only when a runner is
created, so the scoring code works without them.
"""

from __future__ import annotations

import os
from abc import ABC, abstractmethod
from pathlib import Path

SAMPLE_RATE = 16_000


def env_setting(name: str, env_file: Path = Path(".env")) -> str | None:
    """A setting such as an API key, from the environment or a local, git-ignored .env file."""
    if os.environ.get(name):
        return os.environ[name]
    if env_file.exists():
        for line in env_file.read_text(encoding="utf-8").splitlines():
            key, sep, value = line.partition("=")
            if sep and key.strip() == name:
                return value.strip().strip('"').strip("'") or None
    return None


def wav_16k_bytes(path: str | Path) -> bytes:
    """The clip as 16 kHz mono 16-bit PCM WAV, for APIs that take a file."""
    import io

    import soundfile

    buffer = io.BytesIO()
    soundfile.write(buffer, load_audio_16k(path), SAMPLE_RATE, format="WAV", subtype="PCM_16")
    return buffer.getvalue()


def load_audio_16k(path: str | Path):
    """Load an audio file as a mono float32 numpy array at 16 kHz."""
    try:
        import librosa
    except ImportError as e:  # pragma: no cover - depends on optional extras
        raise ImportError("Model runners need extra packages: pip install -e '.[runners]'") from e
    audio, _ = librosa.load(str(path), sr=SAMPLE_RATE, mono=True)
    return audio


def pick_device(device: str | None = None) -> str:
    if device:
        return device
    try:
        import torch

        return "cuda" if torch.cuda.is_available() else "cpu"
    except ImportError:  # pragma: no cover
        return "cpu"


class Runner(ABC):
    #: Benchmark language codes this model supports ("te", "hi", "en").
    languages: frozenset[str] = frozenset()
    #: "text" for speech recognisers (Tracks 1 and 2), "phones" for phone recognisers (Tracks 2 and 3),
    #: "call" for pronunciation checkers (Track 2; see Checker).
    output: str = "text"
    #: Model identifier and version, recorded alongside the results.
    model_id: str = ""

    def supports(self, language: str) -> bool:
        return language in self.languages

    @abstractmethod
    def transcribe(self, audio_path: Path, language: str) -> str:
        """Return the model's answer for one clip: words, or an IPA string for phone models."""


class Checker(Runner):
    """A pronunciation checker: told the intended word, it says 'correct' or 'mispronounced' (Track 2)."""

    output = "call"

    def transcribe(self, audio_path: Path, language: str) -> str:
        raise TypeError("a pronunciation checker is told the intended word: use judge()")

    @abstractmethod
    def judge(self, audio_path: Path, language: str, intended_word: str) -> str:
        """Return 'correct' or 'mispronounced' for one clip."""
