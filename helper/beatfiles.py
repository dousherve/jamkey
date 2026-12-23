"""Keeps the beats jamkey downloads, for as long as the user wants. Only ever deletes files it saved itself."""
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path

import settings

INDEX = settings.FILE.with_name("downloads.json")  # [{path, saved, mtime}]
YT_DLP = os.environ.get("JAMKEY_YT_DLP", "yt-dlp")
GOOD = ("140/bestaudio",) * 3  # m4a, which Live can open
lock = threading.Lock()


def download(video, to, choices, run):
    """Returns the path of the audio, or None. YouTube sometimes refuses a download, then accepts it a moment later."""
    for n, formats in enumerate(choices):
        if run(YT_DLP, "-q", "--no-playlist", "-f", formats, "-o", f"{to}/{n}.%(ext)s", f"https://www.youtube.com/watch?v={video}") is not None:
            return next((str(p) for p in Path(to).glob(f"{n}.*")), None)


def quietly(*cmd):
    """Run a step that goes on when the beat is skipped."""
    try:
        return subprocess.run(cmd, stdin=subprocess.DEVNULL, capture_output=True, timeout=120, check=True).stdout
    except (OSError, subprocess.SubprocessError):
        return None


def load():
    try:
        return json.loads(INDEX.read_text())
    except (OSError, ValueError):
        return []


def store(files):
    tmp = INDEX.with_suffix(".tmp")
    tmp.write_text(json.dumps(files, ensure_ascii=False, indent=1))
    tmp.replace(INDEX)


def file_name(title, video, suffix):
    title = re.sub(r"[/:\\\s\x00-\x1f]+", " ", title).strip(" .")
    title = title.encode()[:180].decode(errors="ignore").strip()  # file names can't pass 255 bytes
    return f"{title} [{video}]{suffix}".strip()


def find(video):
    """A kept beat, or None."""
    try:
        return next((str(p) for p in settings.folder("beats").iterdir() if f"[{video}]" in p.name), None)
    except OSError:
        return None


def keep(path, video, title):
    """Move a downloaded beat to the user's folder."""
    try:
        folder = settings.folder("beats")
        folder.mkdir(parents=True, exist_ok=True)
        to = folder / file_name(title, video, Path(path).suffix)
        with lock:
            if to.exists():
                return
            shutil.move(path, to)
            store(load() + [{"path": str(to), "saved": time.time(), "mtime": to.stat().st_mtime}])
    except OSError as e:
        print("beats:", repr(e), file=sys.stderr, flush=True)
    tidy()


def tidy():
    """Delete the beats that have been kept long enough."""
    days = settings.option("keepDays")
    if not days:
        return  # forever; and "delete at once" is about the next downloads, not those already kept
    with lock:
        files, left = load(), []
        for f in files:
            path = Path(f["path"])
            try:
                if path.stat().st_mtime != f["mtime"]:
                    continue  # changed since: it's the user's now
                if time.time() - f["saved"] > days * 86400:
                    path.unlink()
                    continue
            except FileNotFoundError:
                if path.parent.exists():
                    continue  # moved, renamed or deleted by the user
            except OSError as e:
                print("beats:", repr(e), file=sys.stderr, flush=True)
            left.append(f)
        if left != files:
            store(left)
