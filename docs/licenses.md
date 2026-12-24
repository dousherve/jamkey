# Licenses, names and beats

[Français](fr/licenses.md)

## jamkey

Copyright (C) 2026 dousherve.

jamkey is free software: you can redistribute it and modify it under the terms of the [GNU Affero General Public License](https://github.com/dousherve/jamkey/blob/main/LICENSE), version 3 only (`AGPL-3.0-only`). It comes with no warranty.

In short: use it, change it, share it. If you share a changed version, or let people use one over a network, give them its source code under the same license. This summary doesn't replace the license.

What you make with jamkey is yours. The license is about the program, not about your songs.

## What it's built with

The installer downloads these, or uses those that are already on your Mac. They aren't in jamkey's repository.

| | What it does for jamkey | License |
|---|---|---|
| [Essentia](https://essentia.upf.edu) | finds the key and the BPM by listening | AGPL-3.0-only |
| [yt-dlp](https://github.com/yt-dlp/yt-dlp) | downloads and searches on YouTube | Unlicense |
| [Deno](https://deno.com) | runs what yt-dlp needs for YouTube | MIT |
| [FFmpeg](https://ffmpeg.org) | converts sound | LGPL-2.1-or-later, or GPL for most ready-made builds |
| [imageio-ffmpeg](https://github.com/imageio/imageio-ffmpeg) | brings a ready-made FFmpeg | BSD-2-Clause, and GPL for the FFmpeg inside |
| [NumPy](https://numpy.org) | calculates | BSD-3-Clause, with parts under other permissive licenses |
| [sounddevice](https://github.com/spatialaudio/python-sounddevice), with [PortAudio](https://www.portaudio.com) | records the sound card | MIT |
| [Python](https://www.python.org) | runs the helper | PSF-2.0 |

sounddevice and Essentia also bring [cffi](https://cffi.readthedocs.io) (MIT-0), [pycparser](https://github.com/eliben/pycparser) (BSD-3-Clause), [PyYAML](https://pyyaml.org) and [six](https://github.com/benjaminp/six) (MIT). On Intel Macs with macOS 12 to 14, Essentia also needs [SDL2](https://www.libsdl.org) (Zlib).

They all fit with the AGPL, version 3. Essentia is under the same license as jamkey. FFmpeg, yt-dlp and Deno run as separate programs.

The website, in `site/`, has its own small parts, with their licenses beside them.

## Names

jamkey isn't affiliated with Ableton, Antares, Focusrite or Google, and they haven't approved it. Ableton and Live, AutoTune and Auto-Tune, Focusrite, Scarlett and Vocaster, YouTube and Chrome, and the other names in these pages belong to their owners. They're here to say what jamkey works with.

## Before you release a song

The beats belong to their producers. "Free" often means free for non-profit use, with credit: read the description, and buy the license before you release anything. `Beat.txt` in each project has the producer's name and link.

YouTube's [terms](https://www.youtube.com/t/terms) don't allow downloading, except where YouTube offers it, or with its permission and the owner's. jamkey downloads a beat's sound to listen for its key, to save it with a jam, and when you ask for it. Using these features is your decision and your responsibility.
