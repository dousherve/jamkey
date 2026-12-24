"""The phone page: a second, narrow door, this one on the local network, and only while the user has it on.

server.py listens on this Mac only. This one can do what the page's buttons do (ACTIONS below), and nothing else.
Every request is signed with the secret from the QR code. The secret itself is never sent: it's after the # in the
address, which browsers keep for themselves. The rest isn't encrypted: others on the Wi-Fi could read it.

The page can't reach YouTube. What it wants done there waits here for the extension, which asks in /orders.
"""
import base64
import hashlib
import hmac
import ipaddress
import json
import os
import re
import secrets
import subprocess
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import beatfiles
import jam
import keyparse
import lang
import project
import qr
from lang import say

HERE = Path(__file__).resolve().parent
PORT = int(os.environ.get("JAMKEY_PHONE_PORT", 47812))
HOST = os.environ.get("JAMKEY_PHONE_HOST", "0.0.0.0")
FILE = Path(os.environ.get("JAMKEY_PHONE", HERE.parent / "phone.json"))  # {on, secret}: survives restarts
LIST = FILE.with_name("phone-list.json")  # {titles, lined, at}: from one helper to the next, since Live starts another with every set
RUN = secrets.token_hex(8)  # signed too: a request overheard before a restart can't be sent again after it
WAIT = 20  # seconds a question may stay open until there's news
NO_TAB = say("Open YouTube in Chrome on the Mac first")

helper = None  # server.py
door = None  # the server, while it's on
problem = None
bell = threading.Condition(threading.RLock())  # rings when something changed
tabs = {}  # Chrome's YouTube tabs: {tab: {id, title, author, playing, next, volume, position, blocked, at}}
orders = []  # (time, what to do in which tab)
asked = -1e9  # when the extension last came for orders
turn = 0  # and how many times: only its latest question gets them
lined = None  # the beat chosen with Play next
phones = {}  # when each phone was last heard
titles = {}  # what the page was shown: it can play these, and nothing else
named = (0, "")  # until when this Mac's name holds, and the name
found = {}  # latest searches
wanted = None  # the beat a phone last wanted a download or a project of
looked = (None, 0, None)  # the beat whose project we looked for, until when that holds, what we found
used = set()  # signatures already seen


class Problem(Exception):
    """Something to tell the person holding the phone."""


def load():
    try:
        saved = json.loads(FILE.read_text())
        return {"on": saved["on"] is True, "secret": str(saved["secret"])}
    except (OSError, ValueError, KeyError, TypeError):
        return {"on": False, "secret": ""}


def save(**changes):
    with bell:
        new = {**load(), **changes}
        new["secret"] = new["secret"] or secrets.token_urlsafe(16)
        tmp = FILE.with_suffix(".tmp")
        tmp.unlink(missing_ok=True)
        with open(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w") as f:
            json.dump(new, f)
        tmp.replace(FILE)


def remember():
    """This helper is closing: leave the next one what the phones have on screen."""
    try:
        if titles:
            LIST.write_text(json.dumps({"titles": dict(list(titles.items())[-500:]), "lined": lined, "at": time.time()}))
    except Exception:
        pass  # a full disk, for instance. Closing matters more.


def recall():
    global lined
    try:
        saved = json.loads(LIST.read_text())
        titles.update({beat_id(i): str(title) for i, title in saved["titles"].items()})
        if saved["lined"] and 0 <= time.time() - saved["at"] < 600:  # it was for that evening, not for the next one
            lined = known(saved["lined"]["id"])
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        pass


def name():
    """This Mac on the local network. It stays the same when the address changes, and iPhones understand it. Each request needs it: asking the Mac once every 30 seconds is enough."""
    global named
    if time.monotonic() > named[0]:
        out = subprocess.run(["/usr/sbin/scutil", "--get", "LocalHostName"], capture_output=True, text=True).stdout.strip()
        named = (time.monotonic() + 30, f"{out}.local" if out else "localhost")
    return named[1]


# ---- The door

class Server(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, *a):
        self.room = threading.BoundedSemaphore(32)
        super().__init__(*a)

    def verify_request(self, request, address):
        ip = ipaddress.ip_address(address[0])
        return (ip.is_private or ip.is_loopback) and self.room.acquire(blocking=False)

    def process_request_thread(self, request, address):
        try:
            super().process_request_thread(request, address)
        finally:
            self.room.release()

    def handle_error(self, *a):
        pass  # a phone that left in the middle


class Door(BaseHTTPRequestHandler):
    timeout = 10
    language = "en"  # of the phone that asks
    server_version, sys_version = "jamkey", ""

    def expected(self):
        """Only our own name or a plain address: a web site can't pretend to be this Mac (DNS rebinding)."""
        host = self.headers.get("Host", "").rsplit(":", 1)[0].lower()
        return bool(re.fullmatch(r"\d+(\.\d+){3}", host)) or host == name().lower()

    def do_GET(self):
        if not self.expected():
            return self.reply(403, {})
        if self.path == "/icon.png":
            return self.send("image/png", (HERE.parent / "extension/icons/on-128.png").read_bytes())
        if self.path == "/home-icon.png":  # square and opaque: the iPhone rounds it itself
            return self.send("image/png", (HERE / "home-icon.png").read_bytes())
        if self.path != "/":
            return self.reply(404, {})
        page = (HERE / "phone.html").read_text().replace("{awake}", base64.b64encode((HERE / "awake.mp4").read_bytes()).decode())
        self.send("text/html; charset=utf-8", page.encode())

    def do_POST(self):
        try:
            size = int(self.headers.get("Content-Length", 0))
            if not self.expected() or not 0 < size <= 4000:
                return self.reply(403, {})
            body = self.rfile.read(size)
            run, once, signature = (self.headers.get("X-Jamkey", "").split(" ") + ["", "", ""])[:3]
            if run != RUN:
                return self.reply(401, {"run": RUN})
            secret = load()["secret"]
            right = hmac.new(secret.encode(), f"{run}\n{once}\n{self.path}\n".encode() + body, hashlib.sha256).hexdigest()
            if not secret or not hmac.compare_digest(right.encode(), signature.encode()):
                return self.reply(403, {})
            with bell:
                if right in used:
                    return self.reply(403, {})
                used.add(right)
            body = json.loads(body)
            self.language = lang.wanted(body)
            act = ACTIONS.get(self.path)
            if not act:
                return self.reply(404, {})
            if isinstance(body.get("me"), str):
                with bell:
                    phones[body["me"][:40]] = time.monotonic()
            answer = act(body) or {}
            if door is self.server and load()["secret"] == secret:  # it may have been disconnected meanwhile
                return self.reply(200, {**answer, "now": round(time.time() * 1000)})
            self.reply(403, {})
        except Problem as e:
            self.reply(200, {"problem": e.args[0]})
        except (KeyError, ValueError, TypeError, AttributeError):
            self.reply(400, {})
        except OSError as e:
            helper.complain("phone:", self.path, repr(e))

    def reply(self, code, data):
        self.send("application/json", json.dumps(lang.translate(data, self.language)).encode(), code)

    def send(self, kind, out, code=200):
        self.send_response(code)
        for header, value in {"Content-Type": kind, "Content-Length": len(out), "Cache-Control": "no-store", "Referrer-Policy": "no-referrer", "X-Content-Type-Options": "nosniff",
                              "Content-Security-Policy": "default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src 'self' https://i.ytimg.com; media-src data:; connect-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'"}.items():
            self.send_header(header, str(value))
        self.end_headers()
        self.wfile.write(out)

    def log_message(self, *a):
        pass


def start(server):
    """Called once by server.py. The previous helper may still be closing."""
    global helper
    helper = server
    recall()
    if load()["on"]:
        threading.Thread(target=open_door, args=(20,), daemon=True).start()


def open_door(tries=1):
    global door, problem
    for left in range(tries - 1, -1, -1):
        with bell:
            if door or not load()["on"]:
                return
            try:
                door = Server((HOST, PORT), Door)
                problem = None
                threading.Thread(target=door.serve_forever, daemon=True).start()
                return
            except OSError as e:
                problem = say("Couldn't open port {port} for phones", port=PORT)
                left or helper.complain("phone:", repr(e))
        time.sleep(0.5)


def close_door():
    global door, problem
    with bell:
        old, door, problem = door, None, None
        phones.clear()
        bell.notify_all()
    if old:
        old.shutdown()
        old.server_close()


# ---- For the extension, through server.py

def settle(body):
    """The Phone part of the settings sheet."""
    if "on" in body:
        if not isinstance(body["on"], bool):
            raise ValueError("on or off")
        save(on=body["on"])
        open_door() if body["on"] else close_door()
    if body.get("disconnect") is True:
        with bell:
            save(secret=secrets.token_urlsafe(16))
            phones.clear()
            bell.notify_all()
    saved = load()
    if not saved["on"]:
        return {"on": False}
    now = time.monotonic()
    with bell:
        here = sum(now - t < WAIT + 10 for t in phones.values())
    return {"on": True, "code": qr.draw(f"http://{name()}:{PORT}/#{saved['secret']}"), "phones": here, "problem": problem}


def hear(body):
    """A YouTube tab says what it's showing."""
    global lined
    tab = int(body["tab"])
    with bell:
        old = tabs.pop(tab, {})
        if not body.get("gone"):
            video, after = body.get("id"), body.get("next") or {}
            new = tabs[tab] = {"id": beat_id(video) if video else None, "title": str(body.get("title") or "")[:200], "author": str(body.get("author") or "")[:100],
                               "playing": body.get("playing") is True, "blocked": body.get("blocked") is True, "next": None, "volume": level(body.get("volume")), "position": where(body.get("position")), "at": old.get("at", 0)}
            if after and after["id"] != video:
                new["next"] = {"id": beat_id(after["id"]), "title": str(after.get("title") or "")[:200]}
            if new["id"] == old.get("id") and same(old.get("position"), new["position"]):
                new["position"] = old["position"]  # no news for the phones
            if new["id"] != old.get("id") or new["playing"] and not old.get("playing"):
                new["at"] = time.monotonic()
            if lined and lined["id"] == new["id"]:
                lined = None
            elif lined and body.get("ended") is True and front() == tab:
                order("open", id=lined["id"])
        bell.notify_all()


def wait_for_orders(body):
    """The extension's open question: what do the phones want?"""
    global asked, turn
    if body.get("run") != RUN:  # it doesn't know this helper yet: it has to tell about its tabs first
        return {"on": load()["on"], "run": RUN, "orders": []}
    end = time.monotonic() + WAIT
    with bell:
        turn += 1
        mine = turn
        bell.notify_all()
        while True:
            if mine != turn:
                return {"on": True, "run": RUN, "orders": []}
            asked = time.monotonic()
            now = [o for t, o in orders if asked - t < 5]  # too late is worse than never
            orders.clear()
            if now or not load()["on"] or asked >= end:  # on without a door: its port is busy, or not open yet
                return {"on": load()["on"], "run": RUN, "orders": now}
            bell.wait(end - asked)


def beat_id(video):
    if not isinstance(video, str) or not re.fullmatch(r"[\w-]{11}", video, re.ASCII):
        raise ValueError("bad video id")
    return video


def typed(name):
    """A project's name, typed on a phone. The helper takes out what a folder's name can't have."""
    if name is not None:
        if not isinstance(name, str) or len(name) > 200:
            raise ValueError("bad name")
        name.encode()  # half a character isn't text: a ValueError too
    return name


def level(volume):
    """A volume, from 0 to 100. None: not known."""
    if volume is not None and (type(volume) is not int or not 0 <= volume <= 100):
        raise ValueError("bad volume")
    return volume


def number(x, most):
    if type(x) not in (int, float) or not 0 <= x <= most:  # NaN isn't either
        raise ValueError("bad number")
    return x


def where(p):
    """The beat was at `time` seconds, of `length`, at the moment `at` (ms). It moves on at `rate`: 0 when it's paused or loading."""
    return p and {"time": number(p["time"], 1e6), "length": number(p["length"], 1e6), "rate": number(p["rate"], 16), "at": number(p["at"], 1e14)}


def same(a, b):
    return bool(a and b and (a["length"], a["rate"]) == (b["length"], b["rate"]) and abs(a["time"] + (b["at"] - a["at"]) / 1000 * a["rate"] - b["time"]) < 0.3)


def front():
    """The tab that matters: the one playing, else the last one that did."""
    return max(tabs, key=lambda t: (tabs[t]["playing"], tabs[t]["id"] == helper.current, tabs[t]["at"]), default=None)


def order(do, **more):
    with bell:
        tab = front()
        if tab is None or time.monotonic() - asked > WAIT + 10:
            raise Problem(NO_TAB)
        orders[:] = [o for o in orders if do not in ("volume", "seek") or o[1]["order"] != do]  # only the latest matters
        orders.append((time.monotonic(), {"tab": tab, "order": do, **more}))
        bell.notify_all()


def look():
    """The badge on YouTube shows the change at once."""
    try:
        order("look")
    except Problem:
        pass


# ---- For the page

def files(video, before=True):
    """The download and the Ableton project of this beat. before: a project from another day too."""
    how = {"download": helper.download_state(video), "project": helper.project_state(video) or (before and made_before(video)) or None}
    return {"id": video, "name": helper.suggested_name(video), **{k: h and {"state": h["state"], "problem": pathless(h.get("problem")), "folder": h.get("folder") and Path(h["folder"]).name} for k, h in how.items()}}


def under_way(playing):
    """The same for the beat a phone asked for, when another one is playing since: until it's done, or for a moment when it failed."""
    if wanted and wanted != playing:
        mine = files(wanted, before=False)
        return mine if any(mine[k] and mine[k]["state"] in ("downloading", "making", "opening", "failed") for k in ("download", "project")) else None


def made_before(video):
    """A project from another day opens instead of a new one. Looking through them all takes time: once every 10 seconds is enough."""
    global looked
    if looked[0] != video or time.monotonic() > looked[1]:
        looked = (video, time.monotonic() + 10, {"state": "made", "folder": path.parent} if (path := project.made_alone(video)) else None)
    return looked[2]


def pathless(text):
    """Phones don't need to know where things are on the Mac: only the folder's name."""
    if isinstance(text, lang.Text) and "folder" in text.values:
        return lang.Text(text.words, {**text.values, "folder": Path(text.values["folder"]).name})
    return text


def picture():
    """Everything the page shows."""
    now = helper.status()
    with bell:
        tab = tabs.get(front())
        beat = None
        if tab and tab["id"]:
            b = helper.beats.get(tab["id"]) or {"status": "notbeat"}
            beat = {"id": tab["id"], "title": tab["title"], "author": tab["author"], "playing": tab["playing"], "blocked": tab["blocked"], "position": tab["position"],
                    **{k: b.get(k) for k in ("status", "key", "bpm", "bpmGuess", "bpmWritten", "options", "voices", "written")}}
        now.update(beat=beat, next=lined or (tab and tab["next"]), lined=lined is not None, youtube=tab is not None, volume=tab and tab["volume"])
    now["recordProblem"] = pathless(now["recordProblem"])
    return {**now, "jobs": beat and files(beat["id"]), "other": under_way(beat and beat["id"])}


def state(body):
    """Answers when there's something the page hasn't seen yet."""
    before, end = (door, load()["secret"]), time.monotonic() + WAIT
    while True:
        shown = picture()
        seen = hashlib.sha256(json.dumps([shown, lang.wanted(body)]).encode()).hexdigest()[:16]
        if seen != body.get("seen") or time.monotonic() >= end or (door, load()["secret"]) != before:  # turned off or disconnected
            return {**shown, "seen": seen}
        with bell:
            bell.wait(1)


def record(body):
    helper.record(body["on"] is True)
    look()
    return picture()


def star(body):
    jam.log("star")
    return {"starred": jam.status()["recording"] is not None}


def singer(body):
    helper.give_mic(None if body["name"] is None else str(body["name"]))
    look()
    with bell:
        bell.notify_all()  # the other phones see it at once
    shown = picture()
    if body["name"] is not None and helper.mic["singers"] and not any(s["armed"] for s in helper.mic["singers"]):
        shown["problem"] = say("No mic in Ableton. Is the sound card connected?")
    return shown


def choose(body):
    video = beat_id(body["id"])
    with bell:
        tab = next((t for t in tabs.values() if t["id"] == video), {})  # a helper that has just started may not know the beat yet
    helper.speaking = lang.wanted(body)  # for what Live says about it
    helper.pick(video, {**{k: body[k] for k in ("root", "mode") if k in body}, "title": tab.get("title"), "author": tab.get("author")})
    look()
    return picture()


def player(body):
    if body["do"] not in ("play", "pause", "restart", "use"):
        raise ValueError("bad order")
    order(body["do"])


def volume(body):
    order("volume", level=int(level(body["level"])))


def mute(body):
    order("mute", on=body["on"] is True)


def seek(body):
    """For this beat only: another one may have started meanwhile."""
    order("seek", id=beat_id(body["id"]), to=number(body["to"], 1e6))


def on_the_mac(start, body, **more):
    """For the beat playing now, and no other. It all stays on the Mac: the phone gets no file."""
    global wanted
    video = beat_id(body["id"])
    with bell:
        if video != tabs.get(front(), {}).get("id"):
            raise Problem(say("Another beat is playing now"))
    try:
        start(video, lang.wanted(body), **more)
    except project.Problem as e:
        raise Problem(pathless(e.args[0]))
    wanted = video
    look()
    return picture()


def download(body):
    return on_the_mac(helper.download_beat, body)


def make_project(body):
    """Live opens it when it's ready, unless a jam is recording."""
    return on_the_mac(helper.make_project, body, name=typed(body.get("name")))


def after(body):
    with bell:
        tab = tabs.get(front())
        beat = lined or (tab and tab["next"])
        if tab and not beat:
            raise Problem(say("YouTube has nothing up next"))
        order("open", id=beat and beat["id"])


def known(video):
    if beat_id(video) not in titles:
        raise ValueError("not a beat we've shown")
    return {"id": video, "title": titles[video]}


def play(body):
    order("open", id=known(body["id"])["id"])


def line_up(body):
    global lined
    with bell:
        lined = None if body["id"] is None else known(body["id"])
        bell.notify_all()
    return picture()


def last_played(body):
    with helper.lock:
        beats = [{"id": i, **{k: b.get(k) for k in ("title", "author", "key", "bpm", "bpmGuess")}} for i, b in helper.remembered().items()][:-31:-1]
    titles.update((b["id"], b["title"]) for b in beats)
    return {"beats": beats}


def search(body):
    words = " ".join(str(body["words"]).split())[:100]
    if not words:
        raise ValueError("nothing to look for")
    if not re.search(r"(?i)\b(beats?|instru\w*|riddim)\b", words):
        words += " type beat"
    if words not in found:
        out = beatfiles.quietly(beatfiles.YT_DLP, "--ignore-config", "--flat-playlist", "--no-warnings", "-J", f"ytsearch20:{words}")
        try:
            entries = json.loads(out)["entries"]
        except (TypeError, ValueError, KeyError):
            raise Problem(say("The search didn't work. Is the Mac online?"))
        while len(found) > 20:
            found.pop(next(iter(found)))
        found[words] = [e for e in entries if re.fullmatch(r"[\w-]{11}", str(e.get("id")), re.ASCII) and 30 < (e.get("duration") or 0) < 900]  # no mixes, no live streams
    beats = []
    for e in found[words]:
        title, words_below = str(e.get("title") or ""), str(e.get("description") or "")
        b = helper.remembered().get(e["id"]) or {"key": keyparse.parse_key(title, words_below), "bpm": keyparse.parse_bpm(title, words_below)}
        beats.append({"id": e["id"], "title": title[:200], "author": str(e.get("channel") or "")[:100], "seconds": round(e["duration"]), **{k: b.get(k) for k in ("key", "bpm", "bpmGuess")}})
    titles.update((b["id"], b["title"]) for b in beats)
    return {"beats": beats, "words": words}


ACTIONS = {"/state": state, "/record": record, "/star": star, "/singer": singer, "/choose": choose, "/player": player, "/volume": volume, "/mute": mute, "/seek": seek, "/download": download, "/project": make_project,
           "/next": after, "/play": play, "/line-up": line_up, "/last": last_played, "/search": search}
