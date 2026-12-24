"""The user's settings, changed from the extension: where jams and beats go, how long beats are kept, and more."""
import json
import os
import plistlib
import signal
import subprocess
import sys
import tempfile
import threading
import unicodedata
from pathlib import Path

from lang import say, translate

FILE = Path(os.environ.get("JAMKEY_SETTINGS", Path(__file__).resolve().parent.parent / "settings.json"))
JAMS = os.environ.get("JAMKEY_JAMS", "~/Music/jamkey")
FOLDERS = {"jams": JAMS, "beats": os.environ.get("JAMKEY_BEATS", JAMS + "/Prods"), "projects": os.environ.get("JAMKEY_PROJECTS", JAMS + "/Projects")}
SUNG = ("en", "fr", "es", "de", "it", "pt")


def mac_language():
    """The first language in the Mac's settings, if it's one of those that jamkey writes."""
    try:
        first = os.environ.get("JAMKEY_LANGUAGE") or plistlib.loads((Path.home() / "Library/Preferences/.GlobalPreferences.plist").read_bytes())["AppleLanguages"][0]
    except (OSError, ValueError, LookupError):
        return "en"
    return first[:2] if first[:2] in SUNG else "en"


OPTIONS = {  # the possible values, the default first
    "keepDays": (0, 7, 30, 90, None),  # days to keep a beat downloaded to find its key: 0 = delete it at once, None = forever
    "quality": ("medium", "highest"),  # of the beats downloaded for the user: see beatfiles.WAV
    "tempo": (False, True),  # set Live's tempo to the beat's
    "jamBeats": (True, False),  # save the beats you record over with the jam
    "grid": (True, False),  # in a project, put the first bar of the beat on a bar line
    "lyrics": (mac_language(), *SUNG, None),  # the language you sing in: the Mac's, until you choose. None = don't write the lyrics
}
LIBRARY = Path(__file__).resolve().parent.parent / "user-library"  # where Live's User Library is: install.sh writes it there
TEMPLATES = os.environ.get("JAMKEY_TEMPLATES") or (LIBRARY.read_text().rstrip("\n") if LIBRARY.is_file() else "~/Music/Ableton/User Library") + "/Templates"
# Chrome can't tell an extension where a folder is, so the Mac asks. Floating, or it could open behind Chrome.
PANEL = """
ObjC.import("AppKit");
function run(argv) {
  const app = $.NSApplication.sharedApplication;
  app.setActivationPolicy($.NSApplicationActivationPolicyAccessory);
  const panel = $.NSOpenPanel.openPanel;
  panel.canChooseFiles = false;
  panel.canChooseDirectories = panel.canCreateDirectories = true;
  panel.message = argv[0];
  panel.prompt = argv[1];
  panel.directoryURL = $.NSURL.fileURLWithPath(argv[2]);
  panel.level = $.NSFloatingWindowLevel;
  app.activateIgnoringOtherApps(true);
  return panel.runModal == $.NSModalResponseOK ? panel.URL.path.js : "";
}
"""
ASK = {"jams": say("Where should jamkey save your jams?"), "beats": say("Where should jamkey keep the beats it downloads?"), "projects": say("Where should jamkey make Ableton projects?")}

lock = threading.RLock()
panel = None  # the folder dialog on screen
problem = None
shown = {}  # the folders behind the paths we've shown: the links can open these, and nothing else


def load():
    try:
        saved = json.loads(FILE.read_text())
    except (OSError, ValueError):
        return {}
    return saved if isinstance(saved, dict) else {}


def save(**changes):
    with lock:
        tmp = FILE.with_suffix(".tmp")
        tmp.write_text(json.dumps({**load(), **changes}, ensure_ascii=False, indent=1))
        tmp.replace(FILE)


def folder(which):
    saved = load().get(which)
    return Path(saved if isinstance(saved, str) and saved else FOLDERS[which]).expanduser()


def allowed(name, value):
    return any(value == v and type(value) is type(v) for v in OPTIONS[name])  # 0 isn't False


def option(name):
    value = load().get(name, OPTIONS[name][0])
    return value if allowed(name, value) else OPTIONS[name][0]


def templates():
    """The sets that new projects can start from: {name: path}"""
    return {unicodedata.normalize("NFC", p.stem): p for p in Path(TEMPLATES).expanduser().glob("[!.]*.als") if "backup" not in p.name.lower()}


def template():
    """The name of the chosen one, even if it's gone. None: the latest."""
    name = load().get("template")
    return name if isinstance(name, str) else None


def nice(path):
    """A folder the way people write it: ~/Music/jamkey"""
    path, home = Path(path), Path.home()
    text = str("~" / path.relative_to(home)) if path.is_relative_to(home) else str(path)
    shown[text] = path
    return text


def view():
    with lock:
        return {**{which: nice(folder(which)) for which in FOLDERS}, **{name: option(name) for name in OPTIONS},
                "template": template(), "templates": sorted(templates(), key=str.lower), "choosing": panel is not None, "problem": problem}


def choose(which, language="en"):
    """Ask for a folder. Returns at once; view()["choosing"] is true until there's an answer."""
    global panel, problem
    start = folder(which)
    while not start.is_dir():
        start = start.parent
    cmd = ["/usr/bin/osascript", "-l", "JavaScript", "-e", PANEL, *translate([ASK[which], say("Choose")], language), str(start)]
    if fake := os.environ.get("JAMKEY_FAKE_CHOICE"):  # tests
        cmd = ["/bin/sh", "-c", fake]
    with lock:
        close()  # asked twice: the first one may be lost behind a window
        problem = None
        panel = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        threading.Thread(target=answer, args=(which, panel), daemon=True).start()


def answer(which, asked):
    global panel, problem
    out, err = asked.communicate()
    path, wrong = out.rstrip("\n"), None
    if asked.returncode > 0:
        print("folder:", err.strip()[-300:], file=sys.stderr, flush=True)
        wrong = say("Couldn't ask for a folder")
    elif path:
        try:  # now, so that macOS asks for its permission now and not in the middle of a jam
            tempfile.TemporaryFile(dir=path).close()
        except OSError as e:
            print("folder:", repr(e), file=sys.stderr, flush=True)
            wrong = say("Can't write in {folder}", folder=nice(path))
    with lock:
        if panel is not asked:
            return  # replaced by a newer one
        if path and not wrong:
            save(**{which: path})
        panel, problem = None, wrong


def close():
    if panel:
        try:
            panel.send_signal(signal.SIGTERM)
        except OSError:
            pass


def show(path):
    """Open this folder in the Finder, or the closest one that exists."""
    while not path.is_dir():
        path = path.parent
    subprocess.run([os.environ.get("JAMKEY_OPEN", "/usr/bin/open"), str(path)], check=False)
