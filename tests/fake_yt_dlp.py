#!/usr/bin/env python3
"""Stands in for yt-dlp: "downloads" at once, and notes what was asked."""
import os, sys
open(sys.argv[sys.argv.index("-o") + 1].replace("%(ext)s", "m4a"), "w").write("audio")
if log := os.environ.get("FAKE_YT_LOG"): open(log, "a").write(sys.argv[-1][-11:] + "\n")
