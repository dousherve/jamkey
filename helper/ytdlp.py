"""yt-dlp, which gets the beats from YouTube, with the deno and the ffmpeg it takes: Homebrew's if they're there, or jamkey's own.

YouTube often changes, and then refuses an old yt-dlp. jamkey updates its own copy by itself. It never touches Homebrew's:
when YouTube refuses that one and there's a newer one, jamkey gets its own. install.sh runs this too.
"""
import contextlib
import fcntl
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
from pathlib import Path

import jam

APP = Path(__file__).resolve().parent.parent
ENV = Path(sys.prefix).resolve().parent  # what install.sh downloaded: python, venv, and maybe our copy
OWN = ENV / "yt-dlp"  # a link to our copy: a new one takes over at once, and only if it works
BREW = os.environ.get("JAMKEY_BREW", "/opt/homebrew/bin:/usr/local/bin")
PACKAGES = ("yt-dlp[default,pin-deno]", "imageio-ffmpeg==0.8.2")
DAY, HOUR = 86400, 3600
# What Live starts doesn't have Homebrew in its PATH.
os.environ["PATH"] = f"{OWN}/bin:{Path(sys.executable).parent}:{BREW}:" + os.environ.get("PATH", "/usr/bin:/bin")

refused = threading.Event()  # YouTube refused a beat


def run(*cmd, patience=60):
    return subprocess.run([str(c) for c in cmd], capture_output=True, text=True, check=True, timeout=patience).stdout.strip()


def version():
    """Of the yt-dlp we use. None if it doesn't run, or if deno or ffmpeg doesn't."""
    try:
        return [run(*cmd) for cmd in (("yt-dlp", "--ignore-config", "--version"), ("deno", "--version"), ("ffmpeg", "-version"))][0]
    except (OSError, subprocess.SubprocessError):
        return None


def latest():
    with urllib.request.urlopen("https://pypi.org/pypi/yt-dlp/json", timeout=20) as r:
        info = json.load(r)["info"]
    needs = re.search(r">=\s*3\.(\d+)", info["requires_python"] or "")
    # One day it won't run on the Python of older Macs any more: then there's nothing newer for them.
    return "0" if needs and int(needs[1]) > sys.version_info.minor else info["version"]


def older(a, b):
    a, b = (tuple(map(int, re.findall(r"\d+", v))) for v in (a, b))  # 2026.01.05 is also written 2026.1.5
    return a < b


@contextlib.contextmanager
def alone():
    """Not while install.sh does the same."""
    with open(ENV / "lock", "w") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        yield


def get():
    """Download our own copy."""
    with alone():
        new, link = Path(tempfile.mkdtemp(prefix="yt-dlp-", dir=ENV)), ENV / "new-link"
        try:
            run(sys.executable, "-m", "venv", "--without-pip", new, patience=120)
            run(sys.executable, "-m", "pip", "--isolated", "--python", new / "bin/python", "install", "-q", "--timeout", "20", "--retries", "2",
                "--disable-pip-version-check", "--no-cache-dir", "--only-binary", ":all:", *PACKAGES, patience=900)
            (new / "bin/ffmpeg").symlink_to(next(new.glob("lib/python*/site-packages/imageio_ffmpeg/binaries/ffmpeg-*")))
            for tool, how in (("yt-dlp", "--version"), ("deno", "--version"), ("ffmpeg", "-version")):
                run(new / "bin" / tool, how)
            link.unlink(missing_ok=True)
            link.symlink_to(new.name)
            link.replace(OWN)
        except BaseException:
            shutil.rmtree(new, ignore_errors=True)
            raise


def refresh(own):
    """Download our own copy if nothing here works, or if there's a newer one. own: even if it's Homebrew's that is old."""
    now = version()
    if not now or (own or OWN.exists()) and older(now, latest()):
        get()


def tidy():
    """Remove what isn't used any more. Only when the helper starts: a download may be running with the version before."""
    with alone():
        for old in ENV.glob("yt-dlp-*"):
            if old != OWN.resolve():
                shutil.rmtree(old, ignore_errors=True)
        for old in [*APP.glob("env-*"), APP / "python"]:  # install.sh may be making a newer one right now
            if old.exists() and old.stat().st_birthtime < ENV.stat().st_birthtime:
                shutil.rmtree(old, ignore_errors=True)


def watch():
    """Look for a newer one every day, and when YouTube refuses a beat."""
    if (APP / "venv").resolve() != Path(sys.prefix).resolve():
        return  # not the installed jamkey: a test
    tidy()
    looked, asked = ENV / "looked", float("-inf")
    while True:
        time.sleep(5)
        if jam.folder:  # the Mac has better things to do
            continue
        own = refused.is_set() and time.monotonic() - asked > HOUR
        if not own and looked.exists() and time.time() - looked.stat().st_mtime < DAY:
            continue
        if own:
            refused.clear()
            asked = time.monotonic()
        try:
            looked.touch()
            refresh(own)
        except Exception as e:
            print("yt-dlp:", repr(e), str(getattr(e, "stderr", ""))[-300:], file=sys.stderr, flush=True)


if __name__ == "__main__":  # install.sh
    try:
        refresh(own=True)
    except Exception as e:
        if not version():
            sys.exit(f"yt-dlp couldn't be downloaded: {getattr(e, 'stderr', '') or e}")
        sys.exit(3)  # it couldn't look for a newer one, but the one that's there works
    (ENV / "looked").touch()
    print(f"yt-dlp {version()} ({'jamkey' if OWN.exists() else 'Homebrew'})")
