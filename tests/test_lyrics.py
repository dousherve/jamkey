"""The lyrics of made-up jams, where every word is a tone. A pretend transcriber, then the real one on a spoken line if this Mac has it. No internet, no Ableton."""
import json, os, pathlib, subprocess, sys, tempfile, threading, time, types, wave
TMP = pathlib.Path(tempfile.mkdtemp()); HERE = pathlib.Path(__file__).parent; TOOL, CALLS = TMP / "transcribe", TMP / "calls"
TOOL.write_text(f'#!/bin/sh\nexec "{sys.executable}" "{HERE}/fake_transcribe.py" "$@"\n'); TOOL.chmod(0o755)
os.environ.update(JAMKEY_LANGUAGE="fr", JAMKEY_SETTINGS=str(TMP / "settings.json"), JAMKEY_JAMS=str(TMP / "jams"), JAMKEY_TRANSCRIBE=str(TOOL), FAKE_CALLS=str(CALLS))
from test_jam import Rig, A, B
import numpy as np
import jam as recorder, jamlog, library, lyrics, record, settings, sound
RATE = 16000

def fake_jam(name, length, plays, words, armed=((0, "2 Nova"),), noise=.0003):
    """plays: (beat, start, end, position in the beat). words: (start, seconds, number). armed: (time, track)."""
    jam = TMP / "jams" / name; jam.mkdir(parents=True); n, t0 = round(length * RATE), time.time() - 5000; put = lambda e, at, **d: jamlog.add(jam, e, wall=t0 + at, **d)
    put("start", 0, device="Fake", rate=RATE); put("files", 0, frame=0, voice="voice.wav", heard="heard.wav"); put("clock", 0, frame=0)
    for at, track in armed: put("armed", at, tracks=[track] if track else [])
    for video, title in ((A, "Dark type beat"), (B, "Sad type beat"), ("c" * 11, None)):
        if title: put("beat", .01, id=video, title=title, author="Someone", key=None, bpm=None)
    for video, a, b, position in plays:
        for at in [*np.arange(a, b, 5).tolist(), b]: put("pos", at, id=video, t=round(position + at - a, 3), rate=1, playing=at < b)
    voice = np.random.default_rng(1).normal(0, noise, n)
    for at, seconds, k in words: i, m = round(at * RATE), round(seconds * RATE); voice[i:i + m] += .1 * np.sin(2 * np.pi * (300 + 40 * k) * np.arange(m) / RATE)
    for kind, channels in (("voice", 1), ("heard", 2)):
        x = np.repeat(np.clip(voice * 2**23, -2**23, 2**23 - 1).astype("<i4")[:, None], channels, 1); w = record.Wav(jam / f"{kind}.wav", channels, RATE); w.write(x.reshape(-1, 1).view(np.uint8).reshape(-1, 4)[:, :3].tobytes()); w.close()
    put("stop", length, frame=n, reason="stopped"); return jam

def line(at, first, count=4): return [(at + .3 * k, .25, first + k) for k in range(count)]
def text(first, count=4): return " ".join(f"mot{first + k}" for k in range(count)).capitalize()
def calls(): out = CALLS.read_text().split("\n")[:-1] if CALLS.exists() else []; CALLS.unlink(missing_ok=True); return out
def same(got, want):
    assert [x[2:] for x in got] == [x[2:] for x in want] and all(abs(g[i] - w[i]) < .06 for g, w in zip(got, want) for i in (0, 1)), (got, want)
def beat(jam, video): return [(x["at"], x["end"], x["text"], x["singer"]) for x in next(b for b in library.view(jam)["beats"] if b["id"] == video)["lyrics"]]

def test_lines_passes_and_singers():
    # A twice, with B in between. Sung lines, a pause inside a phrase, and talking between two beats. Nova, then Juno in the middle of a phrase.
    jam = fake_jam("passes", 70, [(A, 5, 25, 0), (B, 30, 45, 10), (A, 50, 65, 0)], [*line(8, 0), *line(10, 4), *line(27, 90), *line(34, 8), *line(52, 12), *line(53.2, 16)], [(0, "2 Nova"), (53.1, "3 Juno")])
    calls(); assert lyrics.write(jam, "fr") and len(c := calls()) == 1 and c[0].startswith("fr-FR"), c
    same(beat(jam, A), [(3, 4.15, text(0), "2 Nova"), (5, 6.15, text(4), "2 Nova"), (22, 23.15, text(12), "2 Nova"), (23.2, 24.35, text(16), "3 Juno")]); same(beat(jam, B), [(4, 5.15, text(8), "2 Nova")])
    t = (jam / "lyrics.txt").read_text(); assert t.count("Dark type beat") == 2 and "2 Nova:\n0:08  Mot0 mot1" in t and "3 Juno:\n0:53  Mot16" in t and "mot90" not in t.lower() and f"youtu.be/{B}" in t, t

def test_every_mic_off():
    """That isn't written, and what was in an older jam isn't shown. When nobody ever turns a mic on, it may all be singing."""
    plays, words = [(A, 5, 45, 0)], [*line(8, 0), *line(16, 4), *line(24, 8), *line(26, 12), *line(36, 16)]; jam = fake_jam("mics", 50, plays, words, [(0, None), (15.5, "2 Nova"), (18, None), (23.5, "2 Nova"), (25.6, "3 Juno"), (28, None)])
    calls(); assert lyrics.write(jam, "fr"); same(beat(jam, A), [(11, 12.15, text(4), "2 Nova"), (19, 20.15, text(8), "2 Nova"), (21, 22.15, text(12), "3 Juno")]); assert len(lyrics.read(jam)["lines"]) == 3
    old = [[8.0, 9.15, "Said before"], *lyrics.read(jam)["lines"]]; lyrics.save(jam, "fr", old); assert len(beat(jam, A)) == 3 and "Said before" not in (jam / "lyrics.txt").read_text()
    jam = fake_jam("no mic", 50, plays, words, [(0, None)]); assert lyrics.write(jam, "fr") and [x[2] for x in beat(jam, A)] == [text(k) for k in (0, 4, 8, 12, 16)] and "None" not in (jam / "lyrics.txt").read_text()

def test_beat_already_playing_and_jumps():
    # The recording starts 40 s into the beat, on a word. Then a jump in the beat, in the middle of a word: it stays whole.
    jam = fake_jam("midway", 30, [(A, -40, 12, 0), (A, 12, 25, 90)], [*line(.02, 0), *line(11.2, 4)]); lyrics.write(jam, "fr"); same(beat(jam, A), [(0, 1.17, text(0), "2 Nova"), (11.2, 12.35, text(4), "2 Nova")])

def test_line_cutting():
    loud = np.zeros(2000, bool); at, words = 1.0, []
    def say(*some, pause=0.0):
        nonlocal at; at += pause
        for word in some: loud[round(at / .05):round((at + .2) / .05)] = True; words.append((at - pause / 2, at + .2, f" {word}")); at, pause = at + .2, 0
    say("on", "y", "va."); say("Encore", "une", "fois,"); say("ouais", pause=.6); say(*["la"] * 11, "bas,", *["et"] * 9, pause=.5); say("là", "tu", "vois", "?", pause=.4)
    got = lyrics.lines(words, loud); assert [x[2] for x in got] == ["On y va", "Encore une fois", "Ouais", " ".join(["La", *["la"] * 10, "bas"]), " ".join(["Et", *["et"] * 8]), "Là tu vois ?"], got
    assert abs(got[2][0] - got[1][1] - .6) < .06 and all(a[1] <= b[0] + .001 for a, b in zip(got, got[1:])), got
    assert lyrics.lines([(20, 23, " Oui.")], loud) == [] and lyrics.lines([(1, 1.2, " ...")], loud) == [] and lyrics.lines([], loud) == []  # heard in silence
    assert lyrics.lines([(1.0, 1.2, "C'est"), (1.2, 1.4, "ça"), (1.4, 1.6, "!")], loud)[0][2] == "C'est ça!"
    room = np.zeros(200); room[20:60] = 8; room[80:100] = 22  # after a word, two seconds of the beat, faint in the mic, then the next word, short and loud
    assert lyrics.lines([(0.5, 5.2, "Oui")], room) == [[4.0, 5.0, "Oui"]]

def test_long_jam():
    # Five minutes without a breath: cut in pieces, sent in several times, and no word lost or written twice.
    lyrics.BATCH, lyrics.LONGEST = 100, 30; n = 550; jam = fake_jam("long", 320, [(A, 5, 315, 0)], [(10 + .5 * k + (k >= 300) * 5, .3, k % 40) for k in range(n)])
    calls(); lyrics.write(jam, "fr"); lyrics.BATCH, lyrics.LONGEST = 600, 90; c = [float(x.split()[1]) for x in calls()]; assert 3 <= len(c) <= 5 and max(c) < 140, c
    got = " ".join(x[2] for x in beat(jam, A)).lower().split(); assert got == [f"mot{k % 40}" for k in range(n)], (len(got), n); at = [x[0] for x in beat(jam, A)]; assert at == sorted(at) and abs(at[-1] - (10 + .5 * n)) < 8, at[-1]

def test_nothing_sung():
    jam = fake_jam("quiet", 30, [(A, 2, 20, 0)], line(24, 0)); (jam / "lyrics.txt").write_text("old"); calls(); assert lyrics.write(jam, "fr") and not calls()  # only after the beat
    assert lyrics.view(jam) == ([], None) and not (jam / "lyrics.txt").exists() and beat(jam, A) == []
    jam = fake_jam("no beat", 10, [], line(3, 0)); assert lyrics.write(jam, "fr") and not calls()

def test_languages():
    jam = fake_jam("languages", 20, [(A, 1, 19, 0)], line(5, 0)); assert lyrics.view(jam) == ([], "writing"); lyrics.write(jam, "fr"); lines, state = lyrics.view(jam); assert len(lines) == 1 and state is None and jam not in lyrics.todo("fr")
    settings.save(lyrics="en"); assert lyrics.view(jam) == (lines, "writing") and jam in lyrics.todo("en"); calls(); lyrics.write(jam, "en"); assert calls()[0].startswith("en-US") and lyrics.view(jam)[1] is None  # the French ones show until then
    settings.save(lyrics=None); assert lyrics.view(jam) == ([], None) and lyrics.wanted() is None and library.view(jam)["beats"][0]["lyrics"] == []; settings.save(lyrics="fr")
    (jam / "voice.wav").unlink()
    try: lyrics.write(jam, "fr"); raise AssertionError("nothing to listen to")
    except OSError: assert len(lyrics.view(jam)[0]) == 1  # kept
    (jam / "lyrics.json").write_text("[1"); assert lyrics.read(jam) is None; (jam / "lyrics.json").write_text('{"lines": 3}'); assert lyrics.read(jam) is None

def test_problems():
    jam = fake_jam("problems", 20, [(A, 1, 19, 0)], line(5, 0)); tool = lyrics.TOOL
    lyrics.TOOL = TMP / "nothing"; assert lyrics.wanted() is None and lyrics.view(jam) == ([], None); lyrics.TOOL = tool
    os.environ["FAKE_TRANSCRIBE"] = "fail"
    try: lyrics.write(jam, "fr"); raise AssertionError("it failed")
    except OSError as e: assert "no such language" in str(e), e
    os.environ["FAKE_TRANSCRIBE"] = "hang"; lyrics.PATIENCE = 1; t = time.time()
    try: lyrics.write(jam, "fr"); raise AssertionError("it hangs")
    except OSError as e: assert "no answer" in str(e) and time.time() - t < 5, e
    lyrics.PATIENCE = 900; threading.Timer(1, lambda: setattr(recorder, "folder", TMP)).start(); assert lyrics.write(jam, "fr") is False and lyrics.read(jam) is None  # a recording started: later
    recorder.folder = None; del os.environ["FAKE_TRANSCRIBE"]; assert lyrics.write(jam, "fr") and len(beat(jam, A)) == 1

def test_what_this_mac_lacks():
    """An old macOS or an Intel Mac can't write lyrics; a Mac without the command line tools could. What was written on another Mac still shows, and nothing is tried."""
    jam = fake_jam("from another Mac", 20, [(A, 1, 19, 0)], line(5, 0)); lyrics.write(jam, "fr"); tool, real = lyrics.TOOL, lyrics.platform; assert lyrics.lack() is None
    lyrics.TOOL = TMP / "nothing"
    for machine, version, lack in (("arm64", "26.0", "tools"), ("arm64", "27.3", "tools"), ("arm64", "15.7.2", "mac"), ("x86_64", "13.7.8", "mac"), ("x86_64", "26.1", "mac")):
        lyrics.platform = types.SimpleNamespace(machine=lambda: machine, mac_ver=lambda: (version, ("", "", ""), machine)); assert lyrics.lack() == lack, (machine, version)
    settings.save(lyrics="es"); assert lyrics.wanted() is None and lyrics.view(jam)[1] is None and len(lyrics.view(jam)[0]) == 1; settings.save(lyrics="fr"); lyrics.TOOL, lyrics.platform = tool, real

def wait(f, seconds=15):
    until = time.time() + seconds
    while time.time() < until:
        if x := f(): return x
        time.sleep(.1)
    raise AssertionError("waited too long")

def test_in_the_background():
    r = Rig(48400, JAMKEY_JAMS=str(TMP / "server")); jams = TMP / "jams"; (TMP / "server").mkdir()
    for k, name in enumerate(("old", "new")): j = fake_jam(name, 20, [(A, 1, 19, 0)], line(5, 10 * k)); os.utime(j / "log.jsonl", (time.time() - 100 + k,) * 2); j.rename(TMP / "server" / name)
    calls(); r.helper(); get = lambda: {j["id"]: j for j in r.post("/jams")["jams"]}; a = r.post("/jams"); assert (a["lyrics"], a["canWrite"], a["lack"]) == ("fr", True, None)
    assert wait(lambda: (g := get()) and g["new"]["lyricsState"] is None and g)["old"]["lyricsState"] == "writing"  # the latest first
    g = wait(lambda: (g := get()) and all(j["lyricsState"] is None for j in g.values()) and g); assert [x["text"] for x in g["new"]["beats"][0]["lyrics"]] == [text(10)] and "turns" not in g["new"], g
    r.post("/settings", lyrics=None); assert all(not j["beats"][0]["lyrics"] and j["lyricsState"] is None for j in get().values()) and r.post("/jams")["lyrics"] is None
    calls(); r.post("/settings", lyrics="es"); wait(lambda: len(CALLS.read_text().split("\n")) == 3 if CALLS.exists() else False); assert all(c.startswith("es-ES") for c in calls()); wait(lambda: all(j["lyricsState"] is None for j in get().values())); r.p.terminate()  # both saved, not just started
    r = Rig(48410, JAMKEY_JAMS=str(TMP / "server"), FAKE_TRANSCRIBE="fail").helper(); wait(lambda: {j["lyricsState"] for j in r.post("/jams")["jams"]} == {"failed"}); assert len(r.post("/jams")["jams"][0]["beats"][0]["lyrics"]) == 1; r.p.terminate()
    r = Rig(48420, JAMKEY_JAMS=str(TMP / "server"), JAMKEY_TRANSCRIBE="/nothing").helper(); a = r.post("/jams"); assert a["canWrite"] is False and a["lack"] and all(len(j["beats"][0]["lyrics"]) == 1 and j["lyricsState"] is None for j in a["jams"]); r.p.terminate()

def test_little_work():
    """The jams are only listed when there may be a new one to write, and it doesn't wait."""
    jam = fake_jam("idle", 20, [(A, 1, 19, 0)], line(5, 0)); real, todo, looks, on = time, lyrics.todo, [], [True]
    def rest(seconds): real.sleep(seconds / 10); on[0] or sys.exit()
    lyrics.time = types.SimpleNamespace(monotonic=time.monotonic, sleep=rest); lyrics.todo = lambda language: looks.append(language) or todo(language); lyrics.tried.clear()
    t = threading.Thread(target=lyrics.watch, daemon=True); t.start(); wait(lambda: lyrics.written(jam, "fr")); wait(lambda: not todo("fr")); time.sleep(.5); n = len(looks); time.sleep(2); assert len(looks) == n, looks  # 20 rounds
    recorder.folder = new = fake_jam("just recorded", 20, [(A, 1, 19, 0)], line(5, 0)); time.sleep(.5); assert not lyrics.written(new, "fr") and len(looks) == n; recorder.folder = None; wait(lambda: lyrics.written(new, "fr"), 5)
    settings.save(lyrics="en"); wait(lambda: lyrics.written(new, "en") and lyrics.written(jam, "en"), 15); settings.save(lyrics="fr"); on[0] = False; t.join(20); lyrics.time, lyrics.todo = real, todo; lyrics.tried.clear()

def test_the_real_one():
    tool = TMP / "real"; line, voice = "La nuit descend et la ville s'allume", next((v for v in ("Jacques", "Thomas") if v in subprocess.run(["say", "-v", "?"], capture_output=True, text=True).stdout), None)
    if not voice or subprocess.run(["xcrun", "swiftc", "-parse-as-library", "-O", str(HERE.parent / "helper/transcribe.swift"), "-o", str(tool)], capture_output=True).returncode: return print("skipped: it takes macOS 26, swiftc and a French voice")
    jam = fake_jam("real", 20, [(A, 1, 19, 0)], [], noise=0); subprocess.run(["say", "-v", voice, "-o", str(TMP / "say.wav"), f"--data-format=LEI16@{RATE}", line], check=True)
    with wave.open(str(TMP / "say.wav")) as w: x = np.trim_zeros(np.frombuffer(w.readframes(w.getnframes()), "<i2")) / 32768
    voice = np.random.default_rng(1).normal(0, .0003, 20 * RATE); voice[5 * RATE:5 * RATE + len(x)] += x * .4; w = record.Wav(jam / "voice.wav", 1, RATE); w.write((voice * 2**23).astype("<i4")[:, None].view(np.uint8).reshape(-1, 4)[:, :3].tobytes()); w.close()
    fake, lyrics.TOOL = lyrics.TOOL, tool
    try: lyrics.write(jam, "fr")
    except OSError as e:
        if os.environ.get("CI"): return print("skipped: Apple's transcriber doesn't answer on this virtual Mac:", e)
        raise
    finally: lyrics.TOOL = fake
    (at, end, got, who), = beat(jam, A); print("     heard:", got)
    assert abs(at - 4) < .2 and abs(end - 4 - len(x) / RATE) < .3 and len({"nuit", "descend", "ville", "s'allume"} & set(got.lower().replace("’", "'").split())) >= 3, (at, end, got)

if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"): f(); print("ok  ", n)
