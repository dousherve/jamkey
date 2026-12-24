"""Saves the beats you recorded over in the jam's own folder, one download at a time."""
import os
import shutil
import sys
import tempfile
import time
from collections import Counter
from pathlib import Path

import beatfiles
import jam
import jamlog
import settings

ENOUGH = float(os.environ.get("JAMKEY_ENOUGH", 10))  # seconds a beat must have played: skipping through beats downloads nothing
tried = set()


def recent():
    """The jams of the last day, the latest first, in case Live was closed before their beats were saved."""
    logs = []
    try:
        for log in settings.folder("jams").glob("*/log.jsonl"):
            try:
                logs.append((log.stat().st_mtime, log.parent))
            except OSError:  # just moved
                pass
    except OSError:
        pass
    return [folder for at, folder in sorted(logs, reverse=True) if time.time() - at < 86400]


def missing(folder):
    """The beats of this jam that still have to be saved: [(id, title)]"""
    played, titles = Counter(), {}
    for b in jamlog.beats(folder):
        if not b["title"]:
            continue  # not a beat, just another video
        played[b["id"]] += sum(s["end"] - s["start"] for s in b["spans"])
        titles[b["id"]] = b["title"]
    saved = {e["id"] for e in jamlog.read(folder) if e["event"] == "audio"}
    return [(i, titles[i]) for i, seconds in played.items() if seconds >= ENOUGH and i not in saved and (folder, i) not in tried]


def save(folder, video, title):
    tried.add((folder, video))
    with tempfile.TemporaryDirectory(prefix="jamkey-") as tmp:
        kept = beatfiles.find(video)
        path = kept or beatfiles.best(video, tmp)
        if not path:
            print("jam beats: couldn't download", video, file=sys.stderr, flush=True)
            return  # tried again the next time Live opens
        with jamlog.changing:
            if not folder.exists() or any(e["event"] == "deleted" and e["id"] == video for e in jamlog.read(folder)):
                return  # deleted meanwhile
            put(folder, video, title, path, shutil.copyfile if kept else shutil.move)


def put(folder, video, title, path, move):
    to = folder / "Prods" / beatfiles.file_name(title, video, Path(path).suffix)
    to.parent.mkdir(exist_ok=True)
    half = to.with_name(f".{video}.part")
    try:
        move(path, half)
        half.replace(to)
    finally:
        half.unlink(missing_ok=True)
    jamlog.add(folder, "audio", id=video, file=f"Prods/{to.name}")


def watch():
    todo = recent()
    while True:
        now = jam.folder
        if now and now not in todo:
            todo.append(now)
        for folder in list(todo):
            try:
                left = missing(folder) if settings.option("jamBeats") else []
            except Exception as e:  # one odd jam doesn't stop the others
                print("jam beats:", folder.name, repr(e), file=sys.stderr, flush=True)
                left = []
            for video, title in left:
                try:
                    save(folder, video, title)
                except OSError as e:  # the jam was moved, or the disk is full
                    print("jam beats:", repr(e), file=sys.stderr, flush=True)
            if not left and folder != now:
                todo.remove(folder)
        time.sleep(3)
