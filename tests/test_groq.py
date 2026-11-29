import numpy as np
import pytest

from open_whisper_windows.groq import GroqError, GroqTranscriber, KeyRejected
from open_whisper_windows.recorder import SAMPLE_RATE
from open_whisper_windows.transcriber import FallbackTranscriber


def one_second():
    return np.zeros(SAMPLE_RATE, dtype=np.float32)


class Sender:
    """Scripted per-key behaviour: a string is a transcript, an exception is raised."""

    def __init__(self, outcomes):
        self.outcomes = outcomes
        self.used = []

    def __call__(self, key, wav, language):
        self.used.append(key)
        outcome = self.outcomes[key]
        if isinstance(outcome, Exception):
            raise outcome
        return outcome


def test_rate_limited_key_hands_over_to_the_next_and_is_not_retried_first():
    send = Sender({"a": KeyRejected("HTTP 429"), "b": "xin chào"})
    groq = GroqTranscriber(["a", "b"], send)
    assert groq.transcribe(one_second(), "vi") == "xin chào"
    assert groq.transcribe(one_second(), "vi") == "xin chào"
    assert send.used == ["a", "b", "b"]


def test_all_keys_rejected_raises():
    send = Sender({"a": KeyRejected("HTTP 429"), "b": KeyRejected("HTTP 429")})
    with pytest.raises(GroqError, match="all 2 key"):
        GroqTranscriber(["a", "b"], send).transcribe(one_second(), None)


def test_non_key_error_does_not_try_other_keys():
    send = Sender({"a": GroqError("HTTP 500"), "b": "x"})
    with pytest.raises(GroqError):
        GroqTranscriber(["a", "b"], send).transcribe(one_second(), None)
    assert send.used == ["a"]


def test_short_clip_makes_no_request():
    send = Sender({"a": "x"})
    short = np.zeros(int(SAMPLE_RATE * 0.1), dtype=np.float32)
    assert GroqTranscriber(["a"], send).transcribe(short, None) == ""
    assert send.used == []


class Local:
    name = "local"

    def transcribe(self, audio, language):
        return "local text"


def test_fallback_loads_local_once_and_reports_who_served():
    groq = GroqTranscriber(["a"], Sender({"a": GroqError("offline")}))
    loads = []

    def make_local():
        loads.append(1)
        return Local()

    t = FallbackTranscriber(groq, make_local)
    assert t.transcribe(one_second(), None) == "local text"
    assert t.name == "local"
    assert t.transcribe(one_second(), None) == "local text"
    assert loads == [1]


def test_fallback_not_loaded_while_primary_works():
    groq = GroqTranscriber(["a"], Sender({"a": "from groq"}))

    def make_local():
        raise AssertionError("local model must not load")

    t = FallbackTranscriber(groq, make_local)
    assert t.transcribe(one_second(), None) == "from groq"
    assert t.name == groq.name
