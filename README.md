# jamkey

Play a type beat on YouTube; AutoTune in Ableton Live follows its key, and Live's tempo too if you like.

jamkey reads the key from the video's title or description. If it isn't there, it listens to the beat, which takes about 5 seconds.

One click turns the beat into an Ableton project, or saves it as a file.

It can also record the whole jam: your voice, what you hear, the beats, and which one was playing when. Afterwards, find the good moments on the Jams page and open them as an Ableton project, with everything in place. jamkey also writes down what you sang, so you can find back a line you half remember.

It speaks English and French. The names in this README are the English ones.

## Install

You need:

- a Mac with macOS 15 or later, or an Intel Mac with macOS 13 or later
- Ableton Live 12 (tested with 12.4.17 Intro; Max for Live isn't needed)
- AutoTune, AutoTune Advanced or Auto-Tune Artist, as an Audio Unit or a VST3
- Google Chrome on the same Mac
- to record: a sound card. Any will do; one with a loopback also records the beat and AutoTune (see [Which sound card](#which-sound-card)). Made with a Focusrite Scarlett 2i2 4th Gen.
- [Homebrew](https://brew.sh), except on an Intel Mac
- for the lyrics: macOS 26 or later, a Mac with an Apple chip, and Apple's command line tools (Homebrew installs them). Without them, everything else works.

### 1. Install the files

On an Intel Mac, or to put jamkey on someone else's Mac, see [On another Mac](#on-another-mac). The repo is private, so your GitHub account needs access to it. In Terminal:

```sh
brew install yt-dlp ffmpeg python@3.14
git clone git@github.com:dousherve/jamkey.git ~/Code/jamkey
cd ~/Code/jamkey
./install.sh
```

It's done when the last line starts with `Installed in`.

### 2. Turn it on in Live

1. Quit Live if it's open, then open it again. Live only looks for new control scripts when it starts.
2. Open **Settings > Tempo & MIDI**.
3. In the first free **Control Surface** menu, choose **jamkey**. Leave Input and Output on None.

Live remembers this.

### 3. Show Key and Scale on each AutoTune

In this README, "AutoTune" means any of the three versions. You can mix them in a set, and each gets the same key.

jamkey can only change settings that Live shows in the plug-in's panel. For each AutoTune in your set:

1. In Live's device view, click the triangle in the AutoTune title bar to unfold its panel.
2. If **Key** and **Scale** are already there, you're done with this one.
3. Otherwise click **Configure**, change Key and then Scale in the AutoTune window, and click **Configure** again.

Save the set as your default template so you only do this once.

Auto-Tune Artist shows them by itself. Leave **Learn Scale from MIDI** off, and don't bypass or remove notes on its keyboard: Key and Scale are then all it needs.

With another version, like Auto-Tune Pro, jamkey sets the key once Live shows its scales by name. If they're only numbers in Live's panel, it changes nothing rather than guess: open the plug-in's window once.

### 4. Add the badge to Chrome

1. Open `chrome://extensions` and turn on **Developer mode** (top right).
2. Click **Load unpacked**.
3. Press Cmd+Shift+G, paste `~/Library/Application Support/jamkey/extension`, press Return, then click the button to select the folder.
4. Reload any YouTube tab that was already open.
5. Click the puzzle piece in Chrome's toolbar, then the pin next to jamkey, to keep its icon in view.

### 5. Check that it works

With a new set open in Live, play a type beat on YouTube. The badge appears: the key on a line under the title, and next to the like button, a pill to record and browse your jams, with the names of your voice tracks. Key and Scale change on every AutoTune.

jamkey only changes a new set, one that was never saved. Once a set is saved, it's a project: jamkey leaves its keys, its tempo and its tracks alone, and the badge says so. The same goes for a set that has audio in it when it opens, even without a name: Live may have recovered it after a crash. So don't leave audio clips in your template. To jam again, open a new set with **File > New Live Set**.

### On another Mac

No GitHub account needed. Ableton Live, AutoTune and Chrome must be there already. To know which Mac it is, choose **Apple menu > About This Mac**: it says Intel, or Apple with a number, like M2.

1. **Get the files.** On the Mac that has jamkey, right-click its folder (`~/Code/jamkey`), choose **Share**, then **AirDrop**, and send it. It arrives in **Downloads**.
2. **Install.** Press Cmd+Space, type `Terminal` and press Return. With an Apple chip, first install [Homebrew](https://brew.sh) and run `brew install yt-dlp ffmpeg python@3.14`. An Intel Mac needs nothing more. Then type `bash` and a space, drag the file `install.sh` from the jamkey folder into the window, and press Return. If the Mac asks to let Terminal use Downloads, allow it.
3. **Wait** for the line that starts with `Installed in`. It takes a few minutes on an Intel Mac, which downloads about 150 MB. You can then delete the folder in Downloads.
4. **Get the template made for that Mac.** It's a separate file, a Live set that isn't in the jamkey folder: ask whoever gives you jamkey. Open it in Live.
5. **Do steps 2 to 5 above.** In step 3, that's the set to check and to save as your default template.

To update later, get the folder again and do 1 to 3 again, then finish as in [Update](#update).

An Intel Mac has everything but the lyrics. Those written on another Mac still show if you copy the jam's folder.

## Use

- **Turn it on or off:** click the jamkey icon in Chrome's toolbar and use the switch, or press Option+Shift+K. A green icon is on, grey is off. When it's off, the badge is hidden and jamkey stops following YouTube, so AutoTune keeps its current key, but a phone that's allowed can still pick a key, arm a singer or record. You can change the shortcut in `chrome://extensions/shortcuts`.
- **Open Live:** when it's closed, click **Open Ableton** on the badge of a beat, or **Open** in the jamkey sheet. The key is set as soon as your set has loaded.
- **Settings:** in the same sheet, under the switch. See below.
- **Where the badge is:** the key is under the video's title, and the recording pill next to YouTube's like button. If that row is too narrow, the recording buttons join the key's line. When you scroll down, both float in the bottom left corner.
- **Change beat:** just open another one. The key follows the beat playing in the tab you're looking at.
- **Sharp or flat:** a key written on YouTube keeps its author's spelling, like B♭ Minor. Keys found in the audio or picked by hand use sharps. AutoTune gets the same note either way.
- **Wrong key:** click **Wrong key?** or press Option+K to try the next likely key, or pick one from the menu. jamkey remembers your choice for that beat. To undo it, choose **Forget and find again** at the bottom of the menu.
- **No badge on a beat:** jamkey didn't detect it as one, so it left everything alone. Click the jamkey icon in the toolbar, then **Use it**.
- **Who's singing:** the badge shows your voice tracks, the ones with AutoTune. Click a name to arm that track in Live and turn the others off. Click it again to turn the mic off. If you arm a track in Live itself, the badge follows. On speakers, turn the mic off when nobody sings, or you may get feedback.
- **Get the beat:** click the arrow next to the BPM, then **Open in Ableton** to make a project with it, or **Download the beat** for the file alone. See below.
- **Record a jam:** click the red dot in the recording pill, and click it again to stop. You can start while a key is still being found. See below.
- **Grey or orange dot next to the key:** the key isn't set in Live yet. The text next to it says why.
- **BPM:** `~` means it was estimated from the audio. Live's tempo only follows it if you turn that on in the settings.

## Get a beat, with or without a project

You don't need to record a jam to work on a beat. Click the arrow next to the BPM, on YouTube:

- **Open in Ableton:** downloads the beat, makes a project from your template and opens it. The beat is on the first track without AutoTune, and Live's tempo and key are set. The audio is in the project's own `Samples` folder, and `Beat.txt` has the producer's name and link.
  When the project is ready in Live, the beat pauses on YouTube. If Live asks whether to save the open set, it keeps playing until you answer.
- **Download the beat:** saves only the beat, as a WAV file. Click the folder in the message to see it in the Finder.

Good to know:

- It takes a few seconds, and the arrow blinks meanwhile. You can already change beats. Then it becomes a checkmark, on YouTube and on your phone, whichever you used. Choose **Beat downloaded** in the menu to see where the file is.
- **Quality:** Medium or Highest, in the settings. Both start from the best sound YouTube has. YouTube compresses everything it gets, so the producer's own WAV is still better if you buy the beat.
- If the key is still being found, the project waits for it. If there's none, the project has no key.
- Either way, the beat goes in `~/Music/jamkey/Prods`, or the folder you chose in the settings. You asked for it, so jamkey never deletes it.
- jamkey asks what to call the project, and suggests the beat's own name, found in the video's title: "Falling" for `(FREE) R&B Type Beat - "Falling"`. Press Return to take it, type another one, or press Escape to cancel. The file in `Prods` and `Beat.txt` keep the whole title.
- If you already made a project from this beat, the menu says **Open the project**. **Make a new one** is just below.
- While you record, the project is made but not opened: that would cut AutoTune in the middle of a take. Open it from the same menu after the jam.
- Live may ask whether to save the set that's open. That's up to you.
- As with the projects made from a jam, save the project in Live to keep your changes.

## Control it from a phone

You're at the mic, the Mac isn't. A page on your phone has the buttons you need: record, star, who's singing, the key, play, restart, next beat, and a search for new ones.

1. On the Mac, click the jamkey icon in Chrome's toolbar and then **Control from a phone**, and turn it on. If the Mac asks to accept incoming connections, allow it.
2. Scan the code with the phone's camera. The phone must be on the same Wi-Fi.
3. Keep the page open. It reconnects by itself, even after you restart Live.

Several phones can use it at the same time: each one scans the code, which stays there. **Disconnect** cuts them all off, and makes a new code.

- **On the Home Screen:** with the page open in Safari, tap Share, then **Add to Home Screen**. jamkey then opens full screen, like an app, while Live is open. If you click **Disconnect** on the Mac, scan the new code, add the page again, and remove the old icon. If the page has a gap when you turn the phone, the icon is an old one: delete it and add it again.
- **Record:** one tap starts it. To stop, hold the red button for a moment, so a stray tap can't cut a jam in two.
- **Position:** slide the bar above the buttons to go somewhere else in the beat. It jumps when you let go.
- **Volume:** slide to set the volume of the YouTube video, the same as YouTube's own. The speaker mutes it, and brings it back. On both bars, a tap alone does nothing.
- **Mic:** only a tap on a name turns it on. Opening the page or recording never does.
- **Search beats:** type an artist, a mood or a style; jamkey adds "type beat". Tap a beat to play it now, or **Play next** to line it up: it starts when this one ends, or when you tap **Next beat**. Before you type, you see the beats you played last.
- **Up next:** what YouTube plays next, or the beat you lined up. The cross goes back to YouTube's.
- **Make the beat's Ableton project, or download the beat:** tap the beat's picture, then choose. Both happen on the Mac: nothing is saved on the phone. The project has the beat's name, unless you type another one first. It opens in Live, in place of the set that's open, so Live may ask on the Mac whether to save it. While a jam is recording, the project is made but not opened: tap **Open the project** after the recording.
- **YouTube must be open** in Chrome on the Mac. The page plays beats in that tab.
- **The screen stays on** after your first tap, as long as the page is open.
- **On its side:** turn the phone: the mics and Record go on the left, the beat on the right.
- **English or French:** the page follows the phone's language. To change it, tap the jamkey logo. Each phone keeps its own.

What it means for safety: the phone can do what's on the page and nothing else. It can make the Mac download the beat that's playing, and make, name and open its Ableton project, but it can't read, choose or delete your files, and it can't reach your recordings or settings. Without the code, nobody can use it. But the connection isn't encrypted: others on the same Wi-Fi could see which beat you're playing and what you tap, and someone able to tamper with the network could do more. Use it at home, and turn it off elsewhere.

## Settings

Click the jamkey icon in Chrome's toolbar. Except for the switch and the language, the settings need Live to be open. Click a folder's path to open it in the Finder.

- **Language** (at the bottom)**:** English or Français. At first, it's Chrome's own language if that's French, and English otherwise. The YouTube tabs and the Jams page follow at once, and so do the messages in Live, from the next beat or project. It has nothing to do with the language you sing in, which is on the Jams page. Folder and file names stay the same in both. In French, notes are too: G♯ Minor is Sol♯ mineur. AutoTune itself still shows G#.
- **Set Live's tempo:** off at first. When it's on, each new beat sets Live's tempo to its BPM, so synced delays follow. If you change the tempo in Live, it stays until the next beat. An estimated BPM can be wrong.
- **Remembered keys:** how many beats jamkey knows the key of. **Forget all** also forgets the keys you picked by hand. The beat being played keeps its key until you open another one.
- **Recording, Sound card or mic:** what records your jams. **Automatic** takes a Scarlett if there's one, otherwise the connected sound card with the most inputs. It never takes the Mac's own mic, an iPhone's, a headset's or a webcam's: choose one here if that's what you want. If the one you chose isn't connected, jamkey says so and records nothing else.
- **Recording, Mic plugged into:** the card's input your mic is in, 1 at first (2 on a Scarlett Solo 4th Gen, 5 on a Vocaster: that's where their mic is). jamkey remembers it for each card.
- **Recording, What you hear:** only for cards jamkey doesn't know, with more than two inputs. If yours has a loopback, choose the inputs it's on: the card's manual says which. A change made during a recording is for the next one.
- **Jams, Save in:** where new jams go, `~/Music/jamkey` at first. Jams you already have stay where they are.
- **Jams, Ableton projects in:** where **Open in Ableton** makes its projects, from a jam or from YouTube, `~/Music/jamkey/Projects` at first.
- **Jams, Template:** the set that new projects start from, also when you make them on the Jams page or a phone. At first, it's the latest one in Live's `User Library > Templates`. With several, choose one here, for instance if you have one for each computer or each AutoTune. Sets with "backup" in their name aren't listed. With only one, there's nothing to choose, so the setting is hidden.
- **Jams, Save the beats too:** on at first. Every beat that plays for 10 seconds or more while you record is saved in the jam's folder. jamkey never deletes these.
- **Downloaded beats, Keep in:** where the beats go, `~/Music/jamkey/Prods` at first. The files are named after the video, ready to drag into Live.
- **Downloaded beats, Quality:** for every beat jamkey saves for you: the ones you download, those in your projects, and those saved with your jams. Beats you already have stay as they are: to get one again in another quality, delete its file first.
  - **Medium**, at first: a WAV at 44.1 kHz and 16 bits, the usual format for beats. About 11 MB a minute, so 30 MB for most beats.
  - **Highest:** a WAV at 48 kHz, YouTube's usual rate, in 32-bit float. Peaks over 0 dB aren't clipped, which many loud beats have. About 23 MB a minute, so 70 MB for most beats. The difference is hard to hear.
- **Downloaded beats, Delete:** only for beats downloaded to find their key, never for those you downloaded yourself. When a beat's key isn't written on YouTube, jamkey downloads a small version of the beat, 1 MB or so, to listen to it. It deletes it once the key is found, unless you choose to keep it for 7, 30 or 90 days, or forever: then it keeps an `.m4a` of about 3 MB, whatever the quality above.

jamkey only deletes beats it kept to find their key. Download, rename or move one, or use it in Live, and it's yours to keep: jamkey sees the `.asd` file that Live puts beside it.

## Jams page and Ableton projects

Click the last button in the recording pill, or the jamkey icon and then **Browse your jams**. Live needs to be open.

- **What you see:** your jams, latest first, with the beats you sang on. Starred ones come first, and beats nobody sang on are folded away. The voice is green in the waveform.
- **Listen:** click the play button, or anywhere in the waveform. It sounds as you heard it live.
- **Lyrics:** what was sung is written under each beat, with the singer's name if there are several. Click a line to listen from there. See below.
- **Search:** looks in lyrics, titles, names and notes. Accents and capitals don't matter, and the start of a word is enough. If nothing has all your words, you get the closest lines.
- **Star:** while recording, click the star on the badge when something was good. You can also star beats on the page, name a jam and add notes.
- **Share:** makes a small `.m4a` of what you heard, beat and voices, and opens the Mac's share menu to send it. To share only one passage, drag over it in the waveform first. If the button changes to **Send**, the file took a while to make: click it to open the menu. The files stay in `~/Music/jamkey/Shared`.
- **Open in Ableton:** asks for a name, makes a project from your template and opens it. To use only one passage, drag over it in the waveform first.

In the project:

- the whole beat is on the first track without AutoTune, and Live's tempo and key are set
- each voice is on the track that was armed, without AutoTune baked in, exactly in time with the beat
- if you sang over the same part several times, the last one plays, and every pass is there as a take: right-click the track's header and choose **Show Take Lanes**
- the audio is in the project's own `Samples` folder, and `Beat.txt` has the producer's name and link

Good to know:

- While you record, the project is made but not opened: that would cut AutoTune in the middle of a take.
- **Open the project** opens the set you saved last in the project's folder, whatever its name.
- **Save the project in Live to keep your changes.** If you close it without saving, jamkey fills it again the next time you open it. Once saved, jamkey never touches it.
- While a project is open, playing beats on YouTube doesn't change its key or tempo. That's true of every saved set, not only those jamkey made.
- The template is the one chosen in the settings, or else the latest set in Live's `User Library > Templates` whose name doesn't contain "backup". If it has clips on its audio tracks, jamkey adds nothing to the project, and says so in Live.
- Moments when the beat played at another speed can be listened to, but aren't put in the project.
- Projects go in `~/Music/jamkey/Projects`. You can change that in the settings.

## Lyrics

When a jam is over, jamkey listens to the voice and writes the lyrics by itself, in a few seconds for most jams. The jams you already have get theirs too, the latest first. It all happens on your Mac: nothing you sing is sent online.

- **Some words will be wrong.** Expect about one in eight when the voice is clear, more when it's noisy, mumbled or very fast. It's there to find a line back, so listen to be sure.
- **Language:** choose the one you sing in at the top of the Jams page. French at first; there's also English, Spanish, German, Italian and Portuguese. It applies to every jam: choosing another one writes them all again. macOS may download a language the first time.
- **Turn it off:** choose **Off** in the same menu. The lyrics are hidden, but the files stay.
- Only what's sung while a beat plays is written, not what you say in between.
- It never works during a recording. If you start one, it waits.
- `lyrics.txt` in the jam's folder has everything, ready to copy. jamkey writes over it if you change the language, so keep your own version under another name.

## Recording a jam

Click the red dot once, then change beats as much as you like: it's one continuous recording. The time shows on the badge, and the toolbar icon says REC. Nothing is armed or recorded in Live itself.

Each jam is a folder in `~/Music/jamkey` (or the folder you chose), named after the date and time:

- `voice.wav`: the mic, without AutoTune
- `heard.wav`: what the Mac plays through the sound card: the beat, and your voice with AutoTune when its track is armed. Only if the card has a loopback
- `prods.txt`: the beats in order, with their time, key, BPM, link and who was armed in Live
- `Prods`: the beats themselves, as WAV files (you can turn this off)
- `lyrics.txt`: what was sung on each beat, with the time and the singer (`lyrics.json` is the same for the Jams page)
- `log.jsonl`: the beats, in full detail, including the exact position in each beat

Good to know:

- To hear and record the beat, the Mac's sound output must be the sound card.
- It takes about 1.5 GB per hour at 48 kHz (0.5 without a loopback), plus about 30 MB for each beat (70 in the highest quality). jamkey never deletes a jam: remove the folders you don't want yourself. You can rename them too.
- Opening another set in Live doesn't interrupt the recording. Closing Live stops it within about a minute, and the badge says so once Live is open again, if you left the YouTube page open. Putting the Mac to sleep doesn't count as closing Live. Turning jamkey off in Chrome stops it at once.
- Beats are saved in the background, about 10 seconds each. If you close Live before it's done, jamkey finishes when you open Live again within a day.
- On a video that isn't a beat there's no badge. To stop recording from there, click the jamkey icon, then **Stop**.
- If the sound card is unplugged or something crashes, what was recorded until then is saved. If the recorder is stuck when you stop, jamkey ends it after about 10 seconds and keeps the jam.

### Which sound card

jamkey records any sound card or mic that macOS sees, at the sample rate it's set to: it never changes it. Plug the card in, and that's it. To choose another one, or say which input the mic is in, see **Recording** in the [settings](#settings).

A **loopback** is a pair of inputs that aren't on the card itself: they carry what the Mac plays, so that it can be recorded too. That's how jamkey gets `heard.wav`.

- **Nothing to set up:** Scarlett 4th Gen (all of them), Scarlett 3rd Gen 4i4, 8i6, 18i8 and 18i20, and Vocaster One and Two. At 88.2 and 96 kHz, a 3rd Gen 18i8 or 18i20 looks like an older one: choose the inputs in the settings, 11 and 12 on the 18i8, 9 and 10 on the 18i20. Above that, 3rd Gen cards may have no loopback.
- **Other cards with a loopback:** choose its inputs in the settings, once. Some cards mix the loopback into the mic's own input instead: turn that off, or the beat ends up in `voice.wav`.
- **No loopback** (Scarlett Solo and 2i2 3rd Gen and older, most small cards, any mic)**:** there's no `heard.wav`, and the rest works. On the Jams page and in shared files, you hear the voice alone, without the beat or AutoTune. In an Ableton project, the voices are placed where Chrome said the beat was, which can be a few hundredths of a second off: move them if you hear it.

## Update

If the files came by AirDrop, see [On another Mac](#on-another-mac). Otherwise:

```sh
cd ~/Code/jamkey
git pull
./install.sh
```

Then restart Live, press the reload arrow on jamkey in `chrome://extensions`, and reload your YouTube tabs.

## If something goes wrong

| What you see | What to do |
|---|---|
| jamkey isn't in the Control Surface menu | Restart Live. If your User Library isn't in `~/Music/Ableton/User Library`, copy `live/jamkey` into its `Remote Scripts` folder, and again after each update. |
| No badge on YouTube | If the video wasn't detected as a beat, click the jamkey icon, then **Use it**. Otherwise, check that the toolbar icon is green, then reload the page. Check that jamkey is turned on in `chrome://extensions`. |
| "jamkey needs Ableton" | Click **Open Ableton**. If Live is already open, check step 2 of the install. If that's fine, look at `helper.log` (below). |
| "Ableton isn't answering" | Live is probably still loading the set, or showing a dialog. The badge keeps trying. |
| "No AutoTune with Key and Scale in this set" | Do step 3 for each AutoTune. If Key and Scale are already there, open the AutoTune window once: until then, Live may not give the names in its menus. |
| "reload this page" | The extension was updated or reloaded. Reload the YouTube tab. |
| "No mic in Ableton" | Live can't arm a track without a sound card. Connect it, and choose it in Live's **Settings > Audio**. |
| "“…” is open in Ableton: its key stays", with your project's name | Open a new set in Live to jam again. If it's already a new set, there's an audio clip in your template: remove it and save the template again. |
| "jamkey added nothing: this project already has clips" in Live | Your template has clips on its audio tracks. Remove them, save the template, and make a new project. |
| "There's no template…" | In Live, save your set with **File > Save Live Set As Template**. |
| "The template “…” is gone" | It was renamed, moved or deleted. Click the jamkey icon and choose another **Template**. |
| "The beat couldn't be downloaded…" | YouTube sometimes refuses, then accepts a moment later. If it keeps happening, run `brew upgrade yt-dlp`, or install jamkey again on an Intel Mac. |
| "The disk is full…" | Make some room, then try again. Nothing half-made is left behind. |
| "Plug in a sound card to record" | Connect it, then click the red dot again. To use the Mac's own mic, or a headset's, choose it in the settings, under **Recording**. |
| "Connect … to record", with a card's or a mic's name | That's the one chosen in the settings. Connect it, or choose **Automatic**. |
| "The sound card couldn't be opened" | Unplug it and plug it in again. In the settings, check the input your mic is in: at high sample rates, some cards have fewer. |
| "The mic is silent" | macOS is blocking the mic. Allow Ableton Live in System Settings > Privacy & Security > Microphone, then restart Live. If it's already allowed, check the input your mic is in, in the settings. |
| "It couldn't be opened from here" | Run `./install.sh` again. Live must be in the Applications folder, or have run jamkey once. |
| "Restart Ableton Live to finish updating jamkey" | Quit Live and open it again: it's still running the previous version. |
| "Can't write in…" | Choose another folder, or connect the disk it's on. If macOS asks to let Live use the folder, allow it. |
| No **Lyrics** menu on the Jams page | A line there says what's missing. If it's the command line tools, run `xcode-select --install`, then `./install.sh` again, and restart Live. |
| "Couldn't write the lyrics" | macOS may need internet to download the language the first time. Choose **Off** in the **Lyrics** menu, then your language again. The reason is in `helper.log`. |
| "No words heard" | Somebody sang, but no word could be made out. Check the language in the **Lyrics** menu. |
| The phone doesn't find the page | Check that it's on the same Wi-Fi as the Mac, not on mobile data or a guest network, and that Live is open. If the Mac's firewall is on, allow incoming connections for Python or Ableton Live in System Settings > Network > Firewall. |
| "Waiting for Ableton" on the phone | Live is closed or opening a set, or the phone left the Wi-Fi. The page comes back by itself. |
| "Chrome wants a click first" on the phone | Chrome doesn't let a tab play sound until you've clicked in it. Click anywhere on the YouTube page, once. |
| "Not connected" on the phone | The code changed. Scan the new one. |
| There's no `heard.wav` | Your card has no loopback, or jamkey doesn't know it: see [Which sound card](#which-sound-card). |
| `heard.wav` is silent | Choose the sound card as the Mac's sound output. With a Scarlett 4th Gen, in Focusrite Control 2, check that Loopback is in its default mode, Audio Capture. |
| "Couldn't find the key, pick it here" | YouTube sometimes refuses the download. Click **Try again**, or pick the key yourself. If it keeps happening, run `brew upgrade yt-dlp`, or install jamkey again on an Intel Mac. |

Logs: `~/Library/Application Support/jamkey/helper.log`, and Live's own log in `~/Library/Preferences/Ableton/Live <version>/Log.txt` (search for jamkey).

## Uninstall

1. In Live, set the jamkey Control Surface back to None, then quit Live.
2. Remove jamkey in `chrome://extensions`.
3. Delete the installed files. This also deletes your settings and the keys it remembers, but not your jams and kept beats:

```sh
rm -rf ~/Library/"Application Support"/jamkey ~/Music/Ableton/"User Library"/"Remote Scripts"/jamkey
rm ~/Library/"Application Support"/Google/Chrome/NativeMessagingHosts/com.jamkey.live.json
```

## How it works

- `extension/`: the Chrome badge, and the settings sheet (`popup.html`) and the Jams page (`jams.html`). Reads the title and description, shows the key, lets you correct it. `lang.js` has every text in French; the English is in the code. The two texts Chrome shows itself are in `_locales`.
- `helper/`: finds the key (`keyparse.py` from the text, `analyze.py` from the audio) and tells Live. Listens on 127.0.0.1:47810 and accepts only the extension. `settings.py` holds the settings and asks for folders, `beatname.py` finds a beat's own name in its title, `beatfiles.py` downloads, keeps and deletes beats, `jambeats.py` saves the beats of a jam. `library.py` lists the jams for the page, `sound.py` finds the voice and lines it up with the beat, `project.py` makes the Ableton project, from a jam or from a beat alone, and `share.py` the files to send. `home-icon.png` is the phone page's icon, drawn in `home-icon.svg`. `lyrics.py` writes the lyrics: it sends the sung parts to `transcribe.swift`, a small tool around the transcriber built into macOS, and cuts the words into lines where the singer breathes. On an Intel Mac, `install.sh` puts Python in jamkey's own folder, with yt-dlp, ffmpeg and deno, since Homebrew has no ready-made packages for Intel any more. All of it runs only while Live is open, except `open_live.sh`, which Chrome starts to open Live. `phone.py` serves the page for phones (`phone.html`) on port 47812 of the local network, only while it's turned on, with its own short list of actions; every request is signed with the secret from the QR code (`qr.py`), which is never sent. What it wants done on YouTube goes through the extension. `jam.py` starts and stops recordings, `record.py` records the sound card in its own process, `cards.py` finds the right card and its inputs, and `jamlog.py` reads the log. `lang.py` has the helper's messages in French: each request says which language it wants, so the Mac and each phone can have their own.
- `live/jamkey/`: the Ableton control script. Starts and stops the helper, and fills the projects, arms the singer's track, and sets Live's tempo and the Key and Scale of every AutoTune that shows them in its panel (UDP 47811).

Remembered keys are in `~/Library/Application Support/jamkey/beats.json`, and settings in `settings.json` beside it. `phone.json` holds the phones' secret, and `phone-list.json` the beats their page showed last.

Tests, after installing (`test_server.py` needs internet, `test_jam.py` and `test_cards.py` use pretend sound cards, `test_settings.py` a pretend folder dialog, `test_project.py` a pretend YouTube, `test_phone.py` a pretend phone, `test_lyrics.py` a pretend transcriber, then the real one on a spoken line, `test_live.py` a pretend Live, `test_extension.py` a pretend Chrome, in Node, `test_lang.py` checks that every text has its French):

```sh
python3.14 tests/test_keyparse.py
python3.14 tests/test_beatname.py
~/Library/"Application Support"/jamkey/venv/bin/python tests/test_server.py
~/Library/"Application Support"/jamkey/venv/bin/python tests/test_jam.py
~/Library/"Application Support"/jamkey/venv/bin/python tests/test_cards.py
~/Library/"Application Support"/jamkey/venv/bin/python tests/test_settings.py
~/Library/"Application Support"/jamkey/venv/bin/python tests/test_library.py
~/Library/"Application Support"/jamkey/venv/bin/python tests/test_project.py
~/Library/"Application Support"/jamkey/venv/bin/python tests/test_lyrics.py
~/Library/"Application Support"/jamkey/venv/bin/python tests/test_phone.py
python3.14 tests/test_live.py
python3.14 tests/test_extension.py
~/Library/"Application Support"/jamkey/venv/bin/python tests/test_lang.py
```
