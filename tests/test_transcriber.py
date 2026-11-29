from types import SimpleNamespace

import numpy as np

from open_whisper_windows.recorder import SAMPLE_RATE
from open_whisper_windows.transcriber import Transcriber


class FakeModel:
    def __init__(self, texts):
        self.texts = texts
        self.kwargs = None

    def transcribe(self, audio, **kwargs):
        self.kwargs = kwargs
        return [SimpleNamespace(text=t) for t in self.texts], None


def test_joins_segments_and_passes_language_with_vad():
    model = FakeModel([" refactor cái ", "function này "])
    audio = np.zeros(SAMPLE_RATE, dtype=np.float32)
    assert Transcriber(model).transcribe(audio, "vi") == "refactor cái function này"
    assert model.kwargs == {"language": "vi", "vad_filter": True}


def test_too_short_audio_skips_model():
    model = FakeModel(["x"])
    audio = np.zeros(int(SAMPLE_RATE * 0.1), dtype=np.float32)
    assert Transcriber(model).transcribe(audio, None) == ""
    assert model.kwargs is None
