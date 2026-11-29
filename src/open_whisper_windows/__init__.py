import argparse
import queue
import sys
import threading
from pathlib import Path

from pynput import keyboard

from .archive import Archive
from .groq import GroqTranscriber, load_keys
from .hotkey import Mode, PushToTalk
from .paster import paste_text
from .recorder import Recorder
from .stream import Stitcher, Streamer
from .transcriber import FallbackTranscriber, Transcriber, detect_device, load_model

type PressedKey = keyboard.Key | keyboard.KeyCode | None

MODES: dict[PressedKey, Mode] = {
    keyboard.Key.f9: Mode("auto", None),
    keyboard.Key.f10: Mode("vi", "vi"),
    keyboard.Key.f11: Mode("en", "en"),
}

GROQ_KEYS_FILE = Path(".groq")


def main() -> None:
    parser = argparse.ArgumentParser(description="Push-to-talk voice input.")
    parser.add_argument(
        "--backend",
        choices=["groq", "local"],
        default="groq",
        help="groq uploads the audio to Groq and falls back to the local model "
        "when Groq is unavailable (default: groq)",
    )
    parser.add_argument(
        "--stream",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="cut the speech at pauses of 1 s while the key is held and paste each "
        "piece as soon as it is transcribed; --no-stream pastes once, on release "
        "(default: on)",
    )
    parser.add_argument(
        "--model",
        help="Local Whisper model, also used as the fallback (default: turbo)",
    )
    parser.add_argument(
        "--device", choices=["cuda", "cpu"], help="Default: auto-detect"
    )
    parser.add_argument(
        "--log-file",
        type=Path,
        help="append everything the app prints, and any traceback, to this file; "
        "needed when it runs without a console",
    )
    parser.add_argument(
        "--save-audio",
        nargs="?",
        const="recordings",
        metavar="DIR",
        help="Save each utterance (each piece with --stream) as a 16 kHz wav plus a "
        "json with the transcript (default dir: ./recordings)",
    )
    args = parser.parse_args()
    if args.log_file:
        # pythonw has no console, so stdout and stderr are None there.
        log = args.log_file.open("a", encoding="utf-8", buffering=1)
        sys.stdout = sys.stderr = log
    model_name = args.model or "turbo"

    def make_local() -> Transcriber:
        device, compute_type = detect_device()
        if args.device:
            device = args.device
            compute_type = "float16" if device == "cuda" else "int8"
        print(f"Loading {model_name} on {device} ({compute_type})...")
        return Transcriber(load_model(model_name, device, compute_type), model_name)

    transcriber: Transcriber | FallbackTranscriber
    keys = load_keys(GROQ_KEYS_FILE) if args.backend == "groq" else []
    if keys:
        transcriber = FallbackTranscriber(GroqTranscriber(keys), make_local)
        print(f"Using Groq ({len(keys)} key(s)); local {model_name} is the fallback.")
    else:
        if args.backend == "groq":
            print(f"No keys in {GROQ_KEYS_FILE}; using the local model.")
        transcriber = make_local()

    archive = Archive(Path(args.save_audio)) if args.save_audio else None
    recorder = Recorder()
    jobs: queue.Queue = queue.Queue()
    stitcher = Stitcher()

    def worker() -> None:
        # Transcribe off the listener thread so key events are never blocked.
        while True:
            audio, mode, first = jobs.get()
            try:
                text = transcriber.transcribe(audio, mode.language)
                if archive is not None:
                    archive.save(audio, mode.name, transcriber.name, text)
                if args.stream:
                    if first:
                        stitcher.reset()
                    text = stitcher.join(text)
                if text.strip():
                    target = paste_text(text)
                    print(f"[{mode.name}] {text}  -> {target!r}")
            except Exception as exc:  # noqa: BLE001 - keep the app alive on one bad clip
                print(f"Error: {exc}")

    threading.Thread(target=worker, daemon=True).start()

    streamer = Streamer(lambda chunk, mode, first: jobs.put((chunk, mode, first)))

    def on_start(mode: Mode) -> None:
        print(f"Recording [{mode.name}]...")
        if args.stream:
            streamer.start(mode)
            recorder.start(streamer.push)
        else:
            recorder.start()

    def on_stop(mode: Mode) -> None:
        audio = recorder.stop()
        if args.stream:
            streamer.finish()
        else:
            jobs.put((audio, mode, True))

    ptt = PushToTalk(MODES, on_start, on_stop)
    print("Hold F9 (auto), F10 (Vietnamese) or F11 (English) to talk. Ctrl+C to quit.")
    if archive is not None:
        print(f"Saving audio to {args.save_audio}")
    with keyboard.Listener(on_press=ptt.press, on_release=ptt.release) as listener:
        try:
            listener.join()
        except KeyboardInterrupt:
            pass
