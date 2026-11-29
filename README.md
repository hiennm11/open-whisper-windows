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

Options: `--model <name>` and `--device cuda|cpu`. The default is `small`: about 4 s for a 7 s clip on an 8-core CPU. `--model medium` takes about 10 s and `--model large-v3` about 18 s. The first run downloads the model.

The app pastes with Ctrl+V and restores your clipboard afterwards. In a window that hosts a [herdr](https://herdr.dev) client, OS key events do not reach the panes, so the app sends the text to the focused pane with `herdr pane send-text` instead. Multi-line text is not supported on that path.

## Development

```
uv sync
uv run ruff check
uv run pytest
```
