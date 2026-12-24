"""A made-up jam with known timings: finding it, listening to it, and making a project from it. No internet, no Ableton."""
import json, os, pathlib, tempfile, time, urllib.request, wave
TMP = pathlib.Path(tempfile.mkdtemp())
os.environ.update(JAMKEY_SETTINGS=str(TMP / "settings.json"), JAMKEY_JAMS=str(TMP / "jams"), JAMKEY_PROJECTS=str(TMP / "projects"), JAMKEY_BEATS=str(TMP / "beats"))
from test_jam import Rig, A, B, ORIGIN, read
import numpy as np
import jamlog, library, lyrics, project, record, settings, share, sound
RATE, LATE = 48000, 0.047  # the beat was really this much further than Chrome said
rng = np.random.default_rng(3)

def write(path, x, channels):
    y = np.repeat(np.clip(x * 2**23, -2**23, 2**23 - 1).astype("<i4")[:, None], channels, 1)
    w = record.Wav(path, channels, RATE); w.write(y.reshape(-1, 1).view(np.uint8).reshape(-1, 4)[:, :3].tobytes()); w.close()

def music(seconds, bpm=120):
    """Hits on every beat, each a bit different, and a tone."""
    t = np.arange(round(seconds * RATE)) / RATE; x = .05 * np.sin(2 * np.pi * 110 * t)
    for k in range(int(seconds * bpm / 60)):
        i = round(k * 60 / bpm * RATE); n = min(6000, len(x) - i); x[i:i + n] += rng.normal(0, .3, n) * np.exp(-np.arange(n) / 1500)
    return x

BEAT = music(60)

def fake_jam(name, tracks=("2 Nova", "3 Juno"), loopback=True):
    """A plays 5-35 s from its start (sung at 12), then 40-60 s from 0:05 (sung at 47: the same place). Juno: 65-80 s from 0:20 (sung at 70). B: 82-90 s."""
    jam = TMP / "jams" / name; (jam / "beats").mkdir(parents=True); n, t0 = 95 * RATE, time.time() - 500; put = lambda e, at, **d: jamlog.add(jam, e, wall=t0 + at, **d)
    voice, heard = rng.normal(0, .0003, n), rng.normal(0, .001, n)
    put("start", 0, device="Fake", rate=RATE); put("files", 0, frame=0, voice="voice.wav", **({"heard": "heard.wav"} if loopback else {}))
    for k in range(0, 95, 5): put("clock", k, frame=k * RATE)
    put("armed", .1, tracks=[tracks[0]] if tracks else [])
    put("beat", 1, id=A, title="Dark / type beat", author="Someone", key={"root": 5, "mode": "minor"}, bpm=120); put("beat", 81, id=B, title="Skipped type beat", key=None, bpm=None)
    def play(video, at, position, seconds):
        for k in range(0, seconds, 5): put("pos", at + k, id=video, t=position + k, rate=1, playing=True)
        put("pos", at + seconds, id=video, t=position + seconds, rate=1, playing=False)
        i, j = round(at * RATE), round((position + LATE) * RATE); heard[i:i + seconds * RATE] += BEAT[j:j + seconds * RATE] * .5
    def sing(at, seconds=3):
        i, m = at * RATE, seconds * RATE; x = .2 * np.sin(2 * np.pi * 300 * np.arange(m) / RATE); voice[i:i + m] += x
        if tracks: heard[i:i + m] += x
    play(A, 5, 0, 30); sing(12); play(A, 40, 5, 20); sing(47)
    if tracks: put("armed", 62, tracks=[tracks[1]])
    play(A, 65, 20, 15); sing(70); play(B, 82, 0, 8); put("star", 48.5)
    write(jam / "voice.wav", voice, 1); loopback and write(jam / "heard.wav", heard, 2); write(jam / "beats/a.wav", BEAT, 2)
    put("stop", 95, frame=n, reason="stopped"); jamlog.add(jam, "audio", id=A, file="beats/a.wav"); return jam

def test_takes_and_project():
    jam = fake_jam("one"); template = TMP / "t.als"; template.write_bytes(b"live set"); project.template = lambda: template
    path = project.make(jam, A); plan = json.loads((path.parent / "jamkey.json").read_text())
    assert path == TMP / "projects/Dark/Dark.als" and path.read_bytes() == b"live set" and (path.parent / "Ableton Project Info").is_dir()
    assert [(c["singer"], c["take"], c["file"].split("/")[-1]) for c in plan["clips"]] == [("2 Nova", 1, "Nova take 1 (1).wav"), ("2 Nova", 2, "Nova take 2 (2).wav"), ("3 Juno", 1, "Juno take 1 (3).wav")], plan["clips"]
    # Sung 7 s into the beat, 12 s, and 25 s, with half a second before.
    for c, sung in zip(plan["clips"], (7, 12, 25)):
        x = np.abs(read(path.parent / c["file"])[:, 0] / 2**23); begins = c["at"] + np.flatnonzero(x > .05)[0] / RATE
        assert abs(begins - sung - LATE) < .002, (c, begins)
        assert 3.9 < c["seconds"] < 4.2 and abs(len(x) / RATE - c["seconds"]) < 1e-3
    assert (plan["bpm"], plan["key"], plan["title"]) == (120, {"root": 5, "mode": "minor"}, "Dark / type beat") and abs(plan["beatSeconds"] - 60) < .01 and plan["size"] == 8
    # A beat whose first bar comes 1.3 s after its start. It waits, and where the voices are in the beat doesn't change.
    listen, project.bars = project.bars, lambda path: {"bpm": 120, "one": 1.3, "half": None}; waits = project.make(jam, A, name="Waits"); project.bars = listen; waits = json.loads((waits.parent / "jamkey.json").read_text())
    assert plan["start"] == 0 and abs(waits["start"] - .7) < 1e-9 and waits["clips"] == plan["clips"], waits
    text = (path.parent / "Beat.txt").read_text(); assert "By Someone" in text and f"youtu.be/{A}" in text and "F Minor" in text and "BPM: 120" in text, text
    part = project.make(jam, A, library.back(library.parts(jam, A), 31, 40)); clips = json.loads((part.parent / "jamkey.json").read_text())["clips"]  # only 41-50 s of the jam
    assert part.parent.name == "Dark 2" and [(c["singer"], c["take"]) for c in clips] == [("2 Nova", 1)], clips
    named = project.make(jam, A, name="Mine: 1"); assert named.name == "Mine 1.als" and named.parent.name == "Mine 1" and library.view(jam)["beats"][0]["suggested"] == project.suggested(A, "Dark / type beat", "Someone")
    empty = project.make(jam, A, [(5, 8)]); assert json.loads((empty.parent / "jamkey.json").read_text())["clips"] == []

def test_opening_a_project():
    """From the Jams page: the set saved last, and never in the middle of a take."""
    from test_project import Studio
    r = Studio(48150); jam = fake_jam("six"); jam.rename(r.tmp / "jams/six"); ask = dict(jam="six", id=A); folder = r.tmp / "projects/Dark"; shown = lambda: next(j for j in r.post("/jams")["jams"] if j["id"] == "six")["beats"][0]["project"]
    r.post("/record", on=True); a = r.post("/project", **ask); assert a == {"problem": f"Open it after the jam: the project is in {folder}"} and not r.opened() and shown(), a
    assert r.post("/project", **ask, lang="fr")["problem"].startswith("À ouvrir après la jam\u00a0:") and not r.opened() and r.files("projects") == ["Dark"]; r.post("/record", on=False)
    assert r.post("/project", **ask) == {"project": str(folder)} and r.opened() == [str(folder / "Dark.als")]
    (folder / "My song.als").write_text("saved by hand"); (folder / "._My song.als").write_text("x"); os.utime(folder / "Dark.als", (1, 1)); r.post("/project", **ask); assert r.opened()[-1] == str(folder / "My song.als")
    (folder / "Dark.als").unlink(); assert shown(); r.post("/project", **ask); assert r.opened()[-1] == str(folder / "My song.als") and r.files("projects") == ["Dark"]
    (folder / "My song.als").unlink(); assert not shown(); r.post("/project", **ask); assert r.files("projects") == ["Dark", "Dark 2"]; r.stop()

def test_sung_before_the_beat():
    """What was sung just before the beat began is left out, instead of making a clip shorter than nothing."""
    jam = fake_jam("seven"); project.template = lambda: TMP / "t.als"; (TMP / "t.als").write_bytes(b"live set"); p = library.jamlog.beats(jam)[0]["spans"][0]; take = lambda start, end: {"singer": "2 Nova", "take": 1, "start": start, "end": end, "position": start - p["start"], "pass": p}
    was = project.takes, sound.shift; project.takes, sound.shift = lambda *_: [take(5, 5.32), take(5, 5.34), take(5, 9)], lambda *_: -.34
    try: clips = json.loads((project.make(jam, A).parent / "jamkey.json").read_text())["clips"]
    finally: project.takes, sound.shift = was
    assert [(c["at"], c["seconds"]) for c in clips] == [(0, 3.66)], clips

def test_shift():
    jam = fake_jam("two"); heard = sound.Sound(jam, "heard"); beat = BEAT.astype(np.float32)
    assert abs(sound.shift(beat, heard, RATE, 5, 35, 0) - LATE) < 1e-4 and abs(sound.shift(beat, heard, RATE, 5, 35, .2) - LATE + .2) < 1e-4
    assert sound.shift(music(60).astype(np.float32), heard, RATE, 5, 35, 0) is None  # another beat: don't guess

def test_page():
    fake_jam("three"); r = Rig(48120, JAMKEY_JAMS=str(TMP / "jams")).helper(); jam = next(j for j in r.post("/jams")["jams"] if j["id"] == "three"); a, b = jam["beats"]
    assert abs(jam["length"] - 95) < .01 and (a["id"], a["singers"], a["starred"], a["project"], a["author"]) == (A, ["2 Nova", "3 Juno"], True, False, "Someone") and 11 < a["sung"] < 13 and abs(a["length"] - 65) < .1, a
    assert abs(a["stars"][0] - 38.5) < .05 and b["sung"] == 0 and not b["starred"], (a, b)  # 30 s of the first pass, then 8.5
    w = r.post("/wave", jam="three", id=A); n = len(w["heard"]); assert n == 600 == len(w["voice"]) == len(w["sung"]); at = [i * 65 / n for i, s in enumerate(w["sung"]) if s]; assert abs(at[0] - 6.5) < .3 and abs(at[-1] - 58.5) < .3, (at[0], at[-1])
    q = urllib.request.Request("http://127.0.0.1:48120/audio", json.dumps({"jam": "three", "id": A}).encode(), {"Origin": ORIGIN}); (TMP / "a.wav").write_bytes(urllib.request.urlopen(q).read())
    with wave.open(str(TMP / "a.wav")) as f: assert (f.getnchannels(), f.getframerate()) == (2, RATE) and abs(f.getnframes() / RATE - 65) < .01; x = np.frombuffer(f.readframes(f.getnframes()), "<i2").reshape(-1, 2)[:, 0] / 32768
    i = round((30 + 1) * RATE); h = sound.Sound(TMP / "jams/three", "heard").read(41 * RATE, 41 * RATE + 100)[:, 0]; assert abs(x[i:i + 100] - h).max() < 1e-3  # the second pass follows the first
    p, q = library.parts(TMP / "jams/three", A)[0]; i = round(q * RATE) - round(p * RATE); assert abs(x[i - 5:i + 5]).max() < 1e-3  # without a click
    r.post("/note", jam="three", id=A, star=False); r.post("/note", jam="three", id=A, note="fast verse"); s = r.post("/note", jam="three", name="Christmas"); assert s["name"] == "Christmas" and (s["beats"][0]["starred"], s["beats"][0]["note"]) == (False, "fast verse"), s
    (TMP / "log.jsonl").touch(); (TMP / "jams/log.jsonl").touch()
    for bad in (dict(jam="..", id=A), dict(jam="", id=A), dict(jam=".", id=A), dict(jam="../jams/three", id=A), dict(jam="nope", id=A), dict(jam="three", id="c" * 11)): assert r.post("/wave", **bad)["problem"] in ("This jam isn't there any more", "This beat isn't in that jam") and (bad["id"] != A or "jam isn't there" in r.post("/wave", **bad)["problem"]), bad
    (TMP / "jams/log.jsonl").unlink()
    r.p.terminate()

def test_odd_lines():
    """No line in a jam's log can hide that jam, or the others."""
    jam = fake_jam("odd"); before = library.describe(jam); fake_jam("odd's neighbour"); good = (jam / "log.jsonl").read_text().split("\n")[:-1]; odd = []; maybe = ("title", "author", "key", "bpm", "heard")
    for event in {e["event"]: e for e in map(json.loads, good)}.values():
        for k in event.keys() - {"device"}:
            for v in (None, [], {}, "x", -1e300, float("nan"), float("inf"), True, [[1]], 10**400):
                fine = k in maybe and v is None or type(v) is type(event[k]) is str or k == "playing" and v is True or k == "tracks" and v == []
                if not fine: odd.append(json.dumps({**event, k: v}))
            if k not in maybe: odd.append(json.dumps({x: y for x, y in event.items() if x != k}))
    odd += ["", "3", "null", "[]", "{}", "[" * 100000, "\0\0", json.dumps({**json.loads(good[0]), "rate": 0}), *(json.dumps({"event": "beat", "wall": 1, "id": A, "key": key}) for key in ({"root": 12, "mode": "minor"}, {"root": 1}, {"root": 1, "mode": "x"}, {"root": 1, "mode": "major", "note": ""})), good[0][:-9]]
    (jam / "log.jsonl").write_bytes("\n".join(x for i, o in enumerate(odd) for x in (o, *good[i:i + 1])).encode() + b"\n" + "{\u00e9".encode()[:-1])
    left = [e for e in jamlog.read(jam) if e not in map(json.loads, good)]; assert not left, left[:5]
    assert len(odd) > 100 and jamlog.read(jam) == [json.loads(x) for x in good] and library.describe(jam) == before
    jamlog.write_summary(jam); names = lambda: {j["id"] for j in library.jams()}; assert {"odd", "odd's neighbour"} <= names()
    (jam / "notes.json").write_text('{"beats": 3}'); assert "odd's neighbour" in names(); (jam / "notes.json").unlink()  # nor anything else in its folder
    jamlog.add(jam, "beat", id=A, title="One\u2028two\udc00", key=None); assert jamlog.read(jam)[-1]["title"] == "One\u2028two?"

def test_share():
    fake_jam("five"); r = Rig(48140, JAMKEY_JAMS=str(TMP / "jams")).helper(); made = r.post("/share", jam="five", id=A, start=31, end=40); folder = TMP / "jams/Shared"
    assert made == {"name": "Dark type beat (five 0.31-0.40).m4a", "folder": str(folder)} and [p.name for p in folder.iterdir()] == [made["name"]], (made, list(folder.iterdir()))
    q = lambda **b: urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:48140/shared", json.dumps(b).encode(), {"Origin": ORIGIN})); a = q(name=made["name"]); assert a.headers["Content-Type"] == "audio/mp4" and a.read() == (folder / made["name"]).read_bytes()
    sound.to_wav(folder / made["name"], TMP / "s.wav", RATE); x = sound.wav_samples(TMP / "s.wav"); y = sound.Sound(TMP / "jams/five", "heard").read(41 * RATE, 50 * RATE)[:, 0]
    assert abs(len(x) / RATE - 9) < .05 and .8 < abs(x).max() < 1 and abs(x[-20:]).max() < .02, (len(x) / RATE, abs(x).max())  # loud, and fades out
    n = min(len(x), len(y)); assert np.corrcoef(x[RATE:n - RATE], y[RATE:n - RATE])[0, 1] > .98  # the same passage: 1 s to 10 s into the second pass
    assert r.post("/share", jam="five", id=A)["name"] == "Dark type beat (five).m4a" and r.post("/share", jam="five", id=A, start=31, end=40) == made and len(list(folder.iterdir())) == 2
    for bad in ("../three/log.jsonl", "nope.m4a"): assert b"problem" in q(name=bad).read()
    assert "problem" in r.post("/share", jam="five", id=A, start=500, end=600) and len(r.post("/jams")["jams"]) == len(list((TMP / "jams").glob("*/log.jsonl"))); r.p.terminate()

def test_every_mic_off():
    """It's all recorded, but what's heard with every mic off is nobody's: no take, no singer."""
    jam = fake_jam("off"); log = jam / "log.jsonl"; events = [e for e in map(json.loads, log.read_text().splitlines()) if e["event"] != "armed"]; t0 = events[0]["wall"]
    turn = lambda at, *tracks, **more: events.append({"event": "armed", "wall": t0 + at, "tracks": list(tracks), **more})
    turn(.1); turn(13, "2 Nova", since=t0 + 12.5); turn(14); turn(14.1); turn(47.5, "2 Nova"); turn(47.9, "2 Nova", since=t0 + 47); turn(60); log.write_text("".join(json.dumps(e) + "\n" for e in events))  # the first one was turned on in Live, seen half a second later
    got = [(t["singer"], t["take"], round(t["start"], 1), round(t["end"], 1)) for t in project.takes(jam, A)]; assert got == [("2 Nova", 1, 12.3, 14.2), ("2 Nova", 2, 47.3, 50.5)], got  # not what was sung at 70 s
    a = library.describe(jam)["beats"][0]; assert a["singers"] == ["2 Nova"] and abs(a["sung"] - 5.1) < .2, a
    whose = [x["singer"] for x in lyrics.with_singers([(12.5, 13.5, "x"), (30, 31, "x"), (48, 49, "x"), (70, 71, "x")], jamlog.singers(jam))]; assert whose == ["2 Nova", "2 Nova"], whose

def test_nobody_armed():
    jam = fake_jam("four", ()); assert library.describe(jam)["beats"][0]["singers"] == [] and {t["singer"] for t in project.takes(jam, A)} == {None}
    length, chunks = library.audio(jam, A); data = b"".join(chunks); x = np.frombuffer(data[44:], "<i2")[::2] / 32768; assert len(data) == length and abs(x[8 * RATE:9 * RATE]).max() > .15  # the voice wasn't in Live: added

def test_other_cards():
    """Other sample rates, and a card without a loopback: then you hear the voice alone, and the takes go where Chrome said."""
    global RATE, BEAT
    was = RATE, BEAT; template = TMP / "t.als"; template.write_bytes(b"live set"); project.template = lambda: template
    try:
        for RATE, loopback in ((44100, True), (192000, True), (96000, False)):
            BEAT = music(60); jam = fake_jam(name := f"at {RATE}", loopback=loopback); w = library.wave(jam, A); at = [i * 65 / 600 for i, s in enumerate(w["sung"]) if s]
            assert abs(at[0] - 6.5) < .3 and abs(at[-1] - 58.5) < .3 and max(w["voice"]) == 100 and max(w["heard"]) == (100 if loopback else 0), (RATE, at[0], at[-1])
            size, chunks = library.audio(jam, A); data = b"".join(chunks); x = np.frombuffer(data[44:], "<i2")[::2] / 32768; assert len(data) == size and int.from_bytes(data[24:28], "little") == RATE and abs(x[8 * RATE:9 * RATE]).max() > .15
            if not loopback: assert abs(x[20 * RATE:30 * RATE]).max() < .01  # no beat, and somebody was armed
            path = project.make(jam, A, name=name); clips = json.loads((path.parent / "jamkey.json").read_text())["clips"]; assert len(clips) == 3
            for c, sung in zip(clips, (7, 12, 25)): assert abs(c["at"] + np.flatnonzero(np.abs(read(path.parent / c["file"], RATE)[:, 0] / 2**23) > .05)[0] / RATE - sung - (LATE if loopback else 0)) < .002, (RATE, c)
            settings.save(jams=str(TMP / "jams")); sound.to_wav(share.make(jam, A, 5, 14), TMP / "r.wav", 48000); x = sound.wav_samples(TMP / "r.wav"); assert abs(len(x) / 48000 - 9) < .06 and .4 < abs(x).max() < 1.05, (RATE, len(x) / 48000, abs(x).max())
    finally: RATE, BEAT = was; settings.save(jams=None)

def test_singer_and_star():
    r = Rig(48130).helper(); r.post("/play", id=A, title="Dark type beat", description="138 / Fm"); r.post("/record", on=True); time.sleep(1)
    s = r.post("/singer", name="Juno"); assert {"arm": "Juno"} in r.got and [x["name"] for x in s["singers"]] == ["Nova", "Juno"], s
    r.post("/singer", name=None); assert {"arm": None} in r.got; r.post("/star"); r.post("/record", on=False); events = [e["event"] for e in jamlog.read(r.jams()[0])]; assert "star" in events and "armed" in events, events
    for _ in range(50):
        if (r.jams()[0] / ".loudness.npz").exists(): break
        time.sleep(.1)
    else: raise AssertionError("no loudness")
    r.p.terminate()

if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"): f(); print("ok  ", n)
