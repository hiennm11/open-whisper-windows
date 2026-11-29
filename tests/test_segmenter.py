import numpy as np

from open_whisper_windows.recorder import SAMPLE_RATE
from open_whisper_windows.segmenter import Segmenter


def speech(seconds):
    t = np.arange(int(seconds * SAMPLE_RATE)) / SAMPLE_RATE
    return (0.05 * np.sin(2 * np.pi * 220 * t)).astype(np.float32)


def silence(seconds):
    return np.zeros(int(seconds * SAMPLE_RATE), dtype=np.float32)


def run(audio, **kwargs):
    """Feed in 100 ms pieces like the microphone; return (chunks while feeding, flush)."""
    seg = Segmenter(**kwargs)
    step = SAMPLE_RATE // 10
    fed = []
    for i in range(0, len(audio), step):
        fed += seg.feed(audio[i : i + step])
    return fed, seg.flush()


def test_cuts_at_a_long_pause_and_keeps_all_speech():
    audio = np.concatenate([speech(4), silence(1), speech(2)])
    fed, rest = run(audio)
    assert len(fed) == 1
    assert 4.0 <= len(fed[0]) / SAMPLE_RATE <= 4.9
    kept = np.concatenate([*fed, *rest])
    assert np.array_equal(kept[kept != 0], audio[audio != 0])


def test_pause_shorter_than_threshold_does_not_cut():
    fed, rest = run(np.concatenate([speech(4), silence(0.4), speech(4)]))
    assert fed == []
    assert len(rest) == 1


def test_no_cut_before_min_seconds_of_speech():
    audio = np.concatenate([speech(1), silence(1), speech(4)])
    fed, rest = run(audio)
    assert fed == []
    assert np.array_equal(rest[0], audio)


def test_leading_digital_silence_is_not_counted_as_speech():
    fed, _ = run(np.concatenate([silence(5), speech(1), silence(1)]))
    assert fed == []


def test_flush_starts_a_new_utterance():
    seg = Segmenter()
    seg.feed(speech(4))
    seg.flush()
    assert seg.flush() == []
    assert seg.feed(np.concatenate([speech(4), silence(1)])) != []


def test_trailing_silence_after_a_cut_leaves_nothing_to_flush():
    fed, rest = run(np.concatenate([speech(4), silence(2)]))
    assert len(fed) == 1
    assert rest == []
