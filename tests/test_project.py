"""A project straight from a beat, and the beat alone, with a pretend YouTube and a pretend Ableton. No internet, nothing opened."""
import json, os, pathlib, subprocess, tempfile, time, urllib.error
TMP = pathlib.Path(tempfile.mkdtemp())
os.environ.update(JAMKEY_SETTINGS=str(TMP / "settings.json"), JAMKEY_JAMS=str(TMP / "jams"), JAMKEY_PROJECTS=str(TMP / "projects"), JAMKEY_BEATS=str(TMP / "beats"))
from test_jam import Rig, A, B, read
import numpy as np
import beatfiles, project, record, settings

def sound(path, seconds=20, rate=44100):
    """Chords in A minor, as YouTube has it: an .m4a at 44.1 kHz."""
    t = np.arange(seconds * rate) / rate; x = sum(np.sin(2 * np.pi * f * t) for f in (220, 261.63, 329.63)) * .1 * (1 + (t % .5 < .1)); y = np.repeat((x * 2**23).astype("<i4")[:, None], 2, 1)
    w = record.Wav(TMP / "s.wav", 2, rate); w.write(y.reshape(-1, 1).view(np.uint8).reshape(-1, 4)[:, :3].tobytes()); w.close()
    subprocess.run(["/usr/bin/afconvert", "-f", "m4af", "-d", "aac", str(TMP / "s.wav"), str(path)], check=True)
SOUND = TMP / "beat.m4a"; sound(SOUND)
DARK = dict(title="Dark / type beat", description="Key: F minor\n138 BPM", author="Someone")

class Studio(Rig):
    """A helper with a template, a pretend YouTube, and an Ableton that only notes what it's asked to open."""
    def __init__(self, port, **env):
        super().__init__(port); t = self.tmp; (t / "templates").mkdir(); (t / "templates/Mine.als").write_bytes(b"live set"); (t / "open").write_text(f'#!/bin/sh\necho "$1" >> "{t}/opened"\n'); (t / "open").chmod(0o755)
        self.env.update(JAMKEY_TEMPLATES=str(t / "templates"), JAMKEY_BEATS=str(t / "beats"), JAMKEY_OPEN=str(t / "open"), FAKE_YT_SOUND=str(SOUND), FAKE_YT_LOG=str(t / "yt.log"), FAKE_YT_REFUSE=str(t / "refuse"), **env); self.helper()
    def opened(self): return (self.tmp / "opened").read_text().splitlines() if (self.tmp / "opened").exists() else []
    def asked(self): return (self.tmp / "yt.log").read_text().split() if (self.tmp / "yt.log").exists() else []
    def key(self): return [d["root"] for d in self.got if "root" in d][-1]  # in Live
    def files(self, folder): return sorted(p.name for p in (self.tmp / folder).iterdir()) if (self.tmp / folder).exists() else []
    def until(self, video, key, *states):
        for _ in range(300):
            if (s := (self.post("/beat", id=video)[key] or {})).get("state") in states: return s
            time.sleep(.1)
        raise AssertionError((s, states))
    def stop(self): self.p.terminate(); self.p.wait(5)

def test_project_and_its_beat():
    r = Studio(48800); t = r.tmp; r.post("/play", id=A, **DARK); s = r.post("/make", id=A); assert s["making"] == {"state": "making"} and s["made"] is False and s["download"] is None, s
    r.post("/make", id=A); s = r.until(A, "making", "opening"); assert s == {"state": "opening", "folder": str(t / "projects/Dark")}, s; time.sleep(.3)
    made = t / "projects/Dark"; assert r.opened() == [str(made / "Dark.als")] and sorted(p.name for p in made.iterdir()) == ["Ableton Project Info", "Beat.txt", "Dark.als", "Samples", "jamkey.json"] and r.files("projects") == ["Dark"]
    plan = json.loads((made / "jamkey.json").read_text()); assert (plan["clips"], plan["bpm"], plan["key"], plan["title"], plan["size"], plan["alone"], plan["id"]) == ([], 138, {"root": 5, "mode": "minor"}, "Dark / type beat", 8, True, A) and abs(plan["beatSeconds"] - 20) < .1, plan
    assert (made / plan["beat"]).read_bytes() == (t / "beats" / r.files("beats")[0]).read_bytes()  # nothing lost
    text = (made / "Beat.txt").read_text(); assert "By Someone" in text and "F Minor" in text and f"youtu.be/{A}" in text and "jam of" not in text, text
    assert r.files("beats") == [f"Dark type beat [{A}].wav"] and r.asked() == [A] and r.post("/beat", id=A)["download"] == {"state": "saved", "folder": str(t / "beats")}  # downloaded once
    # Again, after Live has started another helper: the same project, unless you ask for a new one.
    r.stop(); r.helper(); s = r.post("/beat", id=A); assert s["made"] and s["making"] is None; r.post("/make", id=A); r.until(A, "making", "opening"); time.sleep(.3); assert len(r.opened()) == 2 and r.files("projects") == ["Dark"]
    (made / "Dark.als").rename(made / "Finished.als"); time.sleep(1); r.stop(); r.helper(); r.post("/make", id=A, lang="fr"); r.until(A, "making", "opening"); time.sleep(.3); assert r.opened()[-1] == str(made / "Finished.als")  # renamed by the user
    r.stop(); r.helper(); r.post("/make", id=A, again=True, lang="fr"); r.until(A, "making", "opening"); assert r.files("projects") == ["Dark", "Dark 2"] and r.asked() == [A]
    assert "Fa mineur" in (t / "projects/Dark 2/Beat.txt").read_text(); r.stop()

def test_not_a_jams_project():
    r = Studio(48810); jam = r.tmp / "projects/Jam"; jam.mkdir(parents=True); (jam / "Jam.als").write_bytes(b"x"); r.post("/play", id=A, **DARK)
    for plan in ({"id": A, "clips": []}, {"id": A, "clips": [], "alone": False}, {"id": B, "alone": True}, [], {}): (jam / "jamkey.json").write_text(json.dumps(plan)); assert r.post("/beat", id=A)["made"] is False, plan
    (jam / "jamkey.json").write_text("[oops"); r.post("/make", id=A); r.until(A, "making", "opening"); time.sleep(.3); assert r.files("projects") == ["Dark", "Jam"] and "Dark" in r.opened()[0]; r.stop()

def test_key_still_being_found():
    r = Studio(48820, FAKE_YT_SLOW="1"); r.post("/play", id=A, title="Sad type beat"); assert r.post("/make", id=A)["status"] == "listening"
    r.post("/play", id=B, **DARK); assert r.post("/beat", id=A)["status"] == "listening" and r.key() == 5  # on to another beat: it goes on
    assert "Another project" in r.post("/make", id=B)["problem"] and "autre projet" in r.post("/make", id=B, lang="fr")["problem"]
    r.until(A, "making", "opening"); plan = json.loads((r.tmp / "projects/Sad/jamkey.json").read_text()); assert plan["key"] == {"root": 9, "mode": "minor"}, plan
    assert r.key() == 5 and r.post("/beat", id=B)["current"]; r.stop()  # Live keeps the key of the beat playing
    # Never found: no key. And without a project waiting for it, leaving the beat still stops the search.
    r = Studio(48830); (r.tmp / "refuse").touch(); r.post("/play", id=A, title="Sad type beat")
    while (s := r.post("/beat", id=A)["status"]) == "listening": time.sleep(.1)
    assert s == "failed"; (r.tmp / "refuse").unlink(); r.post("/make", id=A); r.until(A, "making", "opening"); p = r.tmp / "projects/Sad"
    assert json.loads((p / "jamkey.json").read_text())["key"] is None and "Key" not in (p / "Beat.txt").read_text(); r.stop()
    r = Studio(48840, FAKE_YT_SLOW="3"); r.post("/play", id=A, title="Sad type beat"); r.post("/play", id=B, **DARK); assert r.post("/beat", id=A)["status"] == "skipped"; r.stop()

def test_during_a_jam():
    r = Studio(48850); r.post("/play", id=A, **DARK); assert r.post("/record", on=True)["recording"]; r.post("/make", id=A); s = r.until(A, "making", "made")
    assert s == {"state": "made", "folder": str(r.tmp / "projects/Dark")} and not r.opened(), s
    r.post("/make", id=A); assert r.until(A, "making", "made") == s and not r.opened() and r.files("projects") == ["Dark"]
    r.post("/record", on=False); assert r.post("/beat", id=A)["making"] == s; r.post("/make", id=A); r.until(A, "making", "opening"); time.sleep(.3); assert len(r.opened()) == 1 and r.asked().count(A) == 1; r.stop()

def test_names():
    r = Studio(48890); t = r.tmp; r.post("/play", id=A, **DARK); s = r.post("/beat", id=A); assert s["suggested"] == project.suggested(A, DARK["title"], "Someone") and r.post("/beat", id=B)["suggested"] is None, s
    r.post("/record", on=True)  # so that nothing opens
    def make(name, video=A): r.post("/make", id=video, again=True, name=name); return pathlib.Path(r.until(video, "making", "made")["folder"]).name
    assert [make(x) for x in ("Irréel", "Irréel", "  ", None, "../a/b: c\n\0", "...hidden.", "é🔥" * 100, "\ud800x", "$(x) 'q\" \u202e")] == ["Irréel", "Irréel 2", s["suggested"], s["suggested"] + " 2", "a b c", "hidden", ("é🔥" * 100).encode()[:180].decode(), "x", "$(x) 'q\" \u202e"], r.files("projects")
    p = t / "projects/Irréel 2"; plan = json.loads((p / "jamkey.json").read_text()); assert (p / "Irréel 2.als").exists() and plan["set"] == "Irréel 2.als" and plan["title"] == DARK["title"] and DARK["title"] in (p / "Beat.txt").read_text() and r.files("beats") == [f"Dark type beat [{A}].wav"]  # the rest keeps the whole title
    try: r.post("/make", id=A, name=["x"]); assert False
    except urllib.error.HTTPError as e: assert e.code == 400
    n = len(r.files("projects")); r.post("/make", id=A, name="Another"); r.until(A, "making", "made"); assert len(r.files("projects")) == n; r.post("/record", on=False); r.stop()  # there's one already: it's that one

def test_problems():
    r = Studio(48860); t = r.tmp; assert "Play this beat" in r.post("/make", id=A)["problem"] and "Lance d'abord" in r.post("/download", id=A, lang="fr")["problem"]
    r.post("/play", id=A, **DARK); why = lambda key="making": r.until(A, key, "failed")["problem"]
    (t / "refuse").touch(); r.post("/make", id=A); assert "couldn't be downloaded" in why() and r.asked() == [] and r.files("projects") == r.files("beats") == []; r.post("/download", id=A); assert "couldn't be downloaded" in why("download"); (t / "refuse").unlink()
    (t / "templates/Mine.als").rename(t / "templates/Mine backup.als"); r.post("/make", id=A); assert "no template" in why() and r.files("beats") == []; (t / "templates/Mine backup.als").rename(t / "templates/Mine.als")
    (t / "projects").mkdir(); (t / "projects").chmod(0o500); r.post("/make", id=A); assert why() == f"Can't write in {t}/projects" and r.files("projects") == [] and r.asked() == [A]; (t / "projects").chmod(0o700)
    (t / "open").write_text("#!/bin/sh\nexit 1"); r.post("/make", id=A); assert why() == f"Ableton couldn't open the project. It's in {t}/projects/Dark"; r.stop()
    # The copy of the beat fails, but the project is fine: it opens, and you're told.
    r = Studio(48870); t = r.tmp; (t / "beats").mkdir(); (t / "beats").chmod(0o500); r.post("/play", id=A, **DARK); r.post("/make", id=A); s = r.until(A, "making", "opening")
    assert s["problem"] == f"Can't write in {t}/beats" and r.files("projects") == ["Dark"] and r.asked() == [A]; time.sleep(.3); assert r.opened(); r.post("/download", id=A, lang="fr")
    r.until(A, "download", "failed"); assert r.post("/beat", id=A, lang="fr")["download"]["problem"] == f"Impossible d'écrire dans {t}/beats" and r.files("beats") == []; r.stop()

def test_template():
    """The latest one, until you choose. If yours is gone, no other one is taken without a word."""
    r = Studio(48940); t = r.tmp / "templates"; (t / "Mine.als").write_bytes(b"mine"); (t / "Mine backup.als").write_bytes(b"old"); one = r.post("/settings"); assert one["templates"] == ["Mine"] and one["template"] is None
    accent = "E\u0301te\u0301 (Artist)"; (t / f"{accent}.als").write_bytes(b"artist"); os.utime(t / "Mine.als", (1, 1)); (t / "._x.als").write_bytes(b"x"); s = r.post("/settings"); assert s["templates"] == ["Mine", "Été (Artist)"], s
    r.post("/play", id=A, **DARK); r.post("/record", on=True)  # so that nothing opens
    def make(**body): r.post("/make", id=A, again=True, **body); m = r.until(A, "making", "made", "failed"); return next(pathlib.Path(m["folder"]).glob("*.als")).read_bytes() if m["state"] == "made" else m["problem"]
    assert make() == b"artist" and r.post("/settings", template="Mine")["template"] == "Mine" and make() == b"mine" and r.post("/settings", template="Été (Artist)")["template"] == "Été (Artist)" and make() == b"artist"
    for bad in ("Mine backup", "../Mine", "", 1, ["Mine"], False):
        try: r.post("/settings", template=bad); assert False, bad
        except urllib.error.HTTPError as e: assert e.code == 400
    (t / f"{accent}.als").unlink(); s = r.post("/settings"); assert s["template"] == "Été (Artist)" and s["templates"] == ["Mine"]
    n = len(r.files("projects")); assert make() == "The template “Été (Artist)” is gone. Choose another one in jamkey's settings." and len(r.files("projects")) == n and "n'est plus là" in r.post("/beat", id=A, lang="fr")["making"]["problem"]
    assert r.post("/settings", template=None)["template"] is None and make() == b"mine"; r.post("/record", on=False); r.stop()

def wav(r):
    """The format of the beat in the user's folder: (1 for integers or 3 for floats, channels, rate, bits)"""
    return tuple(int.from_bytes((r.tmp / "beats" / r.files("beats")[0]).read_bytes()[a:b], "little") for a, b in ((20, 22), (22, 24), (24, 28), (34, 36)))

def test_quality():
    global SOUND
    mine, SOUND = SOUND, TMP / "48.m4a"; sound(SOUND, 3, 48000)  # as YouTube's best
    for n, (quality, rate, bits) in enumerate((("medium", 44100, 16), ("highest", 48000, 32))):
        r = Studio(48900 + 10 * n); assert r.post("/settings", quality=quality)["quality"] == quality; r.post("/play", id=A, **DARK); r.post("/make", id=A); r.until(A, "making", "opening")
        beat = (r.tmp / "beats" / r.files("beats")[0]).read_bytes(); assert wav(r) == (3 if bits == 32 else 1, 2, rate, bits) and abs(len(beat) - 3 * rate * bits / 4) < rate, (wav(r), len(beat))
        assert next((r.tmp / "projects").glob("*/Samples/Imported/Beat.wav")).read_bytes() == beat; r.stop()
    SOUND = mine

def test_beat_alone():
    r = Studio(48880, FAKE_YT_SLOW=".5"); r.post("/play", id=A, **DARK); assert r.post("/download", id=A)["download"] == {"state": "downloading"}; r.post("/download", id=A); r.post("/make", id=A)  # both at once: one download
    assert r.until(A, "download", "saved")["folder"] == str(r.tmp / "beats"); r.until(A, "making", "opening"); assert r.asked() == [A] and r.files("beats") == [f"Dark type beat [{A}].wav"] and wav(r) == (1, 2, 44100, 16)  # medium
    assert not (r.tmp / "downloads.json").exists() and r.post("/download", id=A)["download"]["state"] == "saved" and r.asked() == [A]; r.stop()

def test_nothing_half_written():
    """A copy that's interrupted never has the name of a beat."""
    import jambeats, shutil
    jam = TMP / "jams/half"; jam.mkdir(parents=True); src = TMP / "half.wav"; copies, real = [], (shutil.move, shutil.copyfile); settings.save(keepDays=7)
    def cut(path, to): pathlib.Path(to).write_bytes(b"ha"); copies.append(pathlib.Path(to).name); raise OSError(28, "No space left on device")
    listed = lambda folder: [p.name for p in folder.iterdir()] if folder.exists() else []; beats = settings.folder("beats"); beats.mkdir(exist_ok=True); before = listed(beats); best, beatfiles.best = beatfiles.best, lambda video, tmp: str(src); C = "c" * 11
    src.write_text("audio"); shutil.move = shutil.copyfile = cut
    try:
        for again in range(2):
            if again: (beats / f"Mine [{C}].wav").write_text("audio"); before.append(f"Mine [{C}].wav")  # copied, rather than moved
            try: jambeats.save(jam, C, "Beat"); assert False
            except OSError: assert listed(jam / "Prods") == [] and not (jam / "log.jsonl").exists()
        beatfiles.keep(str(src), B, "Beat"); assert sorted(listed(beats)) == sorted(before)
        assert len(copies) == 3 and all(name[0] == "." and name.endswith(".part") for name in copies), copies
    finally: (shutil.move, shutil.copyfile), beatfiles.best = real, best
    jambeats.save(jam, C, "Beat"); assert listed(jam / "Prods") == [f"Beat [{C}].wav"]; (beats / f"Mine [{C}].wav").unlink()

def test_the_tools():
    """What the user has set for yt-dlp doesn't change what we download, and a tool that hangs doesn't hang us."""
    cmds = []; beatfiles.download(A, str(TMP), beatfiles.BEST, lambda *cmd: cmds.append(cmd)); assert len(cmds) == 3 and all(c[1] == "--ignore-config" for c in cmds), cmds
    import sound as sounds
    sounds.PATIENCE, t = .3, time.time()
    try: sounds.convert("/bin/sleep", "10"); assert False
    except OSError as e: assert "no answer" in str(e) and time.time() - t < 3; sounds.PATIENCE = 900
    beats = settings.folder("beats"); beats.mkdir(exist_ok=True); (beats / f"._x [{'d' * 11}].wav").write_text("what macOS adds on some disks"); assert beatfiles.find("d" * 11) is None
    t = TMP / "templates"; t.mkdir(); (t / "Mine.als").write_text("x"); (t / "._Mine.als").write_text("x"); os.utime(t / "Mine.als", (1, 1)); was, settings.TEMPLATES = settings.TEMPLATES, str(t); assert project.template().name == "Mine.als"; settings.TEMPLATES = was

def test_never_deleted():
    """What the user asked for stays, whatever the setting says, even if it was only kept for its key until then."""
    src = TMP / "0.wav"; folder = settings.folder("beats"); index = lambda: json.loads(beatfiles.INDEX.read_text())
    def kept(video):
        src.write_text("audio"); beatfiles.keep(str(src), video, "Beat"); return folder / f"Beat [{video}].wav"
    for days in (0, 7):
        settings.save(keepDays=days); mine, theirs = kept(A), kept(B); beatfiles.INDEX.write_text(json.dumps([{**f, "saved": 0} for f in index()])); assert beatfiles.saved(A) is None and len(index()) == 2, index()
        assert project.get_beat(A, "Beat", str(TMP)) == (str(mine), None) and beatfiles.saved(A) == str(mine) and [f["path"] for f in index()] == [str(theirs)]
        settings.save(keepDays=7); beatfiles.tidy(); assert mine.exists() and not theirs.exists() and index() == []; mine.unlink()  # both had expired
    src.write_text("audio"); new = beatfiles.save(str(src), A, "Beat"); assert index() == [] and beatfiles.saved(A) == new
    src.write_text("small"); beatfiles.keep(str(src), A, "Beat"); assert pathlib.Path(new).read_text() == "audio" and index() == []  # the search for the key ends after: it's still the user's

if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"): f(); print("ok  ", n)
