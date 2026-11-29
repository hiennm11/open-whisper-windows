# open-whisper-windows

Local push-to-talk voice input for Windows. Hold a hotkey, speak, and the text goes into the focused window. Supports English and Vietnamese. Runs Whisper locally with `faster-whisper`.

## Status

Project skeleton only. The transcription logic is not written yet.

## Development

```
uv sync
uv run ruff check
uv run pytest
```
