"""Find where the bars of a beat begin. Run as: bars.py FILE -> JSON: its BPM, and where its first "1" is, in seconds. null if it can't be told for sure.

Listens with the small model of Beat This! (Foscarin, Schlüter and Widmer, 2024), redone here with NumPy alone.
Copyright (c) 2024 Institute of Computational Perception, JKU Linz, Austria, under the MIT license: see docs/licenses.md.
"""
import json
import os
import sys
from pathlib import Path

os.environ["OPENBLAS_NUM_THREADS"] = "1"  # NumPy on old Macs takes every core otherwise, for nothing: it's slower, and Live needs them
import essentia.standard as es
import numpy as np

import analyze

RATE, HOP = 22050, 441  # what the model listens to: 50 moments a second
PIECES, LONG = 5, 20  # seconds: as good as the whole song on 43 beats, and twice as fast


class Model:
    def __init__(self):
        with np.load(Path(__file__).with_name("bars.npz")) as file:
            self.w = {name: file[name].astype("f4") for name in file}

    def line(self, x, name):
        """A linear layer."""
        return x @ self.w[name + ".weight"].T + self.w.get(name + ".bias", 0)

    def level(self, x, name):
        """The same loudness everywhere."""
        return x / np.maximum(np.sqrt((x * x).mean(-1, keepdims=True)), 1e-12) * self.w[name + ".gamma"]

    def norm(self, x, name):
        """x: channels first."""
        mean, var, weight, bias = (self.w[f"{name}.{k}"].reshape(-1, *[1] * (x.ndim - 1)) for k in ("running_mean", "running_var", "weight", "bias"))
        return (x - mean) / np.sqrt(var + 1e-5) * weight + bias

    def conv(self, x, name, step):
        """x: channels, notes, time. Puts `step` notes in one, and looks at the moments just before and after."""
        c, f, t = x.shape
        x = np.pad(x, ((0, 0), (0, 0), (1, 1))).reshape(c, f // step, step, t + 2)
        near = np.stack([x[..., i:i + t] for i in range(3)], 3).transpose(1, 4, 0, 2, 3).reshape(f // step, t, -1)
        weight = self.w[name + ".weight"]
        return (near @ weight.reshape(len(weight), -1).T).transpose(2, 0, 1)

    def attend(self, x, name):
        """Every moment (or note) looks at all the others. x: rows, places, values."""
        y = self.level(x, name + ".norm")
        rows, n, size = y.shape
        q, k, v = self.line(y, name + ".to_qkv").reshape(rows, n, 3, size // 32, 32).transpose(2, 0, 3, 1, 4)
        turn = np.arange(n)[:, None] / 10000 ** (np.arange(0, 32, 2) / 32)
        cos, sin = np.cos(turn).astype("f4"), np.sin(turn).astype("f4")
        for z in (q, k):  # where each one is
            a, b = z[..., ::2].copy(), z[..., 1::2].copy()
            z[..., ::2], z[..., 1::2] = a * cos - b * sin, b * cos + a * sin
        out = np.empty_like(v)
        for i in np.ndindex(rows, size // 32):  # one at a time: little memory
            much = q[i] @ k[i].T / np.float32(32 ** 0.5)
            much = np.exp(much - much.max(-1, keepdims=True))
            out[i] = much / much.sum(-1, keepdims=True) @ v[i]
        gates = 1 / (1 + np.exp(-self.line(y, name + ".to_gates")))
        return x + self.line((out.transpose(0, 2, 1, 3) * gates[..., None]).reshape(rows, n, size), name + ".to_out.0")

    def think(self, x, name):
        return x + self.line(bend(self.line(self.level(x, name + ".net.0"), name + ".net.1")), name + ".net.4")

    def hear(self, audio):
        """How likely it is that a bar begins, at every moment of this piece."""
        audio = np.pad(audio, 512, mode="reflect")
        frames = np.lib.stride_tricks.sliding_window_view(audio, 1024)[::HOP] * np.hanning(1025)[:-1].astype("f4")
        x = np.log1p(1000 / 32 * np.abs(np.fft.rfft(frames)).astype("f4") @ self.w["mel"]).T
        x = bend(self.norm(self.conv(self.norm(x, "frontend.stem.bn1d")[None], "frontend.stem.conv2d", 4), "frontend.stem.bn2d"))
        for i in range(3):
            name = f"frontend.blocks.{i}"
            x = self.think(self.attend(x.transpose(2, 1, 0), name + ".partial.attnF"), name + ".partial.ffF").transpose(1, 0, 2)
            x = self.think(self.attend(x, name + ".partial.attnT"), name + ".partial.ffT").transpose(2, 0, 1)
            x = bend(self.norm(self.conv(x, name + ".conv2d", 2), name + ".norm"))
        x = self.line(x.reshape(-1, x.shape[-1]).T, "frontend.linear")[None]
        for i in range(6):
            name = f"transformer_blocks.layers.{i}"
            x = self.think(self.attend(x, name + ".0"), name + ".1")
        x = self.line(self.level(x[0], "transformer_blocks.norm"), "task_heads.beat_downbeat_lin")[:, 1]
        return 1 / (1 + np.exp(-x))


def bend(x):
    """GELU, within a ten-millionth."""
    z = np.abs(x) * np.float32(0.5 ** 0.5)
    t = 1 / (1 + np.float32(0.3275911) * z)
    erf = 1 - ((((1.061405429 * t - 1.453152027) * t + 1.421413741) * t - 0.284496736) * t + 0.254829592) * t * np.exp(-z * z)
    return x * np.float32(0.5) * (1 + np.sign(x) * erf)


def attacks(rises, beat, part=slice(None)):
    """How much new sound there is at each thousandth of a second of the beat, all beats together. 1 is the average."""
    n, index = round(beat * 1000), np.arange(len(rises))[part]
    at = ((index * 256 + 512) / analyze.RATE % beat / beat * n).astype(int) % n
    much = np.bincount(at, rises[part] + 1, n) / np.maximum(np.bincount(at, minlength=n), 1)
    much = np.convolve(np.r_[much[-7:], much, much[:7]], np.hanning(15), "valid")
    return much / much.mean()


def first(rises, pieces, bpm, beats=4):
    """Where the first bar of this many beats begins, up to 60 ms before the file. None unless everything agrees."""
    beat = 60 / bpm
    bar = beats * beat
    when = np.concatenate([start + np.arange(6, len(p) - 6) / 50 for start, p in pieces])  # it's less sure at the edges of a piece
    likely = np.concatenate([p[6:-6] for _, p in pieces])
    places = np.arange(0, bar, 0.005)
    one = places[np.argmax([likely[np.abs((when - x + bar / 2) % bar - bar / 2) < 0.0225].mean() for x in places])]

    def around(reach):
        near = np.arange(-reach, reach + 1)
        much = attacks(rises, beat)[(round(one % beat * 1000) + near) % round(beat * 1000)]
        return near[much.argmax()] / 1000, much.max()
    one += around(45)[0]  # the model is right within a few hundredths of a second, the attacks say exactly where

    def sure(one):
        """How much the model believes in the bars that begin here, on average."""
        lines = [(p, round(x * 50)) for start, p in pieces for x in np.arange((one - start) % bar, (len(p) - 1) / 50, bar)]
        return np.mean([p[max(0, at - 2):at + 3].max() for p, at in lines])
    here, *elsewhere = (sure(one + n * beat / 2) for n in range(2 * beats))
    if here < 0.35 or 1 - max(elsewhere) / here < 0.7 or around(8)[1] < 2:
        return None
    half = len(rises) // 2
    if np.corrcoef(attacks(rises, beat, slice(half)), attacks(rises, beat, slice(half, None)))[0, 1] < 0.3:
        return None  # something was cut out in the middle: the bars aren't in the same place after it
    one %= bar
    return round(float(one - bar if one > bar - 0.06 else one), 4)


def find(path):
    """{"bpm", "one", "half"}. half: where the first bar is if they're twice as long, for a beat written at half its tempo."""
    audio = es.MonoLoader(filename=path, sampleRate=analyze.RATE)()
    bpm = analyze.exact(audio, analyze.guess(audio))
    if not isinstance(bpm, int):
        return None
    rises = analyze.onsets(audio)
    near = bpm + np.arange(-0.3, 0.3, 0.005)
    if abs(near[analyze.follows(rises)(near).argmax()] - bpm) > 0.03:
        return None
    audio = es.Resample(inputSampleRate=analyze.RATE, outputSampleRate=RATE)(audio)
    model, size = Model(), LONG * RATE
    starts = [max(0, min(len(audio) - size, round((n + 0.5) / PIECES * len(audio) - size / 2))) for n in range(PIECES)]
    pieces = [(start / RATE, model.hear(audio[start:start + size])) for start in starts]
    return {"bpm": bpm, "one": first(rises, pieces, bpm), "half": first(rises, pieces, bpm, 8)}


if __name__ == "__main__":
    os.nice(10)  # Live may be playing
    print(json.dumps(find(sys.argv[1])))
