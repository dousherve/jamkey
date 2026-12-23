"""Find the key and BPM of a beat from its audio. Run as: analyze.py FILE -> JSON"""
import json
import sys
from collections import defaultdict

import essentia
essentia.log.infoActive = essentia.log.warningActive = False
import essentia.standard as es

ROOTS = {"C": 0, "C#": 1, "Db": 1, "D": 2, "D#": 3, "Eb": 3, "E": 4, "F": 5, "F#": 6, "Gb": 6, "G": 7, "G#": 8, "Ab": 8, "A": 9, "A#": 10, "Bb": 10, "B": 11}
# Weights follow the benchmark on 24 tagged type beats: bgate and edma were the most reliable.
PROFILES = {"bgate": 3, "edma": 1.5, "krumhansl": 1, "braw": 1, "temperley": 0.5}


def note_set(key):
    """Relative major/minor keys share their notes, so they are the same choice for AutoTune."""
    return (key["root"] + 3) % 12 if key["mode"] == "minor" else key["root"]


def analyze(path):
    audio = es.MonoLoader(filename=path, sampleRate=44100)()
    votes, best = defaultdict(float), {}
    for profile, weight in PROFILES.items():
        root, mode, strength = es.KeyExtractor(profileType=profile, sampleRate=44100)(audio)
        key = {"root": ROOTS[root], "mode": mode}
        votes[note_set(key)] += weight * float(strength)
        best.setdefault(note_set(key), key)
    ranked = [best[n] for n in sorted(votes, key=votes.get, reverse=True)]
    # Then the neighbours a fifth away: one note apart, the usual detection mistake.
    for step in (7, 5):
        key = {"root": (ranked[0]["root"] + step) % 12, "mode": ranked[0]["mode"]}
        if note_set(key) not in {note_set(k) for k in ranked}:
            ranked.append(key)
    bpm = float(es.PercivalBpmEstimator()(audio))
    return {"keys": ranked, "bpm": round(bpm * 2 if bpm < 84 else bpm)}


if __name__ == "__main__":
    print(json.dumps(analyze(sys.argv[1])))
