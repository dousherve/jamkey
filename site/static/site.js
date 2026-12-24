const french = document.documentElement.lang === "fr";
const $ = (s) => document.querySelector(s);

for (const pre of document.querySelectorAll("pre")) {
  const button = document.createElement("button"), code = pre.querySelector("code");
  const name = (text) => { button.textContent = text; };
  name(french ? "Copier" : "Copy");
  button.addEventListener("click", async () => {
    try {
      await navigator.clipboard.writeText(code.textContent.trimEnd());
      name(french ? "Copié" : "Copied");
      setTimeout(name, 1500, french ? "Copier" : "Copy");
    } catch { getSelection().selectAllChildren(code); } // ready for Cmd+C
  });
  const box = document.createElement("div");
  box.className = "code";
  pre.replaceWith(box);
  box.append(pre, button);
}

// The example on the home page: a beat, its key, and the notes AutoTune keeps.
const SHARPS = ["C", "C♯", "D", "D♯", "E", "F", "F♯", "G", "G♯", "A", "A♯", "B"], FLATS = ["C", "D♭", "D", "E♭", "E", "F", "G♭", "G", "A♭", "A", "B♭", "B"];
const FRENCH = { C: "Do", D: "Ré", E: "Mi", F: "Fa", G: "Sol", A: "La", B: "Si" };
const SCALES = { Minor: [0, 2, 3, 5, 7, 8, 10], Major: [0, 2, 4, 5, 7, 9, 11] };
const BEATS = [
  { title: "[FREE] Melodic Trap Type Beat “Nightbus” | ", key: "F Minor", after: " | 142 BPM", root: 5, mode: "Minor", names: FLATS, bpm: "142", from: ["Read in the title", "Lue dans le titre"] },
  { title: "(FREE) R&B Type Beat - “Falling”", root: 1, mode: "Minor", names: SHARPS, bpm: "~92", listen: true, from: ["Not written anywhere: jamkey listened to the beat", "Écrite nulle part : jamkey a écouté la prod"] },
  { title: "Afro Type Beat - “Sunroof” (prod. in the description)", root: 10, mode: "Major", names: FLATS, bpm: "104", from: ["Read in the description", "Lue dans la description"] },
];
const noteName = (beat, i) => (french ? beat.names[i].replace(/^./, (c) => FRENCH[c]) : beat.names[i]);
const keyboard = $(".keys");
let now = 0, waiting = 0;

function show(beat) {
  const scale = SCALES[beat.mode].map((step) => (beat.root + step) % 12);
  $(".pill b").textContent = `${noteName(beat, beat.root)} ${french ? { Minor: "mineur", Major: "majeur" }[beat.mode] : beat.mode}`;
  $(".pill span").textContent = `${beat.bpm} BPM`;
  $(".from").textContent = beat.from[+french].replace(" :", "\u00a0:");
  for (const key of keyboard.children) {
    const i = key.dataset.note % 12;
    key.classList.toggle("in", scale.includes(i));
    key.classList.toggle("root", i === beat.root);
    key.textContent = scale.includes(i) ? noteName(beat, i) : "";
  }
}
function open(beat) {
  clearTimeout(waiting);
  const mark = document.createElement("mark");
  mark.textContent = beat.key;
  $(".beat .title").replaceChildren(beat.title, ...(beat.key ? [mark, beat.after] : []));
  if (!beat.listen) return show(beat);
  $(".pill b").textContent = french ? "Recherche de la tonalité…" : "Finding the key…";
  $(".pill span").textContent = $(".from").textContent = "";
  for (const key of keyboard.children) { key.className = key.className.replace(/ ?\b(in|root)\b/g, ""); key.textContent = ""; }
  waiting = setTimeout(show, 1200, beat);
}

let audio;
function sing(note) { // the note you tapped, then the one AutoTune puts you on
  const inKey = [...keyboard.querySelectorAll(".in")].map((key) => +key.dataset.note);
  if (!inKey.length) return;
  const to = inKey.reduce((best, n) => (Math.abs(n - note) < Math.abs(best - note) ? n : best));
  const key = keyboard.querySelector(`[data-note="${to}"]`), pitch = (n) => 220 * 2 ** ((n + 3) / 12);
  key.classList.add("sung");
  setTimeout(() => key.classList.remove("sung"), 450);
  audio ??= new AudioContext();
  const at = audio.currentTime + 0.01, voice = new OscillatorNode(audio, { type: "sawtooth", frequency: pitch(note) });
  const mouth = new BiquadFilterNode(audio, { frequency: 1100 }), volume = new GainNode(audio, { gain: 0 });
  voice.frequency.setValueAtTime(pitch(note), at + 0.12);
  voice.frequency.exponentialRampToValueAtTime(pitch(to), at + 0.17);
  volume.gain.setValueAtTime(0, at);
  volume.gain.linearRampToValueAtTime(0.16, at + 0.02);
  volume.gain.exponentialRampToValueAtTime(0.001, at + 0.8);
  voice.connect(mouth).connect(volume).connect(audio.destination);
  voice.start(at);
  voice.stop(at + 0.85);
}

if (keyboard) {
  // Two octaves of buttons for the mouse and the finger. Screen readers and the keyboard skip them: the pill says it all.
  for (let note = 0; note < 24; note++) {
    const key = document.createElement("button");
    key.tabIndex = -1;
    key.dataset.note = note;
    key.className = SHARPS[note % 12].length > 1 ? "black" : "white";
    if (note > 11) key.className += " second";
    key.addEventListener("click", () => sing(note));
    keyboard.append(key);
  }
  show(BEATS[0]);
  $(".next").addEventListener("click", () => open(BEATS[(now = (now + 1) % BEATS.length)]));
  $(".next").hidden = $(".hint").hidden = false;
}
