// For the badge, the settings sheet and the Jams page.
const NOTES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"];
// B♭ when that's how the beat's author wrote it, else A♯.
const keyName = (key, language = lang) => (key.mode === "minor" ? t("{note} Minor", { note: key.note ?? NOTES[key.root] }, language) : t("{note} Major", { note: key.note ?? NOTES[key.root] }, language));
const bpmText = (bpm) => String(bpm).replace(".", lang === "fr" ? "," : "."); // 142.5, or 142,5

// Messages end with the folder they talk about, as in "Saved in ~/Music/jamkey": make it a link that opens it in the Finder.
function writeWithLink(el, text, open) {
  if (el.written === text) return; // written again every few seconds: keep the link you may be clicking
  el.written = text;
  const [, words, path] = text.match(/^(.*? (?:in|dans) )([~/].*)$/) ?? [, text, ""];
  el.replaceChildren(...(words ? [words] : []));
  if (!path) return;
  const link = document.createElement("a");
  link.href = "#";
  link.title = t("Open in the Finder");
  link.textContent = path;
  link.addEventListener("click", (e) => { e.preventDefault(); e.stopPropagation(); open(path); });
  el.append(link);
}
