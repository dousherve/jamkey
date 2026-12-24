# Work on jamkey

[Français](fr/contributing.md)

Bugs and ideas go in [the issues](https://github.com/dousherve/jamkey/issues). For a bug, say which Mac, which macOS, which Live, which AutoTune and which sound card you have, and what the [logs](troubleshooting.md#the-logs) say. Take out anything personal first.

By sending code, you agree to publish it under jamkey's license, `AGPL-3.0-only`.

## Set up

```sh
git clone https://github.com/dousherve/jamkey.git
cd jamkey
./install.sh
```

Run from a clone, `install.sh` installs that folder. After a change, run it again, then:

- for `helper/` or `live/`: restart Live. For the helper alone, opening another set is enough
- for `extension/`: click the reload arrow on jamkey in `chrome://extensions`, and reload the YouTube tabs. When the version in `manifest.json` changes, it reloads by itself, once per version, when you switch tabs or come back to Chrome (`update()` in `background.js`)

There's nothing to build, except the small Swift tool for the lyrics, which the installer compiles.

## How the code is laid out

### `extension/`: Chrome

| File | What it does |
|---|---|
| `content.js` | what you see on YouTube: the key and the recording pill |
| `page.js` | runs inside YouTube's page: reads the video, sets the volume, opens another beat |
| `background.js` | the service worker: carries requests to the helper, opens Live, shows REC |
| `popup.html`, `popup.js` | the settings sheet |
| `jams.html`, `jams.js` | the Jams page |
| `lang.js` | every text in French. The English is in the code |
| `shared.js` | what the three have in common |
| `_locales/` | the two texts that Chrome shows itself |

### `helper/`: Python

| File | What it does |
|---|---|
| `server.py` | answers the extension, and follows the beat being played |
| `keyparse.py` | finds the key and the BPM in the text |
| `analyze.py` | finds them in the sound |
| `bars.py`, `bars.npz` | finds where a beat's bars begin, for a project; the model it listens with |
| `beatname.py` | finds a beat's own name in its title |
| `beatfiles.py` | downloads, keeps and deletes beats |
| `jam.py`, `record.py` | start and stop a recording; record the sound card, in a process of its own |
| `cards.py` | finds the right sound card and its inputs |
| `jamlog.py` | reads and writes a jam's log |
| `jambeats.py` | saves the beats of a jam |
| `library.py` | lists the jams for the page, and deletes what you ask it to |
| `sound.py` | finds the voice, and lines it up with the beat |
| `project.py` | makes the Ableton project, from a jam or from a beat alone |
| `share.py` | makes the files to send |
| `lyrics.py`, `transcribe.swift` | write the lyrics, with the transcriber built into macOS |
| `phone.py`, `phone.html`, `qr.py` | the page for phones, and its QR code |
| `settings.py` | the settings, and the folder dialog |
| `lang.py` | the helper's messages in French. Each request says which language it wants |
| `ytdlp.py` | finds yt-dlp, deno and ffmpeg, and updates jamkey's own copy |
| `newtemplate.py` | makes a template for the installer, from those in `templates/` |
| `open_live.sh` | the only part that runs while Live is closed: Chrome starts it to open Live |

### `live/jamkey/`: Ableton Live

One file, `__init__.py`: the control script.

### The rest

- `templates/`: a Live set for each AutoTune
- `install.sh`: installs, updates and removes jamkey
- `docs/`: these pages, which are also on [the website](https://jamkey.dousherve.fr). Its own files are in `site/`

## Tests

Install jamkey first: most tests use its Python. They use pretend sound cards, phones, transcribers, Chrome, YouTube and Live, so nothing is recorded, and your own jams, settings and sets are left alone. `test_server.py` needs internet, and `test_extension.py` and `test_phone.py` need [Node](https://nodejs.org).

```sh
PYTHON=~/Library/"Application Support"/jamkey/venv/bin/python
for test in tests/test_*.py; do "$PYTHON" "$test" || echo "FAILED: $test"; done
```

| Test | What it checks |
|---|---|
| `test_keyparse.py`, `test_beatname.py` | reading keys, BPMs and names in titles |
| `test_analyze.py`, `test_bars.py` | finding a BPM and the bars by listening, on made-up beats |
| `test_server.py` | finding a key, with the real YouTube |
| `test_jam.py`, `test_cards.py` | recording |
| `test_library.py`, `test_project.py` | the Jams page, projects and downloads |
| `test_delete.py` | deleting a jam or a beat of a jam, with a pretend Trash |
| `test_lyrics.py` | the lyrics: with a pretend transcriber, then the real one on a spoken line |
| `test_phone.py` | the phone page |
| `test_settings.py` | the settings and folders |
| `test_live.py` | the control script |
| `test_extension.py` | the extension |
| `test_install.py`, `test_newtemplate.py` | the installer, and the templates it makes |
| `test_ytdlp.py` | choosing yt-dlp, and updating it |
| `test_lang.py` | that every text has its French |

## Style

- Every text exists in English and in French. In French, jamkey says "tu", a beat is a "prod", and notes are Do Ré Mi.
- Plain words and short sentences, in the app and in these pages.
- As few dependencies as possible.
- jamkey never deletes a jam, or a part of one, by itself: only when you ask on the Jams page, and it goes to the Trash. It never changes a saved set. Keep it that way.
- If you change what the app does or says, change its page in `docs/` too.
- Every page in `docs/` is also in French in `docs/fr/`, under the same name. If you change a page, change both languages.
