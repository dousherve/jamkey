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
  :host { all: initial; color: #0f0f0f; font-family: Roboto, Arial, sans-serif; color-scheme: light; --tint: rgb(0 0 0 / .05); --glow: rgb(255 255 255 / .2); --page: #fff }
  :host-context(html[dark]) { color: #f1f1f1; color-scheme: dark; --tint: rgb(255 255 255 / .1); --glow: rgb(255 255 255 / .05); --page: #0f0f0f }
  /* A pill like YouTube's own buttons. */
  .badge { position: relative; isolation: isolate; box-sizing: border-box; height: 40px; padding: 0 6px 0 14px; border-radius: 20px; white-space: nowrap; font-size: 12px; line-height: 16px;
    display: grid; grid: "dot key bpm button" auto "dot note note button" auto / auto auto 1fr auto; align-content: center; gap: 0 8px;
    background: var(--tint) }
  /* The light on YouTube's buttons: a thin rim fading out downwards, and a soft glow from the top. */
  .light { position: absolute; inset: 0; z-index: -1; overflow: hidden; border-radius: inherit; pointer-events: none }
  .light::before { content: ""; position: absolute; inset: 0; padding: .5px; border-radius: inherit; background: linear-gradient(var(--tint), transparent 75%);
    mask: linear-gradient(#fff 0 0) content-box exclude, linear-gradient(#fff 0 0) }
  .light::after { content: ""; position: absolute; inset: -50% 0 50%; border-radius: inherit; background: var(--glow); filter: blur(10px) }
  .badge > span:has(select) { display: contents }
  .badge[hidden], [hidden] { display: none !important }
  .dot { grid-area: dot; align-self: center; margin-right: 2px; width: 9px; height: 9px; border-radius: 50%; background: var(--dot, #7b818c) }
  .busy .dot { animation: pulse 1s ease-in-out infinite alternate }
  @keyframes pulse { to { opacity: .25 } }
  select { grid-area: key; margin-left: -4px; padding: 0 4px 0 0; border: 0; background: transparent; color: inherit; cursor: pointer;
    font: inherit; font-size: 14px; font-weight: 500; line-height: 20px; field-sizing: content }
  select option { font-size: 13px }
  .bpm { grid-area: bpm; align-self: center; opacity: .7; font-variant-numeric: tabular-nums }
  .note { grid-area: note; padding-right: 8px; opacity: .7 }
  button { grid-area: button; align-self: center; height: 28px; margin-left: 6px; padding: 0 12px; border: 0; border-radius: 14px; cursor: pointer;
    font: inherit; font-weight: 500; color: inherit; background: color-mix(in srgb, currentColor 10%, transparent) }
  button:hover { background: color-mix(in srgb, currentColor 20%, transparent) }
  /* Only for the keyboard; the key menu outlines the whole pill. */
  button:focus-visible, .badge:has(select:focus-visible:not(.mouse)) { outline: 2px solid currentColor; outline-offset: 2px }
  select { outline: none }
  .slim :is(.note, .bpm) { display: none }
  .slim select, select[hidden] ~ .note { grid-row: 1 / -1; align-self: center }
  /* In YouTube's own row, next to the like button. The !important ones must beat YouTube's styles. */
  :host(.jamkey-row) { position: absolute !important; align-self: flex-start !important; color: inherit; font-family: inherit }
  /* Floating in the corner: the same pill, on a solid page background. Under its top bar, menus and messages. */
  .corner { position: fixed; left: 24px; bottom: 24px; z-index: 2019; border-radius: 20px; background: var(--page);
    box-shadow: 0 4px 16px rgb(0 0 0 / .25), 0 0 0 1px color-mix(in srgb, currentColor 10%, transparent); animation: rise .2s ease-out }
  @keyframes rise { from { opacity: 0; transform: translateY(8px) } }
  @media (prefers-reduced-motion: reduce) { .busy .dot, .corner { animation: none } }
</style>
<div class="spot corner"><div class="badge" role="status" hidden>
  <span class="light"></span>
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

// YouTube tries different colours on different people: copy the light of the buttons next door.
function matchLight(row) {
  const shape = row?.querySelector("#actions yt-light-shape");
  if (!shape?.firstElementChild) return;
  const rim = getComputedStyle(shape, "::before").backgroundImage.match(/rgba?\([^)]*\)/);
  if (rim) host.style.setProperty("--tint", rim[0]);
  host.style.setProperty("--glow", getComputedStyle(shape.firstElementChild).backgroundColor);
}
// Sit between Subscribe and the like button when that row is on screen and has room, else float in the corner.
let placed = "";
function place() {
  if (badge.hidden) return;
  const row = document.querySelector("ytd-watch-metadata #top-row");
  matchLight(row);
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
      spot.className = slim ? "slim" : "";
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
  host.className = host.style.margin = "";
  spot.className = "corner";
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
// After a click, give the keyboard back to YouTube: Space should pause the beat, not reopen this menu.
select.addEventListener("mousedown", () => {
  select.classList.add("mouse");
  let opened = false;
  const watch = () => {
    if (select.matches(":open")) opened = true;
    else if (opened) return select.blur();
    if (select.classList.contains("mouse")) requestAnimationFrame(watch);
  };
  requestAnimationFrame(watch);
});
select.addEventListener("blur", () => select.classList.remove("mouse"));
badge.addEventListener("mousedown", (e) => e.target.closest("button") && e.preventDefault());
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
