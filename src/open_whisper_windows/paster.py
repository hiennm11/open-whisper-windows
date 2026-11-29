import ctypes
import time

import pyperclip
from pynput.keyboard import Controller, Key

_keyboard = Controller()


def foreground_title() -> str:
    user32 = ctypes.windll.user32
    hwnd = user32.GetForegroundWindow()
    length = user32.GetWindowTextLengthW(hwnd)
    buf = ctypes.create_unicode_buffer(length + 1)
    user32.GetWindowTextW(hwnd, buf, length + 1)
    return buf.value


def paste_text(text: str) -> str:
    """Paste text into the focused window and return that window's title.

    Puts text on the clipboard, sends Ctrl+V, then restores the old clipboard.
    """
    title = foreground_title()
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
    return title
