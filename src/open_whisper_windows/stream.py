"""Streaming dictation: chunks are cut at pauses while the key is held, and the
text of consecutive chunks is joined as it is pasted."""

import queue
import re
import threading
from collections.abc import Callable

import numpy as np

from .hotkey import Mode
from .segmenter import Segmenter

PAUSE_SECONDS = 1.0  # measured: 0.7 s cut mid-sentence, 1.0 s and 1.5 s did not
_TRAILING_ELLIPSIS = re.compile(r"\s*(?:\.{3}|…)+\s*$")
_SENTENCE_END = (".", "!", "?")

type Submit = Callable[[np.ndarray, Mode, bool], None]


class Streamer:
    """Cuts the samples pushed between `start` and `finish` into chunks on its own
    thread and calls `submit(chunk, mode, first)` for each, in order. `first` is
    true for the first chunk of an utterance."""

    def __init__(self, submit: Submit, pause_s: float = PAUSE_SECONDS) -> None:
        self._submit = submit
        self._segmenter = Segmenter(pause_s=pause_s)
        self._items: queue.Queue[tuple[str, object]] = queue.Queue()
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def start(self, mode: Mode) -> None:
        self._items.put(("start", mode))

    def push(self, samples: np.ndarray) -> None:
        self._items.put(("samples", samples))

    def finish(self) -> None:
        self._items.put(("end", None))

    def close(self) -> None:
        """Process everything queued, then stop the thread."""
        self._items.put(("close", None))
        self._thread.join()

    def _run(self) -> None:
        mode: Mode | None = None
        first = True
        while True:
            kind, value = self._items.get()
            if kind == "close":
                return
            if kind == "start":
                assert isinstance(value, Mode)
                mode, first = value, True
                continue
            assert mode is not None and (kind == "end" or isinstance(value, np.ndarray))
            chunks = (
                self._segmenter.feed(value)  # pyright: ignore[reportArgumentType]
                if kind == "samples"
                else self._segmenter.flush()
            )
            for chunk in chunks:
                self._submit(chunk, mode, first)
                first = False


def _lower_first(text: str) -> str:
    # "Phản" -> "phản", but "API" and "I'm" stay as they are.
    if len(text) >= 2 and text[0].isupper() and text[1].islower():
        return text[0].lower() + text[1:]
    return text


class Stitcher:
    """Joins the text of chunks that are pasted one after another. Text already
    pasted cannot be edited, so the fix-ups apply to the new chunk only: drop the
    ellipsis Whisper puts where a pause cut a sentence, add the separating space,
    and lower-case the first letter when the previous chunk did not end a sentence."""

    def __init__(self) -> None:
        self._tail = ""

    def reset(self) -> None:
        self._tail = ""

    def join(self, text: str) -> str:
        text = _TRAILING_ELLIPSIS.sub("", text.strip())
        if not text:
            return ""
        joined = text
        if self._tail:
            if not self._tail.endswith(_SENTENCE_END):
                text = _lower_first(text)
            joined = " " + text
        self._tail = text
        return joined
