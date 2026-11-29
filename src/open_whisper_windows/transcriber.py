from typing import Any, Protocol

import numpy as np

from .recorder import SAMPLE_RATE

MIN_SECONDS = 0.3
AUTO_LANGUAGES = ("vi", "en")


class _Model(Protocol):
    def transcribe(self, audio: Any, **kwargs: Any) -> Any: ...


def load_model(name: str, device: str, compute_type: str) -> Any:
    from faster_whisper import WhisperModel

    # 8 threads = physical cores of this machine; measured 18s vs 25s at 4 for
    # large-v3 on a 7s clip. Ignored on CUDA.
    return WhisperModel(name, device=device, compute_type=compute_type, cpu_threads=8)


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
        segments, info = self._model.transcribe(
            audio, language=language, vad_filter=True
        )
        if language is None and info.language not in AUTO_LANGUAGES:
            # Auto-detect picked something else (short Vietnamese clips come out
            # as Chinese). The segments are lazy, so nothing was decoded yet:
            # pick the likelier of vi/en and decode once with it.
            probs = dict(info.all_language_probs)
            best = max(AUTO_LANGUAGES, key=lambda code: probs.get(code, 0.0))
            segments, _info = self._model.transcribe(
                audio, language=best, vad_filter=True
            )
        return " ".join(s.text.strip() for s in segments).strip()
