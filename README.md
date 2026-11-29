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

By default the app sends each piece of your voice to Groq (`whisper-large-v3`). On 10 Vietnamese sentences it gave 3.2% word error at about 2 s per sentence. Your voice leaves the machine on this path.

Put one Groq API key on each line of a `.groq` file in the directory where you run the app. Never commit this file. The `.gitignore` file already lists it.

The free tier gives 20 requests per minute. It also gives 7,200 s of audio per hour. These limits apply to an organisation. A second key helps only when it belongs to another organisation. When Groq rejects a key or limits it, the app tries the next key.

Groq can be unreachable, or every key can fail. Then the app uses the local model. It loads the local model on the first failure. With no `.groq` file, it uses the local model from the start. The option `--backend local` keeps all audio on the machine.

The options are `--backend groq|local`, `--model <name>`, and `--device cuda|cpu`. The last two options choose the local model. The local default is `turbo` (large-v3-turbo). It gave 4.8% word error on the same sentences at about 7 s per sentence on an 8-core CPU. `--model large-v3` gives 3.2% at about 10 to 15 s. `--model medium` gives 8.0% at about 7 s. `--model small` gives 16.8% at about 2 s. The first local run downloads the model.

## Streaming

By default the app cuts your voice at pauses of 1 s while you still hold the key. It pastes each piece when the text is ready. The option `--no-stream` pastes once, when you release the key.

On a 25 s recording with pauses, streaming and one request gave the same words. Both had 0 of 37 words wrong. With streaming, the first piece is on screen long before you release the key. One request took 9 s after the release.

Each piece is one Groq request. Continuous voice makes about 9 to 10 requests per minute. The limit is 20 per minute.

A piece can end in the middle of a sentence. The app then removes the ellipsis that Whisper adds. The next piece starts in lower case. The app never edits text that it already pasted. The 1 s pause comes from that one recording. Use it as a starting point.

The app pastes with Ctrl+V and then repairs your clipboard. A window can host a [herdr](https://herdr.dev) client. Then OS key events do not reach the panes. The app sends the text to the focused pane with `herdr pane send-text`. Multi-line text does not work on that path.

## Start at login

```
uv run python scripts/startup.py install
uv run python scripts/startup.py uninstall
```

The command `install` puts a shortcut in your Startup folder. The shortcut starts the app at login with no console window. The working directory is this checkout. So `.groq` and `recordings/` resolve there.

Run `install` again on each machine. Run it again after you move the checkout. The script calculates the paths from its own location.

The app writes its output to `open-whisper-windows.log` in the checkout. Use `--log-file <path>` to choose another file. To stop a running copy, end the `pythonw.exe` process in Task Manager. The shortcut runs at the next login. A full logoff and restart is not tested.

The option `--save-audio [DIR]` keeps the audio and the transcript of each piece. The default folder is `./recordings`. The shortcut uses `recordings/live`. A 6 s piece takes about 190 KiB.

## Development

```
uv sync
uv run ruff check
uv run pytest
```

The script `scripts/compare_models.py <clips_dir> <sentences.txt>` measures the word error of local models on saved clips. `GLOSSARY.md` lists the domain terms. The folder `docs/adr/` holds the decisions.
