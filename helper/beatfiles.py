"""Keeps the beats jamkey downloads, for as long as the user wants. Only ever deletes files it saved itself."""
import json
import re
import shutil
import sys
import threading
import time
from pathlib import Path

import settings

INDEX = settings.FILE.with_name("downloads.json")  # [{path, saved, mtime}]
lock = threading.Lock()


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
    days = settings.keep_days()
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
