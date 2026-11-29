# open-whisper-windows

Local push-to-talk voice input for Windows. Hold a hotkey, speak, and the text goes into the focused window. Supports English and Vietnamese. Runs Whisper locally with `faster-whisper`.

## Usage

```
uv sync
uv run open-whisper-windows
```

Hold a key while you speak. Release it to transcribe and paste.

| Key | Language |
| --- | --- |
| F9 | Auto-detect |
| F10 | Vietnamese |
| F11 | English |

Options: `--model <name>` and `--device cuda|cpu`. The default is `medium`. Use `--model large-v3` for the best accuracy; it is about twice as slow on CPU. The first run downloads the model.

The app pastes with Ctrl+V and restores your clipboard afterwards.

## Development

```
uv sync
uv run ruff check
uv run pytest
```
