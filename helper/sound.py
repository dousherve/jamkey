"""Reads the recordings of a jam: samples, loudness, where somebody sings, and where the beat really is."""
import fcntl
import math
import os
import struct
import subprocess
import sys
from pathlib import Path

import numpy as np

import jamlog

BLOCK = 0.05  # seconds per loudness value
LOUD = -36  # dB: singing, in any room
HOLE = 65536  # bytes: holes in a file begin and end on a multiple of this, which suits every disk
PATIENCE = 900  # seconds to convert a file: an hour of sound takes less than a minute


def pcm(raw, channels):
    """24-bit samples -> floats, one column per channel."""
    raw = np.frombuffer(raw, np.uint8).reshape(-1, 3)
    padded = np.zeros((len(raw), 4), np.uint8)
    padded[:, 1:] = raw
    return (padded.view("<i4")[:, 0] / 2**31).astype(np.float32).reshape(-1, channels)


class Sound:
    """voice or heard, from start to end, whatever the number of files."""

    def __init__(self, folder, kind):
        self.channels = 1 if kind == "voice" else 2
        events = jamlog.read(folder)
        self.rate = next(e["rate"] for e in events if e["event"] == "start")
        self.parts = []  # (first frame, path, frames)
        for e in events:
            if e["event"] == "files" and e.get(kind):
                path = Path(folder) / e[kind]
                if path.exists():
                    self.parts.append((e["frame"], path, (path.stat().st_size - 44) // (3 * self.channels)))
        self.frames = max((first + n for first, _, n in self.parts), default=0)

    def raw(self, a, b):
        """The samples from frame a to b, as bytes. Silence where there's nothing."""
        size = 3 * self.channels
        out = bytearray((b - a) * size)
        for first, path, n in self.parts:
            i, j = max(a, first), min(b, first + n)
            if i < j:
                with open(path, "rb") as f:
                    f.seek(44 + (i - first) * size)
                    data = f.read((j - i) * size)
                out[(i - a) * size:(i - a) * size + len(data)] = data
        return bytes(out)

    def read(self, a, b):
        return pcm(self.raw(a, b), self.channels)

    def erase(self, pieces):
        """Silence for good between these frames: [(a, b)]. The files stay as long as they were: the times in the log depend on it."""
        size = 3 * self.channels
        for first, path, n in self.parts:
            with open(path, "r+b") as f:
                for a, b in pieces:
                    i, j = max(a, first), min(b, first + n)
                    if i < j:
                        zero(f, 44 + (i - first) * size, 44 + (j - first) * size)
                f.flush()
                os.fsync(f.fileno())


def zero(f, a, b):
    """Zeros from byte a to b of a file. In the middle it's a hole, if the disk can make one: that gives the room back."""
    i, j = math.ceil(a / HOLE) * HOLE, b // HOLE * HOLE
    if i < j:
        try:
            fcntl.fcntl(f, 99, struct.pack("IIqq", 0, 0, i, j - i))  # F_PUNCHHOLE
        except OSError:
            i = j = b
    else:
        i = j = b
    for p, q in ((a, i), (j, b)):
        f.seek(p)
        for k in range(p, q, 1 << 20):
            f.write(bytes(min(q - k, 1 << 20)))


def loudness(folder):
    """Peak of what was heard and level of the voice, for every BLOCK. Kept in the jam's folder: it takes a while."""
    folder = Path(folder)
    voice, heard = Sound(folder, "voice"), Sound(folder, "heard")
    cache = folder / ".loudness.npz"
    try:
        with np.load(cache) as saved:
            if saved["frames"] == voice.frames:
                out = saved["heard"], saved["voice"]
                if hush(folder, *out):
                    keep(cache, voice.frames, *out)
                return out
    except Exception:  # not there, or cut short
        pass
    step = round(voice.rate * BLOCK)
    out = []
    for sound, measure in ((heard, lambda x: np.abs(x).max(1)), (voice, lambda x: np.sqrt((x**2).mean(1)))):
        values = []
        for a in range(0, voice.frames, step * 1200):  # a minute at a time
            n = min(1200, (voice.frames - a) // step)
            if n:
                values.append(measure(sound.read(a, a + n * step).mean(1).reshape(n, step)))
        out.append(np.concatenate(values).astype(np.float32) if values else np.zeros(0, np.float32))
    hush(folder, *out)
    keep(cache, voice.frames, *out)
    return out


def keep(cache, frames, heard, voice):
    try:
        tmp = cache.with_name(f".loudness {os.getpid()}.tmp")
        with open(tmp, "wb") as f:
            np.savez(f, frames=frames, heard=heard, voice=voice)
        tmp.replace(cache)
    except OSError:
        pass


def hush(folder, heard, voice):
    """Nothing is left of the deleted beats, except how loud the room was. True if there was more.

    The zeros in the recording aren't this room's silence: with them, loud() would find other singing on the other beats.
    """
    rooms = {e["id"]: e.get("room") for e in jamlog.read(folder) if e["event"] == "deleted"}
    changed = False
    for b in jamlog.beats(folder, deleted=True) if rooms else []:
        for s in b["spans"]:
            some = slice(math.ceil(s["start"] / BLOCK), int(s["end"] / BLOCK))
            for values, level in ((heard, 0), (voice, np.float32(rooms[b["id"]] or 0))):
                changed = changed or bool((values[some] != level).any())
                values[some] = level
    return changed


def room(voice):
    """A level to put in the place of a deleted beat: loud() finds the same room as before, and nothing there."""
    return min(float(np.percentile(voice, 10, method="lower")), 10 ** ((LOUD - 0.1) / 20)) if len(voice) else 0.0


def loud(voice):
    """For every BLOCK, how many dB it is above this room's silence. 0: silence."""
    level = 20 * np.log10(np.maximum(voice, 1e-6))
    return np.maximum(level - np.clip(np.percentile(level, 10, method="lower") + 14, -52, LOUD), 0)


def singing(voice, gap=2.0, pad=0.5, least=0.4):
    """Where there's voice, from its loudness: [(start, end)] in seconds. Joins what's less than a gap apart."""
    if not len(voice):
        return []
    phrases = []
    for i in np.flatnonzero(loud(voice)):
        start, end = i * BLOCK, (i + 1) * BLOCK
        if phrases and start - phrases[-1][1] <= gap:
            phrases[-1][1] = end
            phrases[-1][2] += 1
        else:
            phrases.append([start, end, 1])
    # A cough or a knock isn't a phrase.
    return [(max(0, a - pad), min(len(voice) * BLOCK, b + pad)) for a, b, n in phrases if n * BLOCK >= least]


def convert(*cmd):
    """Run ffmpeg or afconvert."""
    try:
        done = subprocess.run(cmd, stdin=subprocess.DEVNULL, capture_output=True, timeout=PATIENCE)
    except subprocess.TimeoutExpired:
        raise OSError(f"{cmd[0]}: no answer")
    if done.returncode:
        raise OSError(f"{cmd[0]}: {done.stderr.decode(errors='replace')[-200:]}")


def to_wav(path, to, rate):
    """Decode a beat the way Live does, so that both agree on where it starts."""
    convert("/usr/bin/afconvert", "-f", "WAVE", "-d", f"LEI24@{rate}", "-c", "2", str(path), str(to))


def wav_samples(path):
    """The samples of a 24-bit stereo WAV that afconvert wrote, mixed to mono."""
    data = Path(path).read_bytes()
    at = data.index(b"data", 12)
    size = int.from_bytes(data[at + 4:at + 8], "little")
    return pcm(data[at + 8:at + 8 + size - size % 6], 2).mean(1)


def shift(beat, heard, rate, start, end, position, reach=0.35, window=8.0):
    """How far (seconds) the beat really was from where Chrome said, from what was heard. None if it can't be told."""
    found = []
    n, r = round(window * rate), round(reach * rate)
    for at in np.linspace(start, max(start, end - window), 5):
        x = heard.read(round(at * rate), round(at * rate) + n).mean(1)
        a = round((position + at - start) * rate) - r
        y = np.zeros(n + 2 * r, np.float32)
        i, j = max(0, a), min(len(beat), a + len(y))
        if i < j:
            y[i - a:j - a] = beat[i:j]
        # Differences rather than samples: attacks line up better than bass notes.
        x, y = np.diff(x, prepend=0), np.diff(y, prepend=0)
        size = 1 << (len(x) + len(y)).bit_length()
        match = np.fft.irfft(np.fft.rfft(y, size) * np.conj(np.fft.rfft(x, size)), size)[:2 * r + 1]
        energy = np.concatenate([[0], np.cumsum(y.astype(np.float64)**2)])
        scale = np.sqrt(np.maximum(energy[n:n + 2 * r + 1] - energy[:2 * r + 1], 1e-12) * max((x.astype(np.float64)**2).sum(), 1e-12))
        score = match / scale
        best = int(np.argmax(score))
        if score[best] > 0.3:
            found.append(((best - r) / rate, float(score[best])))
    if not found:
        return None
    middle = float(np.median([s for s, _ in found]))
    return middle if sum(abs(s - middle) < 0.005 for s, _ in found) * 2 > len(found) else None


if __name__ == "__main__":  # started at the end of a jam, so that the Jams page doesn't have to wait
    loudness(sys.argv[1])
