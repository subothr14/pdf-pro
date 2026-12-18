#!/usr/bin/env python3
"""setup.py - get pdf-pro ready to make PDFs.

1. Creates a private Python environment for pdf-pro (your other Python packages are untouched).
2. Installs ONLY the pinned packages in ../requirements.txt into it (WeasyPrint, Markdown).
3. Checks WeasyPrint's text engine (Pango). With --system it also installs Pango:
   Homebrew on macOS, your package manager on Linux (sudo), MSYS2 on Windows (into C:\\msys64).
4. Builds a test PDF from examples/report.md to prove it works.

Usage: python setup.py [--check] [--system]
Exit codes: 0 ready, 1 error, 2 system libraries (Pango) missing, 3 Python too old.
"""
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKILL = HERE.parent
REQ = SKILL / "requirements.txt"
EXAMPLE = SKILL / "examples" / "report.md"
MIN_PY = (3, 11)
MSYS2_URL = "https://github.com/msys2/msys2-installer/releases/download/nightly-x86_64/msys2-base-x86_64-latest.tar.xz"

try:
    sys.stdout.reconfigure(errors="replace")
except (AttributeError, ValueError):
    pass

sys.path.insert(0, str(HERE))
from make_pdf import prepare_libraries, venv_dir, venv_python  # noqa: E402


def say(msg):
    print(msg, flush=True)


def run(cmd, **kw):
    return subprocess.call([str(c) for c in cmd], **kw)


def pins():
    out = {}
    for line in REQ.read_text(encoding="utf-8").splitlines():
        if "==" in line:
            name, ver = line.split("#")[0].strip().split("==")
            out[name.lower()] = ver.strip()
    return out


def installed_versions(py):
    code = ("import importlib.metadata as m\n"
            "for n in %r:\n"
            "    try: print(n, m.version(n))\n"
            "    except m.PackageNotFoundError: print(n, '-')" % (list(pins()),))
    try:
        out = subprocess.run([str(py), "-I", "-c", code], capture_output=True, text=True, timeout=60).stdout
    except (OSError, subprocess.SubprocessError):
        return {}
    return dict(line.split(" ", 1) for line in out.splitlines() if " " in line)


def packages_ok(py):
    return py is not None and installed_versions(py) == pins()


def libs_ok(py):
    """True if WeasyPrint loads its system libraries inside the private environment."""
    env = dict(os.environ)
    code = "import sys; sys.path.insert(0, %r); import make_pdf; make_pdf.prepare_libraries(); import weasyprint" % str(HERE)
    r = subprocess.run([str(py), "-I", "-c", code], capture_output=True, text=True, env=env, timeout=120)
    return r.returncode == 0


def make_env():
    vdir = venv_dir()
    say(f"Setting up pdf-pro's private Python environment in {vdir} ...")
    if vdir.exists():
        shutil.rmtree(vdir, ignore_errors=True)
    vdir.parent.mkdir(parents=True, exist_ok=True)
    r = subprocess.run([sys.executable, "-m", "venv", str(vdir)], capture_output=True, text=True)
    if r.returncode != 0:
        shutil.rmtree(vdir, ignore_errors=True)
        say("ERROR: could not create a Python virtual environment.")
        if "ensurepip" in (r.stdout + r.stderr):
            say("Debian/Ubuntu: run `sudo apt install python3-venv`, then run setup again.")
        else:
            say((r.stderr or r.stdout).strip()[-800:])
        return None
    py = venv_python()
    say("Installing WeasyPrint and Markdown (pinned versions) ...")
    cmd = [py, "-m", "pip", "install", "--disable-pip-version-check", "--no-input", "-q", "-r", REQ]
    if run(cmd) != 0:
        shutil.rmtree(vdir, ignore_errors=True)
        say("ERROR: pip install failed (no internet or a blocked network?). Run setup again when online.")
        return None
    return py


# ---------- system libraries (Pango) ----------

def linux_command():
    pms = [
        ("apt-get", ["apt-get", "install", "-y", "python3-venv", "libpango-1.0-0", "libpangoft2-1.0-0"]),
        ("dnf", ["dnf", "install", "-y", "pango"]),
        ("yum", ["yum", "install", "-y", "pango"]),
        ("pacman", ["pacman", "-S", "--needed", "--noconfirm", "pango"]),
        ("zypper", ["zypper", "--non-interactive", "install", "libpango-1_0-0"]),
        ("apk", ["apk", "add", "pango"]),
    ]
    for pm, cmd in pms:
        if shutil.which(pm):
            if hasattr(os, "geteuid") and os.geteuid() != 0 and shutil.which("sudo"):
                cmd = ["sudo"] + cmd
            return cmd
    return None


def msys2_root():
    return Path(os.environ.get("PDF_PRO_MSYS2") or r"C:\msys64")


def manual_help():
    if sys.platform == "win32":
        return ("Windows: pdf-pro can install Pango for you with MSYS2 (about 45 MB download, into C:\\msys64):\n"
                f"  python \"{HERE / 'setup.py'}\" --system\n"
                "Or by hand: install MSYS2 from https://www.msys2.org, then in its UCRT64 terminal run\n"
                "  pacman -S mingw-w64-ucrt-x86_64-pango")
    if sys.platform == "darwin":
        return "macOS: run `brew install pango` (Homebrew: https://brew.sh)."
    cmd = linux_command()
    return "Linux: run `" + (" ".join(cmd) if cmd else "your package manager to install pango") + "`."


def download(url, dest):
    say(f"Downloading {url.rsplit('/', 1)[-1]} ...")
    with urllib.request.urlopen(url, timeout=60) as r, open(dest, "wb") as f:
        total = int(r.headers.get("Content-Length") or 0)
        done, step = 0, 10
        while chunk := r.read(1 << 20):
            f.write(chunk)
            done += len(chunk)
            if total and done * 100 // total >= step:
                say(f"  {step}%")
                step += 10


def install_pango_windows():
    root = msys2_root()
    bash = root / "usr" / "bin" / "bash.exe"
    if not bash.exists():
        tmp = Path(tempfile.mkdtemp(prefix="pdf-pro-"))
        try:
            archive = tmp / "msys2-base.tar.xz"
            download(MSYS2_URL, archive)
            say(f"Unpacking MSYS2 into {root} ...")
            unpack = tmp / "x"
            with tarfile.open(archive) as t:
                kw = {"filter": "data"} if hasattr(tarfile, "data_filter") else {}
                t.extractall(unpack, **kw)
            src = unpack / "msys64"
            root.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(src), str(root))
            (root / ".pdf-pro-installed").write_text("Installed by pdf-pro setup.py\n", encoding="utf-8")
        except (OSError, tarfile.TarError, urllib.error.URLError) as e:
            say(f"ERROR: could not install MSYS2: {e}")
            return False
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    say("Installing Pango with MSYS2 pacman (first run sets up MSYS2, this can take a few minutes) ...")
    env = dict(os.environ, MSYSTEM="UCRT64", CHERE_INVOKING="1")
    script = ("pacman -Sy --noconfirm --needed mingw-w64-ucrt-x86_64-pango && "
              "rm -f /var/cache/pacman/pkg/*")
    return run([bash, "-lc", script], env=env) == 0


def install_system():
    if sys.platform == "win32":
        return install_pango_windows()
    if sys.platform == "darwin":
        brew = shutil.which("brew") or next((b for b in ("/opt/homebrew/bin/brew", "/usr/local/bin/brew")
                                             if os.path.exists(b)), None)
        if not brew:
            say("Homebrew not found. Install it from https://brew.sh, then run: brew install pango")
            return False
        say("Installing Pango with Homebrew ...")
        return run([brew, "install", "pango"]) == 0
    cmd = linux_command()
    if not cmd:
        say("No supported package manager found. Install Pango (libpango) yourself.")
        return False
    say("Running: " + " ".join(cmd))
    if run(cmd) == 0:
        return True
    if "apt-get" in cmd:
        run(cmd[: cmd.index("apt-get") + 1] + ["update"])
        return run(cmd) == 0
    return False


def test_pdf(py):
    out = Path(tempfile.gettempdir()) / "pdf-pro-check.pdf"
    r = subprocess.run([str(py), str(HERE / "make_pdf.py"), str(EXAMPLE), "-o", str(out)],
                       capture_output=True, text=True)
    line = (r.stdout + r.stderr).strip().splitlines()
    say("Test PDF: " + (line[-1] if line else "no output"))
    try:
        out.unlink()
    except OSError:
        pass
    return r.returncode == 0 and r.stdout.startswith("OK")


def main():
    check = "--check" in sys.argv
    system = "--system" in sys.argv
    if sys.version_info < MIN_PY:
        say(f"ERROR: pdf-pro needs Python 3.11 or newer; this is {sys.version.split()[0]}. "
            "Get it from https://www.python.org/downloads/")
        return 3
    prepare_libraries()
    py = venv_python()
    if not packages_ok(py):
        if check:
            say("MISSING Python packages. Run: python " + str(HERE / "setup.py"))
            return 1
        py = make_env()
        if py is None:
            return 1
    if not libs_ok(py):
        if check or not system:
            say("MISSING WeasyPrint's system libraries (Pango).")
            say(manual_help())
            return 2
        if not install_system() or not libs_ok(py):
            say("ERROR: Pango is still not available.")
            say(manual_help())
            return 2
    if check:
        say(f"OK pdf-pro is ready (environment: {venv_dir()})")
        return 0
    if not test_pdf(py):
        say("ERROR: the test PDF failed. See the message above.")
        return 1
    say(f"OK pdf-pro is ready (environment: {venv_dir()})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
