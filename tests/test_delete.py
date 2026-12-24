"""Deleting a jam, or a beat of a jam, from the Jams page. Made-up jams, and a pretend Trash. No internet, no Ableton."""
import errno, json, os, pathlib, time
from test_lyrics import TMP, RATE, fake_jam, line, text  # sets where everything goes, first of all
from test_jam import Rig, A, B
import numpy as np
import beatfiles, jam as recorder, jambeats, jamlog, library, lyrics, project, record, settings, sound
TRASH, C, X = TMP / "Trash", "d" * 11, "c" * 11  # X: a video that isn't a beat
TRASH.mkdir(); (TMP / "to-trash").write_text(f'#!/bin/sh\n[ -e "{TMP}/no-trash" ] && {{ echo "no Trash here" >&2; exit 1; }}\nto="{TRASH}/${{1##*/}}"; while [ -e "$to" ]; do to="$to again"; done; mv "$1" "$to"\n'); (TMP / "to-trash").chmod(0o755)
os.environ["JAMKEY_TRASH"] = str(TMP / "to-trash")

def files(folder): return {str(p.relative_to(folder)): p.read_bytes() for p in sorted(folder.rglob("*")) if p.is_file()}
def problem(f, *a):
    try: f(*a)
    except (project.Problem, library.Missing) as e: return e.args[0]
    raise AssertionError("no problem")
def raw(jam, kind): s = sound.Sound(jam, kind); return np.frombuffer(s.raw(0, s.frames), np.uint8).reshape(-1, 3 * s.channels)
def shown(jam, video): return next((b for b in library.view(jam)["beats"] if b["id"] == video), None)

def night(name):
    """A, B, A right after, a video, then A once more and B, which nobody else touches. The room can be heard a little: its level counts."""
    plays = [(B, 5, 25, 0), (A, 25, 45, 10), (B, 45, 60, 30), (A, 60.5, 75, 0), (X, 76, 80, 0), (A, 82, 90, 40), (B, 90, 98, 3)]
    jam = fake_jam(name, 100, plays, [*line(8, 0), *line(23, 4), *line(30, 8), *line(48, 12), *line(65, 16), *line(84, 20), *line(92, 24)], [(0, "2 Nova"), (63, "3 Juno")], noise=.001)
    t0 = jamlog.read(jam)[0]["wall"]; [jamlog.add(jam, "star", wall=t0 + at) for at in (31, 50)]; (jam / "Prods").mkdir()
    for video, title in ((A, "Dark type beat"), (B, "Sad type beat")): f = f"Prods/{title} [{video}].wav"; (jam / f).write_bytes(video.encode()); jamlog.add(jam, "audio", id=video, file=f)
    (jam / f"Prods/Dark type beat [{A}].wav.asd").write_bytes(b"asd"); library.note(jam, A, note="fast verse", star=True, project="x"); library.note(jam, B, note="slow"); library.note(jam, name="Friday")
    lyrics.write(jam, "fr"); jamlog.write_summary(jam); return jam

def gone(jam, before, others=(B,)):
    """Nothing is left of A in this jam, and the rest is as it was: before = (view, voice, heard, what was sung)."""
    view, *was, sung = before; now = library.view(jam)
    assert now == {**view, "beats": [b for b in view["beats"] if b["id"] in others]}, (now, view)
    for kind, old in zip(("voice", "heard"), was):
        new, erased = raw(jam, kind), np.zeros(len(old), bool)
        for a, b in ((25, 45), (60.5, 75), (82, 90)): erased[round(a * RATE):round(b * RATE)] = True
        assert len(new) == len(old) and not new[erased].any() and np.array_equal(new[~erased], old[~erased]), kind
    for cache in (True, False):  # the same singing on the others, even when it's looked for again
        assert singing(jam) == sung, (cache, singing(jam), sung); cache and (jam / ".loudness.npz").unlink()
    left = b"".join(v for k, v in files(jam).items() if k not in ("log.jsonl", "voice.wav", "heard.wav")).decode(errors="ignore"); assert not any(x in left for x in ("Dark", A, "fast verse", "Mot8", "mot9", "mot17", "mot21")), left
    assert all(x in left for x in ("Sad type beat", "slow", "Friday", "Mot0", "mot13", "Mot24")) and [k for k in files(jam) if k.startswith("Prods")] == [f"Prods/Sad type beat [{B}].wav"], files(jam).keys()

def singing(jam): voice = sound.loudness(jam)[1]; return [(round(max(a, x), 2), round(min(b, y), 2)) for a, b in sound.singing(voice) for x, y in library.parts(jam, B) if min(b, y) - max(a, x) > .6]
def before(jam): return library.view(jam), raw(jam, "voice"), raw(jam, "heard"), singing(jam)

def test_a_beat():
    jam = night("beat"); (TMP / "mine").mkdir(); settings.save(beats=str(TMP / "mine")); keep = [TMP / f"mine/Dark type beat [{A}].wav", TMP / "jams/Shared/Dark type beat (beat).m4a", TMP / "jams/Projects/Dark/Dark.als"]
    for p in keep: p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(b"mine")
    was, room, spans = before(jam), (jam / "voice.wav").stat().st_blocks, library.parts(jam, A); assert len(spans) == 3 and len(was[-1]) == 4 and shown(jam, A)["stars"] and shown(jam, B)["stars"], (spans, was)
    library.delete("beat", A); gone(jam, was); assert all(p.read_bytes() == b"mine" for p in keep); settings.save(beats=None)
    assert (jam / "voice.wav").stat().st_blocks < room * .7 and [e["id"] for e in jamlog.read(jam) if e["event"] == "deleted"] == [A]  # the disk got its room back
    copy, = TRASH.iterdir(); assert copy.name == "Dark type beat (beat)" and sorted(p.name for p in copy.iterdir()) == ["Beat.txt", f"Dark type beat [{A}].wav", f"Dark type beat [{A}].wav.asd", "heard.wav", "voice.wav"], sorted(copy.iterdir())
    for kind, old in zip(("voice", "heard"), was[1:]):
        import wave
        with wave.open(str(copy / f"{kind}.wav")) as w: assert w.getframerate() == RATE and w.getsampwidth() == 3 and w.readframes(w.getnframes()) == b"".join(old[round(a * RATE):round(b * RATE)].tobytes() for a, b in spans)
    assert (copy / "Beat.txt").read_text() == f"Dark type beat\nhttps://youtu.be/{A}\nfast verse\n\n2 Nova:\n0:05  {text(8)}\n3 Juno:\n0:24  {text(16)}\n0:36  {text(20)}", (copy / "Beat.txt").read_text()
    assert problem(library.delete, "beat", A) == "This beat isn't in that jam"; library.note(jam, A, project="y"); assert A not in (jam / "notes.json").read_text()  # its project was still being made
    lyrics.write(jam, "en"); assert "ot8" not in (jam / "lyrics.txt").read_text() and "Mot0" in (jam / "lyrics.txt").read_text()  # in another language, later
    project.template = lambda: TMP / "t.als"; (TMP / "t.als").write_bytes(b"set"); assert {t["singer"] for t in project.takes(jam, B)} == {"2 Nova", "3 Juno"} and not project.takes(jam, A)

def test_the_last_beat():
    jam = night("last"); all_ = files(jam); library.delete("last", A); [p.rename(TMP / "copy") for p in TRASH.glob("Dark*(last)")]; assert jam.exists()
    left = files(jam); library.delete("last", B); assert not jam.exists() and files(TRASH / "last") == left and all_.keys() - left.keys() == {k for k in all_ if A in k}  # the video that's left isn't a beat
    library.known.clear(); (TRASH / "last").rename(jam); assert [b["id"] for b in library.view(jam)["beats"]] == [B]; library.delete("last"); assert not jam.exists()  # taken out of the Trash

def test_the_trash_fails():
    jam = night("stays"); sound.loudness(jam); all_, trashed = files(jam), files(TRASH); (TMP / "no-trash").touch()
    for video in (A, None): assert problem(library.delete, "stays", video) == "Nothing was deleted: it couldn't go to the Trash. Some disks don't have one."; assert files(jam) == all_ and files(TRASH) == trashed
    (TMP / "no-trash").unlink(); real = record.Wav.write
    for number, words in ((errno.ENOSPC, "too full"), (errno.EIO, "couldn't be made")):
        def full(*_): raise OSError(number, "x")
        record.Wav.write = full
        try: assert words in problem(library.delete, "stays", A) and files(jam) == all_ and files(TRASH) == trashed
        finally: record.Wav.write = real

def test_interrupted():
    """Wherever it stops, the jam can still be read, and deleting again finishes."""
    class Cut(BaseException): pass
    stops = [(library, "write_notes"), (lyrics, "put"), (jamlog, "write_summary"), (sound, "zero"), (jamlog, "add"), (sound, "loudness")]
    for n, (where, name) in enumerate(stops):
        for how in (Cut, OSError):
            jam = night(f"cut {n} {how.__name__}"); was = before(jam); real, calls = getattr(where, name), []
            def stop(*a, **k):
                calls.append(1)
                if len(calls) == {"zero": 3, "loudness": 2}.get(name, 1): raise how("cut")
                return real(*a, **k)
            setattr(where, name, stop)
            try: library.delete(jam.name, A)
            except how: assert how is Cut or name == "loudness"
            except project.Problem as e: assert how is OSError and str(e) == "Only a part of it was deleted. Try again to finish."
            else: raise AssertionError((name, "not stopped"))
            finally: setattr(where, name, real)
            b = shown(jam, B); assert b["note"] == "slow" and len(b["lyrics"]) == 4 and any(j["id"] == jam.name for j in library.jams()); library.wave(jam, B)
            if name == "loudness": assert not shown(jam, A)
            else: assert shown(jam, A); library.wave(jam, A); library.delete(jam.name, A)
            gone(jam, was)

def test_the_jam_being_recorded():
    r = Rig(48450, JAMKEY_FAKE_LANGUAGE="").helper(); r.post("/play", id=A, title="Dark type beat", description="Fm"); r.post("/record", on=True); r.pos(A, 1); time.sleep(1.5); jam, = r.jams()
    for video in (None, A): assert r.post("/delete", jam=jam.name, id=video)["problem"] == "This jam is being recorded. Stop it first."; assert r.post("/delete", jam=jam.name, id=video, lang="fr")["problem"] == "Cette jam est en cours d'enregistrement. Arrête-la d'abord."
    assert (jam / "voice.wav").exists() and r.post("/status")["recording"]; night("other").rename(r.tmp / "jams/other"); assert r.post("/delete", jam="other", id=A) == {"deleted": True}  # another one can go meanwhile
    r.post("/record", on=False); assert r.post("/delete", jam=jam.name, id=None) == {"deleted": True} and [j["id"] for j in r.post("/jams")["jams"]] == ["other"] and (TRASH / jam.name / "voice.wav").exists(); r.p.terminate()

def test_from_the_page():
    import urllib.error
    r = Rig(48460).helper(); [night(n).rename(r.tmp / "jams" / n) for n in ("p1", "p2")]; a = r.post("/jams"); assert a["canDelete"] is True and len(a["jams"]) == 2
    for body in (dict(jam="p1"), dict(id=None)):  # a jam only goes when it's really asked for
        try: r.post("/delete", **body); raise AssertionError(body)
        except urllib.error.HTTPError as e: assert e.code == 400
    for name in ("..", "", ".", "../jams/p1", "nope"): assert r.post("/delete", jam=name, id=None)["problem"] == "This jam isn't there any more"
    assert r.post("/delete", jam="p1", id=X)["problem"] == "This beat isn't in that jam" and len(r.jams()) == 2
    assert r.post("/delete", jam="p1", id=A) == {"deleted": True} and "problem" in r.post("/wave", jam="p1", id=A); assert r.post("/delete", jam="p2", id=None) == {"deleted": True}
    assert [(j["id"], [b["id"] for b in j["beats"]]) for j in r.post("/jams")["jams"]] == [("p1", [B])]; r.p.terminate()

def test_what_was_running():
    """The lyrics and the beats that were on their way don't come back, nor does the jam's folder."""
    real, best = lyrics.transcribe, beatfiles.best
    try:
        for whole in (False, True):
            jam = night(f"lyrics {whole}"); (jam / "lyrics.json").unlink(); lyrics.transcribe = lambda *a: (words := real(*a), library.delete(jam.name, None if whole else A))[0]
            try: lyrics.write(jam, "fr"); assert not whole and [len(b["lyrics"]) for b in library.view(jam)["beats"]] == [4] and "ot8" not in (jam / "lyrics.json").read_text() + (jam / "lyrics.txt").read_text()
            except AssertionError: raise
            except Exception: assert whole and not jam.exists()  # lyrics.watch says so in the log, and goes on
            lyrics.transcribe = real; jam = night(f"beats {whole}")
            def slow(video, tmp): library.delete(jam.name, None if whole else A); p = pathlib.Path(tmp, "best.wav"); p.write_bytes(b"x"); return str(p)
            beatfiles.best = slow; jambeats.save(jam, A, "Dark type beat"); assert jam.exists() is not whole and not list(jam.glob("Prods/*Dark*")) and all(e["wall"] for e in jamlog.read(jam)) and not jambeats.missing(jam)
    finally: lyrics.transcribe, beatfiles.best = real, best

def test_several_files():
    """A long jam goes on in voice 2.wav, in the middle of the beat. And no loopback: no heard.wav."""
    jam = night("long"); (jam / "heard.wav").unlink(); s = sound.Sound(jam, "voice"); cut = 33 * RATE + 7; old = raw(jam, "voice")
    for name, a, b in (("voice 2.wav", cut, s.frames), ("half", 0, cut)): w = record.Wav(jam / name, 1, RATE); w.write(s.raw(a, b)); w.close()
    (jam / "half").replace(jam / "voice.wav"); jamlog.add(jam, "files", wall=jamlog.read(jam)[0]["wall"] + 33, frame=cut, voice="voice 2.wav"); assert np.array_equal(raw(jam, "voice"), old)
    heads = [(jam / n).read_bytes()[:44] for n in ("voice.wav", "voice 2.wav")]; most, record.MAX_BYTES = record.MAX_BYTES, 30 * RATE * 3
    try: library.delete("long", A)
    finally: record.MAX_BYTES = most
    new = raw(jam, "voice"); assert not new[25 * RATE:45 * RATE].any() and np.array_equal(new[:25 * RATE], old[:25 * RATE]) and np.array_equal(new[45 * RATE:round(60.5 * RATE)], old[45 * RATE:round(60.5 * RATE)]) and heads == [(jam / n).read_bytes()[:44] for n in ("voice.wav", "voice 2.wav")]
    copy = TRASH / "Dark type beat (long)"; assert sorted(p.name for p in copy.glob("*.wav") if "[" not in p.name) == ["voice 2.wav", "voice.wav"]  # the copy too, if it's too long

def test_zeros():
    """Holes or not, the same bytes change, and no other."""
    data = np.random.default_rng(2).integers(1, 255, 400_000, np.uint8).tobytes(); real = sound.fcntl
    for holes in (True, False):
        if not holes: sound.fcntl = type("No", (), {"fcntl": staticmethod(lambda *_: (_ for _ in ()).throw(OSError(errno.ENOTSUP, "no holes")))})
        try:
            for a, b in ((44, 400_000), (44, 47), (65535, 65537), (65536, 131072), (65537, 131071), (100, 200_003), (131072, 131075)):
                (TMP / "z").write_bytes(data)
                with open(TMP / "z", "r+b") as f: sound.zero(f, a, b)
                assert (TMP / "z").read_bytes() == data[:a] + bytes(b - a) + data[b:], (holes, a, b)
        finally: sound.fcntl = real

if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"): f(); print("ok  ", n)
