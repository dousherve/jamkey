"""Starts, follows and stops the recording of a jam. Never deletes one: only the user does (library.py)."""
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
WHY = {"unplugged": say("The sound card was unplugged. The jam is saved up to there."), "full": say("The disk is almost full. The jam is saved up to there."),
       "closed": say("Ableton Live was closed, or stopped answering. The jam is saved up to there.")}
PATIENCE = float(os.environ.get("JAMKEY_PATIENCE", 10))  # seconds for the recorder to start, and to stop
HEADER = 44  # bytes of a WAV file before its first sample

lock = threading.RLock()
turn = threading.Lock()  # one start or stop at a time. They wait without holding the lock: every answer of the helper needs it
folder = pid = since = problem = None
child = None  # the recorder's process, if this helper started it
seen = 0  # bytes of the log already read
ended = False  # the log says how the recording ended
checked = float("-inf")  # when we last made sure that this pid is still a recorder's


def running(sure=False):
    """True while our recorder is alive. When another helper started it, its number may be given to another process: we look every 5 seconds, or now to be sure."""
    global checked
    if child:
        return child.poll() is None
    try:
        os.kill(pid, 0)
    except OSError:
        return False
    if sure or time.monotonic() - checked > 5:
        if "record.py" not in subprocess.run(["/bin/ps", "-o", "command=", "-p", str(pid)], capture_output=True, text=True).stdout:
            return False
        checked = time.monotonic()
    return True


def follow():
    """Read what the recorder has written since last time."""
    global seen, since, problem, ended
    if not folder:
        return
    alive = running()
    events, seen = jamlog.more(folder, seen)
    for e in events:
        if e["event"] == "start":
            since = e["wall"]
        elif e["event"] == "error":
            problem = lang.recognize(e["message"])
        elif e["event"] == "silent":
            problem = say("The mic is silent. Allow Ableton Live in System Settings > Privacy & Security > Microphone.")
        elif e["event"] == "stop":
            problem = WHY.get(e["reason"])
        ended = ended or e["event"] in ("stop", "error")
    if not alive:
        finish()


def finish():
    """The recorder is gone: let go of the jam."""
    global folder, pid, child, since, problem
    if not ended:
        problem = say("The recorder stopped unexpectedly. The jam is saved up to there.")
        try:
            jamlog.write_summary(folder)
        except Exception as e:  # the disk is full, or gone
            print("jam:", repr(e), file=sys.stderr, flush=True)
    if since is None:
        discard(folder)
    folder = pid = child = since = None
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
    global problem
    with turn:
        if not launch():
            return
        for _ in range(round(PATIENCE * 10)):
            time.sleep(0.1)
            with lock:
                follow()
                if since or not folder:
                    return
        end()
        with lock:
            problem = say("The sound card isn't answering")


def launch():
    """Start the recorder. False if there's already one, or if it can't be."""
    global folder, pid, child, problem, seen, ended
    with lock:
        follow()
        if folder:
            return False
        problem = None
        jams = settings.folder("jams")
        try:
            jams.mkdir(parents=True, exist_ok=True)
            if shutil.disk_usage(jams).free < 5_000_000_000:
                problem = say("Not enough free space on the disk to record")
                return False
            new = jams / time.strftime("%Y-%m-%d %H.%M.%S")
            while new.exists():  # stopped and started again within a second
                time.sleep(0.2)
                new = jams / time.strftime("%Y-%m-%d %H.%M.%S")
            new.mkdir()
        except OSError as e:
            print("jam:", repr(e), file=sys.stderr, flush=True)
            problem = say("Couldn't write in {folder}", folder=settings.nice(jams))
            return False
        STATE.touch()
        # In its own session, so it outlives this helper: Live restarts us with every set it opens.
        child = subprocess.Popen([sys.executable, str(HERE / "record.py"), str(new), str(STATE)],
                                 stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, start_new_session=True)
        folder, pid, seen, ended = new, child.pid, 0, False
        STATE.write_text(json.dumps({"folder": str(folder), "pid": pid}))
        return True


def stop():
    with turn:
        end()


def end():
    """Ask the recorder to finish. If it's stuck, kill it: what it wrote stays."""
    for how, patience in ((signal.SIGTERM, PATIENCE), (signal.SIGKILL, 2)):
        with lock:
            follow()
            if folder and running(sure=True):
                try:
                    os.kill(pid, how)
                except OSError:  # it has just finished
                    pass
        for _ in range(round(patience * 10)):
            with lock:
                follow()
                if not folder:
                    return
            time.sleep(0.1)
    with lock:
        if folder:
            finish()  # it waits for a disk that doesn't answer, and dies as soon as it does


def log(event, **data):
    with lock:
        follow()
        if since and not ended:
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
    last = before = None
    while True:
        with lock:
            recording = since
            if folder:
                STATE.touch()
        asked = time.time()
        if not recording:
            last = before = None
        elif (tracks := armed()) is not None:
            if tracks != last:
                last = tracks
                log("armed", tracks=tracks, **({"since": round(before, 4)} if before else {}))  # turned on in Live, at some time since then
            before = asked
        time.sleep(0.5)
