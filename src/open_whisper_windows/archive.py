"""Optional on-disk archive of each utterance: audio plus what the model heard."""

import json
import wave
from datetime import datetime
from pathlib import Path

import numpy as np

from .recorder import SAMPLE_RATE


class Archive:
    def __init__(self, root: Path) -> None:
        self._root = root
        root.mkdir(parents=True, exist_ok=True)

    def save(
        self,
        audio: np.ndarray,
        mode: str,
        model: str,
        text: str,
        now: datetime | None = None,
    ) -> Path:
        """Write <stamp>.wav (16 kHz mono int16) and <stamp>.json; return the wav path."""
        stamp = (now or datetime.now()).strftime("%Y%m%d-%H%M%S-%f")
        wav_path = self._root / f"{stamp}.wav"
        pcm = (np.clip(audio, -1.0, 1.0) * 32767).astype(np.int16)
        with wave.open(str(wav_path), "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(SAMPLE_RATE)
            w.writeframes(pcm.tobytes())
        meta = {
            "mode": mode,
            "model": model,
            "text": text,
            "seconds": len(audio) / SAMPLE_RATE,
        }
        wav_path.with_suffix(".json").write_text(
            json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        return wav_path
