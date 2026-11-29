"""Start the app at Windows login, without a console window.

    uv run python scripts/startup.py install    # create the Startup shortcut
    uv run python scripts/startup.py uninstall  # remove it

The shortcut runs this checkout's own virtualenv with the checkout as the working
directory, so `.groq` and `recordings/` resolve there. The paths are computed
from this file's location, so running `install` again on another machine or
after moving the checkout is all that is needed. Output goes to
`open-whisper-windows.log` in the checkout.
"""

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PYTHONW = ROOT / ".venv" / "Scripts" / "pythonw.exe"
LOG = ROOT / "open-whisper-windows.log"
NAME = "Open Whisper Windows.lnk"


def _ps(script: str) -> str:
    result = subprocess.run(
        ["powershell", "-NoProfile", "-Command", script],
        capture_output=True,
        text=True,
        check=True,
    )
    return result.stdout.strip()


def shortcut_path() -> Path:
    startup = _ps("[Environment]::GetFolderPath('Startup')")
    return Path(startup) / NAME


def install() -> None:
    if not PYTHONW.is_file():
        sys.exit(f"{PYTHONW} not found. Run `uv sync` in {ROOT} first.")
    link = shortcut_path()
    args = f'-m open_whisper_windows --log-file "{LOG}" --save-audio "{ROOT / "recordings" / "live"}"'
    _ps(
        "$s = (New-Object -ComObject WScript.Shell).CreateShortcut("
        f"'{link}'); $s.TargetPath = '{PYTHONW}'; $s.Arguments = '{args}'; "
        f"$s.WorkingDirectory = '{ROOT}'; $s.WindowStyle = 7; $s.Save()"
    )
    print(f"Created {link}\nLog: {LOG}")


def uninstall() -> None:
    link = shortcut_path()
    if link.exists():
        link.unlink()
        print(f"Removed {link}")
    else:
        print("No shortcut to remove.")


if __name__ == "__main__":
    commands = {"install": install, "uninstall": uninstall}
    if len(sys.argv) != 2 or sys.argv[1] not in commands:
        sys.exit(__doc__)
    commands[sys.argv[1]]()
