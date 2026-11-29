import json
import wave
from datetime import datetime

import numpy as np

from open_whisper_windows.archive import Archive
from open_whisper_windows.recorder import SAMPLE_RATE


def test_saved_clip_reads_back_as_16k_mono_with_its_transcript(tmp_path):
    audio = (np.sin(np.linspace(0, 440 * 2 * np.pi, SAMPLE_RATE)) * 0.5).astype(
        np.float32
    )
    path = Archive(tmp_path / "rec").save(
        audio, "vi", "small", "xin chào", now=datetime(2026, 1, 2, 3, 4, 5, 6)
    )
    assert path.name == "20260102-030405-000006.wav"
    with wave.open(str(path)) as w:
        assert (w.getnchannels(), w.getframerate(), w.getsampwidth()) == (1, 16000, 2)
        pcm = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16)
    assert len(pcm) == len(audio)
    assert np.allclose(pcm / 32767, audio, atol=1 / 32767)
    meta = json.loads(path.with_suffix(".json").read_text(encoding="utf-8"))
    assert meta == {"mode": "vi", "model": "small", "text": "xin chào", "seconds": 1.0}


def test_loud_clip_clips_instead_of_wrapping(tmp_path):
    path = Archive(tmp_path).save(
        np.array([2.0, -2.0], dtype=np.float32), "en", "m", ""
    )
    with wave.open(str(path)) as w:
        pcm = np.frombuffer(w.readframes(2), dtype=np.int16)
    assert pcm.tolist() == [32767, -32767]
