"""Settings and kept beats, with a pretend folder dialog. No internet, no windows."""
import json, os, pathlib, plistlib, tempfile, time, urllib.error
os.environ["JAMKEY_SETTINGS"] = tempfile.mkdtemp() + "/settings.json"; os.environ["JAMKEY_BEATS"] = tempfile.mkdtemp() + "/beats"; os.environ["JAMKEY_TEMPLATES"] = tempfile.mkdtemp(); os.environ["JAMKEY_LANGUAGE"] = "fr-FR"
from test_jam import Rig
import beatfiles, settings
HOME = pathlib.Path.home()

def refused(r, path, /, **body):
    try: r.post(path, **body)
    except urllib.error.HTTPError as e: return e.code

def answered(r):
    for _ in range(50):
        if not (s := r.post("/settings"))["choosing"]: return s
        time.sleep(.1)

def test_the_language_you_sing_in():
    """The Mac's, until you choose. Chinese isn't one that jamkey writes, and a Mac without the setting is fine."""
    real = os.environ.pop("JAMKEY_LANGUAGE"); home, settings.Path = settings.Path, type("P", (), {"home": staticmethod(lambda: tmp)}); tmp = pathlib.Path(tempfile.mkdtemp()); prefs = tmp / "Library/Preferences"; prefs.mkdir(parents=True)
    def first(*languages): (prefs / ".GlobalPreferences.plist").write_bytes(plistlib.dumps({"AppleLanguages": list(languages)})); return settings.mac_language()
    assert settings.mac_language() == "en" and first("fr-FR", "en-US") == "fr" and first("es-419") == "es" and first("zh-Hans-CN", "fr-FR") == "en" and first() == "en"
    (prefs / ".GlobalPreferences.plist").write_bytes(b"?"); assert settings.mac_language() == "en"; settings.Path = home; os.environ["JAMKEY_LANGUAGE"] = real

def test_folders():
    tmp = pathlib.Path(tempfile.mkdtemp()); say = tmp / "say"; new = tmp / "Été é jams"; new.mkdir(); locked = tmp / "locked"; locked.mkdir(); locked.chmod(0o500)
    r = Rig(48010, JAMKEY_FAKE_CHOICE=f'sleep .5; cat "{say}"').helper(); s = r.post("/settings")
    assert s == {"jams": str(r.tmp / "jams"), "beats": os.environ["JAMKEY_BEATS"], "projects": str(r.tmp / "projects"), "singers": s["singers"], "project": None, "open": None, "run": s["run"], "current": None, "keepDays": 0, "quality": "medium", "tempo": False, "jamBeats": True, "grid": True, "lyrics": "fr", "remembered": 0, "template": None, "templates": [], "choosing": False, "problem": None, "recording": None, "recordProblem": None}, s
    say.write_text("\n"); assert r.post("/folder", which="jams")["choosing"]; assert answered(r) == s  # cancelled
    say.write_text(f"{locked}\n"); r.post("/folder", which="jams"); a = answered(r); assert a["problem"] == f"Can't write in {locked}" and a["jams"] == s["jams"], a
    say.write_text(f"{new}\n"); r.post("/folder", which="beats"); r.post("/folder", which="jams"); a = answered(r)  # clicked twice: the last one counts
    assert a["jams"] == str(new) and a["beats"] == s["beats"] and a["problem"] is None, a
    assert r.post("/record", on=True)["recording"]; time.sleep(1); assert r.post("/record", on=False)["jams"] == str(new) and len(list(new.iterdir())) == 1 and not r.jams()
    assert r.post("/settings", keepDays=None)["keepDays"] is None
    r.p.terminate(); r.p.wait(5); r.helper(); a = r.post("/settings"); assert a["jams"] == str(new) and a["keepDays"] is None and a["run"] != s["run"], a  # remembered
    assert refused(r, "/settings", keepDays=3) == refused(r, "/settings", keepDays=False) == refused(r, "/settings", quality="low") == refused(r, "/settings", tempo=1) == refused(r, "/folder", which="../x") == refused(r, "/open", which="x") == refused(r, "/open") == 400
    (r.tmp / "settings.json").write_text("[oops"); assert r.post("/settings") == {**s, "run": a["run"]}; r.p.terminate()
    # A folder on a disk that's unplugged: the closest one that's there opens.
    away = tmp / "Volumes"; away.mkdir(); (r.tmp / "settings.json").write_text(json.dumps({"jams": str(away / "SSD/Jams")})); fake = tmp / "open"; fake.write_text(f'#!/bin/sh\necho "$1" >> "{tmp}/opened"\n'); fake.chmod(0o755); away.chmod(0o500)
    r.env["JAMKEY_OPEN"] = str(fake); r.p.wait(5); r.helper(); assert r.post("/open", which="jams")["jams"] == str(away / "SSD/Jams") and (tmp / "opened").read_text() == f"{away}\n"; r.p.terminate()

def test_links():
    tmp = pathlib.Path(tempfile.mkdtemp()); fake = tmp / "open"; fake.write_text(f'#!/bin/sh\necho "$1" >> "{tmp}/opened"\n'); fake.chmod(0o755)
    r = Rig(48030, JAMKEY_OPEN=str(fake)).helper(); jams = r.post("/settings")["jams"]; r.post("/open", which="projects"); r.post("/open", path=jams)
    assert (tmp / "opened").read_text().split() == [str(r.tmp / "projects"), jams]
    assert refused(r, "/open", path="/Applications") == refused(r, "/open", path=["x"]) == 400 and len((tmp / "opened").read_text().split()) == 2  # only what we've shown
    (r.tmp / "jams").rmdir(); r.post("/open", path=jams); assert (tmp / "opened").read_text().split()[-1] == str(r.tmp); r.p.terminate()

def test_names():
    assert settings.nice(HOME / "Music/jamkey") == "~/Music/jamkey" and settings.nice("/Volumes/SSD/Jams") == "/Volumes/SSD/Jams" and settings.nice(HOME) == "~"
    assert beatfiles.file_name('../a/b: "c"\n', "x" * 11, ".m4a") == 'a b "c" [xxxxxxxxxxx].m4a', beatfiles.file_name('../a/b: "c"\n', "x" * 11, ".m4a")
    assert len(beatfiles.file_name("🔥" * 200, "x" * 11, ".m4a").encode()) < 255

def test_kept_beats():
    folder = settings.folder("beats"); src = pathlib.Path(tempfile.mkdtemp())
    def keep(name):
        (src / "0.m4a").write_text(name); beatfiles.keep(str(src / "0.m4a"), "x" * 11, name); return folder / f"{name} [xxxxxxxxxxx].m4a"
    settings.save(keepDays=30); old, new, edited, renamed, used = map(keep, ("old", "new", "edited", "renamed", "used")); used.with_name(used.name + ".asd").touch()  # it's in a Live set
    mine = folder / "mine.wav"; mine.write_text("mine")
    os.utime(mine, (0, 0)); time.sleep(.02); edited.write_text("edited since"); renamed.rename(folder / "my favourite.m4a")
    index = json.loads(beatfiles.INDEX.read_text()); assert len(index) == 5
    for f in index:
        if "new" not in f["path"]: f["saved"] -= 31 * 86400
    index.append({"path": "/Volumes/unplugged/x.m4a", "saved": 0, "mtime": 0}); beatfiles.INDEX.write_text(json.dumps(index))
    for days in (None, 0): settings.save(keepDays=days); beatfiles.tidy(); assert old.exists()  # forever, or only about new ones
    settings.save(keepDays=30); beatfiles.tidy()
    assert sorted(p.name for p in folder.iterdir()) == sorted([new.name, edited.name, used.name, used.name + ".asd", "mine.wav", "my favourite.m4a"]), list(folder.iterdir())
    assert [f["path"] for f in json.loads(beatfiles.INDEX.read_text())] == [str(new), "/Volumes/unplugged/x.m4a"]
    before = edited.read_text(); keep("edited"); assert edited.read_text() == before  # never overwrites

if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"): f(); print("ok  ", n)
