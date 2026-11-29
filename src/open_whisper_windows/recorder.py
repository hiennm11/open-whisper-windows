import threading
from collections.abc import Callable

import numpy as np
import sounddevice as sd

SAMPLE_RATE = 16_000  # Whisper's native rate


class Recorder:
    def __init__(self) -> None:
        self._chunks: list[np.ndarray] = []
        self._lock = threading.Lock()
        self._stream: sd.InputStream | None = None
        self._on_samples: Callable[[np.ndarray], None] | None = None

    def _callback(self, indata: np.ndarray, frames: int, time, status) -> None:
        block = indata[:, 0].copy()
        if self._on_samples is not None:
            self._on_samples(block)
            return
        with self._lock:
            self._chunks.append(block)

    def start(self, on_samples: Callable[[np.ndarray], None] | None = None) -> None:
        """Record. With `on_samples`, each block goes there as it arrives and
        `stop` returns nothing; otherwise `stop` returns everything recorded."""
        self._chunks = []
        self._on_samples = on_samples
        self._stream = sd.InputStream(
            samplerate=SAMPLE_RATE,
            channels=1,
            dtype="float32",
            callback=self._callback,
        )
        self._stream.start()

    def stop(self) -> np.ndarray:
        if self._stream is not None:
            self._stream.stop()
            self._stream.close()
            self._stream = None
        with self._lock:
            chunks, self._chunks = self._chunks, []
        if not chunks:
            return np.zeros(0, dtype=np.float32)
        return np.concatenate(chunks)
