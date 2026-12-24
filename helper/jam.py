"""Starts, follows and stops the recording of a jam. Jams are never deleted: that's up to the user."""
import json
import os
import shutil
import signal
import subprocess
import sys
import threading
import time
from pathlib import Path

import jamlog
import lang
import settings
from lang import say

HERE = Path(__file__).resolve().parent
STATE = Path(os.environ.get("JAMKEY_STATE", HERE.parent / "recording.json"))  # also the recorder's heartbeat
WHY = {"unplugged": say("The sound card was unplugged. The jam is saved up to there."), "full": say("The disk is almost full. The jam is saved up to there.")}
HEADER = 44  # bytes of a WAV file before its first sample

lock = threading.RLock()
folder = pid = since = problem = None
seen = 0  # events of the log already read


def running():
    """True while our recorder is alive."""
    if not pid:
        return False
    try:
        os.waitpid(pid, os.WNOHANG)  # if it's our child, let it go when it has finished
    except OSError:
        pass
    out = subprocess.run(["/bin/ps", "-o", "command=", "-p", str(pid)], capture_output=True, text=True).stdout
    return "record.py" in out


def follow():
    """Read what the recorder has written since last time."""
    global seen, since, problem, folder, pid
    if not folder:
        return
    alive = running()
    events = jamlog.read(folder)
    for e in events[seen:]:
        if e["event"] == "start":
            since = e["wall"]
        elif e["event"] == "error":
            problem = lang.recognize(e["message"])
        elif e["event"] == "silent":
            problem = say("The mic is silent. Allow Ableton Live in System Settings > Privacy & Security > Microphone.")
        elif e["event"] == "stop":
            problem = WHY.get(e["reason"])
    seen = len(events)
    if not alive:
        if not any(e["event"] in ("stop", "error") for e in events):
            problem = say("The recorder stopped unexpectedly. The jam is saved up to there.")
            try:
                jamlog.write_summary(folder)
            except Exception as e:  # the disk is full, or gone
                print("jam:", repr(e), file=sys.stderr, flush=True)
        if since is None:
            discard(folder)
        folder = pid = since = None
        STATE.unlink(missing_ok=True)


def discard(folder):
    """Remove the folder of a recording that never began. If anything else is in there, sound above all, it stays."""
    try:
        files = list(folder.iterdir())
        if all(f.name in ("log.jsonl", ".DS_Store") or f.name.startswith("._") or f.name in ("voice.wav", "heard.wav") and f.stat().st_size <= HEADER for f in files):
            for f in files:
                f.unlink(missing_ok=True)
            folder.rmdir()
    except OSError as e:
        print("jam:", repr(e), file=sys.stderr, flush=True)


def status():
    with lock:
        follow()
        return {"recording": round(since * 1000) if since else None, "recordProblem": problem}


def start():
    global folder, pid, since, problem, seen
    with lock:
        follow()
        if folder:
            return
        problem, seen = None, 0
        jams = settings.folder("jams")
        try:
            jams.mkdir(parents=True, exist_ok=True)
            if shutil.disk_usage(jams).free < 5_000_000_000:
                problem = say("Not enough free space on the disk to record")
                return
            new = jams / time.strftime("%Y-%m-%d %H.%M.%S")
            while new.exists():  # stopped and started again within a second
                time.sleep(0.2)
                new = jams / time.strftime("%Y-%m-%d %H.%M.%S")
            new.mkdir()
        except OSError as e:
            print("jam:", repr(e), file=sys.stderr, flush=True)
            problem = say("Couldn't write in {folder}", folder=settings.nice(jams))
            return
        folder = new
        STATE.touch()
        # In its own session, so it outlives this helper: Live restarts us with every set it opens.
        pid = subprocess.Popen([sys.executable, str(HERE / "record.py"), str(folder), str(STATE)],
                               stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, start_new_session=True).pid
        STATE.write_text(json.dumps({"folder": str(folder), "pid": pid}))
        for _ in range(100):
            time.sleep(0.1)
            follow()
            if since or not folder:
                return
        stop()
        problem = say("The sound card isn't answering")


def stop():
    with lock:
        if not folder:
            return
        try:
            os.kill(pid, signal.SIGTERM)
        except OSError:
            pass
        for _ in range(100):
            follow()
            if not folder:
                return
            time.sleep(0.1)


def log(event, **data):
    with lock:
        if since:
            jamlog.add(folder, event, **data)


def adopt():
    """Pick up the recording that the previous helper left running."""
    global folder, pid
    with lock:
        try:
            state = json.loads(STATE.read_text())
            folder, pid = Path(state["folder"]), int(state["pid"])
        except (OSError, ValueError, KeyError, TypeError):
            return
        follow()


def watch(armed):
    """While recording, tell the recorder we're here and note who is armed. armed() returns track names, or None."""
    last = None
    while True:
        with lock:
            recording = since
            if folder:
                STATE.touch()
        if not recording:
            last = None
        elif (tracks := armed()) is not None and tracks != last:
            last = tracks
            log("armed", tracks=tracks)
        time.sleep(2)
