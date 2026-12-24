"""Finds the BPM of made-up beats. No internet, no sound."""
import json, pathlib, subprocess, sys, tempfile, wave
ROOT = pathlib.Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / "helper"))
import numpy as np
import analyze
RATE = 44100

def beat(bpm, seconds=70, swing=.5, hats=2, drums=True, rate=lambda t: t):
    """Kick on 1, a late one, snare on 3, hats, and a chord per bar. swing: where the second of two hats falls. rate: when what should be at t is heard."""
    x = np.zeros(int((seconds + 2) * RATE), "f4"); noise = np.random.default_rng(1); t = np.arange(RATE // 5) / RATE
    kick, snare, hat = np.sin(2 * np.pi * 50 * t) * np.exp(-t * 18), noise.normal(0, .3, len(t)) * np.exp(-t * 25), noise.normal(0, .1, len(t)) * np.exp(-t * 90)
    def put(sound, at):
        i = round(rate(at * 60 / bpm) * RATE)
        if i < seconds * RATE: x[i:i + len(sound)] += sound[:len(x) - i]
    long = np.arange(int(4 * 60 / bpm * RATE)) / RATE
    for bar in range(int(seconds * bpm / 240) + 1):
        root = 110 * 2 ** ([0, -4, 3, -2][bar % 4] / 12); put(sum(np.sin(2 * np.pi * root * r * long) for r in (1, 1.2, 1.5)) * .1 * np.exp(-long * .5) * np.minimum(1, long * 5), bar * 4)
        if not drums: continue
        put(kick, bar * 4); put(kick, bar * 4 + (1.5 if bar % 2 else 2.5)); put(snare, bar * 4 + 2)
        for n in range(4 * hats): put(hat, bar * 4 + (n // 2 + (swing if n % 2 else 0) if hats == 2 else n / hats))
    return x[:int(seconds * RATE)]

def test_known_tempos():
    for bpm in (86, 107, 142, 166):
        x = beat(bpm)
        for off in (-3.4, -.8, 0, .6, 3.3): assert (found := analyze.exact(x, bpm * (1 + off / 100))) == bpm and type(found) is int, (bpm, off, found)
        assert analyze.exact(x * np.float32(.02), bpm + 1) == bpm, bpm  # however quiet

def test_swing_and_triplets():
    for name, x in {"swing": beat(107, swing=.62), "shuffle": beat(107, swing=2 / 3), "triplets": beat(107, hats=3)}.items(): assert analyze.exact(x, 106) == 107, name
    x = beat(142); assert analyze.exact(x, 142 * 2 / 3) == analyze.exact(x, 142 * 3 / 4) == 142  # counted in dotted beats

def test_today_s_range():
    assert analyze.exact(beat(83), 84.4) == 166 and analyze.exact(beat(180), 178.6) == 180

def test_not_a_whole_tempo():
    assert analyze.exact(beat(142.5), 143) == 142.5 and analyze.exact(beat(107 * .93), 100) == 99.5  # as made, or slowed down

def test_no_steady_tempo():
    """Then the estimate stays as it was."""
    faster = lambda t: t - t * t * .0004  # 6 % in 70 seconds
    noise = np.random.default_rng(2).normal(0, .1, 40 * RATE).astype("f4")
    for name, x in {"faster and faster": beat(120, rate=faster), "noise": noise, "silence": np.zeros(40 * RATE, "f4"), "short": beat(120, 8), "nearly nothing": np.zeros(9, "f4")}.items(): assert analyze.exact(x, 121.3) is None, (name, analyze.exact(x, 121.3))
    assert analyze.exact(beat(142, drums=False), 143) in (142, None)  # chords alone may be enough

def test_as_the_helper_runs_it():
    folder = pathlib.Path(tempfile.mkdtemp())
    def heard(x):
        with wave.open(str(folder / "a.wav"), "wb") as w: w.setparams((1, 2, RATE, 0, "NONE", None)); w.writeframes((np.clip(x, -1, 1) * 32767).astype("<i2").tobytes())
        return json.loads(subprocess.run([sys.executable, str(ROOT / "helper/analyze.py"), str(folder / "a.wav")], capture_output=True, text=True, check=True).stdout)
    found = heard(beat(107)); assert found["bpm"] == 107 and len(found["keys"]) > 2 and set(found["keys"][0]) == {"root", "mode"}, found
    assert type(heard(np.random.default_rng(2).normal(0, .1, 25 * RATE))["bpm"]) is int  # no tempo: still an estimate

if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"): f(); print("ok  ", n)
