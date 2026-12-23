#!/usr/bin/env python3
"""Stands in for yt-dlp: "downloads" at once, and notes what was asked."""
import json, os, shutil, sys, time, wave
if sys.argv[-1].startswith("ytsearch"):
    if log := os.environ.get("FAKE_YT_LOG"): open(log, "a").write(sys.argv[-1] + "\n")
    beat = lambda i, title, seconds: {"id": i * 11, "title": title, "channel": "Somebody", "duration": seconds, "description": "Free for non profit"}
    print(json.dumps({"entries": [beat("s", "Sad type beat | 82 BPM F# Minor", 190), beat("t", "Another type beat", 170), beat("m", "2 hour mix", 7200), beat("l", "Live", None)]}))
    sys.exit()
time.sleep(float(os.environ.get("FAKE_YT_SLOW", 0)))
if os.path.exists(os.environ.get("FAKE_YT_REFUSE", "")): sys.exit("HTTP Error 403: Forbidden")
to = sys.argv[sys.argv.index("-o") + 1].replace("%(ext)s", "m4a")
if sound := os.environ.get("FAKE_YT_SOUND"): shutil.copyfile(sound, to)
else:
    with wave.open(to, "wb") as w: w.setparams((2, 2, 48000, 0, "NONE", None)); w.writeframes(bytes(4 * 4800))  # a moment of silence
if log := os.environ.get("FAKE_YT_LOG"): open(log, "a").write(sys.argv[-1][-11:] + "\n")
