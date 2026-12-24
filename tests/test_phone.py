"""The phone page's door, with a pretend phone, extension and Ableton. No internet, nothing on the network."""
import hashlib, hmac, html.parser, http.client, json, os, pathlib, re, secrets, shutil, socket, stat, sys, threading, time, urllib.error
from test_jam import Rig, A, B, ROOT
import lang, phone

def name(): return phone.name()

class Phone:
    def __init__(self, port, secret): self.port, self.secret, self.run, self.last = port, secret, "", None
    def send(self, method, path, body=b"", **headers):
        c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=25); c.request(method, path, body, headers); r = c.getresponse(); return r.status, r.read(), dict(r.getheaders())
    def raw(self, path, body, signature=None, host=None):
        once = secrets.token_hex(4); signature = signature or hmac.new(self.secret.encode(), f"{self.run}\n{once}\n{path}\n".encode() + body, hashlib.sha256).hexdigest()
        self.last = {"X-Jamkey": f"{self.run} {once} {signature}", **({"Host": host} if host else {})}
        code, out, _ = self.send("POST", path, body, **self.last); return code, json.loads(out)
    def ask(self, path, /, **body):
        body = json.dumps({"me": "phone", **body}).encode(); code, out = self.raw(path, body)
        if code == 401: self.run = out["run"]; code, out = self.raw(path, body)
        return out if code == 200 else code

def rig(port, **env):
    r = Rig(port, JAMKEY_PHONE_HOST="127.0.0.1", JAMKEY_PHONE_PORT=str(port + 2), **env); r.env["JAMKEY_PHONE"] = str(r.tmp / "phone.json"); return r.helper()
def secret(r): return json.loads((r.tmp / "phone.json").read_text())["secret"]
def closed(port):
    try: Phone(port, "").send("GET", "/")
    except ConnectionRefusedError: return True
def later(f, *a, **k):
    out = []
    def go():
        try: out.append(f(*a, **k))
        except OSError as e: out.append(e)  # the helper stopped
    t = threading.Thread(target=go, daemon=True); t.start(); wait = lambda: (t.join(25), out[0])[1]; wait.done = lambda: bool(out); return wait

def test_french():
    page = (ROOT / "helper/phone.html").read_text(); table = re.search(r"const FR = (\{.*?\n\});", page, re.S); french = json.loads(table[1]); script = page.replace(table[0], "").split("<script>")[1]
    said = set(re.findall(r'"((?:[^"\\]|\\.)*)"', " ".join(re.findall(r"\bt\(([^()]*)", script)))) - {"minor"}; bare = []  # t(a ? "x" : "y") counts for both
    class Texts(html.parser.HTMLParser):
        def handle_starttag(self, tag, attrs):
            self.tag, attrs = tag, dict(attrs); self.t = "data-t" in attrs or "lang" in attrs; said.update(attrs[a] for a in ("aria-label", "placeholder") if a in attrs)
        def handle_data(self, text):
            if text.strip() and self.tag not in ("style", "script", "title"): said.add(text) if self.t else bare.append(text)
    Texts().feed(page.split("<script>")[0]); said.difference_update({"English", "Français"})
    assert not bare, bare  # words on the page that nobody translates
    assert said == set(french), (said - set(french), set(french) - said)
    rest = re.sub(r"\bt\([^()]*\)", "", re.sub(r"//.*|const DO_RE_MI.*", "", script)); left = [x for x in re.findall(r'"([A-Z][a-z]+[^"]*)"', rest) + re.findall(r"`([A-Z][a-z]+ [^`]*)`", rest) if x not in ("English", "Français", "X-Jamkey", "NotAllowedError", "Enter")]; assert not left, left
    assert json.loads(re.search(r"const DO_RE_MI = (.*?);", page)[1]) == lang.NOTES  # the same notes as on the Mac
    for en, fr in french.items():
        assert fr and re.findall(r"\{\w+\}", en) == re.findall(r"\{\w+\}", fr) and not re.search(r"[^ ][?!:;»]|«[^ ]|\b(vous|votre|beats?)\b", fr), fr

def test_door():
    r = rig(48600); assert closed(48602) and r.post("/phone") == {"on": False} and not (r.tmp / "phone.json").exists()  # off until turned on
    with socket.create_server(("127.0.0.1", 48602)): assert [r.post("/phone", **x)["problem"] for x in ({"on": True, "lang": "fr"}, {})] == ["Impossible d'ouvrir le port 48602 pour les téléphones", "Couldn't open port 48602 for phones"]
    r.post("/phone", on=False)
    s = r.post("/phone", on=True); assert s["on"] and s["phones"] == 0 and s["problem"] is None and len(s["code"]) == len(s["code"][0]) >= 29, s
    key = secret(r); assert len(key) == 22 and stat.S_IMODE(os.stat(r.tmp / "phone.json").st_mode) == 0o600
    p = Phone(48602, key); code, page, headers = p.send("GET", "/"); assert code == 200 and b"Search beats" in page and key.encode() not in page and "default-src 'none'" in headers["Content-Security-Policy"]
    assert [p.send("GET", x)[0] for x in ("/icon.png", "/home-icon.png", "/phone.json", "/../phone.json", "/settings", "//etc/passwd")] == [200, 200, 404, 404, 404, 404]
    icon = p.send("GET", "/home-icon.png")[1]; assert icon[:4] == b"\x89PNG" and icon[25] == 2 and icon == (ROOT / "helper/home-icon.png").read_bytes()  # opaque: iOS paints what's see-through black
    assert p.send("GET", "/", Host="evil.example")[0] == p.send("GET", "/", Host="127.0.0.1.evil.example:48602")[0] == 403 and p.send("GET", "/", Host=f"{name().upper()}:48602")[0] == 200
    assert p.raw("/state", b"{}")[0] == 401; assert p.ask("/state")["beat"] is None
    unsigned = f"{p.run}\nx\n/state\n{{}}"; assert p.raw("/state", b"{}", "0" * 64)[0] == p.raw("/state", b"{}", "\u00e9")[0] == p.raw("/state", b"{}", host="evil.example")[0] == Phone(48602, "").send("POST", "/state", b"{}", **{"X-Jamkey": f"{p.run} x {hmac.new(b'', unsigned.encode(), hashlib.sha256).hexdigest()}"})[0] == 403
    assert p.raw("/star", b"{}")[0] == 200; assert p.send("POST", "/star", b"{}", **p.last)[0] == 403  # overheard and sent again
    assert p.raw("/star", b"{}")[0] == 200; assert p.send("POST", "/record", b"{}", **p.last)[0] == p.send("POST", "/star", b'{"a":1}', **p.last)[0] == 403  # or changed on the way
    for path in ("/settings", "/folder", "/open", "/forget", "/jams", "/audio", "/share", "/lyrics", "/show", "/note", "/make", "/phone", "/player/", "/orders", "/position", "/"): assert p.ask(path, id=A, which="jams", jam="x", on=True) == 404, path
    assert p.send("POST", "/state", b"x" * 5000)[0] == 403 and p.ask("/record") == p.ask("/player", do="quit") == p.ask("/play", id=A) == p.ask("/line-up", id="../../etc") == p.ask("/search", words=" ") == 400
    try: r.post("/state"); assert False
    except urllib.error.HTTPError as e: assert e.code == 400  # nothing for phones on the Mac's own door
    print("ok   only what's signed, once, and only the page's buttons")
    # Live opens another set: the helper restarts, the phone goes on.
    old = p.last; waiting = later(p.ask, "/state", seen=p.ask("/state")["seen"]); time.sleep(.3); assert r.post("/phone")["phones"] == 1
    r.p.terminate(); r.p.wait(5); r.helper(); time.sleep(.3); assert p.send("POST", "/star", b"{}", **old)[0] == 401 and p.ask("/state")["youtube"] is False
    seen = p.ask("/state")["seen"]; waiting = later(p.ask, "/state", seen=seen); time.sleep(.5); t = time.time(); r.post("/phone", disconnect=True)
    assert waiting() == 403 and time.time() - t < 2 and p.ask("/state") == 403 and secret(r) != key; assert Phone(48602, secret(r)).ask("/state")["beat"] is None
    assert r.post("/phone", on=False) == {"on": False} and closed(48602); r.post("/phone", on=True); assert Phone(48602, secret(r)).ask("/state") and not closed(48602)
    r.p.terminate(); r.p.wait(5)

def test_buttons():
    log = pathlib.Path(__import__("tempfile").mkdtemp()) / "log"; r = rig(48610, FAKE_YT_LOG=str(log)); r.post("/phone", on=True); p = Phone(48612, secret(r)); no = "Open YouTube in Chrome on the Mac first"
    assert p.ask("/player", do="pause")["problem"] == p.ask("/next")["problem"] == no
    seen = p.ask("/state")["seen"]; t = time.time(); assert p.ask("/next", lang="fr")["problem"] == "Ouvre d'abord YouTube dans Chrome sur le Mac" and p.ask("/state", lang="fr", seen=seen)["seen"] != seen and time.time() - t < 2  # each phone has its own language
    tab = lambda n, video, **k: r.post("/player", tab=n, id=video, title=f"Beat {video[:1] if video else ''}", author="Me", **k)
    r.post("/play", id=A, title="Dark type beat", description="Key: F minor\n138 BPM"); tab(1, A, playing=True, next={"id": B, "title": "Next one"}); tab(2, B, playing=False); tab(3, None)
    s = p.ask("/state"); assert s["beat"]["key"] == {"root": 5, "mode": "minor"} and s["beat"]["playing"] and s["next"] == {"id": B, "title": "Next one"} and not s["lined"] and [x["name"] for x in s["singers"]] == ["Nova", "Juno"], s
    t = time.time(); run = r.post("/orders")["run"]; assert time.time() - t < 1  # a helper the extension doesn't know answers at once
    orders = lambda: r.post("/orders", run=run)["orders"]
    def does(path, /, **body): o = later(orders); time.sleep(.2); assert "problem" not in (a := p.ask(path, **body)), a; return o()
    assert does("/player", do="pause") == [{"tab": 1, "order": "pause"}] and does("/next") == [{"tab": 1, "order": "open", "id": B}]
    assert p.ask("/state")["volume"] is None and does("/volume", level=40) == [{"tab": 1, "order": "volume", "level": 40}] and [p.ask("/volume", **x) for x in ({}, {"level": 101}, {"level": -1}, {"level": True}, {"level": "5"}, {"level": 5.5}, {"level": None})] == [400] * 7
    for n in (10, 20, 30): p.ask("/volume", level=n)
    p.ask("/player", do="pause"); assert [(o["order"], o.get("level")) for o in orders()] == [("volume", 30), ("pause", None)]  # sliding: only the last one
    tab(1, A, playing=True, volume=30, next={"id": B, "title": "Next one"}); assert p.ask("/state")["volume"] == 30
    assert does("/mute", on=True) == [{"tab": 1, "order": "mute", "on": True}] and does("/seek", id=A, to=61.5) == [{"tab": 1, "order": "seek", "id": A, "to": 61.5}]
    assert [p.ask("/seek", **{"id": A, "to": 1, **x}) for x in ({"to": -1}, {"to": "5"}, {"to": None}, {"to": True}, {"to": 1e9}, {"to": float("nan")}, {"id": "x"})] == [400] * 7
    at = time.time() * 1000; say = lambda **k: tab(1, A, playing=True, volume=30, next={"id": B, "title": "Next one"}, position={"time": 10, "length": 180.5, "rate": 1, "at": at, **k}); say(); s = p.ask("/state"); assert s["beat"]["position"] == {"time": 10, "length": 180.5, "rate": 1, "at": at}
    say(time=15.1, at=at + 5000); assert p.ask("/state")["seen"] == s["seen"]  # it just went on: nothing to tell
    say(time=60, at=at + 6000); assert p.ask("/state")["beat"]["position"]["time"] == 60; say(time=61, rate=0, at=at + 7000); assert p.ask("/state")["beat"]["position"]["rate"] == 0
    first = later(orders); time.sleep(.2); second = later(orders); time.sleep(.2); p.ask("/player", do="play"); assert first() == [] and second()[0]["order"] == "play"  # Chrome restarted the extension
    assert does("/choose", id=A, root=3, mode="minor") == [{"tab": 1, "order": "look"}] and r.post("/beat", id=A)["key"]["root"] == 3 and p.ask("/choose", id=A, root=99, mode="minor") == 400
    seen = p.ask("/state")["seen"]; w = later(p.ask, "/state", seen=seen); time.sleep(.3); t = time.time(); tab(1, A, playing=False, next={"id": B, "title": "Next one"}); assert w()["beat"]["playing"] is False and time.time() - t < .5  # told at once
    print("ok   playing, next, key")
    found = p.ask("/search", words="  sad   piano "); assert found["words"] == "sad piano type beat" and [(b["title"][:3], b["key"], b["bpm"]) for b in found["beats"]] == [("Sad", {"root": 6, "mode": "minor"} | ({"note": "F#"} if "note" in found["beats"][0]["key"] else {}), 82), ("Ano", None, None)], found
    p.ask("/search", words="sad piano"); p.ask("/search", words="--exec evil beat"); assert log.read_text().splitlines()[-2:] == ["ytsearch20:sad piano type beat", "ytsearch20:--exec evil beat"]
    S, T = "s" * 11, "t" * 11; assert p.ask("/line-up", id=T)["next"] == {"id": T, "title": "Another type beat"} and does("/next")[0]["id"] == T and does("/play", id=S)[0]["id"] == S
    o = later(orders); time.sleep(.2); tab(1, A, playing=False, ended=True, next={"id": B, "title": "x"}); assert o() == [{"tab": 1, "order": "open", "id": T}]  # the beat ended
    tab(1, T, playing=True, next={"id": B, "title": "x"}); s = p.ask("/state"); assert not s["lined"] and s["next"]["id"] == B and s["beat"]["status"] == "notbeat", s
    r.post("/play", id=B, title="Second type beat", description="Key: A minor"); r.post("/play", id=A, title="Dark type beat", description="Key: F minor"); assert [b["id"] for b in p.ask("/last")["beats"]] == [A, B]
    print("ok   search, Play next, last played")
    import test_jam; r.got.clear(); assert p.ask("/singer", name="Nova")["singers"]; assert r.got == [{"arm": "Nova"}], r.got  # Live's answer to this one says who's on: no other question
    test_jam.armed = []; no_mic = p.ask("/singer", name="Nova"); test_jam.armed = ["Nova"]; assert no_mic["problem"].startswith("No mic") and [x["armed"] for x in no_mic["singers"]] == [False, False], no_mic  # refused, and what's true comes with it
    assert not p.ask("/singer", name="Nova").get("problem"); assert p.ask("/star") ["starred"] is False
    assert not any("arm" in g for g in r.got if g != {"arm": "Nova"}); n = sum("arm" in g for g in r.got); assert p.ask("/record", on=True)["recording"] and sum("arm" in g for g in r.got) == n  # recording arms nobody
    assert p.ask("/star")["starred"] and p.ask("/record", on=False)["recording"] is None and len(r.jams()) == 1 and '"star"' in (r.jams()[0] / "log.jsonl").read_text()
    tab(1, A, playing=True); assert {"tab": 1, "order": "look"} in does("/download", id=A)  # YouTube shows it too, and goes on by itself
    r.post("/player", tab=1, gone=True); r.post("/player", tab=2, gone=True); r.post("/player", tab=3, gone=True); assert p.ask("/state")["youtube"] is False and p.ask("/player", do="play")["problem"] == no
    r.p.terminate(); r.p.wait(5); r.env["JAMKEY_FAKE_MISSING"] = "1"; r.helper(); time.sleep(.3)
    assert [p.ask("/record", on=True, lang=x)["recordProblem"] for x in ("fr", "en")] == ["Branche une carte son pour enregistrer, ou choisis un micro dans les réglages de jamkey sur le Mac", "Plug in a sound card to record, or choose a mic in jamkey's settings on the Mac"]; r.p.terminate(); r.p.wait(5)

def test_on_the_mac():
    """Download the beat, make its project: only for the beat playing now, and the phone never learns where things are."""
    from test_project import Studio, DARK
    file = pathlib.Path(__import__("tempfile").mkdtemp()) / "phone.json"; r = Studio(48620, JAMKEY_PHONE_HOST="127.0.0.1", JAMKEY_PHONE_PORT="48622", JAMKEY_PHONE=str(file), FAKE_YT_SLOW=".7"); t = r.tmp
    r.post("/phone", on=True); p = Phone(48622, json.loads(file.read_text())["secret"]); log = []
    def ask(path, /, **body): a = p.ask(path, **body); log.append(json.dumps(a)); return a
    tab = lambda video: r.post("/player", tab=1, id=video, title="Beat", author="Me", playing=True)
    def until(kind, *states, id=A):
        for _ in range(150):
            if (j := ask("/state")["jobs"]) and j["id"] == id and (j[kind] or {}).get("state") in states: return j[kind]
            time.sleep(.1)
        raise AssertionError((j, states))
    r.post("/play", id=B, title="Second type beat", description="Key: A minor"); r.post("/play", id=A, **DARK); assert ask("/state")["jobs"] is None and ask("/project", id=A)["problem"] == "Another beat is playing now"
    tab(A); assert ask("/state")["jobs"] == {"id": A, "name": "Dark", "download": None, "project": None}
    for path in ("/download", "/project"): assert ask(path, id=B, lang="fr")["problem"] == "Une autre prod joue maintenant" and [ask(path, **x) for x in ({}, {"id": None}, {"id": "../../etc"}, {"id": [A]})] == [400] * 4
    assert not r.asked() and not r.files("projects") and not r.files("beats")  # nothing yet
    assert ask("/download", id=A)["jobs"]["download"]["state"] == "downloading"; tab(B); s = ask("/state"); assert s["jobs"] == {"id": B, "name": "Second", "download": None, "project": None} and s["other"]["id"] == A and s["other"]["download"]["state"] == "downloading", s  # still told about it when the next beat starts, whose own sheet opens
    while ask("/state")["other"]: time.sleep(.1)
    tab(A); assert until("download", "saved") == {"state": "saved", "problem": None, "folder": "beats"} and r.files("projects") == [] and not r.opened()
    # While recording: made, not opened. Then a second tap opens it.
    assert ask("/record", on=True)["recording"] and ask("/project", id=A, path="/etc", again=True)["jobs"]["project"]["state"] in ("making", "made"); assert until("project", "made")["folder"] == "Dark"; time.sleep(.3); assert not r.opened()
    ask("/record", on=False); ask("/project", id=A); assert until("project", "opening"); time.sleep(.3); assert r.opened() == [str(t / "projects/Dark/Dark.als")] and r.files("projects") == ["Dark"] and r.asked() == [A]
    # Live restarts the helper: the phone goes on, and the project is there to open again.
    r.stop(); r.helper(); time.sleep(.3); tab(A); assert (j := ask("/state")["jobs"])["project"] == {"state": "made", "problem": None, "folder": "Dark"} and j["download"]["state"] == "saved"
    # What goes wrong: with the folder's name, never the path.
    (t / "open").write_text("#!/bin/sh\nexit 1"); r.post("/play", id=A, **DARK); ask("/project", id=A); assert until("project", "failed")["problem"] == "Ableton couldn't open the project. It's in Dark"
    assert ask("/state", lang="fr")["jobs"]["project"]["problem"] == "Ableton n'a pas pu ouvrir le projet. Il est dans Dark"
    assert not any(str(t) in x for x in log)
    r.stop()

def test_after_another_set():
    """The list on the phone, and the beat lined up, still work when Live has started another helper."""
    r = rig(48630); r.post("/phone", on=True); p = Phone(48632, secret(r)); S, T = "s" * 11, "t" * 11; tab = lambda: r.post("/player", tab=1, id=A, title="Dark type beat", author="Me", playing=True); again = lambda: (r.p.terminate(), r.p.wait(5), r.helper(), time.sleep(.3), tab())
    tab(); p.ask("/search", words="sad"); assert p.ask("/line-up", id=T)["lined"]; again(); s = p.ask("/state"); assert s["lined"] and s["next"] == {"id": T, "title": "Another type beat"}, s
    run = r.post("/orders")["run"]; o = later(r.post, "/orders", run=run); time.sleep(.2); assert p.ask("/play", id=S) == {"now": p.ask("/state")["now"]} or o()["orders"] == [{"tab": 1, "order": "open", "id": S}]; assert p.ask("/line-up", id=S)["next"]["id"] == S and p.ask("/play", id="x" * 11) == 400
    # A key chosen for a beat this helper hasn't met yet, though the list on the phone has it. Never for one that isn't on YouTube.
    assert p.ask("/choose", id=A, root=3, mode="minor", title="Mine")["beat"]["key"] == {"root": 3, "mode": "minor"} and r.post("/beat", id=A)["title"] == "Dark type beat" and p.ask("/choose", id=B, root=3, mode="minor", title="Mine") == 400
    # The next evening: the list still works, but nothing waits in line.
    r.p.terminate(); r.p.wait(5); file = r.tmp / "phone-list.json"; saved = json.loads(file.read_text()); assert saved["lined"]["id"] == S; file.write_text(json.dumps({**saved, "at": saved["at"] - 3600})); r.helper(); time.sleep(.3); tab(); assert not p.ask("/state")["lined"] and p.ask("/line-up", id=T)["lined"]
    for bad in ("[oops", "[]", '{"titles": {"../../etc": "x"}, "lined": null, "at": 0}', '{"titles": {}, "lined": {"id": "%s"}, "at": 9e9}' % T): r.p.terminate(); r.p.wait(5); file.write_text(bad); r.helper(); time.sleep(.3); tab(); assert not p.ask("/state")["lined"] and p.ask("/play", id=T) == 400, bad
    r.p.terminate(); r.p.wait(5)

def test_small_ones():
    r = rig(48650, JAMKEY_FAKE_MISSING="1"); r.post("/phone", on=True); p = Phone(48652, secret(r)); r.p.terminate(); r.p.wait(5)
    # The phone knows the folder's name only.
    (r.tmp / "jams").rmdir(); (r.tmp / "jams").write_text(""); r.helper(); time.sleep(.3); s = [p.ask("/record", on=True), p.ask("/state", lang="fr")]; assert [x["recordProblem"] for x in s] == ["Couldn't write in jams", "Impossible d'écrire dans jams"], s
    assert r.post("/status")["recordProblem"] == f"Couldn't write in {r.tmp}/jams"
    # On, but its port is busy: the extension's question waits all the same.
    r.post("/phone", on=False)
    with socket.create_server(("127.0.0.1", 48652)):
        r.post("/phone", on=True); run = r.post("/orders")["run"]; o = later(r.post, "/orders", run=run); time.sleep(1.5); t = time.time(); r.post("/phone", on=False); assert o() == {"on": False, "run": run, "orders": []} and time.time() - t < 1; assert took(r, run) < 1  # off: at once
        r.post("/phone", on=True); o = later(r.post, "/orders", run=run); time.sleep(1); assert not o.done(); r.post("/phone", on=False); o()
    r.p.terminate(); r.p.wait(5)
    # Settings and phones at the same time. And this Mac's name is asked once, not with each request.
    phone.FILE = r.tmp / "many.json"; wrong = []
    def many():
        try: [phone.save(on=True) for _ in range(50)]
        except OSError as e: wrong.append(e)
    ts = [threading.Thread(target=many) for _ in range(4)]; [t.start() for t in ts]; [t.join() for t in ts]; assert not wrong and phone.load()["on"], wrong[:1]
    calls = []; real, phone.named = phone.subprocess.run, (0, ""); phone.subprocess.run = lambda *a, **k: calls.append(a) or real(*a, **k); names = {phone.name() for _ in range(5)}; assert len(names) == len(calls) == 1; at = phone.named[0]; assert at - time.monotonic() <= 60; phone.named = (time.monotonic() - 1, "old"); assert {phone.name()} == names; phone.subprocess.run = real

def took(r, run): t = time.time(); r.post("/orders", run=run); return time.time() - t

def test_page():
    """The page's own script, with a pretend phone around it."""
    from test_extension import node
    page = (ROOT / "helper/phone.html").read_text(); script = page.split("<script>")[1].split("</script>")[0]
    node("const script = " + json.dumps(script).replace("</", "<\\/") + r""";
      const beat = (id) => ({ id, title: "x", author: "", playing: true, blocked: false, position: null, status: "ready", key: null, bpm: 142.5, voices: 2 }), job = (id, more) => ({ id, name: "Beat " + id[0], download: null, project: null, ...more });
      let state = { recording: null, recordProblem: null, singers: [{ name: "Nova", armed: true }], project: null, beat: beat(A), next: null, lined: false, youtube: true, volume: null, jobs: job(A), other: null }, seen = 0;
      const w = world((path, body) => path === "/state" ? (body.seen === seen ? new Promise((done) => { waiting = () => done({ ...state, seen, now: 0 }); }) : { ...state, seen, now: 0 }) : path === "/record" ? { ...(state = { ...state, recording: body.on ? 1.7e12 : null }), now: 0 } : { ...state, now: 0 }); let waiting;
      const news = async (more) => { state = { ...state, ...more }; seen++; waiting?.(); await settle(); }; w.context.fetch = ((real) => (path, o) => real(path, o))(w.context.fetch);
      const buttons = ["download", "project"].map((k) => Object.assign(new El("button"), { dataset: { get: k } })); w.document.querySelectorAll = (s) => (s === "#files button" ? buttons : s === ".note" ? [w.document.querySelector(".note")] : []); new vm.Script(script).runInContext(w.context); await settle();
      const $ = (s) => w.document.querySelector(s), tap = (el, ms) => { el.fire("pointerdown"); return w.wait(ms).then(() => { el.fire("pointerup"); el.fire("click"); return settle(); }); };
      assert.equal($("#bpm").textContent, "142.5 BPM"); w.eval('lang = "fr"; render()'); assert.equal($("#bpm").textContent, "142,5 BPM"); w.eval('lang = "en"; render()');
      await news({ beat: { ...beat(A), bpm: 89, bpmWritten: 189 } }); assert.equal($("#bpm").textContent, "89 BPM (not 189)"); // the producer's slip
      // A is being downloaded, and B plays: its sheet opens, and stays.
      await news({ beat: beat(B), jobs: job(B), other: job(A, { download: { state: "downloading", problem: null } }) }); $("#get").fire("click"); await settle(); assert($("#files").open); assert.equal(buttons[0].disabled, false); assert.equal($("#called").value, "Beat b");
      await news({ beat: beat(A), jobs: job(A), other: null }); assert(!$("#files").open); // another beat started
      // It fails while B plays: you're told.
      await news({ beat: beat(B), jobs: job(B), other: job(A, { download: { state: "downloading", problem: null } }) }); await news({ other: job(A, { download: { state: "failed", problem: "No download" } }) }); assert.equal($(".note").textContent, "No download");
      // Its project opens: the page knows why the Mac is away.
      await news({ other: job(A, { project: { state: "opening", problem: null } }) }); assert(w.eval("opening") > 0);
      // Hold to stop, and let go whenever you like. Then a tap starts another one.
      const rec = $("#rec"); await tap(rec, 50); assert.equal(w.of("/record").at(-1).on, true); await w.wait(3000); w.forget(); await tap(rec, 5000); assert.deepEqual(w.of("/record").map((x) => x.on), [false]); await w.wait(3000); await tap(rec, 50); assert.deepEqual(w.of("/record").map((x) => x.on), [false, true]);
      await w.wait(3000); w.forget(); await tap(rec, 100); assert.equal(w.of("/record").length, 0); // a stray tap stops nothing""")

def test_at_once():
    """The speaker and the mics change under the finger, before the Mac has done anything. It has the last word."""
    from test_extension import node
    page = (ROOT / "helper/phone.html").read_text(); script = page.split("<script>")[1].split("</script>")[0]
    node("const script = " + json.dumps(script).replace("</", "<\\/") + r"""
      let clock = 0, state = { recording: null, recordProblem: null, singers: [{ name: "Nova", armed: true }, { name: "2 Juno", armed: false }], project: null, beat: null, next: null, lined: false, youtube: true, volume: 68, jobs: null, other: null }, seen = 0, held = [], waiting;
      const arm = (name) => { state = { ...state, singers: state.singers.map((s) => ({ ...s, armed: s.name === name })) }; };
      // The Mac: /state waits for news. The rest waits until the test lets it go: done() does it, done({ problem }) refuses, fail() loses it.
      const w = world((path, body) => path === "/state" ? new Promise((done) => { waiting = (old) => done(old ?? { ...state, seen, now: ++clock }); if (body.seen !== seen) waiting(); })
        : new Promise((done, fail) => { held.push({ path, body, fail: () => fail(Error("lost")), done: (more) => { if (path === "/singer" && !more) arm(body.name); done({ ...(path === "/singer" ? state : {}), ...more, now: ++clock }); return settle(); } }); }));
      const news = async (more) => { state = { ...state, ...more }; seen++; waiting(); await settle(); };
      w.document.querySelectorAll = (s) => (s === ".note" ? [w.document.querySelector(".note")] : []); new vm.Script(script).runInContext(w.context); await settle();
      const $ = (s) => w.document.querySelector(s), note = () => ($(".note").hidden ? "" : $(".note").textContent), mics = () => $("#mic").children.map((b) => +(b.ariaPressed === "true")).join(""), pulse = () => $("#mic").children.some((b) => b.lastChild.classList.contains("busy"));
      const tap = (i) => { $("#mic").fire("click", { target: { closest: () => $("#mic").children[i] } }); return settle(); }, bar = () => [+$("#volume input").value, $("#volume").classList.contains("zero") ? "off" : "on"].join(" "), mute = () => { $("#mute").fire("click"); return settle(); };
      const asked = () => w.sent.filter((x) => x.path !== "/state").map((x) => x.name !== undefined ? x.name : x.level ?? x.on);

      for (const recording of [null, 1.7e12]) { // the same during a recording
        await news({ recording }); arm("Nova"); await news(); w.forget(); assert.equal(mics(), "10"); assert(!pulse());
        await tap(1); assert.equal(mics(), "01"); assert(pulse()); await w.wait(3000); await news({ next: null }); assert.equal(mics(), "01"); // a slow Mac, that still says Nova
        await held.shift().done(); assert.equal(mics(), "01"); assert(!pulse()); assert.deepEqual(asked(), ["2 Juno"]);
        await tap(1); assert.equal(mics(), "00"); await held.shift().done(); assert.equal(mics(), "00"); assert.equal(asked().at(-1), null); assert.equal(note(), "");
      }
      // Fast: one request at a time, and the last tap wins.
      w.forget(); await tap(0); await tap(1); await tap(0); assert.equal(mics(), "10"); assert.equal(held.length, 1); await held.shift().done(); assert.deepEqual([mics(), held.length, asked()], ["10", 0, ["Nova"]]);
      w.forget(); await tap(1); await tap(0); await held.shift().done(); assert.equal(mics(), "10"); await held.shift().done(); assert.deepEqual([mics(), asked()], ["10", ["2 Juno", "Nova"]]);
      // What the Mac said before comes after: old news. What it says next counts, even if it's someone at the Mac who did it.
      const old = { ...state, seen: seen + 1, now: clock }; await tap(1); await held.shift().done(); waiting(old); await settle(); assert.equal(mics(), "01");
      arm("Nova"); await news(); assert.equal(mics(), "10");
      // Refused, no answer from Live, none from the Mac: never lit for nothing.
      await tap(1); arm(null); await held.shift().done({ ...state, problem: "No mic" }); assert.deepEqual([mics(), note()], ["00", "No mic"]);
      await tap(1); assert.equal(note(), ""); await held.shift().done({}); assert.deepEqual([mics(), note()], ["00", "Ableton isn't answering"]);
      await tap(1); assert.equal(mics(), "01"); held.shift().fail(); await settle(); assert.deepEqual([mics(), note()], ["00", "The Mac didn't answer. Try again."]); await w.wait(9000);

      // The speaker. The level comes back with the sound.
      w.forget(); assert.equal(bar(), "68 on"); await mute(); assert.equal(bar(), "0 off"); await w.wait(3000); await news({ next: null }); assert.equal(bar(), "0 off"); await held.shift().done(); await w.wait(100); await news({}); assert.equal(bar(), "0 off"); await news({ volume: 0 }); await w.wait(3000); assert.equal(bar(), "0 off");
      await mute(); assert.equal(bar(), "68 on"); await held.shift().done(); await news({ volume: 68 }); await w.wait(3000); assert.equal(bar(), "68 on"); assert.deepEqual(asked(), [true, false]);
      // Fast taps end on the last one. A slide after a tap wins.
      w.forget(); await mute(); await mute(); await mute(); assert.equal(bar(), "0 off"); await held.shift().done(); await w.wait(100); await held.shift().done(); await w.wait(100); assert.deepEqual([asked(), held.length, bar()], [[true, true], 0, "0 off"]); await news({ volume: 0 }); await w.wait(3000);
      w.forget(); await mute(); w.eval("setVolume(31)"); assert.equal(bar(), "31 on"); await held.shift().done(); await w.wait(100); assert.equal(bar(), "31 on"); await held.shift().done(); await news({ volume: 31 }); await w.wait(3000); assert.deepEqual([asked(), bar()], [[false, 31], "31 on"]);
      // Refused or lost: back to what the Mac says, with the reason.
      await mute(); await held.shift().done({ problem: "No YouTube" }); assert.deepEqual([bar(), note()], ["31 on", "No YouTube"]); await mute(); assert.equal(note(), ""); held.shift().fail(); await settle(); assert.deepEqual([bar(), note()], ["31 on", "The Mac didn't answer. Try again."]);
      // It worked, but YouTube did nothing: what's on screen is true again soon.
      await mute(); await held.shift().done(); await w.wait(1000); assert.equal(bar(), "0 off"); await w.wait(1000); assert.equal(bar(), "31 on");
      // Muted before the page opened: YouTube's level shows as soon as it's known.
      w.eval("loud = 0"); await news({ volume: 0 }); assert.equal(bar(), "0 off"); await mute(); assert.equal(bar(), "50 on"); await news({ volume: 82 }); assert.equal(bar(), "82 on");""")

def test_project_name():
    """A name typed on the phone, or jamkey's. It's only ever a name: never a path, and always in the projects folder."""
    from test_project import Studio, DARK
    file = pathlib.Path(__import__("tempfile").mkdtemp()) / "phone.json"; r = Studio(48640, JAMKEY_PHONE_HOST="127.0.0.1", JAMKEY_PHONE_PORT="48642", JAMKEY_PHONE=str(file)); t = r.tmp; r.post("/phone", on=True); p = Phone(48642, json.loads(file.read_text())["secret"])
    r.post("/play", id=A, **DARK); r.post("/player", tab=1, id=A, title="Beat", author="Me", playing=True); p.ask("/record", on=True)  # so that nothing opens
    around = lambda: sorted(x.name for x in t.iterdir() if x.name not in ("projects", "beats", "yt.log")); before = around()
    for bad in (["x"], {"a": 1}, 7, True, "x" * 201, "../" * 100, "\ud800"): assert p.ask("/project", id=A, name=bad) == 400, bad
    assert p.ask("/state")["jobs"]["project"] is None and not r.files("projects") and not r.asked()
    def make(**name):
        p.ask("/project", id=A, **name); made = pathlib.Path(r.until(A, "making", "made")["folder"]); told = p.ask("/state")["jobs"]["project"]; assert told == {"state": "made", "problem": None, "folder": made.name}, told
        assert made.parent == t / "projects" and r.files("projects") == [made.name] and (made / f"{made.name}.als").exists() and around() == before, name; return made
    for name, want in (("Irréel", "Irréel"), ("../../etc/passwd", "etc passwd"), ("/etc", "etc"), ("..", "Dark"), ("/", "Dark"), ("a\\b:c\n\0d\x7f", "a b c d"), ("  ", "Dark"), (None, "Dark"), ("été 🔥" * 20, "été 🔥" * 18), ("x" * 200, "x" * 180), ("AC/DC: Part 2", "AC DC Part 2"), ("$(x) `y`", "$(x) `y`")):
        made = make(name=name); assert made.name == want, (name, made.name); shutil.rmtree(made)
    assert make().name == "Dark" and make(name="Another").name == "Dark"  # there's one already: it's that one
    assert r.asked() == [A] and not r.opened(); r.post("/record", on=False); r.stop()

if __name__ == "__main__":
    want = sys.argv[1:]
    for n, f in list(globals().items()):
        if n.startswith("test_") and (not want or n in want): f(); print("ok  ", n)
