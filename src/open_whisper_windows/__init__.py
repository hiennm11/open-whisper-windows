import argparse
import queue
import threading
from pathlib import Path

from pynput import keyboard

from .archive import Archive
from .hotkey import Mode, PushToTalk
from .paster import paste_text
from .recorder import Recorder
from .transcriber import Transcriber, detect_device, load_model

type PressedKey = keyboard.Key | keyboard.KeyCode | None

MODES: dict[PressedKey, Mode] = {
    keyboard.Key.f9: Mode("auto", None),
    keyboard.Key.f10: Mode("vi", "vi"),
    keyboard.Key.f11: Mode("en", "en"),
}


def main() -> None:
    parser = argparse.ArgumentParser(description="Local push-to-talk voice input.")
    parser.add_argument("--model", help="Whisper model (default: large-v3)")
    parser.add_argument(
        "--device", choices=["cuda", "cpu"], help="Default: auto-detect"
    )
    parser.add_argument(
        "--save-audio",
        nargs="?",
        const="recordings",
        metavar="DIR",
        help="Save each utterance as a 16 kHz wav plus a json with the transcript "
        "(default dir: ./recordings)",
    )
    args = parser.parse_args()

    device, compute_type = detect_device()
    if args.device:
        device = args.device
        compute_type = "float16" if device == "cuda" else "int8"
    model_name = args.model or "large-v3"

    print(f"Loading {model_name} on {device} ({compute_type})...")
    transcriber = Transcriber(load_model(model_name, device, compute_type))
    archive = Archive(Path(args.save_audio)) if args.save_audio else None
    recorder = Recorder()
    jobs: queue.Queue = queue.Queue()

    def worker() -> None:
        # Transcribe off the listener thread so key events are never blocked.
        while True:
            audio, mode = jobs.get()
            try:
                text = transcriber.transcribe(audio, mode.language)
                if archive is not None:
                    archive.save(audio, mode.name, model_name, text)
                if text:
                    target = paste_text(text)
                    print(f"[{mode.name}] {text}  -> {target!r}")
            except Exception as exc:  # noqa: BLE001 - keep the app alive on one bad clip
                print(f"Error: {exc}")

    threading.Thread(target=worker, daemon=True).start()

    def on_start(mode: Mode) -> None:
        print(f"Recording [{mode.name}]...")
        recorder.start()

    def on_stop(mode: Mode) -> None:
        jobs.put((recorder.stop(), mode))

    ptt = PushToTalk(MODES, on_start, on_stop)
    print("Hold F9 (auto), F10 (Vietnamese) or F11 (English) to talk. Ctrl+C to quit.")
    if archive is not None:
        print(f"Saving audio to {args.save_audio}")
    with keyboard.Listener(on_press=ptt.press, on_release=ptt.release) as listener:
        try:
            listener.join()
        except KeyboardInterrupt:
            pass
