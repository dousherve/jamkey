const NOTES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"];
const SOURCE = { description: "from the description", audio: "heard in the audio", you: "picked by you" };

let beat = null; // what page.js read: { id, title, description }
let shown = null; // the helper's last answer
let timer = 0;
let on = false; // the toolbar icon's switch, read below

const host = document.createElement("div");
const root = host.attachShadow({ mode: "closed" });
root.innerHTML = `
<style>
  :host { all: initial }
  .badge { position: fixed; left: 16px; bottom: 16px; z-index: 2147483000; display: flex; align-items: center; gap: 14px;
    padding: 10px 14px; border-radius: 12px; background: #14161a; color: #f2f3f5; border: 1px solid #2c3038;
    box-shadow: 0 6px 24px rgb(0 0 0 / .35); font: 13px/1.35 system-ui, sans-serif }
  .badge[hidden], [hidden] { display: none !important }
  .dot { width: 9px; height: 9px; border-radius: 50%; background: var(--dot, #7b818c); flex: none }
  .busy .dot { animation: pulse 1s ease-in-out infinite alternate }
  @keyframes pulse { to { opacity: .25 } }
  @media (prefers-reduced-motion: reduce) { .busy .dot { animation: none } }
  select { font: 600 17px/1.2 system-ui, sans-serif; color: inherit; background: transparent; border: 0; padding: 2px 0; cursor: pointer }
  select option { color: #111; background: #fff; font-size: 13px }
  .note { color: #a4aab5 }
  .bpm { font-variant-numeric: tabular-nums; white-space: nowrap }
  button { font: inherit; color: inherit; background: #262a32; border: 1px solid #3a3f4a; border-radius: 8px; padding: 5px 10px; cursor: pointer; white-space: nowrap }
  button:hover { background: #313641 }
  :focus-visible { outline: 2px solid #35d0a5; outline-offset: 2px }
</style>
<div class="badge" role="status" hidden>
  <span class="dot"></span>
  <span><select aria-label="Key sent to AutoTune"></select><div class="note"></div></span>
  <span class="bpm"></span>
  <button class="next" title="Try the next likely key (Option+K)">Wrong key?</button>
  <button class="use">Use this video</button>
</div>`;
const $ = (s) => root.querySelector(s);
const badge = $(".badge"), select = $("select"), note = $(".note"), bpm = $(".bpm"), next = $(".next"), use = $(".use");
select.add(new Option("Chromatic", "chromatic"));
for (const mode of ["minor", "major"]) NOTES.forEach((n, i) => select.add(new Option(`${n} ${mode === "minor" ? "Minor" : "Major"}`, `${mode}:${i}`)));
document.documentElement.append(host);

const value = (key) => (key ? `${key.mode}:${key.root}` : "chromatic");

function render(b) {
  shown = b;
  const ready = b.status === "ready", busy = b.status === "listening", inLive = b.voices > 0;
  badge.hidden = false;
  badge.classList.toggle("busy", busy);
  badge.style.setProperty("--dot", !b.voices ? "#7b818c" : ready ? "#35d0a5" : "#f0b43c");
  select.hidden = !["ready", "listening", "failed"].includes(b.status);
  select.value = value(b.key);
  bpm.textContent = b.bpm ? `${b.bpmGuess ? "~" : ""}${b.bpm} BPM` : "";
  next.hidden = !ready || !(b.options?.length > 1);
  use.hidden = !["notbeat", "failed"].includes(b.status);
  use.textContent = b.status === "failed" ? "Try again" : "Use this video";
  note.textContent =
    b.status === "offline" ? "jamkey: open Ableton to sync the key" :
    b.status === "notbeat" ? "Not a beat?" :
    b.status === "error" ? "jamkey: reload this page" :
    b.voices === null || b.voices === undefined ? "Ableton isn't answering" :
    !inLive ? "No AutoTune with Key and Scale in this set" :
    busy ? "Finding the key…" :
    b.status === "failed" ? "Couldn't find the key, pick it here" :
    `${SOURCE[b.source]} · ${b.voices} voice${b.voices > 1 ? "s" : ""}`;
}

async function ask(path, extra = {}) {
  const id = beat?.id;
  if (!id || !on) return;
  clearTimeout(timer);
  let b;
  try { b = await chrome.runtime.sendMessage({ path, body: { id, ...extra } }); } catch { b = { status: "error" }; }
  if (beat?.id !== id || !b || !on) return; // moved on to another beat, or turned off
  render(b);
  if (b.status === "listening") timer = setTimeout(() => ask("/beat"), 700);
  // Ableton opened later, or still loading the set: keep trying while this tab is on screen.
  else if (b.status === "offline" || (b.status === "ready" && !b.voices)) timer = setTimeout(play, 4000);
}

const play = (force = false) => {
  if (beat && document.visibilityState === "visible") ask("/play", { title: beat.title, description: beat.description, force: force === true });
};
const choose = (v) => {
  const [mode, i] = v.split(":");
  ask("/choose", mode === "chromatic" ? { mode } : { mode, root: Number(i) });
};
const tryNext = () => {
  const options = shown?.options?.map(value);
  if (shown?.status === "ready" && options?.length > 1) choose(options[(options.indexOf(value(shown.key)) + 1) % options.length]);
};

window.addEventListener("message", (e) => {
  if (e.source !== window || !e.data || !("jamkey" in e.data)) return;
  beat = e.data.jamkey;
  clearTimeout(timer);
  badge.hidden = true;
  play();
});
document.addEventListener("visibilitychange", () => play());
document.addEventListener("play", (e) => e.target.matches?.("#movie_player video") && play(), true); // back to this tab's beat
document.addEventListener("keydown", (e) => {
  if (on && e.altKey && !e.shiftKey && e.code === "KeyK" && !e.metaKey && !e.ctrlKey) { e.preventDefault(); tryNext(); }
});
select.addEventListener("change", () => choose(select.value));
next.addEventListener("click", tryNext);
use.addEventListener("click", () => play(true));
const turn = (value) => {
  on = value;
  if (on) return play();
  clearTimeout(timer);
  badge.hidden = true;
  if (beat) chrome.runtime.sendMessage({ path: "/stop", body: { id: beat.id } }).catch(() => {});
};
chrome.storage.onChanged.addListener((c) => c.on && turn(c.on.newValue));
chrome.storage.local.get({ on: true }).then((s) => s.on && turn(true));
window.postMessage({ jamkeyReady: true }, location.origin); // in case page.js spoke first
