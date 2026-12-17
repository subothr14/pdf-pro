#!/usr/bin/env python3
"""setup.py - one-command dependency check/install for pdf-pro.

Installs ONLY the pinned packages listed in ../requirements.txt (WeasyPrint, Markdown).
Nothing else is installed or downloaded. Prints a short status and exits non-zero on failure.

Usage: python setup.py [--check]
"""
import subprocess
import sys
from pathlib import Path

REQ = Path(__file__).resolve().parent.parent / "requirements.txt"

SYSTEM_HELP = {
    "win32": "Windows also needs the GTK3 runtime: install it from "
             "https://github.com/tschoonj/GTK-for-Windows-Runtime-Environment-Installer/releases "
             "(or `winget install tschoonj.GTKForWindows`), then reopen the terminal.",
    "darwin": "macOS: run `brew install pango`.",
    "linux": "Linux: install Pango, e.g. `sudo apt install libpango-1.0-0 libpangoft2-1.0-0`.",
}


def ready():
    try:
        import markdown  # noqa: F401
        import weasyprint  # noqa: F401
    except ImportError:
        return "missing"
    except OSError:
        return "system-libs"
    return "ok"


def main():
    state = ready()
    if state == "ok":
        print("OK pdf-pro dependencies are installed")
        return 0
    if "--check" in sys.argv:
        print(f"MISSING dependencies ({state}). Run: python {Path(__file__).name}")
        return 1
    if state == "missing":
        if not REQ.is_file():
            print(f"ERROR: {REQ} not found")
            return 1
        cmd = [sys.executable, "-m", "pip", "install", "--disable-pip-version-check", "-r", str(REQ)]
        if subprocess.call(cmd) != 0:
            print("ERROR: pip install failed. In a restricted network, ask the user to install "
                  "requirements.txt manually.")
            return 1
        state = ready()
    if state == "ok":
        print("OK pdf-pro dependencies are installed")
        return 0
    print("ERROR: Python packages are installed but WeasyPrint's system libraries are missing.")
    print(SYSTEM_HELP.get(sys.platform, SYSTEM_HELP["linux"]))
    return 1


if __name__ == "__main__":
    sys.exit(main())
