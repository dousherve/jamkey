# Settings

[Français](fr/settings.md)

Click the jamkey icon in Chrome's toolbar. Except for the switch and the language, the settings need Live to be open. Click a folder's path to open it in the Finder.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/settings-dark.webp">
  <img alt="The jamkey sheet, with its switch and four groups: phone, tempo and keys; Recording; Jams; Downloaded beats. The language is at the bottom." src="images/settings-light.webp" width="340">
</picture>

- **Control from a phone:** see [Control it from a phone](phone.md).
- **Set Live's tempo:** off at first. When it's on, each new beat sets Live's tempo to its BPM, so synced delays follow. If you change the tempo in Live, it stays until the next beat. An estimated BPM can be wrong.
- **Remembered keys:** how many beats jamkey knows the key of. **Forget all** also forgets the keys you picked by hand. The beat being played keeps its key until you open another one.

## Recording

- **Sound card or mic:** what records your jams. **Automatic** takes a Scarlett if there's one, otherwise the connected sound card with the most inputs. It never takes the Mac's own mic, an iPhone's, a headset's or a webcam's: choose one here if that's what you want. If the one you chose isn't connected, jamkey says so and records nothing else.
- **Mic plugged into:** the card's input your mic is in, 1 at first (2 on a Scarlett Solo 4th Gen, 5 on a Vocaster: that's where their mic is). jamkey remembers it for each card.
- **What you hear:** the inputs your card's loopback is on. Only for cards jamkey doesn't know, with more than two inputs. See [Which sound card](recording.md#which-sound-card).

A change made during a recording is for the next one.

## Jams

- **Browse your jams:** opens the [Jams page](jams.md).
- **Save in:** where new jams go, `~/Music/jamkey` at first. Jams you already have stay where they are, and the Jams page only shows those in this folder.
- **Save the beats too:** on at first. Every beat that plays for 10 seconds or more while you record is saved in the jam's folder. jamkey never deletes these by itself.
- **Ableton projects in:** where **Open in Ableton** makes its projects, from a jam or from YouTube, `~/Music/jamkey/Projects` at first.
- **Template:** the set that new projects start from, also when you make them on the Jams page or a phone. At first, it's the latest one in Live's `User Library > Templates`. With several, choose one here. Sets with "backup" in their name aren't listed. With only one, there's nothing to choose, so the setting is hidden.
- **Put the beat on the grid:** on at first. In new projects, the beat's first bar starts on one of Live's bar lines, usually bar 2, and the voices move with it. Off, the beat starts at the very beginning of the project, and the project is ready a few seconds sooner. See [Where a beat goes in a project](how-it-works.md#where-a-beat-goes-in-a-project).

## Downloaded beats

- **Keep in:** where the beats go, `~/Music/jamkey/Prods` at first. The files are named after the video, ready to drag into Live.
- **Quality:** for every beat jamkey saves for you: the ones you download, those in your projects, and those saved with your jams. Beats you already have stay as they are: to get one again in another quality, delete its file first.
  - **Medium**, at first: a WAV at 44.1 kHz and 16 bits, the usual format for beats. About 11 MB a minute, so 30 MB for most beats.
  - **Highest:** a WAV at 48 kHz, YouTube's usual rate, in 32-bit float. Peaks over 0 dB aren't clipped, which many loud beats have. About 23 MB a minute, so 70 MB for most beats. The difference is hard to hear.
- **Delete:** only for beats downloaded to find their key, never for those you downloaded yourself. When a beat's key isn't written on YouTube, jamkey downloads a small version of the beat, 1 MB or so, to listen to it. It deletes it once the key is found, unless you choose to keep it for 7, 30 or 90 days, or forever: then it keeps an `.m4a` of about 3 MB, whatever the quality above.

jamkey only deletes beats it kept to find their key. Download, rename or move one, or use it in Live, and it's yours to keep: jamkey sees the `.asd` file that Live puts beside it.

## Language

At the bottom of the sheet: **English** or **Français**. At first, it's French if Chrome is in French, and English otherwise.

The YouTube tabs and the Jams page follow at once, and so do the messages in Live, from the next beat or project. Folder and file names stay the same in both. In French, notes are too: G♯ Minor is Sol♯ mineur. AutoTune itself still shows G#.

The language you sing in is another setting, on the [Jams page](lyrics.md). At first, it's your Mac's first language if jamkey can write it, and English otherwise. Phones have [their own](phone.md#good-to-know).
