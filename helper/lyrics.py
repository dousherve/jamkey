"""Writes down what was sung on each beat once a jam is over, on this Mac (see transcribe.swift)."""
import json
import os
import platform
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
LONGEST = 90  # seconds of singing without a cut
REST = 1.0  # seconds of silence between two phrases
PATIENCE = 900  # seconds: the first time, macOS downloads the language
BREATH = 0.35  # a silence this long ends a line
WORDS = 12  # in a line

lock = threading.Lock()
known = {}  # lyrics.json files already read
tried = {}  # (jam, language): whether it worked


def lack():
    """What this Mac lacks to write lyrics: "mac", a newer one (Apple's transcriber takes macOS 26 and an Apple chip), "tools", those that compile ours, or None."""
    if TOOL.exists():
        return None
    return "tools" if platform.machine() == "arm64" and int(platform.mac_ver()[0].split(".")[0]) >= 26 else "mac"


def wanted():
    """The language to write in, or None: turned off, or this Mac can't."""
    return settings.option("lyrics") if TOOL.exists() else None


def read(folder):
    """What was written for this jam, or None."""
    path = folder / "lyrics.json"
    try:
        changed = path.stat().st_mtime_ns
        with lock:
            if known.get(path, (None,))[0] != changed:
                saved = json.loads(path.read_text())
                known[path] = (changed, {"language": saved["language"], "lines": [(float(a), float(b), str(text)) for a, b, text in saved["lines"]]})
            return known[path][1]
    except (OSError, ValueError, KeyError, TypeError):
        return None


def written(folder, language):
    saved = read(folder)
    return bool(saved) and saved["language"] == language


def view(folder):
    """What the page shows: (lines, state). In the language before, until the new one is written."""
    if not settings.option("lyrics"):
        return [], None
    saved, language = read(folder), wanted()
    state = None if not language or written(folder, language) else {None: "writing", False: "failed"}.get(tried.get((folder, language)))
    return saved["lines"] if saved else [], state


def phrases(folder, voice):
    """Where somebody sang on a beat, in pieces that aren't too long. What you say between two beats isn't lyrics, nor with every mic off."""
    beats = []
    for a, b in sorted((s["start"], s["end"]) for b in jamlog.beats(folder) if b["title"] for s in b["spans"]):
        if beats and a - beats[-1][1] < 0.1:  # you jumped in the beat, maybe in the middle of a word
            beats[-1][1] = max(b, beats[-1][1])
        else:
            beats.append([a, b])
    turns = []
    for a, b, who in jamlog.singers(folder):
        if who == "":
            continue
        if turns and turns[-1][1] == a:  # from one singer to the other, maybe in the middle of a phrase
            turns[-1][1] = b
        else:
            turns.append([a, b])
    left = [(max(a, x, i), min(b, y, j)) for a, b in sound.singing(voice) for x, y in beats for i, j in turns]
    left = sorted(((a, b) for a, b in left if b - a > 0.4), reverse=True)
    out = []
    while left:
        a, b = left.pop()
        if b - a > LONGEST:  # cut it where it's the quietest
            i, j = round((a + LONGEST / 2) / sound.BLOCK), round((a + LONGEST) / sound.BLOCK)
            cut = (i + int(np.argmin(np.convolve(voice[i:j], np.ones(5), "same")))) * sound.BLOCK
            left.append((cut, b))
            b = cut
        out.append((float(a), float(b)))
    return out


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
            until = time.monotonic() + PATIENCE
            while True:
                try:
                    out, err = p.communicate(timeout=0.5)
                    break
                except subprocess.TimeoutExpired:
                    if jam.folder:  # the Mac has better things to do
                        p.kill()
                        return None
                    if time.monotonic() > until:
                        p.kill()
                        raise OSError("transcribe: no answer")
    if p.returncode:
        raise OSError(f"transcribe: {err.strip()[-300:]}")
    words = []
    for start, end, word in map(json.loads, out.splitlines()):
        place, a, b = next(p for p in reversed(places) if p[0] <= end - 0.01 or p is places[0])  # a word begins with the silence before it
        words.append((min(b, max(a, a + start - place)), min(b, a + end - place), word))
    return words


def heard(start, end, loud):
    """Where a word really is: the silences around it count as the word. None if there's only silence."""
    parts = []
    i = int(start / sound.BLOCK + 0.01)
    for k in range(i, min(max(i + 1, round(end / sound.BLOCK)), len(loud))):
        if not loud[k]:
            continue
        if parts and (k - parts[-1][1]) * sound.BLOCK < 0.25:
            parts[-1][1] = k + 1
        else:
            parts.append([k, k + 1])
    if not parts:
        return None
    # Long and loud: the others are the ends of its neighbours, or the beat, faint in the mic.
    i, j = max(parts, key=lambda p: sum(loud[p[0]:p[1]]))
    return max(start, i * sound.BLOCK), min(end, j * sound.BLOCK)


def lines(words, loud, turns=()):
    """Words -> [[start, end, text]], cut where the singer breathes, or changes."""
    breaths = []
    for start, end, word in words:
        if not word.strip():
            continue
        place = heard(start, end, loud)
        start, end = place or (start, end)
        last = breaths[-1] if breaths else None
        if not last or start - last[-1][1] >= BREATH or any(last[-1][0] < t <= start for t in turns) or (last[-1][2][-1] in ".?!…" and len(last) > 2):
            breaths.append(last := [])
        last.append((start, end, word, bool(place)))
    out = []
    while breaths:
        some = breaths.pop(0)
        if len(some) > WORDS:  # no breath: at a comma, a small pause, or about the middle
            half = len(some) / 2
            k = max(range(3, len(some) - 2), key=lambda k: 2 * (some[k][0] - some[k - 1][1]) + (some[k - 1][2][-1] in ",;:.?!…") * 0.5 - abs(k - half) / half)
            breaths[:0] = [some[:k], some[k:]]
            continue
        text = ""
        for _, _, word, _ in some:
            text += word if word[0].isspace() or not word[0].isalnum() else f" {word}"
        text = text.strip().rstrip(",;:.").rstrip()
        # In silence, the transcriber sometimes hears a word that isn't there.
        if any(c.isalnum() for c in text) and any(real for *_, real in some):
            out.append([round(some[0][0], 3), round(max(some[0][0], some[-1][1]), 3), text[0].upper() + text[1:]])
    return out


def write(folder, language):
    """False if a new recording started meanwhile."""
    recording = sound.Sound(folder, "voice")
    if not recording.frames:
        raise OSError("no voice.wav")  # and keep the lyrics it had
    voice = sound.loudness(folder)[1]
    words, left = [], phrases(folder, voice)
    while left:
        some, long = [], 0
        while left and long < BATCH:
            some.append(left.pop(0))
            long += some[-1][1] - some[-1][0]
        more = transcribe(recording, some, language)
        if more is None:
            return False
        words += more
    save(folder, language, lines(words, sound.loud(voice), [start for start, _, _ in jamlog.singers(folder)]))
    return True


def left(folder, found, without=None):
    """These lines, but for those of the deleted beats. without: a beat that's being deleted."""
    beats, gone = jamlog.beats(folder), jamlog.beats(folder, deleted=True)
    gone += [b for b in beats if b["id"] == without]
    on = lambda some, at: any(s["start"] <= at <= s["end"] for b in some for s in b["spans"])
    # Where one beat follows the other, a line that begins right then is the next one's.
    begins = lambda at: any(s["start"] <= at < s["end"] for b in beats if b["id"] != without for s in b["spans"])
    return [x for x in found if not on(gone, x[0]) or begins(x[0])]


def save(folder, language, found, without=None):
    with jamlog.changing:  # a beat may have been deleted while its lyrics were being written
        put(folder, language, left(folder, found, without))


def put(folder, language, found):
    tmp = folder / "lyrics.tmp"
    tmp.write_text(json.dumps({"language": language, "lines": found}, ensure_ascii=False, indent=0))
    # lyrics.txt, for people.
    text, sung = [], with_singers(found, jamlog.singers(folder))
    for b in jamlog.beats(folder):
        mine = [x for x in sung if any(s["start"] <= x["at"] < s["end"] for s in b["spans"])]
        if b["title"] and mine:
            text += [b["title"], f"https://youtu.be/{b['id']}", "", *readable(mine), ""]
    if text:
        (folder / "lyrics.txt").write_text("\n".join(text))
    else:
        (folder / "lyrics.txt").unlink(missing_ok=True)
    tmp.replace(folder / "lyrics.json")


def readable(lines):
    out, who = [], None
    for x in lines:
        if x["singer"] != who:
            who = x["singer"]
            out.append(f"{who}:")
        out.append(f"{jamlog.clock(x['at'])}  {x['text']}")
    return out


def with_singers(found, turns):
    """Without what was said while every mic was off: jamkey used to write that too."""
    lines = [{"at": a, "end": b, "text": text, "singer": next((who for x, y, who in turns if x <= (a + b) / 2 < y), None)} for a, b, text in found]
    return [x for x in lines if x["singer"] != ""]


def todo(language):
    """The jams without lyrics, the latest first."""
    logs = [log for log in settings.folder("jams").glob("*/log.jsonl") if log.parent != jam.folder and (log.parent, language) not in tried]
    return [f for f in (log.parent for log in sorted(logs, key=lambda log: -log.stat().st_mtime)) if not written(f, language)]


def watch():
    looked = None, 0.0  # how things were when we last looked for a jam to write, and when that was
    while True:
        try:
            language = wanted()
            now = language, jam.folder, settings.folder("jams"), len(tried)
            if now == looked[0] and time.monotonic() - looked[1] < 60:  # nothing new. Listing every jam each second would be a lot of work
                time.sleep(1)
                continue
            looked = now, time.monotonic()
            for folder in todo(language)[:1] if language and not jam.folder else []:
                looked = None, 0.0  # look again after this one
                try:
                    if write(folder, language):
                        tried[folder, language] = True
                except Exception as e:
                    print("lyrics:", folder.name, repr(e), file=sys.stderr, flush=True)
                    tried[folder, language] = False  # once: the next start of Live tries again, or choosing the language again
        except OSError as e:  # the disk was unplugged
            print("lyrics:", repr(e), file=sys.stderr, flush=True)
        time.sleep(1)
