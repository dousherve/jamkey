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
  select { font: 600 17px/1.2 system-ui, sans-serif; color: inherit; background: transparent; border: 0; margin-left: -4px; padding: 2px 0; cursor: pointer }
  select option { color: #111; background: #fff; font-size: 13px }
  .note { color: #a4aab5 }
  .bpm { font-variant-numeric: tabular-nums; white-space: nowrap }
  button { font: inherit; color: inherit; background: #262a32; border: 1px solid #3a3f4a; border-radius: 8px; padding: 5px 10px; cursor: pointer; white-space: nowrap }
  button:hover { background: #313641 }
  /* In YouTube's own row, next to the like button. The !important ones must beat YouTube's styles. */
  :host(.jamkey-row) { position: absolute !important; align-self: flex-start !important; color: inherit; font-family: inherit; --chip: 5% }
  :host-context(html[dark]) { --chip: 10% }
  .row .badge { position: static; z-index: auto; box-sizing: border-box; height: 40px; padding: 0 6px 0 14px; border: 0; border-radius: 20px; box-shadow: none;
    display: grid; grid: "dot key bpm button" auto "dot note note button" auto / auto auto 1fr auto; align-content: center; gap: 0 8px; white-space: nowrap;
    background: color-mix(in srgb, currentColor var(--chip), transparent); color: inherit; font-family: inherit; font-size: 12px; line-height: 16px }
  .row .badge > span:has(select) { display: contents }
  .row .dot { grid-area: dot; align-self: center; margin-right: 2px }
  .row select { grid-area: key; font-family: inherit; font-size: 14px; font-weight: 500; line-height: 20px; padding: 0 4px 0 0; field-sizing: content }
  .row .bpm { grid-area: bpm; align-self: center; opacity: .7 }
  .row .note { grid-area: note; color: inherit; opacity: .7 }
  .row.slim :is(.note, .bpm) { display: none }
  .row.slim select, .row select[hidden] ~ .note { grid-row: 1 / -1; align-self: center }
  .row button { grid-area: button; align-self: center; height: 28px; margin-left: 6px; padding: 0 12px; border: 0; border-radius: 14px; font-weight: 500; background: color-mix(in srgb, currentColor 10%, transparent) }
  .row button:hover { background: color-mix(in srgb, currentColor 20%, transparent) }
  :focus-visible { outline: 2px solid #35d0a5; outline-offset: 2px }
</style>
<div class="spot"><div class="badge" role="status" hidden>
  <span class="dot"></span>
  <span><select aria-label="Key sent to AutoTune"></select><div class="note"></div></span>
  <span class="bpm"></span>
  <button class="next" title="Try the next likely key (Option+K)">Wrong key?</button>
  <button class="use">Use this video</button>
</div></div>`;
const $ = (s) => root.querySelector(s);
const spot = $(".spot"), badge = $(".badge"), select = $("select"), note = $(".note"), bpm = $(".bpm"), next = $(".next"), use = $(".use");
select.add(new Option("Chromatic", "chromatic"));
for (const mode of ["minor", "major"]) NOTES.forEach((n, i) => select.add(new Option(`${n} ${mode === "minor" ? "Minor" : "Major"}`, `${mode}:${i}`)));
document.documentElement.append(host);

// Sit between Subscribe and the like button when that row is on screen and has room, else float in the corner.
let placed = "";
function place() {
  if (badge.hidden) return;
  const row = document.querySelector("ytd-watch-metadata #top-row");
  const from = row?.querySelector("#owner"), to = row?.querySelector("#top-level-buttons-computed");
  const box = row?.getBoundingClientRect(), left = from?.getBoundingClientRect().right, right = to?.getBoundingClientRect().left;
  const seen = right > left && box.top > 40 && box.bottom <= innerHeight && !document.fullscreenElement;
  const now = [seen, right - left, right - box?.left, to?.getBoundingClientRect().top - box?.top, badge.className, bpm.textContent, note.textContent, select.value, next.hidden, use.hidden].join();
  if (now === placed && host.isConnected) return;
  placed = now;
  if (seen) {
    if (host.parentNode !== row) row.append(host);
    host.className = "jamkey-row";
    const fits = (slim) => {
      spot.className = slim ? "row slim" : "row";
      return badge.offsetWidth <= right - left - 24;
    };
    // Tight: keep only the key and the button, the tooltip has the rest. Without a key, the note is the message.
    if (fits(false) || (!select.hidden && fits(true))) {
      host.style.margin = 0;
      const at = host.getBoundingClientRect(), like = to.getBoundingClientRect();
      host.style.margin = `${like.top + like.height / 2 - 20 - at.top}px 0 0 ${right - 8 - badge.offsetWidth - at.left}px`;
      return;
    }
  }
  if (host.parentNode !== document.documentElement) document.documentElement.append(host);
  host.className = spot.className = host.style.margin = "";
}
let frame = 0;
const replace = () => { frame ||= requestAnimationFrame(() => { frame = 0; place(); }); };
addEventListener("scroll", replace, { passive: true });
addEventListener("resize", replace);
document.addEventListener("fullscreenchange", replace);
setInterval(replace, 400); // YouTube builds and resizes this row whenever it likes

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
  badge.title = [bpm.textContent, note.textContent].filter(Boolean).join(" · ");
  place();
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
