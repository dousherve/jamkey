# Use jamkey

[Français](fr/using.md)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/badge-dark.webp">
  <img alt="Under a beat's title: G♯ Minor, 142 BPM and an arrow. Next to the like button: a red dot, the singers Nova and Juno, and a button for the jams." src="images/badge-light.webp">
</picture>

Here, the grey shapes stand for YouTube's own page.

- **Under the title:** the key, the BPM, and an arrow to [get the beat](#get-a-beat-with-or-without-a-project).
- **Next to the like button:** the red dot to [record](recording.md), the singers, and your [jams](jams.md).

If the row is too narrow, the recording buttons join the key's line. When you scroll down, both float in the bottom left corner.

These pages use the English names of the buttons. jamkey is also in French: see [Language](settings.md#language).

## Every day

- **Change beat:** just open another one. The key follows the beat playing in the tab you're looking at.
- **Open Live:** when it's closed, click **Open Ableton** on a beat's page, or **Open** in the jamkey sheet, behind its icon in Chrome's toolbar. The key is set as soon as your set has loaded.
- **Turn jamkey on or off:** click its icon in Chrome's toolbar and use the switch, or press Option+Shift+K. A green icon is on, grey is off. When it's off, it shows nothing on YouTube and stops following it: AutoTune keeps its current key. A phone that's allowed can still pick a key, turn on a mic or record. You can change the shortcut in `chrome://extensions/shortcuts`.

## The key

- **Wrong key:** click **Wrong key?** or press Option+K to try the next likely one. The button is there when jamkey found the key by listening. Or pick any key from the menu. jamkey remembers your choice for that beat. To undo it, choose **Forget and find again** at the bottom of the menu.
- **Grey or orange dot next to the key:** the key isn't set in Live yet. The text next to it says why.
- **Sharp or flat:** a key written on YouTube keeps its author's spelling, like B♭ Minor. Keys found by listening or picked by hand use sharps. AutoTune gets the same note either way.
- **BPM:** `~` means jamkey found it by listening. When it's written, jamkey still checks it a few seconds after you open the beat. If the beat clearly plays at another BPM, jamkey shows the one it hears, and says so. Live's tempo only follows it if you turn that on in the [settings](settings.md).
- **Nothing shows on a beat:** jamkey didn't take the video for a beat, so it left everything alone. Click its icon in the toolbar, then **Use it**.

Listening takes about 5 seconds. It isn't always right: the usual mistake is a key that's one note apart, and **Wrong key?** tries those too.

## Who's singing

The pill shows your voice tracks, the ones with AutoTune, up to four of them. Click a name to arm that track in Live and turn the others off. Click it again to turn the mic off. If you arm a track in Live itself, the pill follows.

On speakers, turn the mic off when nobody sings, or you may get feedback.

## Get a beat, with or without a project

You don't need to record a jam to work on a beat. Click the arrow next to the BPM:

- **Open in Ableton:** downloads the beat, makes a project from your template and opens it. The beat is on the first track without AutoTune, and Live's tempo and key are set. If jamkey is sure where the beat's bars begin, they're on Live's bar lines. The audio is in the project's own `Samples` folder, and `Beat.txt` has the producer's name and link. When the project is ready in Live, the beat pauses on YouTube.
- **Download the beat:** saves only the beat, as a WAV file. Click the folder in the message to see it in the Finder.

Good to know:

- jamkey asks what to call the project, and suggests the beat's own name, found in the video's title: "Falling" for `(FREE) R&B Type Beat - "Falling"`. Press Return to take it, type another one, or press Escape to cancel. The beat's file and `Beat.txt` keep the whole title.
- It takes a few seconds, and the arrow blinks meanwhile. You can already change beats. Then it becomes a checkmark. Choose **Beat downloaded** in the menu to see where the file is.
- Live may ask whether to save the set that's open. That's up to you. The beat keeps playing until you answer.
- If the key is still being found, the project waits for it. If there's none, the project has no key.
- Either way, the beat goes in `~/Music/jamkey/Prods`, or the folder you chose in the settings. You asked for it, so jamkey never deletes it.
- **Quality:** Medium or Highest, in the [settings](settings.md#downloaded-beats). Both start from the best sound YouTube has. YouTube compresses everything it gets, so the producer's own WAV is still better if you buy the beat.
- If you already made a project from this beat, the menu says **Open the project**. **Make a new one** is just below.
- While you record, the project is made but not opened: that would cut AutoTune in the middle of a take. Open it from the same menu after the jam.
- **Save the project in Live to keep your changes.** [Your jams](jams.md#open-in-ableton) says more about these projects.

A free beat isn't always free to release: see [Before you release a song](licenses.md#before-you-release-a-song).
