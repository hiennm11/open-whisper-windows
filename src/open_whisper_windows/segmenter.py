"""Cuts a live audio stream into chunks at pauses, so a chunk can be transcribed
while the talk key is still held."""

import numpy as np

from .recorder import SAMPLE_RATE

FRAME = SAMPLE_RATE * 30 // 1000  # 30 ms
# Below this a frame is silence whatever the peak is; digital silence from the
# microphone sits near -180 dB, speech of this user near -40 dB.
FLOOR_DB = -70.0


class Segmenter:
    """Feed samples as they arrive; `feed` returns the chunks that ended in a pause.

    A frame is silent when it is `drop_db` below the loudest frame of the
    utterance so far (or below FLOOR_DB). Silence before the first sound is
    dropped. A chunk ends once `pause_s` of silence follows at least `min_s` of
    audio since that first sound. `flush` returns the rest and starts a new
    utterance. Apart from that leading silence, the chunks concatenate back to
    the input.
    """

    def __init__(
        self, pause_s: float = 0.7, min_s: float = 3.0, drop_db: float = 20.0
    ) -> None:
        self._pause = round(pause_s * SAMPLE_RATE / FRAME)
        self._min = round(min_s * SAMPLE_RATE / FRAME)
        self._drop_db = drop_db
        self._reset()

    def _reset(self) -> None:
        self._frames: list[np.ndarray] = []
        self._rest = np.zeros(0, dtype=np.float32)  # less than one frame
        self._peak_db = -np.inf
        self._silent_tail = 0
        self._started = False

    def feed(self, samples: np.ndarray) -> list[np.ndarray]:
        data = np.concatenate([self._rest, samples])
        count = len(data) // FRAME
        self._rest = data[count * FRAME :]
        frames = data[: count * FRAME].reshape(count, FRAME)
        levels = 20 * np.log10(np.sqrt((frames**2).mean(axis=1)) + 1e-9)
        chunks: list[np.ndarray] = []
        for frame, level in zip(frames, levels):
            self._peak_db = max(self._peak_db, level)
            silent = level < max(self._peak_db - self._drop_db, FLOOR_DB)
            if silent and not self._started:
                continue
            self._started = True
            self._frames.append(frame)
            self._silent_tail = self._silent_tail + 1 if silent else 0
            speech = len(self._frames) - self._silent_tail
            if self._silent_tail >= self._pause and speech >= self._min:
                chunks.append(np.concatenate(self._frames))
                self._frames = []
                self._silent_tail = 0
                self._started = False
        return chunks

    def flush(self) -> list[np.ndarray]:
        rest = np.concatenate([*self._frames, self._rest])
        started = self._started
        self._reset()
        return [rest] if started and len(rest) else []
