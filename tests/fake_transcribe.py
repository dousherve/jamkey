"""A pretend transcriber: every tone in the file is a word, named after its pitch (300 Hz is "mot0", 340 Hz "mot1"...). As with the real one, the silences count as words."""
import json, os, sys, time, wave
import numpy as np
language, path = sys.argv[1:]
with wave.open(path) as w: rate = w.getframerate(); x = np.frombuffer(w.readframes(w.getnframes()), "<i2") / 32768
with open(os.environ["FAKE_CALLS"], "a") as f: f.write(f"{language} {len(x) / rate:.1f}\n")
if mode := os.environ.get("FAKE_TRANSCRIBE"):
    if mode == "fail": sys.exit("no such language")
    time.sleep(60)
n = rate // 100; loud = np.abs(x[:len(x) // n * n].reshape(-1, n)).max(1) > .1; edges = np.flatnonzero(np.diff(np.concatenate([[0], loud, [0]]).astype(int))).reshape(-1, 2); words = []
for i, j in edges:
    y = x[i * n:j * n]; pitch = np.argmax(np.abs(np.fft.rfft(y * np.hanning(len(y)), 1 << 17))) * rate / (1 << 17); words.append((i / 100, j / 100, f" mot{round((pitch - 300) / 40)}"))
for k, (a, b, word) in enumerate(words):
    print(json.dumps([(a + words[k - 1][1]) / 2 if k else 0, (b + words[k + 1][0]) / 2 if k + 1 < len(words) else len(x) / rate, word]))
