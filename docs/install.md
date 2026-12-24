# Install jamkey

[Français](fr/install.md)

About ten minutes, most of them waiting. You do this once.

- [What you need](#what-you-need)
- [1. Install the files](#1-install-the-files)
- [2. Set up Live](#2-set-up-live)
- [3. Add jamkey to Chrome](#3-add-jamkey-to-chrome)
- [4. Check that it works](#4-check-that-it-works)
- [Use your own template](#use-your-own-template)
- [On another Mac](#on-another-mac)
- [Update](#update)
- [Uninstall](#uninstall)

## What you need

- **A Mac.** With an Apple chip: macOS 15 or later. With an Intel chip: macOS 12 or later. To know which one you have, choose **Apple menu > About This Mac**: it says Intel, or Apple with a number, like M2.
- **Ableton Live 12.3 or later.** The template needs it; updates within Live 12 are free. jamkey is made with 12.4.17 Intro. Other versions and editions haven't been tried. Max for Live isn't needed.
- **AutoTune, AutoTune Advanced or Auto-Tune Artist**, by Antares.
- **Google Chrome**, on the same Mac, version 133 or later.
- **To record:** a sound card, or any mic. See [Which sound card](recording.md#which-sound-card). Recording hasn't been tried with a real one yet.
- **For the lyrics:** macOS 26 or later, an Apple chip, and Apple's command line tools. Without them, everything else works.

You don't need Homebrew. If you have it, with the latest yt-dlp, deno and ffmpeg, jamkey uses those instead of downloading its own, and never changes them.

On Intel Macs with macOS 15 and 26, each version is installed and tested automatically, but nobody has said yet how it goes there with Live and Chrome. macOS 12 to 14 haven't been tried. If you have an Intel Mac, [say how it went](https://github.com/dousherve/jamkey/issues).

## 1. Install the files

Open Terminal: press Cmd+Space, type `Terminal` and press Return. Paste this line and press Return:

```sh
curl -fsSL https://jamkey.dousherve.fr/install.sh | bash
```

This downloads a script and runs it. You can [read it first](https://github.com/dousherve/jamkey/blob/main/install.sh).

It downloads what jamkey needs, about 125 MB, which takes a few minutes. It needs no password, and speaks French if that's your Mac's first language, English otherwise. The first time, it also offers a **template**, the set your jams start from:

- If you already have templates in Live, it asks before it adds one, and adds nothing unless you say yes. It never replaces one of yours.
- It finds which AutoTune you have. If you have several, it asks which one you use. If AutoTune is only there as a VST3, it can't add a template, which needs the Audio Unit. Then use [your own](#use-your-own-template), where the VST3 works too. Or open AutoTune's installer again, choose the Audio Unit (AU), and run the command with [`--template yes`](#answer-in-advance).
- It asks who sings: one or two names. Their tracks get these names, and jamkey names the takes after them. If you just press Return, they're called Voice 1 and Voice 2.

The template is called `jamkey (AutoTune)`, `jamkey (AutoTune Advanced)` or `jamkey (Auto-Tune Artist)`. It has a track for the beat and one for each voice, with AutoTune and only Live's own effects.

For the lyrics, if the installer says that Apple's command line tools are missing, run `xcode-select --install`, then the command above again.

### Answer in advance

You can give the answers with the command, for instance when nobody is there to type them:

```sh
curl -fsSL https://jamkey.dousherve.fr/install.sh | bash -s -- --template advanced --singers "Nova, Juno"
```

- `--template` followed by `autotune`, `advanced`, `artist`, `yes` (the best one for this Mac) or `no`. This also works later, to add a template after an update or once AutoTune is installed.
- `--singers` followed by one or two names, in quotes, with a comma between them.
- `--lang` followed by `en` or `fr`: the language to speak, instead of the Mac's.
- `--yes` asks nothing and takes the usual answers: a template if you have none, with the best AutoTune for this Mac.

## 2. Set up Live

Quit Live if it's open, then open it again: it only looks for new control scripts when it starts. Open its settings with Cmd+comma.

1. **Settings > Plug-Ins:** turn on **Use Audio Units v2**. The installer's template needs it. If Live has never seen your AutoTune, it looks for it now, which can take a while.
2. **Settings > Tempo & MIDI** (**Link, Tempo & MIDI** in some versions): in the first free **Control Surface** menu, choose **jamkey**. Leave Input and Output on None.
3. **Settings > Audio:** choose your sound card for the input and the output.
4. In Live's browser, click **Templates**, right-click the one called **jamkey**, with your AutoTune's name after it, and choose **Set Default Live Set**. Every new set now starts from it. If you'd rather keep your own template, see [what it needs](#use-your-own-template) instead.
5. Choose **File > New Live Set**.

Live remembers all this.

## 3. Add jamkey to Chrome

At the end, the installer opens Chrome's extensions page, `chrome://extensions`, and jamkey's folder in Finder.

1. On the page, turn on **Developer mode**, at the top right.
2. Drag the folder named `extension` from Finder onto the page. That folder itself, not a copy: Chrome reads it from there each time.
3. Reload any YouTube tab that was already open.
4. Click the puzzle piece in Chrome's toolbar, then the pin next to jamkey, to keep its icon in view.

If dragging doesn't work, click **Load unpacked** on the page, drag the folder into the window that opens, and click the button to select it.

To see the folder again, paste this in Terminal:

```sh
open -R ~/Library/Application\ Support/jamkey/extension
```

## 4. Check that it works

With a new set open in Live, play a type beat on YouTube. Two things appear:

- the key, on a line under the title
- a pill next to the like button, with a red dot and the names of your voice tracks

**Key** and **Scale** change on every AutoTune in Live. If they don't, see [If something goes wrong](troubleshooting.md).

jamkey only changes a new set, one that was never saved. Once a set is saved, it's a project: jamkey leaves its keys, its tempo and its tracks alone, and says so on YouTube. The same goes for a set that already has audio in it when it opens, even without a name: Live may have recovered it after a crash. To jam again, choose **File > New Live Set**.

## Use your own template

You can use your own set, with your own effects, instead of the one the installer makes. This is what jamkey needs from it:

- **One audio track for each singer, with AutoTune on it.** The track's name is what you see on YouTube, on the phone and on the takes. With more than four such tracks, the keys still follow, but YouTube and the phone don't show the names.
- **Key and Scale in the AutoTune's panel.** See below.
- **One audio track without AutoTune.** In the projects that jamkey makes, the beat goes on the first one.
- **No audio clips.** With a clip in it, jamkey takes the set for a project and leaves it alone.

Then save it twice: with **File > Save Live Set As Default Set…**, so that every new set starts from it, and with **File > Save Live Set As Template…**, so that jamkey finds it when it makes a project. Don't put the word "backup" in the template's name: jamkey skips those. If you have several templates, jamkey uses the latest, or [the one you choose](settings.md#jams).

### Show Key and Scale

jamkey can only change what Live shows in the plug-in's panel. For each AutoTune in your set:

1. In Live's device view, click the triangle in the AutoTune title bar to unfold its panel.
2. If **Key** and **Scale** are already there, you're done with this one.
3. Otherwise click **Configure**, change Key and then Scale in the AutoTune window, and click **Configure** again.

Auto-Tune Artist shows them by itself. Leave its **Learn Scale from MIDI** off, and don't bypass or remove notes on its keyboard: Key and Scale are then all it needs.

You can mix the three versions in a set, as Audio Units or VST3. Each gets the same key.

With another version, like Auto-Tune Pro, jamkey sets the key once Live shows its scales by name. If they're only numbers in Live's panel, it changes nothing rather than guess: open the plug-in's window once. No other version has been tested.

## On another Mac

Run the same command there, and do the same steps. The installer finds which AutoTune that Mac has and makes the right template for it.

You can also install from a folder, for instance one sent by AirDrop, or a clone of [the repository](https://github.com/dousherve/jamkey). In Terminal, type `bash` and a space, drag the file `install.sh` from the folder into the window, and press Return. If the Mac asks to let Terminal use Downloads, allow it. You still need internet. You can delete the folder afterwards.

An Intel Mac has everything but the lyrics. Those written on another Mac still show if you copy the jam's folder.

## Update

Run the same command. During a recording, it refuses: stop the recording first.

```sh
curl -fsSL https://jamkey.dousherve.fr/install.sh | bash
```

It asks nothing, and your settings, jams and templates stay as they are. At the end, it says which of these are left to do:

1. Quit Live and open it again.
2. With Live open, come back to Chrome: the extension starts again by itself. Then reload your YouTube tabs.

The extension waits while you record, while its settings are open, and while you're typing, listening or choosing a passage in the Jams page. Otherwise that page comes back by itself, where you were.

From version 0.23.2 or older, there's one more step, for the last time: in `chrome://extensions`, click the reload arrow on jamkey before you reload the tabs.

If you installed from a clone, run `git pull`, then `./install.sh`.

## Uninstall

1. Quit Live.
2. In Terminal:

   ```sh
   curl -fsSL https://jamkey.dousherve.fr/install.sh | bash -s -- uninstall
   ```

3. In `chrome://extensions`, click **Remove** on jamkey.
4. In Live, if a **Control Surface** menu in **Settings > Tempo & MIDI** still says jamkey, choose None.

This also removes your jamkey settings and the keys it remembered. Your jams, beats and projects stay in `~/Music/jamkey`, or the folders you chose, and your templates stay in Live. Delete them yourself if you don't want them any more.
