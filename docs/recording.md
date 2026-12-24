# Record a jam

[Français](fr/recording.md)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/recording-dark.webp">
  <img alt="While recording, the pill shows a pulsing dot with the time, the singers, a star and the button for the jams." src="images/recording-light.webp">
</picture>

Click the red dot once, then change beats as much as you like: it's one continuous recording. The time shows in the pill, and jamkey's icon in the toolbar says REC. Click the dot again to stop.

When something was good, click the star: you'll find it again on the [Jams page](jams.md).

You can start while the key is still being found. No track is recorded in Live itself.

**Not tried with a real sound card yet.** Recording has only been tested with a stand-in, a program that plays the part of the card. Before a jam that matters, record a minute and listen to it. Then [tell us how it went](https://github.com/dousherve/jamkey/issues), with your card's name.

## Good to know

- To hear and record the beat, the Mac's sound output must be the sound card.
- jamkey records **one mic**, whoever is singing. The names in the pill say whose turn it is. With two mics plugged in, only the one you chose in the settings is recorded.
- Your voice is recorded for the whole jam, even when every mic is off in Live, so you can hear it all again. [Projects](jams.md#open-in-ableton) only get what was sung with a mic on.
- Opening another set in Live doesn't interrupt the recording. Closing Live stops it within about a minute, and jamkey says so once Live is open again, if you left the YouTube page open. Putting the Mac to sleep doesn't count as closing Live. Turning jamkey off in Chrome stops it at once.
- On a video that isn't a beat, there's no pill. To stop recording from there, click the jamkey icon, then **Stop**.
- If the sound card is unplugged or something crashes, what was recorded until then is saved. If the recorder is stuck when you stop, jamkey ends it after about 10 seconds and keeps the jam.

## Where it goes

Each jam is a folder in `~/Music/jamkey` (or the folder you chose), named after the date and time:

| File | What's in it |
|---|---|
| `voice.wav` | the mic, without AutoTune |
| `heard.wav` | what the Mac plays through the sound card: the beat, and your voice with AutoTune when its track is armed. Only if the card has a [loopback](#which-sound-card) |
| `prods.txt` | the beats in order, with their time, key, BPM, link, and who was armed in Live |
| `Prods` | the beats themselves, as WAV files. You can turn this off in the [settings](settings.md#jams) |
| `lyrics.txt` | what was sung on each beat, with the time and the singer. `lyrics.json` is the same for the Jams page |
| `log.jsonl` | the beats in full detail, including the exact position in each beat. The Jams page needs it |
| `notes.json` | the jam's name, your notes and your stars from the Jams page |

After about three hours at 48 kHz, the recording goes on in `heard 2.wav` and `voice 2.wav`, without losing anything.

**Room on the disk.** It takes about 1.5 GB per hour at 48 kHz (0.5 without a loopback), plus about 30 MB for each beat (70 in the highest quality). jamkey needs 5 GB free to start, and stops when less than 2 GB is left.

**jamkey never deletes a jam by itself**, only when you ask: on the [Jams page](jams.md#delete), a jam or one of its beats can go to the Trash. You can also remove or rename the folders yourself.

**The beats** are saved in the background, about 10 seconds each. If you close Live before it's done, jamkey finishes when you open Live again within a day.

## Which sound card

jamkey records any sound card or mic that macOS sees, at the sample rate it's set to: it never changes it. Plug the card in, and that's it. To choose another one, or say which input the mic is in, see [Recording](settings.md#recording) in the settings.

A **loopback** is a pair of inputs that aren't on the card itself: they carry what the Mac plays, so that it can be recorded too. That's how jamkey gets `heard.wav`.

| Your card | What to do |
|---|---|
| Scarlett 4th Gen, all of them | nothing |
| Scarlett 3rd Gen 4i4, 8i6, 18i8 and 18i20 | nothing, up to 48 kHz |
| Vocaster One and Two | nothing |
| Another card with a loopback | choose its inputs in the settings, once, under **What you hear**. The card's manual says which |
| No loopback: Scarlett Solo and 2i2 3rd Gen and older, most small cards, any mic | nothing, but there's no `heard.wav` |

- **At high sample rates:** at 88.2 and 96 kHz, a 3rd Gen 18i8 or 18i20 looks like an older one. Choose the inputs in the settings: 11 and 12 on the 18i8, 9 and 10 on the 18i20. Above that, 3rd Gen cards may have no loopback.
- **If the loopback comes with the mic:** some cards mix it into the mic's own input. Turn that off, or the beat ends up in `voice.wav`.
- **Without a loopback,** the rest works. On the Jams page and in shared files, you hear the voice alone, without the beat or AutoTune. In an Ableton project, the voices are placed where Chrome said the beat was, which can be a few hundredths of a second off: move them if you hear it.

jamkey was made for a Scarlett 2i2 4th Gen. What it knows about Focusrite's cards comes from their user guides: none has been tried for real yet, not even that one. If yours isn't recorded the way this page says, [open an issue](https://github.com/dousherve/jamkey/issues) with the card's name.
