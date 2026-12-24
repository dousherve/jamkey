# jamkey

Play a type beat on YouTube, and AutoTune in Ableton Live is already in its key.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/recording-dark.webp">
  <img alt="A beat's page: under the title, jamkey shows G♯ Minor and 142 BPM. Lower down, its pill has the recording time, the singers Nova and Juno, a star, and a button for the jams." src="docs/images/recording-light.webp">
</picture>

You open a beat. jamkey reads its key in the title or the description, or listens to the beat if nobody wrote it down, and sets it on every AutoTune in your set. You open another beat, and the key follows. You just sing.

It can also:

- **record the whole jam**: your voice, what you hear, and which beat was playing when
- **find the good moments again**, and open them in Live with the beat and the voices in place
- **write down what you sang**, so you can look for a line you half remember
- **turn any beat into an Ableton project**, in one click
- **be controlled from your phone**, when you're at the mic and the Mac isn't

It's free, and it speaks English and French.

## What you need

- a Mac: macOS 15 or later with an Apple chip, macOS 13 or later with an Intel one
- Ableton Live 12.3 or later (Intro is enough)
- AutoTune, AutoTune Advanced or Auto-Tune Artist
- Google Chrome
- to record: a sound card, or any mic (not tried with a real one yet: [tell us how it goes](docs/recording.md))
- for the lyrics: macOS 26 and an Apple chip

## Install

Open Terminal (press Cmd+Space, type `Terminal`, press Return), paste this line and press Return:

```sh
curl -fsSL https://jamkey.dousherve.fr/install.sh | bash
```

It takes a few minutes. The first time, it also gives Live a template with your AutoTune, a track for the beat and one for each singer. Then, once:

1. **In Live:** turn on Audio Units, choose **jamkey** as a Control Surface, and make the template the set that Live opens with.
2. **In Chrome:** load the jamkey extension.
3. Play a type beat on YouTube. The key appears under the title.

[The install page](docs/install.md) shows where to click for each step. The same command updates jamkey later.

If you use an AI agent, you can give it [llms.txt](https://jamkey.dousherve.fr/llms.txt) and ask it to help you install jamkey.

## How a session goes

1. Open Live with a new set, and a beat on YouTube.
2. Click your name next to the like button: your mic is on in Live, with AutoTune in the right key.
3. Click the red dot to record. Change beats as much as you like, it's one long recording. When something was good, click the star.
4. Click the dot again to stop.
5. Open your jams, listen, search the lyrics. Drag over the part you like and click **Open in Ableton**.

jamkey only changes new sets. As soon as you save one, it's your project, and jamkey leaves it alone.

## Documentation

- [Install](docs/install.md), update, uninstall, use your own template
- [Use it](docs/using.md): keys, singers, and a project from any beat
- [Record a jam](docs/recording.md), and which sound cards work
- [Your jams](docs/jams.md): listen, share, open in Ableton
- [Lyrics](docs/lyrics.md)
- [Control it from a phone](docs/phone.md)
- [Settings](docs/settings.md)
- [If something goes wrong](docs/troubleshooting.md)
- [How it works](docs/how-it-works.md), and what it sends online
- [Work on jamkey](docs/contributing.md)
- In French: [Installer jamkey](docs/fr/install.md), [Si ça ne marche pas](docs/fr/troubleshooting.md)

## Before you release a song

The beats belong to their producers. "Free" often means free for non-profit use, with credit: read the description, and buy the license before you release anything. YouTube's terms don't allow downloading videos, except where YouTube offers it or has agreed to it, and some of jamkey's features download the beat's sound. Using them is your decision.

## License

jamkey is free software by dousherve, under the [GNU AGPL, version 3 only](LICENSE) (`AGPL-3.0-only`). [What it's built with](docs/licenses.md) has its own licenses.

jamkey isn't affiliated with Ableton, Antares, Focusrite or Google. Live, AutoTune, Scarlett, YouTube, Chrome and the other names belong to their owners.
