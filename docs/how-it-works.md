# How jamkey works

[Français](fr/how-it-works.md)

jamkey is made of three parts. They run on your Mac and talk to each other there.

1. **The Chrome extension** (`extension/`) reads the title and description of the video, shows the key on YouTube, and has the settings sheet and the Jams page.
2. **The helper** (`helper/`) is a small Python program. It finds the key, records, downloads, writes the lyrics and makes the projects. It only runs while Live is open.
3. **The control script** (`live/jamkey/`) runs inside Ableton Live. It starts and stops the helper, sets Key and Scale on each AutoTune, arms the singer's track, and fills the projects.

## From a beat to AutoTune

1. You open a video. The extension sends its title and description to the helper.
2. The helper decides if it's a beat: a title with words like "type beat" or "instrumental", or a key written somewhere.
3. It looks for the key in the text: "Key: F#m", "140 BPM C minor", "Fa mineur" and many other ways to write it.
4. If there's none, it downloads a small version of the sound and listens to it with [Essentia](https://essentia.upf.edu), a library made by the Music Technology Group in Barcelona. It compares five ways to recognise a key, and keeps the others for **Wrong key?**. If the BPM isn't written either, it finds it at the same time: it looks for the tempo that the whole beat follows from start to end. If there isn't one, it's only an estimate.
5. It sends the key to the control script, which changes Key and Scale on every AutoTune that shows them.
6. The helper remembers the key for next time.

## How a jam is lined up

While you record, jamkey notes where the beat was on YouTube and at which moment of the recording. With a loopback, it then compares what the sound card heard with the beat itself, to place your voice exactly in time. That's how a project can have the clean beat and the dry voice, and still sound like what you played.

## Where a beat goes in a project

A beat rarely starts exactly on its first "1". When it makes a project, jamkey listens for the beat's bars with the small model of [Beat This!](https://github.com/CPJKU/beat_this), from the Johannes Kepler University in Linz, and finds the first one to a few thousandths of a second. The beat then starts a little later, so that this "1" is on a bar line: usually bar 2, or bar 1 if it's already there. The voices move with it.

If it isn't sure, the beat starts at the very beginning of the project.

## When the written BPM is wrong

Producers make typing mistakes too. When a beat has been open for 3 seconds, jamkey listens to it to check the BPM, once per beat. If the one that's written has nothing to do with what it hears, like 189 for a beat at 89, it shows the one it hears on YouTube and on the phone, with a note, and uses it for Live's tempo and in projects. Half or double the BPM isn't a mistake: the written one stays.

## What it sends online

jamkey has no account and no server that collects anything. It uses the internet for this:

- **YouTube:** to download a beat's sound, to find its key or check its BPM and when you ask for the beat, and to search from the phone page. The phone also loads the beats' pictures from YouTube.
- **Apple:** macOS may download a language, the first time you want lyrics in it.
- **The installer:** downloads jamkey and the tools it needs, from GitHub and PyPI, where Python packages are.
- **PyPI:** jamkey updates yt-dlp, the tool it downloads with, because YouTube often changes. It looks for a newer one once a day, and when YouTube refuses a beat. If you use Homebrew's, it leaves that one alone, and gets its own if YouTube refuses it.

Your voice, your jams and your lyrics stay on your Mac.

## What listens on your Mac

| Port | Who can use it |
|---|---|
| TCP 47810, on this Mac only | the helper. It only answers requests that come from the jamkey extension. A web page can't pretend to be it |
| UDP 47811, on this Mac only | the control script in Live |
| TCP 47812, on the local network | the [phone page](phone.md), only while you've turned it on. Every request is signed with the secret in the QR code, which is never sent itself. The connection isn't encrypted |

## Where things are

| Where | What |
|---|---|
| `~/Library/Application Support/jamkey` | jamkey itself |
| … `settings.json` | your settings |
| … `beats.json` | the remembered keys |
| … `phone.json`, `phone-list.json` | the phones' secret, and the beats their page showed last |
| … `recording.json` | only there during a recording |
| … `helper.log` | the helper's [log](troubleshooting.md#the-logs) |
| … `env-…` | Python and what jamkey needs, unless it's Homebrew's |
| `Remote Scripts/jamkey`, in Live's User Library | the control script |
| `~/Library/Application Support/Google/Chrome/NativeMessagingHosts/com.jamkey.live.json` | lets the extension open Live |
| `~/Music/jamkey` | your jams, beats, projects and shared files, unless you chose other folders |

To work on the code, see [Work on jamkey](contributing.md).
