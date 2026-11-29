# open-whisper-windows

Local push-to-talk voice input for Windows. Hold a hotkey, speak, and the text goes into the focused window. Supports English and Vietnamese. Transcribes with Whisper on Groq, and falls back to a local `faster-whisper` model when Groq is unavailable.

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

## Backends

By default the app uploads each utterance to Groq (`whisper-large-v3`). On 10 Vietnamese sentences it measured 3.2% word error at about 2 s per sentence. Your voice leaves the machine on this path.

Put one Groq API key per line in a `.groq` file in the directory where you run the app. Never commit it; `.gitignore` already lists it. The free tier allows 20 requests per minute and 7,200 s of audio per hour per organisation, so a second key helps only when it belongs to another organisation. When a key is rate limited or rejected, the app tries the next key.

When Groq is unreachable or every key is rejected, the app decodes with the local model instead and loads it on the first failure. With no `.groq` file it uses the local model from the start. `--backend local` keeps all audio on the machine.

Options: `--backend groq|local`, `--model <name>` and `--device cuda|cpu`. The last two choose the local model. The local default is `turbo` (large-v3-turbo): 4.8% word error on the same sentences, about 7 s per sentence on an 8-core CPU. `--model large-v3` gives 3.2% at about 10 to 15 s, `--model medium` 8.0% at about 7 s and `--model small` 16.8% at about 2 s. The first local run downloads the model.

## Streaming

By default the app cuts your speech at pauses of 1 s while you still hold the key, and pastes each piece as soon as it is transcribed. `--no-stream` pastes once, on release. On a 25 s recording with pauses, streaming and one request gave the same words (0 of 37 wrong), but the first piece is on screen long before the key is released, where one request took 9 s after release. Each piece is one Groq request, about 9 to 10 requests per minute of continuous speech against the 20 per minute limit. A piece that ends mid-sentence loses the ellipsis Whisper adds, and the next piece starts in lower case. Text already pasted is never edited. The 1 s pause was chosen on that one recording, so treat it as a starting point.

The app pastes with Ctrl+V and restores your clipboard afterwards. In a window that hosts a [herdr](https://herdr.dev) client, OS key events do not reach the panes, so the app sends the text to the focused pane with `herdr pane send-text` instead. Multi-line text is not supported on that path.

## Start at login

```
uv run python scripts/startup.py install
uv run python scripts/startup.py uninstall
```

`install` puts a shortcut in your Startup folder. It starts the app at login with no console window, with this checkout as the working directory, so `.groq` and `recordings/` resolve there. Run `install` again on each machine or after you move the checkout, because the paths are computed from where the script sits. The app writes its output to `open-whisper-windows.log` in the checkout; use `--log-file <path>` to choose another file. To stop a running copy, end the `pythonw.exe` process in Task Manager. The shortcut starts the app at the next login only, and I have not tested a full logoff or restart.

## Development

```
uv sync
uv run ruff check
uv run pytest
```
