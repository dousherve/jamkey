"""Keeps the beats jamkey downloads, for as long as the user wants. Only ever deletes files it saved itself.

Those downloaded to find their key are in downloads.json, and deleted after a while. Those the user asked for aren't.
"""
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
import sound
import ytdlp

INDEX = settings.FILE.with_name("downloads.json")  # [{path, saved, mtime}]
YT_DLP = os.environ.get("JAMKEY_YT_DLP", "yt-dlp")
BEST = ("bestaudio",) * 3  # usually Opus: it goes up to 20 kHz, where the m4a stops at 16
LIGHT = ("140/bestaudio",) * 3  # that .m4a: ten times smaller than a WAV
WAV = {
    "medium": ("-ar", "44100", "-c:a", "pcm_s16le", "-dither_method", "triangular"),  # like most WAVs of beats
    "highest": ("-ar", "48000", "-c:a", "pcm_f32le"),  # as YouTube has it: its usual sample rate, and floats, since many beats go over 0 dB once decoded
}
lock = threading.Lock()


def download(video, to, choices, run):
    """Returns the path of the audio, or None. YouTube sometimes refuses a download, then accepts it a moment later."""
    for n, formats in enumerate(choices):
        if run(YT_DLP, "--ignore-config", "-q", "--no-playlist", "-f", formats, "-o", f"{to}/{n}.%(ext)s", f"https://www.youtube.com/watch?v={video}") is not None:
            return next((str(p) for p in Path(to).glob(f"{n}.*")), None)
    ytdlp.refused.set()  # maybe it's too old


def best(video, to):
    """A beat for the user: the best sound YouTube has, as a WAV of the quality they chose. Returns its path, or None if it couldn't be downloaded."""
    path = download(video, to, BEST, quietly)
    if not path:
        return None
    wav = f"{to}/best.wav"
    sound.convert("ffmpeg", "-v", "error", "-y", "-i", path, "-vn", "-map_metadata", "-1", "-bitexact", *WAV[settings.option("quality")], wav)
    return wav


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


def clean(name):
    """A name for a file or a folder. It may be empty."""
    name = re.sub(r"[/:\\\s\x00-\x1f\x7f-\x9f]+", " ", name).strip(" .")
    return name.encode(errors="ignore")[:180].decode(errors="ignore").strip(" .")  # file names can't pass 255 bytes


def file_name(title, video, suffix):
    return f"{clean(title)} [{video}]{suffix}".strip()


def find(video):
    """A kept beat, or None. Only a WAV counts: an .m4a was only kept to find its key."""
    try:
        return next((str(p) for p in settings.folder("beats").iterdir() if f"[{video}]" in p.name and p.name[0] != "." and p.suffix.lower() == ".wav"), None)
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
            half = to.with_name(f".{video}{to.suffix}.part")  # not save()'s: both may be at it
            try:
                shutil.move(path, half)
                half.replace(to)
            finally:
                half.unlink(missing_ok=True)
            store(load() + [{"path": str(to), "saved": time.time(), "mtime": to.stat().st_mtime}])
    except OSError as e:
        print("beats:", repr(e), file=sys.stderr, flush=True)
    tidy()


def save(path, video, title):
    """Copy a beat the user asked for to their folder, for good. Returns its path there."""
    folder = settings.folder("beats")
    folder.mkdir(parents=True, exist_ok=True)
    half, to = folder / f".{video}.part", folder / file_name(title, video, Path(path).suffix)
    try:
        shutil.copyfile(path, half)
        half.replace(to)
    finally:
        half.unlink(missing_ok=True)
    return claim(video)


def claim(video):
    """If this beat is in the user's folder, it's theirs from now on: tidy() leaves it alone. Returns its path, or None."""
    with lock:
        path, files = find(video), load()
        if path and any(f["path"] == path for f in files):
            store([f for f in files if f["path"] != path])
        return path


def saved(video):
    """This beat's path in the user's folder, if it's there for good."""
    path = find(video)
    return None if path and any(f["path"] == path for f in load()) else path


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
                if path.with_name(path.name + ".asd").exists():
                    continue  # Live writes this beside a sample it uses: a set may need it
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
