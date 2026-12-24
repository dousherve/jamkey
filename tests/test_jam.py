"""Records with a pretend sound card and a pretend Ableton. No sound, no internet, nothing written in ~/Music."""
import json, os, pathlib, socket, subprocess, sys, tempfile, threading, time, urllib.request, wave
ROOT = pathlib.Path(__file__).parent.parent
sys.path[:0] = [str(ROOT / "helper"), str(ROOT / "tests")]
import numpy as np
import fake_card, jamlog
ORIGIN = [l for l in (ROOT / "helper/server.py").read_text().splitlines() if l.startswith("ORIGIN")][0].split('"')[1]
A, B = "a" * 11, "b" * 11
armed = ["LH"]


class Rig:
    """A helper with its own ports, folders and Ableton."""
    def __init__(self, port, **env):
        self.got = []; self.port, self.tmp = port, pathlib.Path(tempfile.mkdtemp())
        self.env = {**os.environ, "JAMKEY_YT_DLP": str(ROOT / "tests/fake_yt_dlp.py"), "JAMKEY_PORT": str(port), "JAMKEY_LIVE_PORT": str(port + 1), "JAMKEY_CACHE": str(self.tmp / "b.json"), "JAMKEY_JAMS": str(self.tmp / "jams"),
                    "JAMKEY_STATE": str(self.tmp / "recording.json"), "JAMKEY_SETTINGS": str(self.tmp / "settings.json"), "JAMKEY_PROJECTS": str(self.tmp / "projects"), "JAMKEY_FAKE_CARD": str(ROOT / "tests/fake_card.py"), **env}
        (self.tmp / "jams").mkdir()
        self.live = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); self.live.bind(("127.0.0.1", port + 1))
        threading.Thread(target=self.answer, daemon=True).start()

    def answer(self):
        while True:
            d, a = self.live.recvfrom(1024)
            d = json.loads(d); self.got.append(d)
            self.live.sendto(json.dumps({"singers": [{"name": n, "armed": n in armed} for n in ("LH", "Napp")], "project": None} if "ask" in d or "arm" in d else d if "tempo" in d else {"voices": 2}).encode(), a)

    def helper(self):
        self.p = subprocess.Popen([sys.executable, str(ROOT / "helper/server.py")], env=self.env, stdout=subprocess.PIPE); self.p.stdout.readline(); return self

    def post(self, path, /, **body):
        r = urllib.request.Request(f"http://127.0.0.1:{self.port}{path}", json.dumps(body).encode(), {"Origin": ORIGIN})
        return json.load(urllib.request.urlopen(r, timeout=15))

    def rec(self, path="/status", **body): return {k: v for k, v in self.post(path, **body).items() if k not in ("singers", "project")}
    def pos(self, video, t, playing=True): return self.post("/position", id=video, at=time.time() * 1000, t=t, rate=1, playing=playing)
    def jams(self): return sorted((self.tmp / "jams").iterdir())


def read(path):
    with wave.open(str(path)) as w:
        raw = np.frombuffer(w.readframes(w.getnframes()), np.uint8).reshape(-1, w.getnchannels(), 3)
        assert w.getsampwidth() == 3 and w.getframerate() == 48000
    return (np.concatenate([np.zeros((*raw.shape[:2], 1), np.uint8), raw], 2).copy().view("<i4")[:, :, 0] >> 8)


def test_a_jam():
    global armed
    r = Rig(47920).helper()
    assert r.rec() == {"recording": None, "recordProblem": None}
    r.post("/play", id=A, title="Dark type beat", description="Key: F minor\n138 BPM")
    s = r.post("/record", on=True); assert abs(s["recording"] / 1000 - time.time()) < 3, s
    assert r.post("/record", on=True)["recording"] == s["recording"] and len(r.jams()) == 1  # twice changes nothing
    t0 = time.time(); r.pos(A, 60.0); time.sleep(3); r.pos(A, 60 + time.time() - t0); r.pos(B, 5, False)  # another tab, paused
    jump = time.time(); r.pos(A, 10.0); time.sleep(2); armed = ["Napp"]
    r.post("/play", id=B, title="Sad type beat", description="90 / Am"); t1 = time.time(); r.pos(B, 0.0); time.sleep(3)
    r.post("/choose", id=B, root=4, mode="minor"); time.sleep(1); r.pos(B, time.time() - t1, False); paused = time.time(); time.sleep(1)
    # Live opens another set: the helper restarts, the recording goes on.
    r.p.terminate(); r.p.wait(5); time.sleep(1); r.helper(); assert r.post("/status")["recording"] == s["recording"]
    time.sleep(1); e = r.rec("/record", on=False); assert e == {"recording": None, "recordProblem": None, "jams": str(r.tmp / "jams")}, e
    jam, = r.jams(); assert not (r.tmp / "recording.json").exists()
    voice, heard = read(jam / "voice.wav"), read(jam / "heard.wav"); assert len(voice) == len(heard) and voice.shape[1] == 1 and heard.shape[1] == 2
    assert abs(len(voice) / 48000 - (time.time() - s["recording"] / 1000)) < 1.5
    b = jamlog.beats(jam); assert [x["id"] for x in b] == [A, B], b
    assert b[0]["key"] == {"root": 5, "mode": "minor"} and b[0]["bpm"] == 138 and b[1]["key"] == {"root": 4, "mode": "minor"} and b[1]["bpm"] == 90
    assert b[0]["armed"][0] == "LH" and "Napp" in b[1]["armed"], b
    (s1, s2), (s3,) = b[0]["spans"], b[1]["spans"]
    assert abs(s1["position"] - 60) < .02 and abs(s2["position"] - 10) < .02 and abs(s3["position"]) < .02, b
    assert abs(s3["end"] - s3["start"] - (paused - t1)) < .05
    # The log's times land on the right sample of the recording.
    for wall, span in ((t0, s1), (jump, s2), (t1, s3)):
        i = round(span["start"] * 48000); want = round(wall * 48000) % fake_card.PERIOD
        found = next(k for k in range(-2400, 2400) if np.array_equal(heard[i:i + 64, 0], fake_card.NOISE[(want + k + np.arange(64)) % fake_card.PERIOD]))
        assert abs(found) < 480, (found, "samples off")
    text = (jam / "prods.txt").read_text(); assert "F Minor, 138 BPM, LH" in text and f"youtu.be/{B}" in text and "E Minor" in text, text
    r.p.terminate(); print(text)

def test_problems():
    r = Rig(47930, JAMKEY_FAKE_MISSING="1").helper(); s = r.rec("/record", on=True)
    assert s == {"recording": None, "recordProblem": "Plug in the Scarlett to record", "jams": str(r.tmp / "jams")} and not r.jams(), s; r.p.terminate()
    r = Rig(47940, JAMKEY_FAKE_UNPLUG="2").helper(); assert r.post("/record", on=True)["recording"]; time.sleep(6.5)
    s = r.post("/status"); assert s["recording"] is None and "unplugged" in s["recordProblem"], s
    assert abs(len(read(r.jams()[0] / "voice.wav")) / 48000 - 2) < .1 and (r.jams()[0] / "prods.txt").exists(); r.p.terminate()

def test_quick_clicks():
    r = Rig(47980).helper()
    for _ in range(3): assert r.post("/record", on=True)["recording"]; assert r.post("/record", on=False)["recording"] is None
    assert len(r.jams()) == 3; r.p.terminate()
    r = Rig(47990); (r.tmp / "jams").rmdir(); (r.tmp / "jams").write_text(""); r.helper()
    assert r.rec("/record", on=True) == {"recording": None, "recordProblem": f"Couldn't write in {r.tmp / 'jams'}", "jams": str(r.tmp / "jams")}; r.p.terminate()

def test_live_closed_and_long_jams():
    r = Rig(47950, JAMKEY_STALE="3", JAMKEY_MAX_BYTES="1000000").helper(); r.post("/record", on=True); time.sleep(4); r.p.kill(); time.sleep(9)
    jam, = r.jams(); e = jamlog.read(jam); assert e[-1]["event"] == "stop" and e[-1]["reason"] == "closed", e[-1]
    parts = sorted(jam.glob("heard*.wav")); assert len(parts) > 1, parts  # split before 4 GB, without losing a sample
    whole = np.concatenate([read(jam / f"heard{n}.wav") for n in [""] + [f" {k}" for k in range(2, len(parts) + 1)]])[:, 0]
    assert len(whole) == e[-1]["frame"]; k = int(np.flatnonzero(fake_card.NOISE == whole[0])[0])
    k = next(k for k in np.flatnonzero(fake_card.NOISE == whole[0]) if np.array_equal(whole[:64], fake_card.NOISE[(k + np.arange(64)) % fake_card.PERIOD]))
    assert np.array_equal(whole, fake_card.NOISE[(k + np.arange(len(whole))) % fake_card.PERIOD])

def test_recorder_killed():
    r = Rig(47960).helper(); r.post("/record", on=True); time.sleep(7)
    os.kill(json.loads((r.tmp / "recording.json").read_text())["pid"], 9); time.sleep(.5); s = r.post("/status")
    assert s["recording"] is None and "unexpectedly" in s["recordProblem"], s
    assert len(read(r.jams()[0] / "voice.wav")) > 4 * 48000; r.p.terminate()

def test_a_damaged_log():
    """After a power cut, the log may be anything: the helper starts, and what was recorded stays."""
    r = Rig(48200); start = json.dumps({"event": "start", "wall": time.time(), "device": "Fake", "rate": 48000}).encode()
    def left(name, log, **files):
        jam = r.tmp / "jams" / name; jam.mkdir(); log is None or (jam / "log.jsonl").write_bytes(log)
        for n, size in files.items(): (jam / (n if n[0] == "." else n.replace("_", "."))).write_bytes(bytes(size))
        (r.tmp / "recording.json").write_text(json.dumps({"folder": str(jam), "pid": 999999}))  # its recorder is gone
        r.helper(); s = r.rec(); r.p.terminate(); r.p.wait(5); assert not (r.tmp / "recording.json").exists() and s["recording"] is None; return jam, s["recordProblem"]
    for n, log in enumerate((bytes(500), start[:40], start[:-1], None, start + b"\n" + '{"event": "beat", "title": "\u00e9'.encode()[:-1], b'[]\n{}\n3\n{"event": "start"}\n{"event": "stop", "wall": NaN}\n')):
        jam, problem = left(f"cut {n}", log, voice_wav=5000, notes_json=2); assert (jam / "voice.wav").stat().st_size == 5000 and "unexpectedly" in problem, (n, problem)
    assert left("two", b"", voice_wav=44, **{"voice 2_wav": 45})[0].exists() and left("mine", b"", lyrics_txt=5)[0].exists() and left("gone", None)[0].exists() is False
    assert not left("header only", b"", voice_wav=44, heard_wav=44, **{".DS_Store": 9})[0].exists() and not left("nothing", start[:40])[0].exists()  # nothing was recorded
    for state in ("[]", "[oops", '{"folder": 3, "pid": 1}', '{"folder": "/", "pid": null}'): (r.tmp / "recording.json").write_text(state); r.helper(); assert r.rec()["recording"] is None; r.p.terminate(); r.p.wait(5)
    jam = r.jams()[0]; jamlog.add(jam, "star"); jamlog.add(jam, "star"); assert (jam / "log.jsonl").read_bytes().count(b"\n") == 3 and len(jamlog.read(jam)) == 2  # what comes after a line cut short is still read

def test_old_jams_are_kept():
    r = Rig(47970); old = r.tmp / "jams" / "2026-01-01 20.00.00"; old.mkdir(); (old / "voice.wav").write_text("x"); (old / "log.jsonl").write_text("{}")
    os.utime(old / "log.jsonl", (time.time() - 400 * 86400,) * 2)
    r.helper(); r.post("/record", on=True); time.sleep(3); r.post("/record", on=False); assert (old / "voice.wav").exists() and len(r.jams()) == 2; r.p.terminate()

def test_beats_saved_with_the_jam():
    r = Rig(48100, JAMKEY_ENOUGH="2.5").helper(); log = r.tmp / "yt.log"; r.env["FAKE_YT_LOG"] = str(log); r.p.terminate(); r.p.wait(5); r.helper()
    C, D = "c" * 11, "d" * 11; old = r.tmp / "jams/Prods"; old.mkdir(); (old / f"Kept [{B}].m4a").write_text("the lesser one"); (old / f"Kept [{B}].wav").write_text("kept earlier")
    def open_beat(i): r.post("/play", id=i, title=f"{i[0]} type beat", description="100 / Am")
    for i in (A, B, C, D): open_beat(i)
    r.post("/record", on=True)
    def over(i, seconds, start=0):
        if i[0] != "e": open_beat(i)
        r.pos(i, start); time.sleep(seconds); r.pos(i, start + seconds, False)
    over(A, 1.5); over(C, 1.2); over(A, 1.5, 60); over("e" * 11, 3); over(B, 3)  # A in two parts, C only skipped through, E isn't a beat
    open_beat(D); r.pos(D, 0); time.sleep(3); r.post("/record", on=False); r.p.terminate(); r.p.wait(5)  # Live closed at once: D comes next time
    jam, = [j for j in r.jams() if j != old]; r.helper(); time.sleep(5)
    files = {p.name: p.read_bytes()[:12] for p in (jam / "Prods").iterdir()}
    assert files == {f"a type beat [{A}].wav": (wav := files[f"a type beat [{A}].wav"]), f"b type beat [{B}].wav": b"kept earlier", f"d type beat [{D}].wav": wav} and wav[8:] == b"WAVE", files
    assert {e["id"]: e["file"] for e in jamlog.read(jam) if e["event"] == "audio"} == {i: f"Prods/{i[0]} type beat [{i}].wav" for i in (A, B, D)}
    assert jamlog.beats(jam)[-1]["spans"][-1]["end"] < 16 and sorted(log.read_text().split()) == [A, D], log.read_text()  # each once, B not at all
    (jam / f"Prods/a type beat [{A}].wav").unlink(); r.post("/settings", jamBeats=False); r.p.terminate(); r.p.wait(5); r.helper()
    r.post("/record", on=True); over(C, 3); r.post("/record", on=False); time.sleep(4); assert log.read_text().split().count(A) == 1 and C not in log.read_text(); r.p.terminate()

def test_tempo_and_forgetting():
    r = Rig(48110).helper(); tempos = lambda: [d["tempo"] for d in r.got if "tempo" in d]
    beat = dict(id=A, title="Dark type beat", description="Key: F minor\n138 BPM"); other = dict(id=B, title="Sad type beat", description="90 / Am")
    r.post("/play", **beat); assert tempos() == []  # off at first
    assert r.post("/settings", tempo=True)["tempo"] is True and tempos() == [138]  # at once
    r.post("/choose", id=A, root=1, mode="minor"); r.post("/play", **beat); assert tempos() == [138]  # changed by hand in Live? It stays.
    r.post("/play", **other); r.post("/play", **beat); assert tempos() == [138, 90, 138]
    r.post("/play", id="c" * 11, title="Type beat", description="Key: C minor"); assert tempos() == [138, 90, 138]  # no BPM: left alone
    r.post("/settings", tempo=False); r.post("/play", **other); assert len(tempos()) == 3
    s = r.post("/play", **beat); assert s["source"] == "you" and s["key"]["root"] == 1 and r.post("/settings")["remembered"] == 3
    s = r.post("/play", **beat, again=True); assert s["source"] == "description" and s["key"]["root"] == 5 and s["voices"] == 2 and r.got[-1] == {"root": 5, "mode": "minor"}, s
    r.post("/choose", id=A, root=1, mode="minor"); r.post("/choose", id=B, root=2, mode="minor"); saved = lambda: json.loads((r.tmp / "b.json").read_text())
    assert r.post("/forget")["remembered"] == 0 and saved() == {} and r.post("/beat", id=A)["key"]["root"] == 1  # still playing
    assert r.post("/play", **other)["key"]["root"] == 9 and r.post("/play", **beat)["key"]["root"] == 5 and set(saved()) == {A, B}
    r.post("/forget"); r.post("/choose", id=A, root=3, mode="major"); assert saved()[A]["key"]["root"] == 3; r.p.terminate()

if __name__ == "__main__":
    def run(n, f):
        try: f(); print("ok  ", n)
        except Exception as e: failed.append(n); print("FAIL", n, repr(e)[:600])
    failed = []; ts = [threading.Thread(target=run, args=x) for x in list(globals().items()) if x[0].startswith("test_")]
    [t.start() for t in ts]; [t.join() for t in ts]; sys.exit(bool(failed))
