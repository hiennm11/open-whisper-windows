import json

from open_whisper_windows.paster import focused_pane_id, session_from_cmdline


def pane_list(*focused_flags):
    panes = [
        {"pane_id": f"w{i}:p1", "focused": flag} for i, flag in enumerate(focused_flags)
    ]
    return json.dumps({"id": "cli:pane:list", "result": {"panes": panes}})


def test_picks_the_single_focused_pane():
    assert focused_pane_id(pane_list(False, True, False)) == "w1:p1"


def test_refuses_to_guess_when_zero_or_several_panes_are_focused():
    assert focused_pane_id(pane_list(False, False)) is None
    assert focused_pane_id(pane_list(True, True)) is None


def test_garbage_output_is_not_a_pane():
    assert focused_pane_id("not json") is None
    assert focused_pane_id('{"result": {}}') is None


def test_session_flag_forms():
    assert session_from_cmdline(["herdr.exe", "--session", "work"]) == "work"
    assert session_from_cmdline(["herdr.exe", "--session=work"]) == "work"
    assert session_from_cmdline(["herdr.exe"]) is None
    assert session_from_cmdline(["herdr.exe", "--session"]) is None
