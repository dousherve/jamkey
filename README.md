# Jam Key

Play a type beat on YouTube; AutoTune in Ableton Live follows its key.

- `extension/`: Chrome badge. Reads the title and description, shows the key, lets you correct it.
- `helper/`: finds the key (`keyparse.py` from the text, `analyze.py` from the audio) and tells Live. Listens on 127.0.0.1:47810, accepts only the extension.
- `live/JamKey/`: Ableton control script. Starts and stops the helper, sets Key and Scale on every AutoTune that shows them in its panel (UDP 47811).

`./install.sh` installs or updates everything. Then restart Live, and press reload on the extension in `chrome://extensions` if it changed.

First install only: in Live, Settings > Tempo & MIDI > Control Surface: JamKey. In Chrome, `chrome://extensions` > Developer mode > Load unpacked > `~/Library/Application Support/JamKey/extension`.

Remembered keys: `~/Library/Application Support/JamKey/beats.json`. Problems: `helper.log` next to it, and Live's Log.txt (search JamKey).

Tests: `python3.14 tests/test_keyparse.py`, and `~/Library/Application\ Support/JamKey/venv/bin/python tests/test_server.py` (needs internet).
