import numpy as np

from open_whisper_windows.hotkey import Mode
from open_whisper_windows.recorder import SAMPLE_RATE
from open_whisper_windows.stream import Stitcher, Streamer

VI = Mode("vi", "vi")
EN = Mode("en", "en")


def tone(seconds):
    t = np.arange(int(seconds * SAMPLE_RATE)) / SAMPLE_RATE
    return (0.05 * np.sin(2 * np.pi * 220 * t)).astype(np.float32)


def silence(seconds):
    return np.zeros(int(seconds * SAMPLE_RATE), dtype=np.float32)


def talk(streamer, mode, audio):
    streamer.start(mode)
    step = SAMPLE_RATE // 10
    for i in range(0, len(audio), step):
        streamer.push(audio[i : i + step])
    streamer.finish()


def test_chunks_arrive_in_order_with_the_mode_and_only_the_first_flagged():
    got = []
    s = Streamer(lambda chunk, mode, first: got.append((len(chunk), mode, first)))
    talk(s, VI, np.concatenate([tone(4), silence(1.5), tone(4), silence(1.5), tone(2)]))
    talk(s, EN, np.concatenate([tone(3.5), silence(1.2)]))
    s.close()
    assert [(m.name, first) for _, m, first in got] == [
        ("vi", True),
        ("vi", False),
        ("vi", False),
        ("en", True),
    ]


def test_release_flushes_the_unfinished_tail():
    got = []
    s = Streamer(lambda chunk, mode, first: got.append(len(chunk)))
    talk(s, VI, tone(2))  # shorter than the minimum: no cut while held
    s.close()
    assert len(got) == 1 and got[0] >= 2 * SAMPLE_RATE


def test_silence_only_utterance_submits_nothing():
    got = []
    s = Streamer(lambda *args: got.append(args))
    talk(s, VI, silence(2))
    s.close()
    assert got == []


def test_stitcher_lowercases_after_an_unfinished_chunk_and_adds_a_space():
    st = Stitcher()
    assert st.join("Lần thử đầu tiên") == "Lần thử đầu tiên"
    assert st.join("Phản hồi khá nhanh") == " phản hồi khá nhanh"


def test_stitcher_keeps_the_capital_after_a_finished_sentence():
    st = Stitcher()
    st.join("Mày nghe rõ không?")
    assert st.join("Hãy refactor cái này") == " Hãy refactor cái này"


def test_stitcher_drops_the_ellipsis_left_by_a_cut_sentence():
    st = Stitcher()
    assert st.join("Hãy refactor cái function này để nó...") == (
        "Hãy refactor cái function này để nó"
    )
    assert st.join("trả về giá trị") == " trả về giá trị"


def test_stitcher_leaves_acronyms_and_contractions_alone():
    st = Stitcher()
    st.join("Gọi hàm")
    assert st.join("API này") == " API này"
    assert st.join("I'm sure") == " I'm sure"


def test_stitcher_reset_starts_a_new_utterance_without_a_leading_space():
    st = Stitcher()
    st.join("xin chào")
    st.reset()
    assert st.join("Tạm biệt") == "Tạm biệt"


def test_empty_chunk_text_changes_nothing():
    st = Stitcher()
    assert st.join("...") == ""
    assert st.join("Xin chào") == "Xin chào"
