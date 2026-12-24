"""Runs the real helper with a stand-in for Ableton. The last test needs internet (downloads one beat)."""
import http.client, json, os, pathlib, socket, subprocess, sys, tempfile, threading, time, urllib.request, urllib.error
ROOT = pathlib.Path(__file__).parent.parent
ORIGIN = [l for l in (ROOT / "helper/server.py").read_text().splitlines() if l.startswith("ORIGIN")][0].split('"')[1]
got = []

def fake_live(port):
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); s.bind(("127.0.0.1", port))
    while True:
        d, a = s.recvfrom(1024); d = json.loads(d); "ask" in d or got.append(d); s.sendto(b'{"voices": 2}', a)

def post(path, body, origin=ORIGIN):
    r = urllib.request.Request("http://127.0.0.1:47910" + path, json.dumps(body).encode(), {"Origin": origin})
    try: return json.load(urllib.request.urlopen(r, timeout=5))
    except urllib.error.HTTPError as e: return e.code

# Offline: what goes wrong on the Mac, with test_jam's pretend Ableton and YouTube.
sys.path.insert(0, str(ROOT / "tests"))
from test_jam import Rig, A, B
C, D, F = "c" * 11, "d" * 11, dict(title="Dark type beat", description="Key: F minor\n142.5 BPM")
def keys(r): return [d for d in r.got if "root" in d]
def stop(r): r.p.terminate(); r.p.wait(5)

class Set(Rig):
    """Live answers what we want."""
    reply = {"voices": 0}
    def answer(self):
        while True:
            d, a = self.live.recvfrom(1024); d = json.loads(d); self.got.append(d)
            self.live.sendto(json.dumps({"singers": [], "project": self.reply.get("project"), "open": self.reply.get("open")} if "ask" in d else d if "tempo" in d else self.reply).encode(), a)

def raw(r, path, body, **headers):
    c = http.client.HTTPConnection("127.0.0.1", r.port, timeout=5); c.request("POST", path, body, {"Origin": ORIGIN, **headers}); return c.getresponse().status

def refused(r, path, /, **body):
    try: r.post(path, **body)
    except urllib.error.HTTPError as e: return e.code

def test_trying_again():
    """Chrome plays the beat again while Live has no AutoTune: nothing is written again. And a saved set is known at once."""
    r = Set(48310).helper(); r.post("/settings", tempo=True); s = r.post("/play", id=A, **F); assert s["bpm"] == 142.5 and s["current"] == A and [d["tempo"] for d in r.got if "tempo" in d] == [142.5], s
    r.post("/record", on=True); log = lambda: [json.loads(l) for l in (r.jams()[0] / "log.jsonl").read_text().splitlines() if '"event": "beat"' in l]; before = (r.tmp / "b.json").stat().st_mtime_ns, len(log()), len(keys(r))
    for _ in range(3): assert r.post("/play", id=A, **F)["voices"] == 0
    assert ((r.tmp / "b.json").stat().st_mtime_ns, len(log()), len(keys(r))) == (before[0], before[1], before[2] + 3)  # Live is asked again, and nothing else
    r.reply = {"voices": 0, "singers": [], "project": None}; r.post("/status"); r.reply = {"voices": 0, "tempo": 0, "singers": [], "project": "Song"}; s = r.post("/play", id=A, **F); assert s["project"] == "Song", s  # the set was saved just now
    assert s["open"] is None; r.reply["open"] = A; time.sleep(1.1); assert r.post("/status")["open"] == A; r.reply["open"] = None; time.sleep(1.1); assert r.post("/status")["open"] is None  # its project is ready in Live
    r.reply = {"voices": 2}; r.post("/play", id=B, title="Sad type beat", description="90 / Am"); assert len(log()) == before[1] + 1 and log()[-1]["bpm"] == 90; r.post("/record", on=False); stop(r)

def test_a_new_helper():
    # Live opens another set: another helper, which knows nothing of a beat whose key wasn't found.
    r = Rig(48350).helper(); r.post("/play", id=B, title="Sad type beat", description="90 / Am"); s = r.post("/status"); run = s["run"]; assert s["current"] == B; stop(r); r.helper(); s = r.post("/status"); assert s["run"] != run and s["current"] is None, s
    assert refused(r, "/choose", id=C, root=3, mode="minor") == 400; s = r.post("/choose", id=C, root=3, mode="minor", title="New type beat", author="Me", description="92,5 BPM"); assert s["key"] == {"root": 3, "mode": "minor"} and (s["status"], s["source"], s["bpm"]) == ("ready", "you", 92.5), s
    assert refused(r, "/choose", id=D, root=99, mode="minor", title="x") == refused(r, "/choose", id=D, mode="odd", title="x") == 400 and r.post("/beat", id=D)["status"] == "unknown"; r.post("/play", id=C, title="New type beat", description="92,5 BPM"); assert keys(r)[-1]["root"] == 3
    # Remembered by an older jamkey: read again when the description is there.
    stop(r); (r.tmp / "b.json").write_text(json.dumps({A: {"title": "x", "author": "", "status": "ready", "source": "description", "key": {"root": 9, "mode": "minor"}, "bpm": 142}, B: {"title": "x", "author": "", "status": "ready", "source": "you", "key": {"root": 9, "mode": "minor"}, "bpm": 142}})); r.helper()
    s = r.post("/play", id=B, title="I Am type beat | 142.5 BPM", description="Free"); assert s["key"]["root"] == 9 and s["bpm"] == 142.5; assert r.post("/play", id=A, title="I Am type beat | 142.5 BPM")["key"]["root"] == 9; r.post("/play", id=B, title="x"); s = r.post("/play", id=A, title="I Am type beat | 142.5 BPM", description="Free"); assert s["status"] == "listening" and s["key"] is None, s; stop(r)

def test_a_full_disk():
    # The disk is full: no file can be written, not even helper.log. The key follows all the same.
    r = Rig(48320); log = open(r.tmp / "helper.log", "w"); r.p = subprocess.Popen(["/bin/sh", "-c", 'ulimit -f 0; exec "$0" "$1"', sys.executable, str(ROOT / "helper/server.py")], env=r.env, stdout=log, stderr=log)
    for _ in range(50):
        try: r.post("/status"); break
        except OSError: time.sleep(.1)
    assert r.post("/play", id=A, **F)["key"]["root"] == 5 and keys(r)[-1]["root"] == 5 and r.post("/choose", id=A, root=1, mode="minor")["voices"] == 2 and keys(r)[-1]["root"] == 1 and not (r.tmp / "b.json").exists() and (r.tmp / "helper.log").stat().st_size == 0; stop(r)
    os.environ["JAMKEY_SETTINGS"] = str(r.tmp / "settings.json"); import server, types; full = r.tmp / "full"; full.mkdir(); (full / "helper").mkdir(); full.chmod(0o500); server.HERE = full / "helper"
    server.subprocess = types.SimpleNamespace(run=lambda *a, **k: types.SimpleNamespace(stdout="/Applications/Ableton Live 12 Intro.app/Contents/MacOS/Live\n")); server.note_live(); server.subprocess = subprocess

def test_the_search_ends():
    # yt-dlp isn't there, or the audio can't be read: the search ends, and a project doesn't wait for ever.
    def ends(r, video):
        for _ in range(100):
            if (s := r.post("/beat", id=video)["status"]) != "listening": return s
            time.sleep(.1)
    r = Rig(48330, JAMKEY_YT_DLP="/nowhere/yt-dlp").helper(); r.post("/play", id=A, title="Sad type beat"); assert ends(r, A) == "failed" and r.post("/play", id=A, title="Sad type beat")["status"] == "listening" and ends(r, A) == "failed"; stop(r)
    wrong = r.tmp / "yt-dlp"; wrong.write_text("#!/bin/sh\nexit 0"); wrong.chmod(0o755); r.env["JAMKEY_YT_DLP"] = str(wrong); r.helper(); r.post("/play", id=B, title="Sad type beat"); assert ends(r, B) == "failed"; stop(r)
    os.environ["JAMKEY_SETTINGS"] = str(r.tmp / "settings.json"); import server; b = {"title": "x", "status": "listening", "bpm": None}; server.beats[A] = b; real, server.analyze = server.analyze, lambda *a: 1 / 0; server.listen(A, b); assert b["status"] == "failed"; server.analyze = real

def test_odd_requests():
    r = Rig(48340).helper()
    for body in (b"[]", b"3", b'"x"', b"null", b""): assert raw(r, "/settings", body) == raw(r, "/player", body) == 400, body
    assert raw(r, "/status", b"{}", **{"Content-Length": "-1"}) == raw(r, "/status", b"{}", **{"Content-Length": "x"}) == raw(r, "/player", b'{"tab": 1, "next": [1]}') == 400 and refused(r, "/play", id="é" * 11, title="x") == 400 and raw(r, "/status", b"{}") == 200; stop(r)

def test_an_old_guess():
    """An older jamkey was a little off: the BPM is found again when the beat is opened. Not the key, nor a written BPM."""
    from test_analyze import RATE, beat; import wave
    r = Rig(48360); sound = r.tmp / "107.wav"; log = r.tmp / "asked"; no = r.tmp / "no"; r.env.update(FAKE_YT_SOUND=str(sound), FAKE_YT_LOG=str(log), FAKE_YT_REFUSE=str(no), JAMKEY_BEATS=str(r.tmp / "beats"))
    with wave.open(str(sound), "wb") as w: w.setparams((1, 2, RATE, 0, "NONE", None)); w.writeframes((beat(107, 40).clip(-1, 1) * 32767).astype("<i2").tobytes())
    old = {"title": "Sad type beat", "author": "", "status": "ready", "source": "audio", "key": {"root": 9, "mode": "minor"}, "options": [{"root": 9, "mode": "minor"}], "bpm": 103, "bpmGuess": True}; saved = lambda: json.loads((r.tmp / "b.json").read_text())
    (r.tmp / "b.json").write_text(json.dumps({A: old, B: {**old, "source": "you"}, C: {**old, "bpmGuess": False}, D: old})); r.helper(); r.post("/settings", tempo=True); r.post("/record", on=True)
    def checked(video):
        for _ in range(150):
            if not (s := r.post("/beat", id=video))["checking"]: return s
            time.sleep(.1)
    no.touch(); s = r.post("/play", id=A, title="Sad type beat"); assert (s["status"], s["key"], s["bpm"], s["checking"]) == ("ready", old["key"], 103, True), s  # at once, as before
    assert checked(A)["bpm"] == 103 and "bpmChecked" not in saved()[A]; r.post("/play", id=A, title="Sad type beat"); assert not r.post("/beat", id=A)["checking"]  # YouTube refused: not again and again
    no.unlink(); r.post("/play", id=B, title="Sad type beat"); s = checked(B); assert (s["bpm"], s["bpmGuess"], s["source"], s["key"]) == (107, True, "you", old["key"]) and saved()[B]["bpm"] == 107, s
    assert [d["tempo"] for d in r.got if "tempo" in d] == [103, 103, 107] and keys(r)[-1]["root"] == 9; assert [e["bpm"] for e in map(json.loads, (r.jams()[0] / "log.jsonl").read_text().splitlines()) if e["event"] == "beat" and e["id"] == B] == [103, 107]
    r.post("/play", id=A, title="Sad type beat"); assert checked(A)["bpm"] == 107; asked = log.read_text(); r.post("/play", id=B, title="Sad type beat"); assert not r.post("/beat", id=B)["checking"]  # once is enough
    s = r.post("/play", id=C, title="Sad type beat"); assert (s["bpm"], s["bpmGuess"]) == (103, False); s = r.post("/play", id=D, title="Sad type beat | 103 BPM"); assert (s["bpm"], s["bpmGuess"]) == (103, False), s
    r.post("/record", on=False); time.sleep(.5); stop(r)

def test_a_slip_of_the_producer():
    """189 is written, but it plays at 107: jamkey hears it, says so, and follows what it hears. Skipping through beats downloads nothing."""
    from test_analyze import RATE, beat; import wave
    r = Rig(48380, JAMKEY_CHECK=".6"); sound = r.tmp / "107.wav"; log = r.tmp / "asked"; log.touch(); r.env.update(FAKE_YT_SOUND=str(sound), FAKE_YT_LOG=str(log), JAMKEY_BEATS=str(r.tmp / "beats"))
    with wave.open(str(sound), "wb") as w: w.setparams((1, 2, RATE, 0, "NONE", None)); w.writeframes((beat(107, 40).clip(-1, 1) * 32767).astype("<i2").tobytes())
    r.helper(); r.post("/settings", tempo=True); r.post("/record", on=True); play = lambda v, bpm: r.post("/play", id=v, title="Sad type beat", description=f"Key: Ebm, BPM: {bpm}")
    def checked(video):
        for _ in range(150):
            if not (s := r.post("/beat", id=video))["checking"]: return s
            time.sleep(.1)
    s = play(A, 189); assert (s["status"], s["bpm"], s["checking"]) == ("ready", 189, True), s; play(B, 107); play(C, 214); time.sleep(.3); play(D, 107); time.sleep(.5); assert A not in log.read_text() and B not in log.read_text() and C not in log.read_text(), log.read_text()
    s = checked(D); assert s["bpm"] == 107 and "bpmWritten" not in s, s; play(C, 214); s = checked(C); assert s["bpm"] == 214 and "bpmWritten" not in s, s  # twice as fast is another way to count
    play(A, 189); s = checked(A); assert (s["bpm"], s["bpmWritten"], s["bpmGuess"], s["key"]["root"]) == (107, 189, False, 3), s; assert [d["tempo"] for d in r.got if "tempo" in d][-2:] == [189, 107]
    assert [e["bpm"] for e in map(json.loads, (r.jams()[0] / "log.jsonl").read_text().splitlines()) if e["event"] == "beat" and e["id"] == A][-1] == 107
    asked = log.read_text(); play(B, 107); s = play(A, 189); assert (s["bpm"], s["bpmWritten"], s["checking"]) == (107, 189, False), s; assert log.read_text() == asked  # remembered
    play(D, 107); s = play(A, 107); assert s["bpm"] == 107 and "bpmWritten" not in s, s; r.post("/record", on=False); time.sleep(.5); stop(r)  # the producer has corrected it

def test_a_real_beat():
    if os.environ.get("JAMKEY_NO_YOUTUBE"): return print("skipped: YouTube refuses the servers that run these tests")
    threading.Thread(target=fake_live, args=(47911,), daemon=True).start()
    tmp = tempfile.mkdtemp(); env = {**os.environ, "JAMKEY_PORT": "47910", "JAMKEY_LIVE_PORT": "47911", "JAMKEY_CACHE": tmp + "/b.json", "JAMKEY_JAMS": tmp + "/jams", "JAMKEY_STATE": tmp + "/recording.json", "JAMKEY_SETTINGS": tmp + "/settings.json"}
    p = subprocess.Popen([sys.executable, str(ROOT / "helper/server.py")], env=env, stdout=subprocess.PIPE)
    p.stdout.readline()
    try:
        assert post("/play", {"id": "a" * 11, "title": "x"}, "https://evil.example") == 403
        assert post("/play", {"id": "../../etc", "title": "x"}) == 400
        assert post("/play", {"id": "a" * 11, "title": "How to cook pasta"})["status"] == "notbeat" and not got
        r = post("/play", {"id": "b" * 11, "title": "Trap type beat", "description": "140 BPM\nKey: Bbm"})
        assert (r["status"], r["key"], r["bpm"], r["voices"]) == ("ready", {"root": 10, "mode": "minor", "note": "Bb"}, 140, 2), r
        assert got[-1] == {"root": 10, "mode": "minor"}
        c = lambda root: post("/choose", {"id": "b" * 11, "root": root, "mode": "minor"})["key"]
        assert c(0) == {"root": 0, "mode": "minor"} and c(10)["note"] == "Bb"  # changed your mind: spelled as before
        print("ok   described key, security checks")
        assert post("/settings", {"keepDays": 7})["keepDays"] == 7
        # An untagged beat goes Chromatic at once, then to the key found in the audio (really D# minor).
        beat = {"id": "OISWVLo9_8o", "title": "Melodic Type Beat"}
        t = time.time(); r = post("/play", beat); assert r["status"] == "listening" and got[-1]["mode"] == "chromatic", r
        post("/play", {"id": "b" * 11, "title": "Trap type beat"}); assert got[-1]["root"] == 10  # flick away...
        r = post("/play", beat); assert r["status"] == "listening", r  # ...and back
        n = len(got); r = post("/stop", {"id": beat["id"]}); assert r["status"] == "skipped", r  # turned off while listening
        time.sleep(6); assert len(got) == n, got[n:]
        t = time.time(); r = post("/play", beat); assert r["status"] == "listening", r  # and on again
        print("ok   turned off, Live left alone")
        while r["status"] == "listening" and time.time() - t < 60: time.sleep(.3); r = post("/beat", {"id": beat["id"]})
        assert r["status"] == "ready" and r["key"] == {"root": 3, "mode": "minor"} and got[-1] == r["key"], r
        print(f"ok   heard {r['key']} ~{r['bpm']} BPM in {time.time()-t:.1f}s, options {len(r['options'])}")
        t = time.time(); folder = pathlib.Path(tmp, "jams/Prods"); post("/play", {"id": "b" * 11, "title": "Trap type beat"})  # kept even after moving on
        while not os.path.exists(tmp + "/downloads.json") and time.time() - t < 40: time.sleep(.3)
        kept, = folder.iterdir()
        assert kept.name == "Melodic Type Beat [OISWVLo9_8o].m4a" and 2e6 < kept.stat().st_size < 1e7 and json.load(open(tmp + "/downloads.json"))[0]["path"] == str(kept), kept
        assert "44100" in subprocess.run(["/usr/bin/afinfo", str(kept)], capture_output=True, text=True, check=True).stdout; print("ok   beat kept, plays on a Mac")
        written = {**beat, "description": "133 / Dm"}
        post("/play", {"id": "b" * 11, "title": "Trap type beat"}); r = post("/play", written)
        assert (r["source"], r["key"], r["bpm"]) == ("description", {"root": 2, "mode": "minor"}, 133) and got[-1] == r["key"], r
        print("ok   a written key replaces a guessed one")
        r = post("/choose", {"id": beat["id"], "root": 5, "mode": "minor"}); assert got[-1] == {"root": 5, "mode": "minor"} and r["source"] == "you"
        assert post("/choose", {"id": beat["id"], "root": 99, "mode": "minor"}) == 400
        assert json.load(open(tmp + "/b.json"))[beat["id"]]["key"]["root"] == 5
        post("/play", {"id": "b" * 11, "title": "Trap type beat"}); assert post("/play", written)["key"]["root"] == 5
        print("ok   manual correction, remembered")
    finally:
        p.terminate(); p.wait(5)
    print("ok   helper stops cleanly")

if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_") and (len(sys.argv) < 2 or n in sys.argv): f(); print("ok  ", n)
