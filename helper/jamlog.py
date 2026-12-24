"""The log of a jam: which beat was playing, where in the beat, in which key, and who was armed in Live.

log.jsonl holds one event per line, each with the clock time it happened ("wall"):
  start, files, clock (wall time of a sample), beat (key, BPM), pos (position in the beat), armed (tracks), stop,
  audio (a beat was saved: its file), star (that was good), deleted (a beat: everything about it is gone, see library.py)
"""
import json
import threading
import time
from bisect import bisect_right
from pathlib import Path
from statistics import median

import keyparse

changing = threading.RLock()  # held while a jam that's over is changed: by one at a time
GAP = 90  # a beat without news for this long (seconds) is over: its tab was closed


def number(v, least=-1e11):
    return type(v) in (int, float) and least <= v < 1e11  # not NaN either


def text(v):
    return isinstance(v, str)


def key(v):
    return isinstance(v, dict) and v.get("root") in range(12) and v.get("mode") in ("major", "minor") and ("note" not in v or text(v["note"]) and v["note"][:1] in {*"ABCDEFG"})


# What each event can't do without, and what it may have.
NEEDS = {"start": {"rate": lambda v: number(v, 1)}, "files": {"frame": number, "voice": text}, "clock": {"frame": number}, "beat": {"id": text}, "stop": {"frame": number, "reason": text},
         "pos": {"id": text, "t": number, "rate": lambda v: number(v, 0), "playing": lambda v: isinstance(v, bool)}, "audio": {"id": text, "file": text}, "error": {"message": text}, "deleted": {"id": text},
         "armed": {"tracks": lambda v: isinstance(v, list) and all(map(text, v))}}
MAY = {"files": {"heard": text}, "beat": {"title": text, "author": text, "key": key, "bpm": number}, "armed": {"since": number}, "deleted": {"room": number}}
EDGE = 0.2  # seconds kept around a turn at the mic: nobody turns it on and off right on time


def readable(e):
    if not isinstance(e, dict) or not text(e.get("event")) or not number(e.get("wall")):
        return False
    return all(fine(e.get(k)) for k, fine in NEEDS.get(e["event"], {}).items()) and all(e.get(k) is None or fine(e[k]) for k, fine in MAY.get(e["event"], {}).items())


def add(folder, event, wall=None, **data):
    line = json.dumps({"event": event, "wall": round(wall or time.time(), 4), **data}, ensure_ascii=False)
    with open(Path(folder) / "log.jsonl", "ab+") as f:
        if f.tell():
            f.seek(-1, 2)
            if f.read(1) != b"\n":  # the last line was cut short by a crash: this one isn't part of it
                line = "\n" + line
        f.write(line.encode(errors="replace") + b"\n")


def read(folder):
    try:
        return parse((Path(folder) / "log.jsonl").read_bytes())
    except OSError:
        return []


def more(folder, at):
    """The events written after this byte of the log, and where to go on from next time."""
    try:
        with open(Path(folder) / "log.jsonl", "rb") as f:
            f.seek(at)
            new = f.read()
    except OSError:
        return [], at
    end = new.rfind(b"\n") + 1  # the last line may still be being written
    return parse(new[:end]), at + end


def parse(lines):
    """The events in these lines. After a crash or a power cut, a line may be anything: those are left out."""
    events = []
    for line in lines.split(b"\n"):
        try:
            e = json.loads(line.decode(errors="replace"))
        except (ValueError, RecursionError):
            continue
        if readable(e):
            events.append(e)
    return events


def timeline(events):
    """Returns a function: clock time -> seconds into the recording."""
    rate = next(e["rate"] for e in events if e["event"] == "start")
    clocks = sorted((e["wall"], e["frame"]) for e in events if e["event"] == "clock")
    walls = [w for w, _ in clocks]

    def seconds(wall):
        i = max(0, bisect_right(walls, wall) - 1)
        w, frame = clocks[i]
        return frame / rate + (wall - w)
    return seconds


def beats(folder, deleted=False):
    """The beats of a jam in order: [{id, title, key, bpm, armed, spans: [{start, end, position, rate}]}]

    start and end are seconds into the recording, position is where the beat was at start. deleted: those that the
    user deleted, instead of the others.
    """
    events = sorted(read(folder), key=lambda e: e["wall"])
    if not any(e["event"] == "start" for e in events) or not any(e["event"] == "clock" for e in events):
        return []
    seconds = timeline(events)
    end = max(e["wall"] for e in events if e["event"] not in ("audio", "deleted"))  # that may be long after the end
    known, spans = {}, []
    span = None

    def close(wall):
        nonlocal span
        if span:
            span["until"] = min(wall, span["last"] + GAP)
            if span["until"] - span["wall"] > 0.5:
                spans.append(span)
        span = None

    for e in events:
        if e["event"] == "beat":
            known[e["id"]] = {**known.get(e["id"], {}), **{k: e[k] for k in ("title", "author", "key", "bpm") if k in e}}
            for s in (span, *spans[-1:]):
                if s and s["id"] == e["id"]:
                    s["key"] = e.get("key")
        elif e["event"] == "pos":
            if span and not e["playing"] and e["id"] != span["id"]:
                continue  # another tab, paused
            offset = e["wall"] - e["t"] / (e["rate"] or 1)
            if span and e["playing"] and e["id"] == span["id"] and e["rate"] == span["rate"] and abs(offset - span["offsets"][-1]) < 0.15 and e["wall"] - span["last"] < GAP:
                span["offsets"].append(offset)
                span["last"] = e["wall"]
                continue
            close(e["wall"])
            if e["playing"]:
                span = {"id": e["id"], "wall": e["wall"], "last": e["wall"], "rate": e["rate"], "offsets": [offset], "key": known.get(e["id"], {}).get("key")}
    close(end)

    result = []
    for s in spans:
        # The first news of a span can be a little off; the middle value of them all isn't.
        position = (s["wall"] - median(s["offsets"])) * s["rate"]
        start, stop = seconds(s["wall"]), seconds(s["until"])
        if start < 0:  # already playing when the recording started
            position, start = position - start * s["rate"], 0.0
        if stop - start < 0.5:
            continue
        if not result or result[-1]["id"] != s["id"]:
            result.append({"id": s["id"], **{k: known.get(s["id"], {}).get(k) for k in ("title", "author", "bpm")}, "armed": [], "spans": []})
        b = result[-1]
        b["key"] = s["key"] or known.get(s["id"], {}).get("key")
        b["spans"].append({"start": round(start, 3), "end": round(stop, 3), "position": round(position, 3), "rate": s["rate"]})
    # Who was armed in Live during each beat.
    armed = [(seconds(e["wall"]), e["tracks"]) for e in events if e["event"] == "armed"]
    for i, (at, tracks) in enumerate(armed):
        until = armed[i + 1][0] if i + 1 < len(armed) else float("inf")
        for b in result:
            if at < b["spans"][-1]["end"] and until > b["spans"][0]["start"]:
                b["armed"] += [t for t in tracks if t not in b["armed"]]
    gone = {e["id"] for e in events if e["event"] == "deleted"}
    return [b for b in result if (b["id"] in gone) == deleted]


def armed(folder):
    """The armed tracks: [(start, end, tracks)] in seconds, for the whole jam."""
    events = read(folder)
    seconds = timeline(events)
    turns = [(seconds(e["wall"]), e["tracks"]) for e in events if e["event"] == "armed"] or [(0.0, [])]
    starts = [0.0] + [at for at, _ in turns[1:]] + [float("inf")]
    return [(starts[i], starts[i + 1], tracks) for i, (_, tracks) in enumerate(turns)]


def singers(folder):
    """Who was at the mic: [(start, end, track)] in seconds, for the whole jam. One mic: the first armed track.

    "" when every mic was off: that's recorded too, but it's nobody's take. None if they were off during the
    whole jam: then nobody turns them on here, and it may all be singing.
    """
    events = read(folder)
    seconds = timeline(events)
    turns = []
    for e in events:
        if e["event"] != "armed" or turns and turns[-1][1] == "".join(e["tracks"][:1]):
            continue
        who = "".join(e["tracks"][:1])
        at = seconds(who and e.get("since") or e["wall"])
        if not who or not turns or not turns[-1][1]:  # from one singer to the other, nothing is lost
            at += -EDGE if who else EDGE
        turns.append((max(at, turns[-1][0] if turns else 0.0), who))
    if not any(who for _, who in turns):
        return [(0.0, float("inf"), None)]
    starts = [0.0] + [at for at, _ in turns[1:]] + [float("inf")]
    return [(starts[i], starts[i + 1], name) for i, (_, name) in enumerate(turns)]


def clock(s):
    s = int(s)
    return f"{s // 3600}:{s // 60 % 60:02}:{s % 60:02}" if s >= 3600 else f"{s // 60}:{s % 60:02}"


def duration(s):
    """clock is for a moment, this for how long: "1 h 5 min", "6 min 12 s", "37 s"."""
    h, m, s = int(s) // 3600, int(s) // 60 % 60, int(s) % 60
    return " ".join([f"{h} h"] * (h > 0) + [f"{m} min"] * (m > 0) + [f"{s} s"] * (not h and (s > 0 or not m)))


def write_summary(folder, without=None):
    """prods.txt, for people. without: a beat that's being deleted."""
    events = read(folder)
    start, stop = (next((e for e in events if e["event"] == n), None) for n in ("start", "stop"))
    if not start:
        return
    length = f", {duration(stop['frame'] / start['rate'])} long" if stop else ""
    lines = [f"Jam of {time.strftime('%Y-%m-%d, %H:%M', time.localtime(start['wall']))}{length}", ""]
    for b in beats(folder):
        if b["id"] == without:
            continue
        details = [keyparse.name(b["key"]) if b["key"] else "Chromatic", f"{b['bpm']} BPM" if b["bpm"] else "", " + ".join(b["armed"])]
        lines += [f"{clock(b['spans'][0]['start'])} to {clock(b['spans'][-1]['end'])}  {b['title'] or b['id']}",
                  "    " + ", ".join(d for d in details if d), f"    https://youtu.be/{b['id']}", ""]
    (Path(folder) / "prods.txt").write_text("\n".join(lines))
