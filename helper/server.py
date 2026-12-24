"""jamkey helper: receives beats from the Chrome extension, finds their key, tells Ableton Live.

Started and stopped by the Ableton control script; listens on this Mac only.
"""
import json
import math
import os
import re
import signal
import socket
import subprocess
import sys
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import beatfiles
import cards
import jam
import jambeats
import keyparse
import lang
import library
import lyrics
import phone
import project
import settings
import share
import ytdlp

SMALLEST = ("139/140/bestaudio", "140/bestaudio", "bestaudio/best")  # quick to get, and enough to find the key and the BPM
PORT = int(os.environ.get("JAMKEY_PORT", 47810))
LIVE = ("127.0.0.1", int(os.environ.get("JAMKEY_LIVE_PORT", 47811)))
ORIGIN = "chrome-extension://hedlkmjefnlpbcenhdjpefafihchniic"
HERE = Path(__file__).resolve().parent
CACHE = Path(os.environ.get("JAMKEY_CACHE", HERE.parent / "beats.json"))

lock = threading.RLock()
beats = {}
current = None
CHECK = float(os.environ.get("JAMKEY_CHECK", 3))  # seconds a beat stays open before its written BPM is checked: skipping through beats downloads nothing
checking = {}  # the beats whose BPM is being checked, or soon will be: {video id: whether it has begun}
jobs = {}  # the analyses under way: {video id: process}
making = None  # the project being made with just a beat, or the last one: {id, state, folder, problem, until}
downloads = {}  # the beats being downloaded for the user, or that couldn't be: {video id: {state, problem, until}}
speaking = "en"  # the language of whoever played or chose last, for what Live says about the key
NOT_PLAYED = lang.say("Play this beat on YouTube first")
tempo = None  # (video id, BPM) last sent to Live: a tempo changed by hand stays until the next beat


def complain(*what):
    """In helper.log. When the disk is full, that doesn't work either: go on without it."""
    try:
        print(*what, file=sys.stderr, flush=True)
    except OSError:
        pass


def load_cache():
    try:
        beats.update(json.loads(CACHE.read_text()))
    except (OSError, ValueError):
        pass


def remembered():
    return {i: b for i, b in list(beats.items()) if b["status"] == "ready" and not b.get("forgotten")}


def save_cache():
    """If the disk is full, the keys are only remembered until Live closes: AutoTune follows all the same."""
    done = {i: {k: v for k, v in b.items() if k != "voices"} for i, b in remembered().items()}
    tmp = CACHE.with_suffix(".tmp")
    try:
        tmp.write_text(json.dumps(done, ensure_ascii=False, indent=1))
        tmp.replace(CACHE)
    except OSError as e:
        complain("beats.json:", repr(e))


def ask_live(request):
    """Returns Live's answer, empty if there's none."""
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.settimeout(1.0)
        s.sendto(json.dumps(request).encode(), LIVE)
        try:
            return json.loads(s.recv(65535))
        except (OSError, ValueError):
            return {}


def tell_live(key):
    """Set the key in Live (None = Chromatic). Returns the number of AutoTunes set."""
    answer = ask_live({"root": key and key["root"], "mode": key["mode"] if key else "chromatic", **({} if speaking == "en" else {"lang": speaking})})
    if "singers" in answer:  # a saved set is open: say so at once
        hear_mic(answer)
    return answer.get("voices")


def tell_tempo(again=False):
    global tempo
    with lock:
        if again:
            tempo = None
        now = (current, beats.get(current, {}).get("bpm"))
        if now[1] and now != tempo and settings.option("tempo") and ask_live({"tempo": now[1]}).get("tempo"):
            tempo = now


mic = {"at": 0, "singers": [], "project": None, "open": None}  # who can sing and who does, the saved set that's open, if any: jamkey leaves it alone. And its beat, once a project that jamkey made is ready


def status():
    """What every answer tells: the recording, the singers, the project, and which helper this is, following which beat. Live starts a new one with every set."""
    if time.monotonic() - mic["at"] > 1:
        hear_mic(ask_live({"ask": "singers"}))
    return {**jam.status(), "singers": mic["singers"], "project": mic["project"], "open": mic["open"], "run": phone.RUN, "current": current}


def hear_mic(answer):
    mic.update(at=time.monotonic(), singers=answer.get("singers", []), project=answer.get("project", mic["project"] if answer else None), open=answer.get("open", mic["open"]))


def give_mic(name):
    """Arm this singer's track and no other. None: nobody's."""
    asked = time.time()
    hear_mic(ask_live({"arm": name}))
    if mic["singers"]:
        jam.log("armed", wall=asked if name else None, tracks=on())  # they may sing before Live has answered


def armed():
    hear_mic(ask_live({"ask": "singers"}))
    return on()


def on():
    return [s["name"] for s in mic["singers"] if s["armed"]] if mic["singers"] else None


def note_beat(video):
    """Write the beat being played and its key in the jam's log."""
    if b := beats.get(video):
        try:
            jam.log("beat", id=video, title=b["title"], author=b.get("author"), key=b.get("key"), bpm=b.get("bpm"), source=b.get("source"))
        except OSError as e:
            complain("log.jsonl:", repr(e))


def record(on):
    if on:
        jam.start()
        note_beat(current)
    else:
        jam.stop()


def view(video):
    b = beats.get(video) or {"status": "unknown"}
    return {**b, "id": video, "checking": video in checking, "making": project_state(video), "download": download_state(video), "made": project.made_alone(video) is not None, "suggested": suggested_name(video)}


def apply(video, news=True):
    """Send this beat's key to Live if it is still the beat being played. news: the jam's log doesn't know it yet."""
    with lock:
        if video == current:
            beats[video]["voices"] = tell_live(beats[video].get("key"))
            if beats[video]["voices"] is not None:
                tell_tempo()
            if news:
                note_beat(video)


def stop_job(video):
    if p := jobs.pop(video, None):
        try:
            os.killpg(p.pid, signal.SIGTERM)
        except OSError:
            pass


def leave(forget=False):
    """Stop working on the current beat, unless its project waits for the key."""
    global current
    if forget or (project_state(current) or {}).get("state") != "making":
        stop_job(current)
        if beats.get(current, {}).get("status") == "listening":
            beats[current]["status"] = "skipped"
    if beats.get(current, {}).get("forgotten"):
        del beats[current]
    current = None


def run(video, b, *cmd):
    """Run one step of an analysis; returns stdout, or None if it failed or the beat was skipped."""
    with lock:
        if b["status"] != "listening":
            return None
        p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, start_new_session=True)
        jobs[video] = p
    try:
        out, err = p.communicate(timeout=90)
    except subprocess.TimeoutExpired:
        try:
            os.killpg(p.pid, signal.SIGKILL)
        except OSError:
            pass  # it has just finished
        out, err = p.communicate()
    with lock:
        if jobs.get(video) is p:
            del jobs[video]
    if p.returncode:
        if b["status"] == "listening":  # not just skipped
            complain(video, cmd[0], "failed:", err.strip()[-300:])
        return None
    return out


def listen(video, b):
    """Find the key in the beat's audio. Whatever goes wrong, the search ends: a project may be waiting for it."""
    try:
        analyze(video, b)
    except Exception as e:
        complain(video, "failed:", repr(e))
    finally:
        heard(video, b, None)  # nothing, if it's already known


def analyze(video, b):
    """Download the beat's audio, detect its key, then keep or delete the audio."""
    with tempfile.TemporaryDirectory(prefix="jamkey-") as tmp:
        step = lambda *cmd: run(video, b, *cmd)
        path = beatfiles.download(video, tmp, SMALLEST, step)
        out = step(sys.executable, str(HERE / "analyze.py"), path) if path else None
        heard(video, b, out and json.loads(out))
        if path and b["status"] != "skipped" and settings.option("keepDays") != 0:
            # That was the smallest version, quick to get. Keep a better one, but still light, now that the key isn't waiting for it.
            better = Path(tmp, "better")
            better.mkdir()
            beatfiles.keep(beatfiles.download(video, better, beatfiles.LIGHT, beatfiles.quietly) or path, video, b["title"])


def heard(video, b, found):
    with lock:
        if b["status"] != "listening":
            return  # skipped, or a key was picked by hand meanwhile
        if found:
            b.update(status="ready", source="audio", key=found["keys"][0], options=found["keys"])
            hear_bpm(b, found)
            save_cache()
        else:
            b["status"] = "failed"
    apply(video)


def hear_bpm(b, found):
    """What's written wins, unless the beat clearly plays at another BPM."""
    written = None if b.get("bpmGuess") else b["bpm"]
    bpm = project.tempo(found if found["sure"] else None, written) or found["bpm"]
    b.update(bpm=bpm, bpmGuess=not written, bpmChecked=True)
    if written and bpm != written:
        b["bpmWritten"] = written


def check_bpm(video, b):
    """Listen to a BPM that's written, which can be a slip, or that an older jamkey guessed. The key stays, it may have been chosen by hand."""
    old = b["bpm"]
    try:
        if not b.get("bpmGuess"):
            time.sleep(CHECK)
        with lock:
            if video != current:
                return
            checking[video] = True
        with tempfile.TemporaryDirectory(prefix="jamkey-") as tmp:
            path = beatfiles.find(video) or beatfiles.download(video, tmp, SMALLEST, beatfiles.quietly)
            out = path and beatfiles.quietly(sys.executable, str(HERE / "analyze.py"), path)
        with lock:
            if out and beats.get(video) is b and b["bpm"] == old:  # not forgotten, nor written since
                hear_bpm(b, json.loads(out))
                save_cache()
    except Exception as e:  # it's tried again the next time this beat is opened
        complain(video, "BPM:", repr(e))
    finally:
        with lock:
            checking.pop(video, None)
            if video == current and b["bpm"] != old:
                if b.get("voices") is not None:
                    tell_tempo()
                note_beat(video)


def play(video, title, description, author=""):
    global current
    with lock:
        if video == current and beats.get(video, {}).get("status") in ("ready", "listening"):
            if beats[video].get("voices"):
                return
        news = opened = video != current
        if news:
            leave()
        current = video
        b = beats.get(video)
        key, bpm = keyparse.parse_key(title, description), keyparse.parse_bpm(title, description)
        misread = b and not key and description and b["source"] == "description" and b["key"]  # by an older jamkey, or taken out since
        # A written key also replaces one we had to guess from the audio.
        if not b or b["status"] in ("failed", "skipped") or (key and b["source"] == "audio") or misread:
            news = True
            b = beats[video] = {"title": title[:200], "author": author[:100], "status": "ready" if key else "listening", "source": "description", "key": key, "bpm": bpm}
            if not key:
                threading.Thread(target=listen, args=(video, b), daemon=True).start()
        elif key and b["source"] == "description" and key != b["key"]:  # remembered by an older jamkey, or rewritten since
            news, b["key"] = True, key
        if bpm and (bpm != b.get("bpmWritten", b.get("bpm")) or b.get("bpmGuess")):
            news = True
            b.update(bpm=bpm, bpmGuess=False, bpmChecked=False)
            b.pop("bpmWritten", None)
        if opened and b["status"] == "ready" and b.get("bpm") and not b.get("bpmChecked") and video not in checking:
            checking[video] = False
            threading.Thread(target=check_bpm, args=(video, b), daemon=True).start()
        if news:  # else it's Chrome trying again, until Live has an AutoTune
            beats[video] = beats.pop(video)  # the last one played is last
            save_cache()
    apply(video, news)


def pick(video, wanted):
    """The key chosen by hand: {root, mode}, and the title, author and description in case this helper hasn't met the beat yet."""
    root, mode = wanted.get("root"), wanted["mode"]
    if mode not in ("major", "minor", "chromatic") or (mode != "chromatic" and root not in range(12)) or not (video in beats or wanted.get("title")):
        raise ValueError("bad key")
    with lock:
        if video not in beats:
            title = str(wanted["title"])
            beats[video] = {"title": title[:200], "author": str(wanted.get("author") or "")[:100], "status": "skipped", "source": "you", "key": None, "bpm": keyparse.parse_bpm(title, str(wanted.get("description") or ""))}
    choose(video, None if mode == "chromatic" else {"root": root, "mode": mode})


def choose(video, key):
    with lock:
        b = beats[video]
        if (b.get("key") or {}).get("note"):
            b["written"] = b["key"]  # going back to it later keeps its spelling
        if key and "written" in b and all(b["written"][k] == key[k] for k in ("root", "mode")):
            key = b["written"]
        b.update(status="ready", source="you", key=key)
        beats[video].pop("forgotten", None)
        save_cache()
    apply(video)


def forget(video):
    """Forget one beat's key, to find it again."""
    with lock:
        if video == current:
            leave(forget=True)
        beats.pop(video, None)
        save_cache()


def forget_all():
    """The beat being played keeps its key until the next one."""
    with lock:
        for i in [i for i in beats if i != current]:
            del beats[i]
        if current in remembered():
            beats[current]["forgotten"] = True
        save_cache()


def suggested_name(video):
    """What to call this beat's project, unless the user has a better idea."""
    if b := beats.get(video):
        return project.suggested(video, b["title"], b.get("author"))


def make_project(video, language, again=False, name=None):
    """Make a project with just this beat, or open the one made before. name: suggested_name() if it's empty. Returns at once: project_state() tells the rest."""
    global making
    with lock:
        b = beats.get(video)
        if not b:
            raise project.Problem(NOT_PLAYED)
        if making and still(making)["state"] in ("making", "opening"):
            if making["id"] == video:
                return
            raise project.Problem(lang.say("Another project is being made. Try again in a moment."))
        making = {"id": video, "state": "making"}
    threading.Thread(target=build, args=(making, b, language, again, name), daemon=True).start()


def build(mine, b, language, again, name):
    video = mine["id"]

    def about():
        while (now := beats.get(video, b))["status"] == "listening" or checking.get(video):
            time.sleep(0.2)
        return now
    try:
        path = None if again else project.made_alone(video)
        if not path:
            path, mine["problem"] = project.make_alone(video, b["title"], about, language, name)
        mine["folder"] = settings.nice(path.parent)
        if jam.status()["recording"]:  # another set would cut AutoTune in the middle of a take
            mine["state"] = "made"
            return
        mine["state"] = "opening"
        project.open_set(path)  # Live starts another helper with it. If you cancel in Live, this one stays:
        mine.update(until=time.monotonic() + 20, then="made")
    except project.Problem as e:
        fail(mine, e.args[0])
    except Exception as e:
        fail(mine, project.trouble(e, "projects"))


def named(body):
    """The name typed for a project. None: jamkey's."""
    if not isinstance(body.get("name"), (str, type(None))):
        raise ValueError("bad name")
    return body.get("name")


def fail(mine, problem):
    mine.update(state="failed", problem=problem, until=time.monotonic() + 30, then=None)


def still(mine):
    """Where a project or a download is now. A state may last only until some time, then become another one, or None."""
    over = time.monotonic() > mine.get("until", math.inf)
    return {**{k: mine[k] for k in ("folder", "problem") if mine.get(k)}, "state": mine["then"] if over else mine["state"]}


def project_state(video):
    """None, or {"state": "making", "opening", "made" (but not open) or "failed", "folder", "problem"}. It may be open and still have a problem: its beat isn't in the user's folder."""
    mine = making
    if mine and mine["id"] == video and (now := still(mine))["state"]:
        return now


def download_beat(video, language):
    """Put this beat in the user's folder, for good. Returns at once: download_state() tells the rest."""
    with lock:
        b = beats.get(video)
        if not b:
            raise project.Problem(NOT_PLAYED)
        if (download_state(video) or {}).get("state") in ("downloading", "saved"):
            return
        mine = downloads[video] = {"state": "downloading"}
    threading.Thread(target=fetch, args=(mine, video, b["title"]), daemon=True).start()


def fetch(mine, video, title):
    try:
        with tempfile.TemporaryDirectory(prefix="jamkey-") as tmp:
            _, wrong = project.get_beat(video, title, tmp)
    except project.Problem as e:
        wrong = e.args[0]
    except Exception as e:
        wrong = project.trouble(e, "beats")
    if wrong:
        fail(mine, wrong)
    else:
        del downloads[video]  # it's on the disk now


def download_state(video):
    """None, or {"state": "downloading", "saved" (for good) or "failed", "folder", "problem"}"""
    mine = downloads.get(video)
    if mine and (now := still(mine))["state"]:
        return now
    path = beatfiles.saved(video)
    return {"state": "saved", "folder": settings.nice(Path(path).parent)} if path else None


class Handler(BaseHTTPRequestHandler):
    language = "en"  # of whoever asks

    def do_POST(self):
        global speaking
        # Only our extension may talk to us: web pages can't forge this header.
        if self.headers.get("Origin") != ORIGIN:
            return self.reply(403, {"error": "forbidden"})
        try:
            body = json.loads(self.rfile.read(max(0, min(int(self.headers.get("Content-Length", 0)), 200_000))))
            if not isinstance(body, dict):
                raise ValueError("bad request")
            self.language = lang.wanted(body)
            if self.path == "/status":
                return self.reply(200, status())
            if self.path == "/singer":
                give_mic(None if body["name"] is None else str(body["name"]))
                return self.reply(200, status())
            if self.path == "/star":
                jam.log("star")
                return self.reply(200, status())
            if self.path in ("/jams", "/wave", "/audio", "/note", "/project", "/show", "/share", "/shared", "/delete"):
                return self.browse(body)
            if self.path == "/card":  # the settings sheet
                return self.reply(200, cards.settle(body))
            if self.path == "/phone":  # the same
                return self.reply(200, phone.settle(body))
            if self.path == "/player":  # a YouTube tab, for the phones
                return self.reply(200, phone.hear(body) or {})
            if self.path == "/orders":
                return self.reply(200, phone.wait_for_orders(body))
            if self.path == "/record":
                record(body["on"] is True)
                return self.reply(200, {**status(), "jams": settings.nice(settings.folder("jams"))})
            if self.path in ("/settings", "/folder", "/open", "/forget"):
                changes = {k: v for k, v in body.items() if k in settings.OPTIONS}
                if not all(settings.allowed(k, v) for k, v in changes.items()):
                    raise ValueError("bad setting")
                if "template" in body:
                    if body["template"] not in (None, *settings.templates()):
                        raise ValueError("bad template")
                    changes["template"] = body["template"]
                if changes:
                    settings.save(**changes)
                if "tempo" in changes:
                    tell_tempo(again=True)
                if "lyrics" in changes:
                    lyrics.tried.clear()
                if self.path == "/forget":
                    forget_all()
                elif self.path == "/open" and "path" in body:  # a link in a message
                    settings.show(settings.shown[body["path"]])
                elif self.path != "/settings":
                    if body["which"] not in settings.FOLDERS:
                        raise ValueError("bad folder")
                    if self.path == "/folder":
                        settings.choose(body["which"], self.language)
                    else:
                        path = settings.folder(body["which"])
                        try:
                            path.mkdir(parents=True, exist_ok=True)
                        except OSError:
                            pass  # its disk is unplugged: show the closest folder that's there
                        settings.show(path)
                return self.reply(200, {**settings.view(), "remembered": len(remembered()), **status()})
            video = body["id"]
            if not re.fullmatch(r"[\w-]{11}", video, re.ASCII):
                raise ValueError("bad video id")
            if self.path in ("/play", "/choose"):
                speaking = self.language
            if self.path == "/play":
                title, description = str(body["title"]), str(body.get("description", ""))
                if body.get("again"):
                    forget(video)
                elif not body.get("force") and video not in beats and not keyparse.looks_like_beat(title, description):
                    return self.reply(200, {"id": video, "status": "notbeat", **status()})
                play(video, title, description, str(body.get("author") or ""))
            elif self.path == "/choose":
                pick(video, body)
            elif self.path == "/make":
                make_project(video, self.language, again=body.get("again") is True, name=named(body))
            elif self.path == "/download":
                download_beat(video, self.language)
            elif self.path == "/position":  # where the beat is, for the jam's log
                numbers = [float(body[k]) for k in ("at", "t", "rate")]
                if not all(math.isfinite(n) and n >= 0 for n in numbers) or abs(numbers[0] / 1000 - time.time()) > 60:
                    raise ValueError("bad position")
                jam.log("pos", wall=numbers[0] / 1000, id=video, t=round(numbers[1], 3), rate=numbers[2], playing=body["playing"] is True)
                return self.reply(200, status())
            elif self.path == "/stop":  # turned off in Chrome: leave AutoTune alone from now on
                with lock:
                    if video == current:
                        leave()
            elif self.path != "/beat":
                return self.reply(404, {"error": "not found"})
            self.reply(200, {**view(video), **status()})
        except (project.Problem, library.Missing) as e:
            self.reply(200, {"problem": e.args[0]})
        except OSError as e:
            complain(self.path, repr(e))
            self.reply(500, {"error": str(e)})
        except (KeyError, ValueError, TypeError, AttributeError) as e:
            self.reply(400, {"error": str(e)})

    def browse(self, body):
        """The Jams page."""
        if self.path == "/jams":
            return self.reply(200, {"jams": library.jams(), "lyrics": settings.option("lyrics"), "canWrite": lyrics.TOOL.exists(), "lack": lyrics.lack(), "canDelete": True, **status()})
        if self.path == "/shared":
            return self.send("audio/mp4", share.find(str(body["name"])).read_bytes())
        if self.path == "/delete":  # the whole jam if the id is null
            library.delete(str(body["jam"]), None if body["id"] is None else str(body["id"]))
            return self.reply(200, {"deleted": True})
        folder = library.find(str(body["jam"]))
        if self.path == "/show":
            settings.show(folder)
            return self.reply(200, {})
        if self.path == "/note" and "id" not in body:
            library.note(folder, name=str(body["name"])[:100])
            return self.reply(200, library.view(folder))
        video = body["id"]
        if not library.parts(folder, video):
            raise library.Missing(lang.say("This beat isn't in that jam"))
        part = [float(body[k]) for k in ("start", "end")] if "start" in body else []
        if self.path == "/share":
            made = share.make(folder, video, *part)
            self.reply(200, {"name": made.name, "folder": settings.nice(made.parent)})
        elif self.path == "/note":
            library.note(folder, video, **{k: t(body[k]) for k, t in (("star", bool), ("note", lambda x: str(x)[:500])) if k in body})
            self.reply(200, library.view(folder))
        elif self.path == "/wave":
            self.reply(200, library.wave(folder, video))
        elif self.path == "/project":
            self.reply(200, {"project": library.to_ableton(folder, video, *part, again=body.get("again") is True, language=self.language, name=named(body))})
        else:
            length, chunks = library.audio(folder, video)
            self.send_response(200)
            self.send_header("Content-Type", "audio/wav")
            self.send_header("Content-Length", str(length))
            self.end_headers()
            for chunk in chunks:
                self.wfile.write(chunk)

    def reply(self, code, data):
        self.send("application/json", json.dumps(lang.translate(data, self.language)).encode(), code)

    def send(self, kind, out, code=200):
        self.send_response(code)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(out)))
        self.end_headers()
        self.wfile.write(out)

    def log_message(self, *a):
        pass


def quit_with_parent():
    """Live crashed or quit: don't linger."""
    parent = os.getppid()
    while os.getppid() == parent:
        time.sleep(1)
    leave_all()


def leave_all():
    for video in list(jobs):
        stop_job(video)
    phone.remember()
    settings.close()
    os._exit(0)


def note_live():
    """Remember which Live runs us, for open_live.sh."""
    out = subprocess.run(["/bin/ps", "-o", "comm=", "-p", str(os.getppid())], capture_output=True, text=True).stdout.strip()
    if out.endswith(".app/Contents/MacOS/Live"):
        try:
            (HERE.parent / "live-app").write_text(out.removesuffix("/Contents/MacOS/Live"))
        except OSError as e:
            complain("live-app:", repr(e))


def main():
    load_cache()
    note_live()
    signal.signal(signal.SIGTERM, lambda *_: leave_all())
    threading.Thread(target=quit_with_parent, daemon=True).start()
    for _ in range(20):  # the previous helper may still be closing
        try:
            server = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
            break
        except OSError:
            time.sleep(0.5)
    else:
        sys.exit(f"port {PORT} is busy")
    jam.adopt()
    phone.start(sys.modules[__name__])
    threading.Thread(target=beatfiles.tidy, daemon=True).start()
    threading.Thread(target=jambeats.watch, daemon=True).start()
    threading.Thread(target=lyrics.watch, daemon=True).start()
    threading.Thread(target=ytdlp.watch, daemon=True).start()
    threading.Thread(target=jam.watch, args=(armed,), daemon=True).start()
    try:
        print("ready", flush=True)
    except OSError:
        pass  # helper.log again
    server.serve_forever()


if __name__ == "__main__":
    main()
