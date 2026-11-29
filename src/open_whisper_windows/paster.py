import time

import pyperclip
from pynput.keyboard import Controller, Key

_keyboard = Controller()


def paste_text(text: str) -> None:
    """Put text on the clipboard, send Ctrl+V, then restore the old clipboard."""
    try:
        previous = pyperclip.paste()
    except pyperclip.PyperclipException:
        previous = None
    pyperclip.copy(text)
    with _keyboard.pressed(Key.ctrl):
        _keyboard.press("v")
        _keyboard.release("v")
    time.sleep(0.15)  # let the target app read the clipboard before restoring
    if previous is not None:
        pyperclip.copy(previous)
