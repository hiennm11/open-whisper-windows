from open_whisper_windows.hotkey import Mode, PushToTalk

VI = Mode("vi", "vi")
EN = Mode("en", "en")


def make():
    events = []
    ptt = PushToTalk(
        {"f10": VI, "f11": EN},
        lambda m: events.append(("start", m.name)),
        lambda m: events.append(("stop", m.name)),
    )
    return ptt, events


def test_hold_and_release_records_once_despite_key_repeat():
    ptt, events = make()
    for _ in range(5):
        ptt.press("f10")
    ptt.release("f10")
    assert events == [("start", "vi"), ("stop", "vi")]


def test_second_bound_key_ignored_while_recording():
    ptt, events = make()
    ptt.press("f10")
    ptt.press("f11")
    ptt.release("f11")  # must not stop the vi recording
    ptt.release("f10")
    assert events == [("start", "vi"), ("stop", "vi")]


def test_unbound_key_ignored():
    ptt, events = make()
    ptt.press("a")
    ptt.release("a")
    assert events == []
