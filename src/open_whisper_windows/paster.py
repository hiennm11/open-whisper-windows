import ctypes
import json
import os
import shutil
import subprocess
import time
from ctypes import wintypes

import psutil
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


def _foreground_pid() -> int | None:
    user32 = ctypes.windll.user32
    pid = wintypes.DWORD()
    user32.GetWindowThreadProcessId(user32.GetForegroundWindow(), ctypes.byref(pid))
    return pid.value or None


def session_from_cmdline(cmdline: list[str]) -> str | None:
    """Return the herdr session named by `--session <name>`, or None for default."""
    for i, arg in enumerate(cmdline):
        if arg == "--session" and i + 1 < len(cmdline):
            return cmdline[i + 1]
        if arg.startswith("--session="):
            return arg.removeprefix("--session=")
    return None


def focused_pane_id(pane_list_json: str) -> str | None:
    """Return the focused pane id from `herdr pane list`, or None if not exactly one."""
    try:
        panes = json.loads(pane_list_json)["result"]["panes"]
    except (ValueError, KeyError, TypeError):
        return None
    focused = [p["pane_id"] for p in panes if p.get("focused")]
    return focused[0] if len(focused) == 1 else None


def _herdr_client_session() -> tuple[bool, str | None]:
    """Is a herdr client running under the foreground window? Which session?"""
    pid = _foreground_pid()
    if pid is None:
        return False, None
    try:
        children = psutil.Process(pid).children(recursive=True)
    except psutil.Error:
        return False, None
    for child in children:
        try:
            if child.name().lower() != "herdr.exe":
                continue
            cmdline = child.cmdline()
        except psutil.Error:
            continue
        if "server" in cmdline:  # the background server is not the attached client
            continue
        return True, session_from_cmdline(cmdline)
    return False, None


def _herdr_send_text(text: str, session: str | None) -> bool:
    """Type text into herdr's focused pane through its API. False on any failure."""
    exe = os.environ.get("HERDR_BIN_PATH") or shutil.which("herdr")
    if not exe:
        return False
    base = [exe, *(["--session", session] if session else [])]
    try:
        listed = subprocess.run(
            [*base, "pane", "list"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=5,
            check=False,
        )
        if listed.returncode != 0:
            return False
        pane = focused_pane_id(listed.stdout)
        if pane is None:
            return False
        sent = subprocess.run(
            [*base, "pane", "send-text", pane, text],
            capture_output=True,
            timeout=5,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return False
    return sent.returncode == 0


def _paste_with_ctrl_v(text: str) -> None:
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


def paste_text(text: str) -> str:
    """Insert text into the focused window and return that window's title.

    A window that hosts a herdr client does not receive OS key events in its
    panes, so the text goes through herdr's API. Anything else gets Ctrl+V with
    the previous clipboard restored.
    """
    title = foreground_title()
    in_herdr, session = _herdr_client_session()
    if in_herdr and _herdr_send_text(text, session):
        return f"{title} (herdr)"
    _paste_with_ctrl_v(text)
    return title
