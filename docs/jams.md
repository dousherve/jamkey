# Your jams

[Français](fr/jams.md)

Click the last button in the recording pill, or the jamkey icon in Chrome's toolbar and then **Browse your jams**. Live needs to be open.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/jams-dark.webp">
  <img alt="The Jams page. A jam called Friday, late has an arrow to fold it, a bin and the button Show in Finder. It has two beats, each with a waveform where the voice is green, the first lines of the lyrics, a bin, a star, a note, and the buttons Share and Open in Ableton." src="images/jams-light.webp">
</picture>

- **What you see:** your jams, latest first, with the beats you sang on. Starred ones come first, and beats nobody sang on are folded away, unless they have a star or a note. The voice is green in the waveform.
- **Listen:** click the play button, or anywhere in the waveform. It sounds as you heard it live, if your sound card has a [loopback](recording.md#which-sound-card).
- **Lyrics:** what was sung is written under each beat, with the singer's name if several people sang in the jam. A vertical line under a name means it's still the same singer. Click a line to listen from there. See [Lyrics](lyrics.md).
- **Search:** looks in lyrics, titles, names and notes. Accents and capitals don't matter, and the start of a word is enough. If nothing has all your words, you get the closest lines.
- **Star, name, note:** star the beats you like, click a jam's date to give it a name, and add a note under any beat. **Starred** at the top shows only those.
- **Fold:** the arrow by a jam's name hides its beats, and it stays that way the next time. Option-click it to fold or unfold every jam. Searching and **Starred** always show what they find.
- **Show in Finder:** opens the jam's folder. See [what's in it](recording.md#where-it-goes).

## Delete

Click the small bin, then **Delete** to confirm. Live needs to be open.

- **A jam:** the bin by its name. Its whole folder goes to the Mac's Trash. To get it back, drag it from the Trash into the jams folder, `~/Music/jamkey` at first.
- **A beat in a jam:** the bin on its card. What was recorded each time it played is erased from the jam's `voice.wav` and `heard.wav`, and it's gone from the lyrics and `prods.txt`, with its star, its note, and its file in the jam's `Prods` folder. The other beats don't change. First, a copy goes to the Trash: a folder with the beat's name and the jam's, with the sound, the beat, and the note and lyrics in `Beat.txt`. You can listen to it, but not put it back in the jam.
- **The last beat of a jam:** the whole jam goes to the Trash. Beats folded under "without singing" count too.

It takes no room on the disk any more once you empty the Trash. Your Ableton projects, the files in `Shared` and the beats in your own `Prods` folder always stay. But if you dragged a jam's own files into a set yourself, that set needs them: in Live, use **File > Collect All and Save** first.

The jam that's being recorded can't be deleted: stop it first.

## Share

**Share** makes a small `.m4a` of what you heard, beat and voices, and opens the Mac's share menu to send it. To share only one passage, drag over it in the waveform first.

If the button changes to **Send**, the file took a while to make: click it to open the menu. The files stay in `~/Music/jamkey/Shared`.

## Open in Ableton

**Open in Ableton** asks for a name, makes a project from your template and opens it. To use only one passage, drag over it in the waveform first.

In the project:

- the whole beat is on the first track without AutoTune, and Live's tempo and key are set. If jamkey is sure where the beat's bars begin, they're on Live's bar lines
- each voice is on the track that was armed, without AutoTune baked in, exactly in time with the beat
- what was said while every mic was off isn't there, but you can still listen to it on the Jams page. If no mic was on during the whole jam, you get everything
- if you sang over the same part several times, the last one plays, and every pass is there as a take: right-click the track's header and choose **Show Take Lanes**
- the audio is in the project's own `Samples` folder, and `Beat.txt` has the producer's name and link

Good to know:

- **Save the project in Live to keep your changes.** If you close it without saving, jamkey fills it again the next time you open it. Once saved, jamkey never touches it.
- **Open the project** opens the set you saved last in the project's folder, whatever its name. **Make a new one** is next to it.
- While you record, the project is made but not opened: that would cut AutoTune in the middle of a take.
- While a project is open, playing beats on YouTube doesn't change its key or tempo. That's true of every saved set, not only those jamkey made.
- The template is the one chosen in the [settings](settings.md#jams), or else the latest set in Live's `User Library > Templates` whose name doesn't contain "backup". If it has clips on its audio tracks, jamkey adds nothing to the project, and says so in Live.
- Moments when the beat played at another speed can be listened to, but aren't put in the project.
- Projects go in `~/Music/jamkey/Projects`. You can change that in the settings.
