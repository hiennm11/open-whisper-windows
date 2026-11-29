from types import SimpleNamespace

import numpy as np

from open_whisper_windows.recorder import SAMPLE_RATE
from open_whisper_windows.transcriber import Transcriber


class FakeModel:
    """Records each call; detected language and probabilities are configurable."""

    def __init__(self, texts, detected="vi", probs=None):
        self.texts = texts
        self.detected = detected
        self.probs = probs or [("vi", 0.6), ("en", 0.3), ("zh", 0.1)]
        self.calls = []

    def transcribe(self, audio, **kwargs):
        self.calls.append(kwargs)
        info = SimpleNamespace(language=self.detected, all_language_probs=self.probs)
        return [SimpleNamespace(text=t) for t in self.texts], info


def one_second():
    return np.zeros(SAMPLE_RATE, dtype=np.float32)


def test_joins_segments_and_passes_language_with_vad():
    model = FakeModel([" refactor cái ", "function này "])
    audio = np.zeros(SAMPLE_RATE, dtype=np.float32)
    assert Transcriber(model).transcribe(audio, "vi") == "refactor cái function này"
    assert model.kwargs == {"language": "vi", "vad_filter": True}


def test_too_short_audio_skips_model():
    model = FakeModel(["x"])
    audio = np.zeros(int(SAMPLE_RATE * 0.1), dtype=np.float32)
    assert Transcriber(model).transcribe(audio, None) == ""
    assert model.calls == []


def test_auto_keeps_a_vi_or_en_detection_in_one_pass():
    model = FakeModel(["xin chào"], detected="en")
    Transcriber(model).transcribe(one_second(), None)
    assert [c["language"] for c in model.calls] == [None]


def test_auto_redecodes_with_likelier_of_vi_en_when_detection_is_other():
    # Short Vietnamese clips get detected as Chinese; vi (0.2) beats en (0.1).
    model = FakeModel(
        ["xin chào"],
        detected="zh",
        probs=[("zh", 0.6), ("vi", 0.2), ("en", 0.1)],
    )
    assert Transcriber(model).transcribe(one_second(), None) == "xin chào"
    assert [c["language"] for c in model.calls] == [None, "vi"]
