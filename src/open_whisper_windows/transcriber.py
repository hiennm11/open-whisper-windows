from typing import Protocol

import numpy as np

from .recorder import SAMPLE_RATE

MIN_SECONDS = 0.3


class _Model(Protocol):
    def transcribe(self, audio, **kwargs): ...


def load_model(name: str, device: str, compute_type: str) -> _Model:
    from faster_whisper import WhisperModel

    return WhisperModel(name, device=device, compute_type=compute_type)


def detect_device() -> tuple[str, str]:
    """Return (device, compute_type): CUDA fp16 if available, else CPU int8."""
    import ctranslate2

    if ctranslate2.get_cuda_device_count() > 0:
        return "cuda", "float16"
    return "cpu", "int8"


class Transcriber:
    def __init__(self, model: _Model) -> None:
        self._model = model

    def transcribe(self, audio: np.ndarray, language: str | None) -> str:
        if len(audio) < MIN_SECONDS * SAMPLE_RATE:
            return ""
        # vad_filter drops silence, which is where Whisper hallucinates text.
        segments, _info = self._model.transcribe(
            audio, language=language, vad_filter=True
        )
        return " ".join(s.text.strip() for s in segments).strip()
