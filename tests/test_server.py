"""Runs the real helper with a stand-in for Ableton. Needs internet (downloads one beat)."""
import json, os, pathlib, socket, subprocess, sys, tempfile, threading, time, urllib.request, urllib.error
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

def main():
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
        assert kept.name == "Melodic Type Beat [OISWVLo9_8o].wav" and kept.stat().st_size > 2e7 and json.load(open(tmp + "/downloads.json"))[0]["path"] == str(kept), kept
        assert "2 ch,  48000 Hz, Float32" in subprocess.run(["/usr/bin/afinfo", str(kept)], capture_output=True, text=True, check=True).stdout; print("ok   beat kept, plays on a Mac")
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
main()
