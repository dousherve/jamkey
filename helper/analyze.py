"""Find the key and BPM of a beat from its audio. Run as: analyze.py FILE -> JSON"""
import json
import sys
from collections import defaultdict

import essentia
essentia.log.infoActive = essentia.log.warningActive = False
import essentia.standard as es
import numpy as np

RATE = 44100
ROOTS = {"C": 0, "C#": 1, "Db": 1, "D": 2, "D#": 3, "Eb": 3, "E": 4, "F": 5, "F#": 6, "Gb": 6, "G": 7, "G#": 8, "Ab": 8, "A": 9, "A#": 10, "Bb": 10, "B": 11}
# Weights follow the benchmark on 24 tagged type beats: bgate and edma were the most reliable.
PROFILES = {"bgate": 3, "edma": 1.5, "krumhansl": 1, "braw": 1, "temperley": 0.5}


def note_set(key):
    """Relative major/minor keys share their notes, so they are the same choice for AutoTune."""
    return (key["root"] + 3) % 12 if key["mode"] == "minor" else key["root"]


def onsets(audio, size=1024, hop=256):
    """How much new sound there is, every 6 ms, whatever the loudness around."""
    window, last, rises = np.hanning(size).astype("f4"), None, []
    for start in range(0, len(audio) - size, 2048 * hop):  # a part at a time: little memory
        frames = np.lib.stride_tricks.sliding_window_view(audio[start:start + 2047 * hop + size], size)[::hop]
        loud = np.log1p(np.abs(np.fft.rfft(frames * window)))
        loud = np.concatenate([loud[:2] if last is None else last, loud])
        rises.append(np.maximum(loud[2:] - loud[:-2], 0).mean(1))
        last = loud[-2:]
    rises, around = np.concatenate(rises), 4 * RATE // hop
    usual = np.convolve(rises, np.ones(around) / around)[around // 2:][:len(rises)]
    return (rises - usual) / (usual + 0.3 * usual.mean() + 1e-9)


def follows(rises, hop=256, size=2 ** 19):
    """Returns a function that says how well these onsets follow a tempo from start to end: its beats, halves, thirds and quarters."""
    power = np.abs(np.fft.rfft(rises, size)) ** 2
    return lambda bpm: sum(np.interp(n * bpm / 60 * hop / RATE * size, np.arange(len(power)), power) for n in (1, 2, 3, 4))


def exact(audio, guess):
    """The beat's exact tempo, near this guess. None if it isn't steady, or can't be told.

    Beats are made at a fixed tempo, nearly always a whole one. Over a whole song, 1 BPM off is more than a second late.
    """
    if len(audio) < 20 * RATE:
        return None  # too short
    rises = onsets(audio)
    fit = follows(rises)
    whole = lambda bpm: fit(round(bpm)) > 0.9 * fit(bpm)

    def best(ratio):
        near = guess * ratio * np.arange(0.96, 1.04, 0.0001)
        near = np.where(near < 84, near * 2, np.where((near >= 168) & (ratio != 1), near / 2, near))
        return float(near[fit(near).argmax()])
    bpm = best(1)
    other = max((best(r) for r in (3 / 2, 2 / 3, 4 / 3, 3 / 4)), key=fit)  # the guess may have counted triplets, or dotted notes
    if fit(other) > 1.3 * fit(bpm) and whole(other):
        bpm = other
    if not fit(bpm) > 2 * np.percentile(fit(np.arange(84, 168, 0.01)), 99):
        return None  # hardly better than any other tempo
    if whole(bpm):
        return round(bpm)
    # A beat that was slowed down, for instance. Or its tempo changes: then its three parts don't say the same.
    near = bpm * np.arange(0.99, 1.01, 0.0001)
    if any(abs(near[follows(part)(near).argmax()] / bpm - 1) > 0.0005 for part in np.array_split(rises, 3)):
        return None
    bpm = round(bpm, 1)
    return int(bpm) if bpm.is_integer() else bpm


def guess(audio):
    """About how fast it is, from 84 up to twice that."""
    bpm = float(es.PercivalBpmEstimator()(audio))
    return bpm * 2 if bpm < 84 else bpm


def analyze(path):
    audio = es.MonoLoader(filename=path, sampleRate=RATE)()
    votes, best = defaultdict(float), {}
    for profile, weight in PROFILES.items():
        root, mode, strength = es.KeyExtractor(profileType=profile, sampleRate=RATE)(audio)
        key = {"root": ROOTS[root], "mode": mode}
        votes[note_set(key)] += weight * float(strength)
        best.setdefault(note_set(key), key)
    ranked = [best[n] for n in sorted(votes, key=votes.get, reverse=True)]
    # Then the neighbours a fifth away: one note apart, the usual detection mistake.
    for step in (7, 5):
        key = {"root": (ranked[0]["root"] + step) % 12, "mode": ranked[0]["mode"]}
        if note_set(key) not in {note_set(k) for k in ranked}:
            ranked.append(key)
    bpm = guess(audio)
    found = exact(audio, bpm)
    return {"keys": ranked, "bpm": found or round(bpm), "sure": isinstance(found, int)}


if __name__ == "__main__":
    print(json.dumps(analyze(sys.argv[1])))
