"""Finds where the bars of made-up beats begin, and puts them on the bar lines of a project. No internet, no sound."""
import json, os, pathlib, shutil, subprocess, sys, tempfile, wave
from concurrent.futures import ThreadPoolExecutor
TMP = pathlib.Path(tempfile.mkdtemp())
os.environ.update(JAMKEY_SETTINGS=str(TMP / "settings.json"), JAMKEY_PROJECTS=str(TMP / "projects"))
from test_analyze import ROOT, RATE, beat
import numpy as np
import project, sound

def write(name, x):
    with wave.open(str(TMP / name), "wb") as w: w.setparams((2, 3, RATE, 0, "NONE", None)); w.writeframes((np.clip(np.repeat(x, 2), -1, 1) * (2 ** 31 - 256)).astype("<i4").view("u1").reshape(-1, 4)[:, 1:].tobytes())
    return TMP / name

cut = lambda x, a, b=0: np.r_[x[:round(a * RATE)], x[round((a + b) * RATE):]] if b else x[round(a * RATE):]
late = lambda seconds, x: np.r_[np.zeros(round(seconds * RATE), "f4"), x]
PICKUP = cut(beat(120), .7)  # the first bar has lost 0.7 of its 2 seconds

def test_the_first_one():
    """And nothing at all when it isn't sure."""
    clicks = np.zeros(60 * RATE, "f4"); t = np.arange(RATE // 10) / RATE
    for at in range(0, 118): i = at * RATE // 2; clicks[i:i + len(t)] = np.sin(2 * np.pi * 50 * t) * np.exp(-t * 30)
    sounds = {"already there": beat(107), "pickup": PICKUP, "silence before": late(1.3, beat(107)), "slow, heard twice as fast": cut(beat(80), .7), "every beat the same": clicks, "a piece cut out": cut(beat(107), 33, .17), "another one": cut(beat(120), 34, .5), "less than a beat": cut(beat(120), 34, .15),
              "faster and faster": beat(120, rate=lambda t: t - t * t * .0004), "noise": np.random.default_rng(2).normal(0, .1, 40 * RATE), "short": beat(120, 12), "nearly nothing": np.zeros(9)}
    with ThreadPoolExecutor(4) as pool: found = dict(zip(sounds, pool.map(lambda n: project.bars(write(n + ".wav", sounds[n])), sounds)))
    for name, bpm, one, half in (("already there", 107, 0, None), ("pickup", 120, 1.3, None), ("silence before", 107, 1.3, None), ("slow, heard twice as fast", 160, .8, 2.3)):
        f = found.pop(name); assert f["bpm"] == bpm and abs(f["one"] - one) < .004 and (f["half"] is None if half is None else abs(f["half"] - half) < .004), (name, f)
    for name, f in found.items(): assert f is None or f["one"] is f["half"] is None, (name, f)

def test_how_long_to_wait():
    """The first "1" goes on the first bar line that cuts nothing off the beat. A BPM that was written may be half or double."""
    found = lambda one, half=None: {"bpm": 150, "one": one, "half": half}  # a bar is 1.6 s
    for (f, bpm), wait in {(0, 150): 0, (.004, 150): 0, (.006, 150): 1.594, (-.01, 150): .01, (1.1, 150): .5, (.803, 300): 0, (1.1, 300): .5, (.7, 300): .1, (1.1, 75): 0, (1.1, 149): 0, (1.1, 100): 0, (1.1, None): 0}.items():
        assert abs(project.wait(found(f), bpm) - wait) < 1e-9, (f, bpm)
    assert abs(project.wait(found(.9, 2.5), 75) - .7) < 1e-9 and project.wait(found(None, 2.5), 150) == project.wait(None, 150) == 0

def made(bpm=120):
    """Where the beat begins in a new project, and its sound as the set will play it."""
    (TMP / "t.als").write_bytes(b"live set"); about = lambda: {"id": "a" * 11, "title": "Dark", "key": None, "bpm": bpm}
    path = project.create(TMP / "t.als", about, write("pickup.wav", PICKUP), "en"); plan = json.loads((path.parent / "jamkey.json").read_text())
    x = sound.wav_samples(path.parent / plan["beat"]); assert len(x) == len(PICKUP) and np.abs(x - np.clip(PICKUP, -1, 1)).max() < 1e-4; return plan["start"]

def test_in_a_project():
    start = made(); assert abs(start - .7) < .004 and abs(start * 48000 - round(start * 48000)) < 1e-6, start
    assert made(240) == start and made(60) == made(180) == 0  # 60: which half of its bars comes first isn't clear. 180: triplets, maybe
    assert made(121) == made(220) == made(None) == start  # a slip, or not written
    f = {"bpm": 89, "one": 0, "half": None}; assert [project.tempo(f, b) for b in (189, 89, 178, 44.5, 90, 133, 134, None)] == [89, 89, 178, 44.5, 89, 133, 134, 89] and project.tempo(None, 189) == project.tempo(False, 189) == 189
    (TMP / "settings.json").write_text('{"grid": false}'); real, project.bars = project.bars, None; assert made() == 0  # turned off: it doesn't even listen
    (TMP / "settings.json").unlink(); project.bars = real; assert made() == start

def test_a_project_whatever_happens():
    """Not the time, not the model, or not in its right mind: the beat goes at the very start, as it always did."""
    project.PATIENCE = .05; assert made() == 0; project.PATIENCE = 20
    here = project.__file__; shutil.copytree(ROOT / "helper", TMP / "helper", ignore=shutil.ignore_patterns("bars.npz", "__pycache__")); project.__file__ = str(TMP / "helper/project.py"); assert made() == 0
    (TMP / "helper/bars.npz").write_bytes(b"oops"); assert made() == 0
    (TMP / "helper/bars.py").write_text("print('{')"); assert made() == 0; (TMP / "helper/bars.py").unlink(); assert made() == 0; project.__file__ = here

if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"): f(); print("ok  ", n)
