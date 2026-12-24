"""Makes an Ableton project from a beat of a jam, or from a beat alone: a copy of the user's template, the beat, and the voices on their tracks.

The Live script adds the clips when the set opens (jamkey.json says which), because only Live knows its own file format.
"""
import errno
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import wave
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from pathlib import Path

import beatfiles
import beatname
import jamlog
import keyparse
import settings
import sound
from lang import say, translate

PLAN = "jamkey.json"
PATIENCE = 20  # seconds to find the bars of a beat, while the rest is being made. Then the beat goes at the very start
getting = defaultdict(threading.Lock)  # a beat is only downloaded once, even for its project and for itself at the same time


class Problem(Exception):
    """Something to tell the user."""


def plain(track):
    """Live shows "2 Nova" for the second track."""
    return re.sub(r"^\d+\s+", "", track or "") or "Voice"


def template():
    """The set chosen in the settings, or else the latest in the user's Templates folder."""
    sets, chosen = settings.templates(), settings.template()
    if not sets:
        raise Problem(say("There's no template in Ableton's User Library > Templates"))
    if chosen and chosen not in sets:
        raise Problem(say("The template “{name}” is gone. Choose another one in jamkey's settings.", name=chosen))
    return sets[chosen] if chosen else max(sets.values(), key=lambda p: p.stat().st_mtime)


def beat_file(jam, video, tmp):
    for e in jamlog.read(jam):
        if e["event"] == "audio" and e["id"] == video and (jam / e["file"]).exists():
            return jam / e["file"]
    return Path(beatfiles.find(video) or download(video, tmp))


def download(video, tmp):
    path = beatfiles.best(video, tmp)
    if not path:
        raise Problem(say("The beat couldn't be downloaded from YouTube. Try again in a moment."))
    return path


def get_beat(video, title, tmp):
    """Put a beat in the user's folder, for good. Returns its path, and what went wrong with that folder: then the beat is in tmp."""
    path = None
    with getting[video]:
        try:
            if path := beatfiles.claim(video):
                return path, None
            path = download(video, tmp)
            return beatfiles.save(path, video, title), None
        except OSError as e:
            return path or download(video, tmp), trouble(e, "beats")


def trouble(e, which):
    """What to say when something couldn't be written in this folder."""
    print("project:", repr(e), file=sys.stderr, flush=True)
    folder = near = settings.folder(which)
    while not near.exists():
        near = near.parent
    if getattr(e, "errno", None) == errno.ENOSPC or min(shutil.disk_usage(p).free for p in (near, tempfile.gettempdir())) < 200_000_000:
        return say("The disk is full. Make some room, then try again.")
    if getattr(e, "errno", None) or isinstance(e, shutil.Error):
        return say("Can't write in {folder}", folder=settings.nice(folder))
    return say("The beat couldn't be read. Details are in helper.log.")  # afconvert's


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
            if singer == "":
                continue  # every mic was off
            for a, b in phrases:
                for i, j in parts or [(0, float("inf"))]:
                    x, y = max(p["start"], start, a, i), min(p["end"], end, b, j)
                    if y - x > 0.3:
                        here.setdefault(singer, []).append((x, y))
        for singer, cuts in here.items():
            count[singer] = count.get(singer, 0) + 1
            result += [{"singer": singer, "take": count[singer], "start": x, "end": y, "position": p["position"] + x - p["start"], "pass": p} for x, y in sorted(cuts)]
    return sorted(result, key=lambda t: t["start"])


def make(jam, video, parts=None, language="en", name=None):
    """Returns the path of the new set. language: for what Live says about it, and Beat.txt. name: the user's, if they gave one."""
    jam = Path(jam)
    beat = next((b for b in jamlog.beats(jam) if b["id"] == video), None)
    if not beat:
        raise Problem(say("This beat isn't in that jam"))
    base = template()
    voice, heard = sound.Sound(jam, "voice"), sound.Sound(jam, "heard")
    rate = voice.rate

    def cut(mono, samples):
        """The voices, each in its file, and where they go."""
        clips, shifts = [], {}
        for n, t in enumerate(takes(jam, video, parts), 1):
            p = t["pass"]
            if p["start"] not in shifts:
                shifts[p["start"]] = sound.shift(mono, heard, rate, p["start"], p["end"], p["position"]) or 0.0
            a, b = round(t["start"] * rate), round(t["end"] * rate)
            at = t["position"] + shifts[p["start"]]
            if at < 0:
                a, at = a - round(at * rate), 0.0
                if b - a < rate // 10:
                    continue  # it was all before the beat
            name = f"{plain(t['singer'])} take {t['take']} ({n}).wav"
            name = re.sub(r"[/:]", "-", name)
            with wave.open(str(samples / name), "wb") as w:
                w.setnchannels(1)
                w.setsampwidth(3)
                w.setframerate(rate)
                w.writeframes(voice.raw(a, b))
            clips.append({"file": f"Samples/Imported/{name}", "singer": t["singer"], "take": t["take"], "at": round(at, 5), "seconds": round((b - a) / rate, 5)})
        return clips

    with tempfile.TemporaryDirectory(prefix="jamkey-") as tmp:
        return create(base, lambda: beat, beat_file(jam, video, tmp), language, name, rate, jam.name, cut)


def make_alone(video, title, about, language="en", name=None):
    """A project with just the beat, also left in the user's folder. about() gives its title, author, key and BPM: it may wait for them.

    Returns the path of the new set, and what went wrong with the copy in the user's folder, if anything.
    """
    base = template()
    with tempfile.TemporaryDirectory(prefix="jamkey-") as tmp:
        audio, wrong = get_beat(video, title, tmp)
        return create(base, lambda: {**about(), "id": video}, audio, language, name), wrong


def latest(folder):
    """The set of this project that was saved last: you may have given it another name. None if there's none."""
    try:
        return max(((p.stat().st_mtime, p) for p in folder.glob("[!.]*.als")), default=(0, None))[1]
    except OSError:
        return None


def made_alone(video):
    """The latest set of the projects made with just this beat, or None."""
    sets = []
    for path in settings.folder("projects").glob(f"[!.]*/{PLAN}"):
        try:
            plan = json.loads(path.read_text())
            if plan["id"] == video and plan.get("alone") and (live_set := latest(path.parent)):
                sets.append((live_set.stat().st_mtime, live_set))
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            pass
    return max(sets)[1] if sets else None


@lru_cache(1000)  # the Jams page asks for all of them every few seconds
def suggested(video, title, author):
    """What to call a project if the user doesn't say."""
    return title and beatfiles.clean(beatname.guess(title, author or "")) or video


def bars(path):
    """What bars.py finds in this beat, or None."""
    try:
        return json.loads(subprocess.run([sys.executable, str(Path(__file__).with_name("bars.py")), str(path)],
                                         stdin=subprocess.DEVNULL, capture_output=True, timeout=PATIENCE, check=True).stdout)
    except (OSError, ValueError, subprocess.SubprocessError) as e:
        print("bars:", repr(e), file=sys.stderr, flush=True)


def tempo(found, bpm):
    """The project's BPM: the one that's written, unless the beat plays at another. Producers make typing mistakes too: 189 for 89."""
    if not found or bpm in (found["bpm"], found["bpm"] * 2, found["bpm"] / 2):
        return bpm
    if bpm and any(abs(bpm - found["bpm"] * n) < 1 for n in (3 / 2, 2 / 3, 4 / 3, 3 / 4)):
        return bpm  # triplets, or dotted notes: either may be right
    return found["bpm"]


def wait(found, bpm):
    """How long (seconds) the project waits before the beat starts, so that its first "1" is on the first bar line it can be on. 0 if that isn't sure."""
    if not found or not bpm or bpm not in (found["bpm"], found["bpm"] * 2, found["bpm"] / 2):
        return 0.0  # the bars of the project wouldn't follow the beat
    one, bar = found["half" if bpm < found["bpm"] else "one"], 240 / bpm
    if one is None or one % bar < 0.005:
        return 0.0  # it's already there
    return -one % bar


def create(base, about, audio, language, name=None, rate=48000, jam=None, cut=lambda mono, samples: []):
    """Put a project together, then in the user's folder: nothing half-made is left there. about() tells what the beat is, cut() adds the voices of a jam."""
    projects = settings.folder("projects")
    projects.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="jamkey-") as tmp:
        new, moving = Path(tmp) / "project", projects / f".{Path(tmp).name}"
        samples = new / "Samples" / "Imported"
        samples.mkdir(parents=True)
        (new / "Ableton Project Info").mkdir()  # what makes a folder a project for Live
        decoded = Path(tmp) / "beat.wav"  # to measure it, and line up the voices
        sound.to_wav(audio, decoded, rate)
        listener = ThreadPoolExecutor(1)
        found = listener.submit(lambda: settings.option("grid") and bars(decoded))
        listener.shutdown(wait=False)
        beat = about()
        video = beat["id"]
        name = beatfiles.clean(name or "") or suggested(video, beat["title"], beat.get("author"))
        mono = sound.wav_samples(decoded)
        shutil.copyfile(audio if str(audio).endswith(".wav") else decoded, samples / "Beat.wav")
        clips = cut(mono, samples)
        to = projects / name
        for n in range(2, 1000):
            if not to.exists():
                break
            to = projects / f"{name} {n}"
        live_set = new / f"{to.name}.als"
        shutil.copyfile(base, live_set)
        # The beat and the voices all start later by the same time, a whole number of samples: they stay together.
        bpm = tempo(found.result(), beat["bpm"])
        if bpm != beat["bpm"]:
            beat = {**beat, "bpm": bpm, "bpmWritten": beat["bpm"]}
        start = round(wait(found.result(), beat["bpm"]) * rate) / rate
        # Live's script only fills a set that hasn't been saved since: after that, it's the user's.
        plan = {"set": live_set.name, "size": live_set.stat().st_size, "title": beat["title"], "id": video, "key": beat["key"], "bpm": beat["bpm"],
                "beat": "Samples/Imported/Beat.wav", "beatSeconds": round(len(mono) / rate, 5), "start": start, "clips": clips, "alone": jam is None, "lang": language}
        (new / PLAN).write_text(json.dumps(plan, ensure_ascii=False, indent=1))
        (new / "Beat.txt").write_text("\n".join(line for line in translate([
            beat["title"], say("By {author}", author=beat["author"]) if beat.get("author") else None, f"https://youtu.be/{video}", "",
            say("Key: {key}", key=keyparse.name(beat["key"])) if beat["key"] else None, say("BPM: {bpm}", bpm=beat["bpm"]) if beat["bpm"] else None,
            say("The video says {bpm} BPM, but that's not what jamkey hears", bpm=beat["bpmWritten"]) if beat.get("bpmWritten") else None,
            say("From the jam of {jam}", jam=jam) if jam else None, say("Made {date} by jamkey", date=time.strftime("%Y-%m-%d")), ""], language) if line is not None))
        try:
            shutil.move(new, moving)  # another disk takes a while
            moving.rename(to)
        finally:
            shutil.rmtree(moving, ignore_errors=True)
    return to / live_set.name


def open_set(path):
    app = settings.FILE.with_name("live-app")
    cmd = [os.environ.get("JAMKEY_OPEN", "/usr/bin/open")] + (["-a", app.read_text().strip()] if app.exists() else []) + [str(path)]
    if subprocess.run(cmd, capture_output=True).returncode:
        raise Problem(say("Ableton couldn't open the project. It's in {folder}", folder=settings.nice(path.parent)))
