"""Makes an Ableton project from a beat of a jam: a copy of the user's template, the beat, and the voices on their tracks.

The Live script adds the clips when the set opens (jamkey.json says which), because only Live knows its own file format.
"""
import json
import os
import re
import shutil
import subprocess
import tempfile
import time
import wave
from pathlib import Path

import beatfiles
import jamlog
import keyparse
import settings
import sound
from lang import say, translate

PLAN = "jamkey.json"


class Problem(Exception):
    """Something to tell the user."""


def plain(track):
    """Live shows "2 LH" for the second track."""
    return re.sub(r"^\d+\s+", "", track or "") or "Voice"


def template():
    """The latest set in the user's Templates folder."""
    folder = Path("~/Music/Ableton/User Library/Templates").expanduser()
    sets = [p for p in folder.glob("*.als") if "backup" not in p.name.lower()]
    if not sets:
        raise Problem(say("There's no template in Ableton's User Library > Templates"))
    return max(sets, key=lambda p: p.stat().st_mtime)


def beat_file(jam, video, title, tmp):
    for e in jamlog.read(jam):
        if e["event"] == "audio" and e["id"] == video and (jam / e["file"]).exists():
            return jam / e["file"]
    path = beatfiles.find(video) or beatfiles.download(video, tmp, beatfiles.GOOD, beatfiles.quietly)
    if not path:
        raise Problem(say("The beat couldn't be downloaded from YouTube. Try again in a moment."))
    return Path(path)


def passes(jam, video):
    """Every time this beat played, at normal speed: [{start, end, position}] in seconds of the jam."""
    return [s for b in jamlog.beats(jam) if b["id"] == video for s in b["spans"] if s["rate"] == 1]


def takes(jam, video, parts=None):
    """What was sung over this beat: [{singer, take, start, end, position}]. parts limits it to these moments of the jam."""
    phrases = sound.singing(sound.loudness(jam)[1])
    singers = jamlog.singers(jam)
    result, count = [], {}
    for p in passes(jam, video):
        here = {}
        for start, end, singer in singers:
            for a, b in phrases:
                for i, j in parts or [(0, float("inf"))]:
                    x, y = max(p["start"], start, a, i), min(p["end"], end, b, j)
                    if y - x > 0.3:
                        here.setdefault(singer, []).append((x, y))
        for singer, cuts in here.items():
            count[singer] = count.get(singer, 0) + 1
            result += [{"singer": singer, "take": count[singer], "start": x, "end": y, "position": p["position"] + x - p["start"], "pass": p} for x, y in sorted(cuts)]
    return sorted(result, key=lambda t: t["start"])


def make(jam, video, parts=None, language="en"):
    """Returns the path of the new set. language: for what Live says about it, and Beat.txt."""
    jam = Path(jam)
    beat = next((b for b in jamlog.beats(jam) if b["id"] == video), None)
    if not beat:
        raise Problem(say("This beat isn't in that jam"))
    base = template()
    title = beatfiles.file_name(beat["title"] or video, video, "").removesuffix(f" [{video}]").strip() or video
    projects = settings.folder("projects")
    projects.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="jamkey-") as tmp:
        new = Path(tmp) / "project"
        samples = new / "Samples" / "Imported"
        samples.mkdir(parents=True)
        (new / "Ableton Project Info").mkdir()  # what makes a folder a project for Live
        voice, heard = sound.Sound(jam, "voice"), sound.Sound(jam, "heard")
        rate = voice.rate
        sound.to_wav(beat_file(jam, video, title, tmp), samples / "Beat.wav", rate)
        mono = sound.wav_samples(samples / "Beat.wav")
        clips, shifts = [], {}
        for n, t in enumerate(takes(jam, video, parts), 1):
            p = t["pass"]
            if p["start"] not in shifts:
                shifts[p["start"]] = sound.shift(mono, heard, rate, p["start"], p["end"], p["position"]) or 0.0
            a, b = round(t["start"] * rate), round(t["end"] * rate)
            at = t["position"] + shifts[p["start"]]
            if at < 0:
                a, at = a - round(at * rate), 0.0
            name = f"{plain(t['singer'])} take {t['take']} ({n}).wav"
            name = re.sub(r"[/:]", "-", name)
            with wave.open(str(samples / name), "wb") as w:
                w.setnchannels(1)
                w.setsampwidth(3)
                w.setframerate(rate)
                w.writeframes(voice.raw(a, b))
            clips.append({"file": f"Samples/Imported/{name}", "singer": t["singer"], "take": t["take"], "at": round(at, 5), "seconds": round((b - a) / rate, 5)})
        to = projects / title
        for n in range(2, 1000):
            if not to.exists():
                break
            to = projects / f"{title} {n}"
        live_set = new / f"{to.name}.als"
        shutil.copyfile(base, live_set)
        # Live's script only fills a set that hasn't been saved since: after that, it's the user's.
        plan = {"set": live_set.name, "size": live_set.stat().st_size, "title": beat["title"], "id": video, "key": beat["key"], "bpm": beat["bpm"],
                "beat": "Samples/Imported/Beat.wav", "beatSeconds": round(len(mono) / rate, 5), "clips": clips, "lang": language}
        (new / PLAN).write_text(json.dumps(plan, ensure_ascii=False, indent=1))
        (new / "Beat.txt").write_text("\n".join(line for line in translate([
            beat["title"], say("By {author}", author=beat["author"]) if beat.get("author") else None, f"https://youtu.be/{video}", "",
            say("Key: {key}", key=keyparse.name(beat["key"])) if beat["key"] else None, say("BPM: {bpm}", bpm=beat["bpm"]) if beat["bpm"] else None,
            say("From the jam of {jam}", jam=jam.name), say("Made {date} by jamkey", date=time.strftime("%Y-%m-%d")), ""], language) if line is not None))
        shutil.move(new, to)
    return to / live_set.name


def open_set(path):
    app = settings.FILE.with_name("live-app")
    cmd = [os.environ.get("JAMKEY_OPEN", "/usr/bin/open")] + (["-a", app.read_text().strip()] if app.exists() else []) + [str(path)]
    if subprocess.run(cmd, capture_output=True).returncode:
        raise Problem(say("Ableton couldn't open the project. It's in {folder}", folder=settings.nice(path.parent)))
