"""Makes a small audio file of a beat from a jam, or of a passage of it, ready to send."""
import re
import subprocess
import tempfile
import wave
from pathlib import Path

import numpy as np

import beatfiles
import jamlog
import library
import settings
from lang import say


def folder():
    return settings.folder("jams") / "Shared"


def find(name):
    path = folder() / name
    if Path(name).name != name or not path.is_file():
        raise library.Missing(say("This file isn't there any more"))
    return path


def make(jam, video, start=None, end=None):
    """Returns the path of the new file."""
    title = next(b["title"] for b in jamlog.beats(jam) if b["id"] == video) or video
    title = beatfiles.file_name(title, video, "").removesuffix(f" [{video}]").strip() or video
    part = "" if start is None else f" {jamlog.clock(start)}-{jamlog.clock(end)}".replace(":", ".")
    name = re.sub(r"[/:]", "-", f" ({jam.name}{part}).m4a")
    to = folder() / (title.encode()[:250 - len(name.encode())].decode(errors="ignore").rstrip() + name)
    to.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="jamkey-") as tmp:
        wav, m4a = Path(tmp) / "a.wav", Path(tmp) / "a.m4a"
        with open(wav, "wb") as f:
            for chunk in library.audio(jam, video, start, end)[1]:
                f.write(chunk)
        with wave.open(str(wav)) as f:
            rate = f.getframerate()
        x = np.memmap(wav, "<i2", "r+", offset=44).reshape(-1, 2)
        if not len(x):
            raise library.Missing(say("There's nothing to hear there"))
        # Loud enough to be heard on a phone, and a soft end.
        gain = min(0.89 * 32767 / max(1, int(x.max()), -int(x.min())), 4)
        for i in range(0, len(x), rate * 60):
            x[i:i + rate * 60] = x[i:i + rate * 60] * gain
        n = min(round(rate * 0.15), len(x))
        x[-n:] = x[-n:] * np.linspace(1, 0, n)[:, None]
        x.flush()
        done = subprocess.run(["/usr/bin/afconvert", "-f", "m4af", "-d", "aac", "-b", "256000", str(wav), str(m4a)], capture_output=True)
        if done.returncode:
            raise OSError(f"can't make the file: {done.stderr.decode()[-200:]}")
        half = to.with_name(f".{video}.tmp")
        half.write_bytes(m4a.read_bytes())
        half.replace(to)
    return to
