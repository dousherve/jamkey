# If something goes wrong

[Français](fr/troubleshooting.md)

Look for the message you see. If nothing here helps, look at the [logs](#the-logs), or [open an issue](https://github.com/dousherve/jamkey/issues).

- [The key](#the-key)
- [Recording](#recording)
- [Projects and downloads](#projects-and-downloads)
- [Jams and lyrics](#jams-and-lyrics)
- [The phone](#the-phone)
- [The logs](#the-logs)

## The key

| What you see | What to do |
|---|---|
| **jamkey** isn't in Live's **Control Surface** menu | Quit Live and open it again. If you've moved Live's User Library since you installed jamkey, install jamkey again: it goes in there. |
| Nothing from jamkey on YouTube | If the video wasn't taken for a beat, click the jamkey icon, then **Use it**. Otherwise, check that the icon is green, then reload the page. Check that jamkey is turned on in `chrome://extensions`. |
| "jamkey needs Ableton" | Click **Open Ableton**. If Live is already open, check that **jamkey** is chosen in Live's **Settings > Tempo & MIDI**. If it is, look at the [logs](#the-logs). |
| "It couldn't be opened from here…" | Live must be in the Applications folder, or have run jamkey once. Otherwise, install jamkey again. |
| "Ableton isn't answering" | Live is probably still loading the set, or showing a dialog. jamkey keeps trying. |
| "No AutoTune with Key and Scale in this set" | [Show Key and Scale](install.md#show-key-and-scale) on each AutoTune. If they're already there, open the AutoTune window once: until then, Live may not give the names in its menus. If AutoTune is missing from the set, check that **Use Audio Units v2** is on in Live's **Settings > Plug-Ins**. |
| "“…” is open in Ableton: its key stays", with your project's name | Open a new set in Live to jam again. If it's already a new set, there's an audio clip in your template: remove it and save the template again. |
| "Couldn't find the key, pick it here" | YouTube sometimes refuses the download. Click **Try again**, or pick the key yourself. If it keeps happening, wait a few minutes: jamkey gets a newer version of the tool it downloads with. Then [update jamkey](install.md#update). |
| "jamkey: reload this page" | The extension was updated or reloaded. Reload the YouTube tab. |
| Chrome still has the previous version after an update | With Live open and no recording, close jamkey's settings and the Jams page, then switch to another tab: the extension starts again within about 10 seconds. If it doesn't, click the reload arrow on jamkey in `chrome://extensions`. |
| "Restart Ableton Live to finish updating jamkey." | Quit Live and open it again: it's still running the previous version. |
| "No mic in Ableton. Is the sound card connected?" | Live can't arm a track without a sound card. Connect it, and choose it in Live's **Settings > Audio**. |

## Recording

| What you see | What to do |
|---|---|
| "Plug in a sound card to record…" | Connect it, then click the red dot again. To use the Mac's own mic, or a headset's, choose it in the [settings](settings.md#recording). |
| "Connect … to record…", with a card's or a mic's name | That's the one chosen in the settings. Connect it, or choose **Automatic**. |
| "The sound card couldn't be opened", "The sound card isn't answering" | Unplug it and plug it in again. In the settings, check the input your mic is in: at high sample rates, some cards have fewer. |
| "The mic is silent…" | macOS is blocking the mic. Allow Ableton Live in **System Settings > Privacy & Security > Microphone**, then restart Live. If it's already allowed, check the input your mic is in, in the settings. |
| "Not enough free space on the disk to record", "The disk is almost full…" | jamkey needs 5 GB free to start, and stops when less than 2 GB is left. |
| "The recorder stopped unexpectedly…" | What was recorded until then is saved. Start again. |
| "Can't write in …", "Couldn't write in …" | Choose another folder, or connect the disk it's on. If macOS asks to let Live use the folder, allow it. |
| There's no `heard.wav` | Your card has no loopback, or jamkey doesn't know it: see [Which sound card](recording.md#which-sound-card). |
| `heard.wav` is silent | Choose the sound card as the Mac's sound output. With a Scarlett 4th Gen, in Focusrite Control 2, check that Loopback is in its default mode, Audio Capture. |

## Projects and downloads

| What you see | What to do |
|---|---|
| "The beat couldn't be downloaded from YouTube…" | YouTube sometimes refuses, then accepts a moment later. If it keeps happening, wait a few minutes: jamkey gets a newer version of the tool it downloads with. Then [update jamkey](install.md#update). |
| "The download was cut short…" | Live was closed, or opened another set, before the end. Try again. |
| "Another project is being made…" | One at a time. Try again in a moment. |
| "There's no template in Ableton's User Library > Templates" | Add jamkey's with [`--template yes`](install.md#answer-in-advance). Or in Live, open the set you want to start from, and choose **File > Save Live Set As Template…**. |
| "The template “…” is gone…" | It was renamed, moved or deleted. Click the jamkey icon and choose another **Template**. |
| "jamkey added nothing: this project already has clips…", in Live | Your template has clips on its audio tracks. Remove them, save the template, and make a new project. |
| "jamkey couldn't finish this project…", in Live | The audio is in the project's `Samples` folder: you can drag it in yourself. The reason is in [Live's log](#the-logs). |
| "Ableton couldn't open the project…" | Open it from the folder in the message. |
| "The disk is full…" | Make some room, then try again. Nothing half-made is left behind. |

## Jams and lyrics

| What you see | What to do |
|---|---|
| "Open Ableton to see your jams." | They're read by the part of jamkey that runs with Live. Click **Open Ableton**. |
| "Not saved yet. Open Ableton…" | Your name, note or star is waiting for Live. Leave the page open until then. |
| No **Lyrics** menu on the Jams page | A line there says what's missing. If it's the command line tools, run `xcode-select --install` in Terminal, then install jamkey again, and restart Live. |
| "Couldn't write the lyrics…" | macOS may need internet to download the language the first time. Choose **Off** in the **Lyrics** menu, then your language again. The reason is in `helper.log`. |
| "No words heard." | Somebody sang, but no word could be made out. Check the language in the **Lyrics** menu. |
| "This jam is being recorded. Stop it first." | Click the red dot to stop, then delete it. |
| "Nothing was deleted: it couldn't go to the Trash…" | jamkey never deletes anything for good. Some disks, such as network ones, have no Trash: remove the jam's folder yourself in the Finder. |
| "Nothing was deleted: the disk is too full…", "…the copy for the Trash couldn't be made…" | A copy of a beat goes to the Trash before it's erased. Make some room and try again. Otherwise, the reason is in `helper.log`. |
| "Only a part of it was deleted…" | Delete it again to finish. The disk may be full or unplugged: the reason is in `helper.log`. |

## The phone

| What you see | What to do |
|---|---|
| The phone doesn't find the page | Check that it's on the same Wi-Fi as the Mac, not on mobile data or a guest network, and that Live is open. If the Mac's firewall is on, allow incoming connections for Python or Ableton Live in **System Settings > Network > Firewall**. |
| "Waiting for Ableton" | Live is closed or opening a set, or the phone left the Wi-Fi. The page comes back by itself. |
| "Not connected" | The code changed. On the Mac, click the jamkey icon, then **Control from a phone**, and scan the new one. |
| "Chrome wants a click first…" | Chrome doesn't let a tab play sound until you've clicked in it. Click anywhere on the YouTube page, once. |
| "Open YouTube in Chrome on the Mac first" | The phone plays beats in a YouTube tab on the Mac: open one. |
| "Couldn't open port … for phones", on the Mac | Another program uses it. Restart Live. If it stays, restart the Mac. |
| "The search didn't work. Is the Mac online?" | Check the Mac's internet. If it works, [update jamkey](install.md#update). |

## The logs

- `~/Library/Application Support/jamkey/helper.log`: the part of jamkey that finds keys, records and downloads. It starts again with every set you open in Live. It says `ready` once it has started.
- `~/Library/Preferences/Ableton/Live <version>/Log.txt`: Live's own log. Search it for `jamkey`.

They can contain the titles of your beats, your folders and your singers' names. Read them before you send them to anyone.
