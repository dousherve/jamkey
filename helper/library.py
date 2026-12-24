"""The jams on disk, for the Jams page: what was played and sung, what to hear, and the user's stars and notes."""
import json
import struct
import threading
from pathlib import Path

import numpy as np

import jam as recorder
import jamlog
import lyrics
import project
import settings
import sound
from lang import say

lock = threading.RLock()
known = {}  # what listing a jam gave, until its files change


class Missing(Exception):
    pass


def find(name):
    path = settings.folder("jams") / name
    if Path(name).name != name or name in ("", "..") or not (path / "log.jsonl").is_file():
        raise Missing(say("This jam isn't there any more"))
    return path


def notes(folder):
    try:
        saved = json.loads((folder / "notes.json").read_text())
        return saved if isinstance(saved, dict) else {}
    except (OSError, ValueError):
        return {}


def note(folder, video=None, **changes):
    """Remember something about a jam, or about one of its beats."""
    with lock:
        saved = notes(folder)
        about = saved.setdefault("beats", {}).setdefault(video, {}) if video else saved
        about.update(changes)
        tmp = folder / "notes.tmp"
        tmp.write_text(json.dumps(saved, ensure_ascii=False, indent=1))
        tmp.replace(folder / "notes.json")


def parts(folder, video):
    """When this beat played, in seconds of the jam."""
    return [(s["start"], s["end"]) for b in jamlog.beats(folder) if b["id"] == video for s in b["spans"]]


def along(pieces, at):
    """A moment of the jam -> its place when only these pieces are played one after the other. None if it's in none."""
    before = 0.0
    for a, b in pieces:
        if a <= at <= b:
            return before + at - a
        before += b - a
    return None


def back(pieces, start, end):
    """The opposite, for a selection: the moments of the jam it covers."""
    out, before = [], 0.0
    for a, b in pieces:
        i, j = max(start, before), min(end, before + b - a)
        if i < j:
            out.append((a + i - before, a + j - before))
        before += b - a
    return out


def describe(folder):
    events = jamlog.read(folder)
    start = next((e for e in events if e["event"] == "start"), None)
    if not start or not any(e["event"] == "clock" for e in events):
        return None
    seconds = jamlog.timeline(events)
    phrases = sound.singing(sound.loudness(folder)[1])
    turns = jamlog.singers(folder)
    stars = [seconds(e["wall"]) for e in events if e["event"] == "star"]
    beats = {}
    for b in jamlog.beats(folder):
        if not b["title"]:
            continue  # not a beat, just another video
        if b["id"] not in beats:
            beats[b["id"]] = {**{k: b.get(k) for k in ("id", "title", "author", "key", "bpm")}, "pieces": [], "singers": [], "sung": 0.0}
        beats[b["id"]]["key"] = b["key"]
        beats[b["id"]]["pieces"] += [(s["start"], s["end"]) for s in b["spans"]]
    for b in beats.values():
        for start_, end_ in b["pieces"]:
            for i, j in phrases:
                for x, y, who in turns:
                    length = min(end_, j, y) - max(start_, i, x)
                    if length > 0 and who != "":  # "": every mic was off
                        b["sung"] += length
                        if who and who not in b["singers"]:
                            b["singers"].append(who)
        b["length"] = sum(j - i for i, j in b["pieces"])
        b["stars"] = [round(at, 2) for s in stars if (at := along(b["pieces"], s)) is not None]
        b["sung"] = round(b["sung"], 1)
    return {"id": folder.name, "start": round(start["wall"] * 1000), "length": sound.Sound(folder, "voice").frames / start["rate"], "turns": turns, "beats": list(beats.values())}


def view(folder):
    """A jam as the page shows it."""
    changed = (folder / "log.jsonl").stat().st_mtime
    with lock:
        if known.get(folder, (None,))[0] != changed:
            known[folder] = (changed, describe(folder))
        jam = known[folder][1]
    if not jam:
        return None
    mine = notes(folder)
    about = mine.get("beats", {})
    beats = []
    lines, state = lyrics.view(folder)
    lines = lyrics.with_singers(lines, jam["turns"])
    for b in jam["beats"]:
        n = about.get(b["id"], {})
        words = [{**x, "at": round(at, 2), "end": round(at + x["end"] - x["at"], 2)} for x in lines if (at := along(b["pieces"], x["at"])) is not None]
        beats.append({**{k: v for k, v in b.items() if k != "pieces"}, "lyrics": words, "starred": n.get("star", bool(b["stars"])), "note": n.get("note", ""),
                      "suggested": project.suggested(b["id"], b["title"], b["author"]), "project": made(n) is not None})
    return {**{k: v for k, v in jam.items() if k != "turns"}, "name": mine.get("name", ""), "beats": beats, "lyricsState": state}


def jams():
    """The latest first."""
    out = []
    try:
        folders = [log.parent for log in settings.folder("jams").glob("*/log.jsonl") if log.parent != recorder.folder]
    except OSError:
        return out
    for folder in folders:
        try:
            if jam := view(folder):
                out.append(jam)
        except Exception as e:  # one odd jam doesn't hide the others
            print("jams:", folder.name, repr(e), flush=True)
    return sorted(out, key=lambda j: -j["start"])


def wave(folder, video, points=600):
    """The shape of a beat: how loud it was, how loud the voice, and whether somebody sang, from 0 to 100."""
    heard, voice = sound.loudness(folder)
    sung = np.zeros(len(voice), bool)
    for a, b in sound.singing(voice):
        sung[round(a / sound.BLOCK):round(b / sound.BLOCK)] = True
    pick = [np.arange(round(a / sound.BLOCK), min(len(voice), round(b / sound.BLOCK))) for a, b in parts(folder, video)]
    pick = np.concatenate(pick) if pick else np.zeros(0, int)
    if not len(pick):
        return {"heard": [], "voice": [], "sung": []}
    edges = np.linspace(0, len(pick), min(points, len(pick)) + 1).astype(int)[:-1]
    scale = lambda x: np.clip(100 * np.maximum.reduceat(x[pick], edges) / max(np.percentile(x[pick], 99), 1e-4), 0, 100).round().astype(int).tolist()
    return {"heard": scale(heard), "voice": scale(voice), "sung": np.maximum.reduceat(sung[pick].astype(int), edges).tolist()}


def audio(folder, video, start=None, end=None):
    """The beat's pieces one after the other (or a passage), as you heard them: (length, chunks) of a WAV file."""
    heard, voice = sound.Sound(folder, "heard"), sound.Sound(folder, "voice")
    rate = voice.rate
    pieces = parts(folder, video)
    if start is not None:
        pieces = back(pieces, start, end)
    pieces = [(round(a * rate), round(b * rate)) for a, b in pieces]
    # Without an armed track, Live didn't play the voice: add the dry one. And the card may have no loopback: then it's all there is.
    alone = [(round(a * rate), round(min(b, 1e6) * rate)) for a, b, tracks in jamlog.armed(folder) if not tracks or not heard.parts]
    size = sum(b - a for a, b in pieces) * 4

    def chunks():
        yield b"RIFF" + struct.pack("<I", 36 + size) + b"WAVEfmt " + struct.pack("<IHHIIHH", 16, 1, 2, rate, rate * 4, 4, 16) + b"data" + struct.pack("<I", size)
        for a, b in pieces:
            for i in range(a, b, rate * 10):
                j = min(b, i + rate * 10)
                x = heard.read(i, j).copy()
                for p, q in alone:
                    p, q = max(p, i), min(q, j)
                    if p < q:
                        x[p - i:q - i] += voice.read(p, q)
                x *= np.clip(np.minimum(np.arange(i - a, j - a), np.arange(b - i, b - j, -1)) / (rate * 0.01), 0, 1)[:, None]  # no click where it's cut
                yield (np.clip(x, -1, 1) * 32767).astype("<i2").tobytes()
    return 44 + size, chunks()


def made(about):
    """The set to open for a beat that already has its project, from what we noted about it. None if it's gone."""
    path = Path(about.get("project") or "")
    return project.latest(path.parent) if path.suffix == ".als" else None


def to_ableton(folder, video, start=None, end=None, again=False, language="en", name=None):
    """Make the project (or find the one made before) and open it."""
    path = made(notes(folder).get("beats", {}).get(video, {}))
    if start is not None:
        path = project.make(folder, video, back(parts(folder, video), start, end), language, name)
    elif again or not path:
        path = project.make(folder, video, language=language, name=name)
    note(folder, video, project=str(path))
    if recorder.status()["recording"]:  # another set would cut AutoTune in the middle of a take
        raise project.Problem(say("Open it after the jam: the project is in {folder}", folder=settings.nice(path.parent)))
    project.open_set(path)
    return settings.nice(path.parent)
