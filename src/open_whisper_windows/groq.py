"""Whisper hosted by Groq, through its OpenAI-compatible transcription endpoint."""

import io
import json
import urllib.error
import urllib.request
import uuid
import wave
from collections.abc import Callable
from pathlib import Path

import numpy as np

from .recorder import SAMPLE_RATE
from .transcriber import MIN_SECONDS, BackendUnavailable

URL = "https://api.groq.com/openai/v1/audio/transcriptions"
MODEL = "whisper-large-v3"
TIMEOUT_SECONDS = 30
# Statuses that mean "this key cannot serve the request right now": a rate limit
# or a rejected key. Another key may still work.
_KEY_STATUSES = (401, 403, 429)

type Send = Callable[[str, bytes, str | None], str]


class GroqError(BackendUnavailable):
    pass


class KeyRejected(GroqError):
    pass


def load_keys(path: Path) -> list[str]:
    """One API key per line; blank lines are ignored. Missing file means no keys."""
    if not path.is_file():
        return []
    return [line.strip() for line in path.read_text().splitlines() if line.strip()]


def wav_bytes(audio: np.ndarray) -> bytes:
    pcm = (np.clip(audio, -1.0, 1.0) * 32767).astype(np.int16)
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SAMPLE_RATE)
        w.writeframes(pcm.tobytes())
    return buf.getvalue()


def _multipart(fields: dict[str, str], wav: bytes) -> tuple[bytes, str]:
    boundary = uuid.uuid4().hex
    body = b""
    for name, value in fields.items():
        body += (
            f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"'
            f"\r\n\r\n{value}\r\n"
        ).encode()
    body += (
        f'--{boundary}\r\nContent-Disposition: form-data; name="file"; '
        'filename="audio.wav"\r\nContent-Type: audio/wav\r\n\r\n'
    ).encode()
    body += wav + f"\r\n--{boundary}--\r\n".encode()
    return body, f"multipart/form-data; boundary={boundary}"


def post(key: str, wav: bytes, language: str | None) -> str:
    fields = {"model": MODEL, "response_format": "json", "temperature": "0"}
    if language:
        fields["language"] = language
    body, content_type = _multipart(fields, wav)
    request = urllib.request.Request(
        URL,
        data=body,
        headers={
            "Authorization": f"Bearer {key}",
            "Content-Type": content_type,
            # Groq's CDN rejects the default Python-urllib agent.
            "User-Agent": "open-whisper-windows",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
            return json.load(response)["text"].strip()
    except urllib.error.HTTPError as exc:
        detail = f"HTTP {exc.code}"
        if exc.code in _KEY_STATUSES:
            raise KeyRejected(detail) from exc
        raise GroqError(detail) from exc
    except (OSError, ValueError, KeyError) as exc:
        raise GroqError(f"{type(exc).__name__}: {exc}") from exc


class GroqTranscriber:
    """Tries each key in turn; the rate limit is per organisation, so a second key
    helps only when it belongs to another one."""

    name = f"groq/{MODEL}"

    def __init__(self, keys: list[str], send: Send = post) -> None:
        if not keys:
            raise ValueError("at least one Groq API key is required")
        self._keys = keys
        self._send = send
        self._first = 0  # start with the key that worked last

    def transcribe(self, audio: np.ndarray, language: str | None) -> str:
        if len(audio) < MIN_SECONDS * SAMPLE_RATE:
            return ""
        wav = wav_bytes(audio)
        rejected: KeyRejected | None = None
        for offset in range(len(self._keys)):
            index = (self._first + offset) % len(self._keys)
            try:
                text = self._send(self._keys[index], wav, language)
            except KeyRejected as exc:
                rejected = exc
                continue
            self._first = index
            return text
        raise GroqError(f"all {len(self._keys)} key(s) rejected: {rejected}")
