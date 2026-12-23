"""Writes down what was sung on each beat once a jam is over, on this Mac (see transcribe.swift)."""
import json
import os
import subprocess
import sys
import tempfile
import threading
import time
import wave
from pathlib import Path

import numpy as np

import jam
import jamlog
import settings
import sound

TOOL = Path(os.environ.get("JAMKEY_TRANSCRIBE", Path(__file__).resolve().parent.parent / "transcribe"))
LANGUAGES = {"fr": "fr-FR", "en": "en-US", "es": "es-ES", "de": "de-DE", "it": "it-IT", "pt": "pt-PT"}
BATCH = 600  # seconds of singing at a time
REST = 1.0  # seconds of silence between two phrases

lock = threading.Lock()
known = {}  # lyrics.json files already read
tried = set()


def wanted():
    """The language to write in, or None: turned off, or this macOS is too old."""
    return settings.option("lyrics") if TOOL.exists() else None


def read(folder):
    """What was written for this jam, or None."""
    path = folder / "lyrics.json"
    try:
        changed = path.stat().st_mtime_ns
        with lock:
            if known.get(path, (None,))[0] != changed:
                known[path] = (changed, json.loads(path.read_text()))
            return known[path][1]
    except (OSError, ValueError):
        return None


def written(folder):
    """The lines in the language you want, or None if they're still to be written."""
    saved = read(folder)
    return saved["lines"] if saved and saved["language"] == wanted() else None


def phrases(folder, voice):
    """Where somebody sang on a beat. What you say between two beats isn't lyrics."""
    beats = [(s["start"], s["end"]) for b in jamlog.beats(folder) if b["title"] for s in b["spans"]]
    found = [(max(a, x), min(b, y)) for a, b in sound.singing(voice) for x, y in beats]
    return sorted((a, b) for a, b in found if b - a > 0.4)


def transcribe(recording, some, language):
    """[(start, end, word)] in seconds of the jam. None if a new recording started meanwhile."""
    rate, at, places = recording.rate, 0.0, []
    with tempfile.TemporaryDirectory(prefix="jamkey-") as tmp:
        path = Path(tmp) / "voice.wav"
        with wave.open(str(path), "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(rate)
            for a, b in some:
                x = recording.read(round(a * rate), round(b * rate))[:, 0]
                x = x * min(0.5 / max(float(np.abs(x).max()), 1e-6), 30)  # as easy to hear whoever is far from the mic
                w.writeframes((x * 32767).astype("<i2").tobytes() + bytes(2 * round(REST * rate)))
                places.append((at, a, b))
                at += len(x) / rate + REST
        with subprocess.Popen([str(TOOL), LANGUAGES[language], str(path)], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) as p:
            while True:
                try:
                    out, err = p.communicate(timeout=0.5)
                    break
                except subprocess.TimeoutExpired:
                    if jam.folder:  # the Mac has better things to do
                        p.kill()
                        return None
    if p.returncode:
        raise OSError(f"transcribe: {err.strip()[-300:]}")
    words = []
    for start, end, word in map(json.loads, out.splitlines()):
        place, a, b = next(p for p in reversed(places) if p[0] <= end - 0.01 or p is places[0])  # a word begins with the silence before it
        words.append((min(b, max(a, a + start - place)), min(b, a + end - place), word))
    return words


def lines(words, loud):
    """Words -> [[start, end, text]], cut where the singer breathes."""
    out = []
    for start, end, word in words:
        # The silence before a word counts as the word: find where it really starts.
        i, j = round(start / sound.BLOCK), round(end / sound.BLOCK)
        quiet = pause = 0
        for k in range(i, min(j, len(loud))):
            quiet = 0 if loud[k] else quiet + 1
            if quiet * sound.BLOCK >= 0.25 and k + 1 < j:
                pause, start = quiet * sound.BLOCK, (k + 1) * sound.BLOCK
        text = out[-1][2] if out else ""
        count = len(text.split())
        if not out or pause >= 0.35 or start - out[-1][1] > 0.35 or (text[-1:] in ".?!…" and count > 2) or (text[-1:] == "," and count > 7) or count > 13:
            out.append([start, end, word.strip()])
        else:
            out[-1][1:] = [end, text + word if word[:1].isspace() or not word[:1].isalnum() else f"{text} {word}"]
    return [[round(a, 2), round(b, 2), text] for a, b, text in out if any(c.isalnum() for c in text)]


def write(folder, language):
    recording = sound.Sound(folder, "voice")
    voice = sound.loudness(folder)[1]
    words, some, long = [], [], 0
    left = phrases(folder, voice)
    while left:
        some, long = [], 0
        while left and long < BATCH:
            some.append(left.pop(0))
            long += some[-1][1] - some[-1][0]
        more = transcribe(recording, some, language)
        if more is None:
            return
        words += more
    save(folder, language, lines(words, sound.loud(voice)))


def save(folder, language, found):
    tmp = folder / "lyrics.tmp"
    tmp.write_text(json.dumps({"language": language, "lines": found}, ensure_ascii=False, indent=0))
    # lyrics.txt, for people.
    text = []
    for b in jamlog.beats(folder):
        mine = [x for x in with_singers(folder, found) for s in b["spans"] if s["start"] <= x["at"] < s["end"]]
        if b["title"] and mine:
            text += [b["title"], f"https://youtu.be/{b['id']}", ""]
            for i, x in enumerate(mine):
                if x["singer"] and (not i or mine[i - 1]["singer"] != x["singer"]):
                    text.append(f"{x['singer']}:")
                text.append(f"{jamlog.clock(x['at'])}  {x['text']}")
            text.append("")
    (folder / "lyrics.txt").write_text("\n".join(text))
    tmp.replace(folder / "lyrics.json")


def with_singers(folder, found):
    turns = jamlog.singers(folder)
    return [{"at": a, "end": b, "text": text, "singer": next((who for x, y, who in turns if x <= (a + b) / 2 < y), None)} for a, b, text in found]


def todo(language):
    """The jams without lyrics, the latest first."""
    logs = [log for log in settings.folder("jams").glob("*/log.jsonl") if log.parent != jam.folder and (log.parent, language) not in tried]
    return [f for f in (log.parent for log in sorted(logs, key=lambda log: -log.stat().st_mtime)) if written(f) is None]


def watch():
    while True:
        try:
            language = wanted()
            if language and not jam.folder:
                for folder in todo(language)[:1]:
                    try:
                        write(folder, language)
                    except (OSError, ValueError, KeyError, StopIteration) as e:
                        print("lyrics:", folder.name, repr(e), file=sys.stderr, flush=True)
                    if not jam.folder:
                        tried.add((folder, language))  # once: if it failed, the next start of Live tries again
        except OSError as e:  # the disk was unplugged
            print("lyrics:", repr(e), file=sys.stderr, flush=True)
        time.sleep(2)
