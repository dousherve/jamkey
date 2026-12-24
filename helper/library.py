"""The jams on disk, for the Jams page: what was played and sung, what to hear, the user's stars and notes, and deleting."""
import errno
import json
import os
import struct
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

import numpy as np

import beatfiles
import jam as recorder
import jamlog
import lyrics
import project
import record
import settings
import sound
from lang import say

lock = threading.RLock()
known = {}  # what listing a jam gave, until its files change
# Prints where it is in the Trash. A disk without one is an error: nothing is ever deleted for good.
TRASH = """
ObjC.import("Foundation");
function run(argv) {
  const where = $(), error = $();
  if (!$.NSFileManager.defaultManager.trashItemAtURLResultingItemURLError($.NSURL.fileURLWithPath(argv[0]), where, error)) throw new Error(error.localizedDescription.js);
  return where.path.js;
}
"""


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
        if video and not parts(folder, video):
            return  # deleted meanwhile
        saved = notes(folder)
        about = saved.setdefault("beats", {}).setdefault(video, {}) if video else saved
        about.update(changes)
        write_notes(folder, saved)


def write_notes(folder, saved):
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


def delete(name, video=None):
    """Move a jam to the Trash. Or one of its beats: its sound is erased everywhere it played, and a copy goes to the Trash."""
    with jamlog.changing:
        folder = find(name)
        recorder.status()  # it may have just ended
        if recorder.folder and recorder.folder.exists() and folder.samefile(recorder.folder):
            raise project.Problem(say("This jam is being recorded. Stop it first."))
        beats = [b for b in jamlog.beats(folder) if b["title"]]
        if video and all(b["id"] != video for b in beats):
            raise Missing(say("This beat isn't in that jam"))
        if video and any(b["id"] != video for b in beats):
            erase(folder, next(b for b in beats if b["id"] == video))
        else:
            trash(folder)
        with lock:
            known.pop(folder, None)


def trash(path):
    cmd = [os.environ["JAMKEY_TRASH"]] if "JAMKEY_TRASH" in os.environ else ["/usr/bin/osascript", "-l", "JavaScript", "-e", TRASH]  # tests have their own
    try:
        done = subprocess.run([*cmd, str(path)], stdin=subprocess.DEVNULL, capture_output=True, timeout=60)
        why = done.stderr.decode(errors="replace").strip()
    except (OSError, subprocess.TimeoutExpired) as e:
        why = repr(e)
    if path.exists():
        print("trash:", why, file=sys.stderr, flush=True)
        raise project.Problem(say("Nothing was deleted: it couldn't go to the Trash. Some disks don't have one."))


def erase(folder, beat):
    """The log comes last: until it says so, the beat is still there, and deleting it again finishes what was interrupted."""
    video = beat["id"]
    recordings = {kind: sound.Sound(folder, kind) for kind in ("voice", "heard")}
    rate = recordings["voice"].rate
    pieces = [(round(a * rate), round(b * rate)) for a, b in parts(folder, video)]
    for b in jamlog.beats(folder):
        for s in b["spans"] if b["id"] != video else []:  # not a sample of the others
            x, y = round(s["start"] * rate), round(s["end"] * rate)
            pieces = [(i, j) for a, b_ in pieces for i, j in ((a, min(b_, x)), (max(a, y), b_)) if i < j]
    files = beat_files(folder, video)
    room = sound.room(sound.loudness(folder)[1])  # before there are zeros in it
    try:
        with tempfile.TemporaryDirectory(prefix="jamkey-") as tmp:
            jam = beatfiles.clean(folder.name).encode()[:70].decode(errors="ignore")
            copy = Path(tmp) / f"{beatfiles.clean(beat['title']) or video} ({jam})"
            copy.mkdir()
            keep(folder, beat, recordings, pieces, files, copy)
            trash(copy)
    except OSError as e:
        print("delete:", repr(e), file=sys.stderr, flush=True)
        if e.errno == errno.ENOSPC:
            raise project.Problem(say("Nothing was deleted: the disk is too full for the copy that goes to the Trash."))
        raise project.Problem(say("Nothing was deleted: the copy for the Trash couldn't be made. Details are in helper.log."))
    try:
        with lock:
            saved = notes(folder)
            if saved.get("beats", {}).pop(video, None) is not None:
                write_notes(folder, saved)
        if written := lyrics.read(folder):
            lyrics.save(folder, written["language"], written["lines"], without=video)
        for path in files:
            path.unlink(missing_ok=True)
        jamlog.write_summary(folder, without=video)
        for recording in recordings.values():
            recording.erase(pieces)
        jamlog.add(folder, "deleted", id=video, room=room)
    except OSError as e:
        print("delete:", repr(e), file=sys.stderr, flush=True)
        raise project.Problem(say("Only a part of it was deleted. Try again to finish."))
    sound.loudness(folder)


def beat_files(folder, video):
    """The files of this beat in the jam's own folder."""
    said = {folder / e["file"] for e in jamlog.read(folder) if e["event"] == "audio" and e["id"] == video}
    mine = {p for p in (folder / "Prods").glob("*") if f"[{video}]" in p.name}
    return [p for p in sorted(said | mine) if p.is_file() and p.resolve().is_relative_to(folder.resolve())]


def keep(folder, beat, recordings, pieces, files, to):
    """All that's about to be deleted: the sound, as it was recorded, each time the beat played after the other, the beat, and what was written."""
    for kind, recording in recordings.items():
        n, out = 0, None
        for a, b in pieces if recording.parts else []:
            for i in range(a, b, recording.rate * 10):
                if not out or out.bytes > record.MAX_BYTES:
                    n += 1
                    out and out.close()
                    out = record.Wav(to / (f"{kind}.wav" if n == 1 else f"{kind} {n}.wav"), recording.channels, recording.rate)
                out.write(recording.raw(i, min(b, i + recording.rate * 10)))
        out and out.close()
    for path in files:
        (to / path.name).write_bytes(path.read_bytes())
    mine = notes(folder).get("beats", {}).get(beat["id"], {}).get("note")
    saved = lyrics.read(folder)
    lines = lyrics.with_singers(saved["lines"], jamlog.singers(folder)) if saved else []
    where = parts(folder, beat["id"])
    lines = [{**x, "at": at} for x in lines if (at := along(where, x["at"])) is not None]
    (to / "Beat.txt").write_text("\n".join([beat["title"], f"https://youtu.be/{beat['id']}", *([mine] if mine else []), "", *lyrics.readable(lines)]))
