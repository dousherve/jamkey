"""Starts, follows and stops the recording of a jam, and tidies up old ones."""
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import threading
import time
from pathlib import Path

import jamlog

HERE = Path(__file__).resolve().parent
JAMS = Path(os.environ.get("JAMKEY_JAMS", "~/Music/jamkey")).expanduser()
STATE = Path(os.environ.get("JAMKEY_STATE", HERE.parent / "recording.json"))  # also the recorder's heartbeat
KEEP_DAYS = 30
FOLDER = re.compile(r"\d{4}-\d\d-\d\d \d\d\.\d\d\.\d\d")  # rename a jam and it's yours to keep
WHY = {"unplugged": "The sound card was unplugged. The jam is saved up to there.", "full": "The disk is almost full. The jam is saved up to there."}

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
            problem = e["message"]
        elif e["event"] == "silent":
            problem = "The mic is silent. Allow Ableton Live in System Settings > Privacy & Security > Microphone."
        elif e["event"] == "stop":
            problem = WHY.get(e["reason"])
    seen = len(events)
    if not alive:
        if not any(e["event"] in ("stop", "error") for e in events):
            problem = "The recorder stopped unexpectedly. The jam is saved up to there."
            jamlog.write_summary(folder)
        if since is None:
            shutil.rmtree(folder, ignore_errors=True)  # nothing was recorded
        folder = pid = since = None
        STATE.unlink(missing_ok=True)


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
        try:
            JAMS.mkdir(parents=True, exist_ok=True)
            if shutil.disk_usage(JAMS).free < 5_000_000_000:
                problem = "Not enough free space on the disk to record"
                return
            new = JAMS / time.strftime("%Y-%m-%d %H.%M.%S")
            while new.exists():  # stopped and started again within a second
                time.sleep(0.2)
                new = JAMS / time.strftime("%Y-%m-%d %H.%M.%S")
            new.mkdir()
        except OSError as e:
            print("jam:", repr(e), file=sys.stderr, flush=True)
            problem = "Couldn't write in Music > jamkey"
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
        problem = "The sound card isn't answering"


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
        except (OSError, ValueError, KeyError):
            return
        follow()


def tidy():
    """Move jams older than KEEP_DAYS to the Trash."""
    if not JAMS.is_dir():
        return
    for jam in JAMS.iterdir():
        if FOLDER.fullmatch(jam.name) and (jam / "log.jsonl").exists() and jam != folder:
            if time.time() - (jam / "log.jsonl").stat().st_mtime > KEEP_DAYS * 86400:
                subprocess.run([os.environ.get("JAMKEY_TRASH", "/usr/bin/trash"), str(jam)], stdin=subprocess.DEVNULL)


def watch(armed):
    """While recording, tell the recorder we're here and note who is armed. armed() returns track names, or None."""
    last, tidied = None, 0
    while True:
        if time.time() - tidied > 86400:
            tidied = time.time()
            tidy()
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
