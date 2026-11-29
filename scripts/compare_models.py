"""Compare Whisper models on saved recordings against reference sentences.

Usage: uv run python scripts/compare_models.py recordings recordings/sentences.txt
       [--models small medium large-v3] [--language vi]

Clips are paired with sentences in filename (= time) order. The error metric is
word error rate over whitespace-separated words, which for Vietnamese means
syllables. Text is lowercased and stripped of punctuation first.
"""

import argparse
import re
import sys
import time
import wave
from pathlib import Path

import numpy as np
from faster_whisper import WhisperModel


def normalize(text: str) -> list[str]:
    return re.sub(r"[^\w\s]", " ", text.lower()).split()


def edit_distance(a: list[str], b: list[str]) -> int:
    prev = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        cur = [i]
        for j, y in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (x != y)))
        prev = cur
    return prev[-1]


def load_wav(path: Path) -> np.ndarray:
    with wave.open(str(path)) as w:
        assert w.getframerate() == 16000 and w.getnchannels() == 1
        pcm = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16)
    return pcm.astype(np.float32) / 32767


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("clips", type=Path, help="directory with .wav files")
    ap.add_argument("sentences", type=Path, help="one reference sentence per line")
    ap.add_argument("--models", nargs="+", default=["small", "medium", "large-v3"])
    ap.add_argument("--language", default="vi")
    ap.add_argument("--last", type=int, help="use only the newest N clips")
    args = ap.parse_args()

    refs = [
        s for s in args.sentences.read_text(encoding="utf-8").splitlines() if s.strip()
    ]
    wavs = sorted(args.clips.glob("*.wav"))
    if args.last:
        wavs = wavs[-args.last :]
    if len(wavs) != len(refs):
        print(f"{len(wavs)} clips but {len(refs)} sentences; use --last {len(refs)}.")
        return 1
    clips = [load_wav(p) for p in wavs]

    for name in args.models:
        model = WhisperModel(name, device="cpu", compute_type="int8", cpu_threads=8)
        errors = words = 0
        secs = 0.0
        print(f"\n=== {name} ===")
        for ref, audio in zip(refs, clips, strict=True):
            t = time.time()
            segs, _ = model.transcribe(audio, language=args.language, vad_filter=True)
            hyp = " ".join(s.text.strip() for s in segs).strip()
            secs += time.time() - t
            r, h = normalize(ref), normalize(hyp)
            e = edit_distance(r, h)
            errors, words = errors + e, words + len(r)
            print(f"  {e:2d}/{len(r):2d}  {hyp}")
        print(
            f"  WER {errors / words:.1%}  ({errors}/{words} words)  {secs / len(clips):.1f} s/clip"
        )
        del model
    return 0


if __name__ == "__main__":
    sys.exit(main())
