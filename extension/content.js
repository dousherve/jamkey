const source = (b) => (b.source === "description" ? t("from the description") : b.source === "audio" ? t("heard in the audio") : b.source === "you" ? t("picked by you") : "");

// The helper decides what's a beat (keyparse.py). While Ableton is closed, the title has to do.
const BEAT = /\btype\s*beat|\binstru(?:mental)?s?\b|\b(?:free|rap|trap|drill)\s+beat|\briddim\b|\bbeat\s+(?:instrumental|rap)|\bprod(?:\.|\s+by)/i;

let beat = null; // what page.js read: { id, title, description }
let mini = null; // the last one, while it goes on in YouTube's small player
let shown = null; // the helper's last answer
let timer = 0;
let on = false; // the switch in the toolbar icon's sheet, read below

const host = document.createElement("div");
const root = host.attachShadow({ mode: "closed" });
root.innerHTML = `
<style>
  :host { all: initial; color: #0f0f0f; font-family: Roboto, system-ui, Arial, sans-serif; /* Roboto has no ♯ or ♭ */ color-scheme: light; --tint: rgb(0 0 0 / .05); --glow: rgb(255 255 255 / .2); --page: #fff; --ink: #0f0f0f }
  :host-context(html[dark]) { color: #f1f1f1; color-scheme: dark; --tint: rgb(255 255 255 / .1); --glow: rgb(255 255 255 / .05); --page: #0f0f0f; --ink: #f1f1f1 }
  :has(> .badge) { display: flex; gap: 8px }
  /* Pills like YouTube's own buttons: one for your jams, one for the key. */
  .badge, .jam { position: relative; isolation: isolate; flex: none; box-sizing: border-box }
  .badge { height: 40px; padding: 0 14px 0 6px; border-radius: 20px; white-space: nowrap; font-size: 12px; line-height: 16px;
    display: grid; grid: "dot key bpm get button" auto "dot note note get button" auto / auto auto 1fr auto auto; align-content: center;
    background: var(--tint) }
  .badge:has(:is(.get, .next, .retry, .live):not([hidden])) { padding-right: 6px }
  /* The light on YouTube's buttons: a thin rim fading out downwards, and a soft glow from the top. */
  .light { position: absolute; inset: 0; z-index: -1; overflow: hidden; border-radius: inherit; pointer-events: none }
  .light::before { content: ""; position: absolute; inset: 0; padding: .5px; border-radius: inherit; background: linear-gradient(var(--tint), transparent 75%);
    mask: linear-gradient(#fff 0 0) content-box exclude, linear-gradient(#fff 0 0) }
  .light::after { content: ""; position: absolute; inset: -50% 0 50%; border-radius: inherit; background: var(--glow); filter: blur(10px) }
  .badge > span:has(select) { display: contents }
  .badge[hidden], [hidden] { display: none !important }
  :has(> .badge[hidden]) > * { display: none }
  /* Only when something's up with the key. */
  .dot { grid-area: dot; align-self: center; margin: 0 9.5px; width: 9px; height: 9px; border-radius: 50%; background: var(--dot, #7b818c) }
  .busy .dot { animation: pulse 1s ease-in-out infinite alternate }
  @keyframes pulse { to { opacity: .25 } }
  select { grid-area: key; margin-left: 4px; padding: 0 4px 0 0; border: 0; background: transparent; color: inherit; cursor: pointer;
    font: inherit; font-size: 14px; font-weight: 500; line-height: 20px; field-sizing: content }
  select option { font-size: 13px }
  .bpm { grid-area: bpm; margin-left: 8px; align-self: center; opacity: .7; font-variant-numeric: tabular-nums }
  .note { grid-area: note; margin-left: 8px; opacity: .7 }
  /* The beat's project, or the beat alone: a menu behind an icon. */
  .badge > .get { grid-area: get; align-self: center; position: relative; display: flex; align-items: center; justify-content: center; width: 28px; height: 28px; margin: -4px 0 -4px 8px; border-radius: 14px }
  .get:hover { background: color-mix(in srgb, currentColor 10%, transparent) }
  .get:has(select:focus-visible:not(.mouse)) { outline: 2px solid currentColor; outline-offset: 2px }
  .get svg { width: 16px; height: 16px; fill: none; stroke: currentColor; stroke-width: 1.8; stroke-linecap: round; stroke-linejoin: round }
  .get.wait svg { animation: pulse 1s ease-in-out infinite alternate }
  .badge .get select { position: absolute; inset: 0; width: 100%; margin: 0; padding: 0; appearance: none; field-sizing: fixed; opacity: 0 }
  .get select option { color: initial }
  /* The project's name, asked in the place of the messages. In the corner, over the key: the pill stays where it is. */
  .badge > .name { align-self: center; box-sizing: border-box; height: 24px; margin: 0; padding: 0 8px; border: 0; border-radius: 12px; outline: 1px solid color-mix(in srgb, currentColor 45%, transparent); outline-offset: -1px;
    background: color-mix(in srgb, currentColor 6%, transparent); color: inherit; font: inherit; font-size: 13px; text-overflow: ellipsis }
  .line .badge > .name { flex: 0 1 auto; width: 240px; min-width: 0; margin: 0 4px; order: 1 }
  .corner .badge > .name { grid-area: dot / dot / note / bpm; z-index: 1; width: 100%; min-width: 180px; height: 28px; border-radius: 14px }
  .naming > :is(.note, .next, .retry), .naming .note { display: none }
  .corner .naming > :is(.dot, .words, .bpm) { visibility: hidden }
  a { color: inherit; text-underline-offset: 2px }
  .note:has(a:hover) { opacity: 1 }
  button { grid-area: button; align-self: center; height: 28px; margin-left: 14px; padding: 0 12px; border: 0; border-radius: 14px; cursor: pointer;
    font: inherit; font-weight: 500; color: inherit; background: color-mix(in srgb, currentColor 10%, transparent) }
  button:hover { background: color-mix(in srgb, currentColor 20%, transparent) }
  /* Only for the keyboard; the key menu outlines the whole pill. */
  button:focus-visible, a:focus-visible, .badge:has(.words select:focus-visible:not(.mouse)) { outline: 2px solid currentColor; outline-offset: 2px }
  select { outline: none }
  /* Record, who sings, the star, and the jams you have. */
  .jam { display: flex; align-items: center; gap: 8px; height: 40px; padding: 0 6px; border-radius: 20px; white-space: nowrap; font-size: 12px; line-height: 16px; background: var(--tint) }
  .jam button { margin: 0 }
  .rec { display: flex; align-items: center; justify-content: center; gap: 6px; min-width: 28px; padding: 0; font-variant-numeric: tabular-nums }
  .rec i { width: 10px; height: 10px; border-radius: 50%; background: #ff0033 }
  .rec span:empty { display: none }
  .rec.live { padding: 0 10px }
  .rec.live i, .rec.wait i { animation: pulse 1s ease-in-out infinite alternate }
  .star { display: flex; align-items: center; justify-content: center; width: 28px; padding: 0 }
  .browse { display: flex; align-items: center; justify-content: center; width: 28px; padding: 0 }
  .browse svg { width: 18px; height: 18px; fill: none; stroke: currentColor; stroke-width: 1.8; stroke-linecap: round; stroke-linejoin: round }
  .star svg { width: 16px; height: 16px; fill: none; stroke: currentColor; stroke-width: 1.6; stroke-linejoin: round }
  .star.done svg { fill: #ffb300; stroke: #ffb300; animation: pop .3s ease-out }
  @keyframes pop { 50% { transform: scale(1.35) } }
  /* Who's at the mic. */
  .mic { display: flex; height: 28px; border-radius: 14px; background: color-mix(in srgb, currentColor 10%, transparent) }
  .mic button { max-width: 90px; overflow: hidden; text-overflow: ellipsis; background: transparent }
  .mic button:hover { background: color-mix(in srgb, currentColor 10%, transparent) }
  .mic button[aria-pressed="true"] { background: var(--ink); color: var(--page) }
  select[hidden] ~ .note { grid-row: 1 / -1; align-self: center }
  /* On the page: the key as a line of text under the title, and the jams next to the like button. The !important ones must beat YouTube's styles. */
  :host(.jamkey-line) { display: block !important; position: relative !important; z-index: 1; color: inherit }
  .line { height: 28px; align-items: center }
  .line .badge { flex: 0 1 auto; min-width: 0; display: flex; align-items: center; gap: 8px; height: 28px; padding: 0; background: none; font-size: 14px; line-height: 20px }
  .line .badge > .light { display: none }
  .line .badge > * { flex: none; margin: 0 }
  .line select { flex: none; margin: 0 0 0 -4px } /* its text starts right under the title's */
  .line :is(.bpm, .note):empty { display: none }
  .line .note { flex: 0 1 auto; min-width: 0; margin: 0; overflow: hidden; text-overflow: ellipsis; order: 1 }
  .line .badge > .get { width: 24px; height: 24px; margin: 0 0 0 -2px }
  .line .badge > button { order: 2; height: 24px; margin-left: 4px; font-size: 12px }
  .line .jam { position: absolute }
  /* No room there: the jams join the line. */
  .packed .jam { position: static; height: 28px; margin-left: auto; padding: 0; background: none }
  .packed .jam > .light { display: none }
  .packed .badge { order: -1 }
  /* Floating in the corner: two pills, on a solid page background. Under its top bar, menus and messages. */
  .corner { position: fixed; left: 24px; bottom: 24px; z-index: 2019; animation: rise .2s ease-out }
  .corner > * { background: linear-gradient(var(--tint) 0 0) var(--page); box-shadow: 0 4px 16px rgb(0 0 0 / .25), 0 0 0 1px color-mix(in srgb, currentColor 10%, transparent) }
  @keyframes rise { from { opacity: 0; transform: translateY(8px) } }
  @media (prefers-reduced-motion: reduce) { .busy .dot, .rec i, .corner, .star svg, .get svg { animation: none !important } .get.wait svg { opacity: .4 } }
</style>
<div class="spot corner"><div class="jam" role="group" aria-label="Jams">
  <span class="light"></span>
  <button class="rec"><i></i><span></span></button>
  <span class="mic" role="group" aria-label="Who's singing"></span>
  <button class="star" title="That was good: find it again in your jams"><svg viewBox="0 0 24 24"><path d="m12 3 2.8 5.7 6.2.9-4.5 4.4 1.1 6.2-5.6-3-5.6 3 1.1-6.2L3 9.6l6.2-.9z"/></svg></button>
  <button class="browse" title="Browse your jams" aria-label="Browse your jams"><svg viewBox="0 0 24 24"><rect x="7" y="3" width="14" height="14" rx="3"/><path d="M3 7.5V17a4 4 0 0 0 4 4h9.5M13.8 12V6.6l3 1.2"/><circle cx="12.2" cy="12" r="1.6"/></svg></button>
</div><div class="badge" role="status" hidden>
  <span class="light"></span>
  <span class="dot"></span>
  <span class="words"><select aria-label="Key sent to AutoTune"></select><div class="note"></div></span>
  <span class="bpm"></span>
  <span class="get"><svg viewBox="0 0 24 24" aria-hidden="true"><path/></svg><select><option value="" hidden></option><option value="/make"></option><option value="again"></option><option value="/download"></option></select></span>
  <input class="name" aria-label="Project name" placeholder="Project name" title="Return makes the project, Escape cancels" spellcheck="false" autocomplete="off" maxlength="200" hidden>
  <button class="next" title="Try the next likely key (Option+K)">Wrong key?</button>
  <button class="retry">Try again</button>
  <button class="live">Open Ableton</button>
</div></div>`;
const $ = (s) => root.querySelector(s);
const spot = $(".spot"), badge = $(".badge"), select = $("select"), note = $(".note"), bpm = $(".bpm"), next = $(".next"), retry = $(".retry"), rec = $(".rec"), dot = $(".dot"), live = $(".live"), star = $(".star"), mic = $(".mic"), browse = $(".browse"), jam = $(".jam"), get = $(".get"), menu = $(".get select"), field = $(".name");
select.add(new Option("", "chromatic"));
say(select.options[0], () => t("Chromatic"));
for (const mode of ["minor", "major"]) NOTES.forEach((_, i) => select.add(new Option(keyName({ root: i, mode }), `${mode}:${i}`)));
select.append(document.createElement("hr"), new Option("", "again"));
say(select.options[select.length - 1], () => t("Forget and find again"));
speak(root);
document.documentElement.append(host);

// YouTube tries different colours on different people: copy the light of the buttons next door.
function matchLight(row) {
  const shape = row?.querySelector("#actions yt-light-shape");
  if (!shape?.firstElementChild) return;
  const rim = getComputedStyle(shape, "::before").backgroundImage.match(/rgba?\([^)]*\)/);
  if (rim) host.style.setProperty("--tint", rim[0]);
  host.style.setProperty("--glow", getComputedStyle(shape.firstElementChild).backgroundColor);
}
// When they're on screen, the key goes under the title and the jams between Subscribe and the like button. Else both float in the corner.
// The slot under the title stays while you scroll, so the page doesn't jump.
const slot = document.createElement("div");
slot.style.cssText = "height: 28px; margin-top: 4px";
let placed = "";
function place() {
  if (badge.hidden) return void slot.remove();
  const row = document.querySelector("ytd-watch-metadata #top-row");
  if (row && slot.nextSibling !== row) row.before(slot);
  matchLight(row);
  const from = row?.querySelector("#owner")?.getBoundingClientRect(), like = row?.querySelector("#top-level-buttons-computed")?.getBoundingClientRect();
  const line = slot.getBoundingClientRect();
  // Moving the badge would take the keyboard from the project's name: it stays where you're typing.
  const seen = like?.width > 0 && !field.hidden ? spot.className !== "corner" : like?.width > 0 && line.top > 52 && row.getBoundingClientRect().bottom <= innerHeight && !document.fullscreenElement;
  const now = [seen, line.width, from?.right, like?.left, like?.top - line.top, jam.hidden, rec.hidden, star.hidden, mic.hidden, mic.textContent, rec.textContent.length].join();
  if (now === placed && host.isConnected) return;
  placed = now;
  jam.style.cssText = "";
  if (!seen) {
    if (host.parentNode !== document.documentElement) document.documentElement.append(host);
    host.className = "";
    spot.className = "corner";
    return;
  }
  if (host.parentNode !== slot) slot.append(host);
  host.className = "jamkey-line";
  spot.className = "line";
  if (jam.offsetWidth > like.left - from.right - 24) return void (spot.className = "line packed");
  jam.style.left = `${like.left - 8 - jam.offsetWidth - line.left}px`;
  jam.style.top = `${like.top + like.height / 2 - 20 - line.top}px`;
}
let frame = 0;
const replace = () => { frame ||= requestAnimationFrame(() => { frame = 0; place(); }); };
addEventListener("scroll", replace, { passive: true });
addEventListener("resize", replace);
document.addEventListener("fullscreenchange", replace);
setInterval(() => { // YouTube builds and resizes this row whenever it likes
  if (notice.until && Date.now() > notice.until) { notice.until = 0; if (shown && !badge.hidden) render(shown); }
  if (!badge.hidden) renderRecording();
  replace();
}, 400);

const value = (key) => (key ? `${key.mode}:${key.root}` : "chromatic");

const clock = (s) => [s / 3600, (s / 60) % 60, s % 60].map(Math.floor).map((n, i) => (i ? String(n).padStart(2, "0") : n)).join(":").replace(/^0:0?/, "");
let recording = null; // when the recording started
let singers = []; // the voice tracks in Live, and who is armed
let project = null; // the saved set open in Live, if any: jamkey changes nothing in it
let helper = {}; // which one answered last, and the beat it was following: { run, current }
let opened = null; // the same for the project that's ready in Live: "run beat", or null before the first answer
let changed = -Infinity; // when the language did
let notice = { say: () => "", until: 0 }; // problem: what the helper said, if it's from there

function renderRecording() {
  rec.classList.toggle("live", !!recording);
  rec.lastChild.textContent = recording ? clock(Math.max(0, Date.now() - recording) / 1000) : "";
  rec.title = recording ? t("Stop recording") : t("Record this jam");
  rec.ariaLabel = rec.title;
}

// Every answer says whether we're recording, and what went wrong if we aren't any more.
function hearRecording(b, asked = false, before = recording) {
  if (!("recording" in b)) return;
  const old = helper;
  if (b.run) helper = { run: b.run, current: b.current };
  if (b.singers) [singers, project] = [b.singers, b.project];
  if (notice.problem && b.recordProblem && Date.now() < changed + 1500) notice.problem = b.recordProblem; // the same one, in the other language
  // The project of the beat you're hearing is ready in Live: over to you. Not while Live asks whether to save the open set: that one is still there.
  if (b.run) {
    const ready = `${b.run} ${b.open ?? ""}`, before = opened;
    opened = ready;
    if (before && !before.startsWith(b.run)) opening = -Infinity; // it's open
    if (before && before !== ready && b.open && b.open === here()?.id && !b.recording && heard()) video().pause();
  }
  const problem = b.recordProblem && (asked || (recording && b.recordProblem !== notice.problem));
  if (problem) notice = { say: () => notice.problem, problem: b.recordProblem, until: Date.now() + 10000 };
  else if (asked && before && !b.recording) notice = { say: () => (b.jams ? t("Saved in {folder}", { folder: b.jams }) : t("Jam saved")), until: Date.now() + 10000 };
  const started = b.recording && !recording;
  recording = b.recording;
  if (started) tellPosition();
  if (shown) render(shown);
  // Live has opened another set, and started another helper with it: the beat that the last one was following needs its key there too.
  if (old.run && helper.run !== old.run && old.current && old.current === here()?.id) play(true);
}

// Where the beat is, for the recording's log. Hidden tabs too: Live often covers Chrome.
const video = () => document.querySelector("#movie_player video");
const here = () => beat ?? mini, heard = () => video()?.paused === false;
function tellPosition(gone = false) {
  const v = video(), { id } = here() ?? {};
  if (!on || !recording || !id) return;
  const ad = document.querySelector("#movie_player")?.classList.contains("ad-showing");
  const playing = gone !== true && !!v && !ad && !v.paused && !v.ended && v.readyState > 2;
  if (playing && location.pathname === "/watch" && new URLSearchParams(location.search).get("v") !== id) return; // on to the next beat: page.js says so in a moment
  const body = { id, at: Date.now(), t: v?.currentTime ?? 0, rate: v?.playbackRate ?? 1, playing };
  // No answer: only the tab whose beat was followed looks for the next helper, or another one could put its own beat's key.
  chrome.runtime.sendMessage({ path: "/position", body }).then((b) => (b?.status === "offline" ? (helper.current ?? id) === id && play() : b && hearRecording(b)), () => {});
}
for (const event of ["playing", "pause", "seeked", "ratechange", "waiting", "ended", "emptied"])
  document.addEventListener(event, (e) => { if (e.target.matches?.("#movie_player video")) { tellPosition(); tellPhone(); } }, true);
document.addEventListener("durationchange", (e) => e.target.matches?.("#movie_player video") && tellPhone(), true);
addEventListener("pagehide", () => { tellPosition(true); tellPhone({ gone: true }); });
setInterval(tellPosition, 5000);

// While a phone may control jamkey, the helper knows what this tab is playing, and may ask for something else.
let phone = false, upNext = null, volume = null, blocked = false, arriving;
function tellPhone(more = {}) {
  if (!phone || (!on && !more.gone)) return;
  const v = video(), playing = !!v && !v.paused && !v.ended, ad = document.querySelector("#movie_player")?.classList.contains("ad-showing");
  if (playing) blocked = false;
  const position = v && !ad && Number.isFinite(v.duration) && v.duration > 0 ? { time: v.currentTime, length: v.duration, rate: playing && v.readyState > 2 ? v.playbackRate : 0, at: Date.now() } : null;
  const body = { id: beat?.id ?? null, title: beat?.title, author: beat?.author, playing, ended: !!v?.ended && !ad, next: upNext, volume, position, blocked, ...more };
  chrome.runtime.sendMessage({ path: "/player", body }).catch(() => {});
}
const start = () => video()?.play().catch((e) => { if (e.name === "NotAllowedError") { blocked = true; tellPhone(); } }); // nobody has clicked in this tab yet
function obey({ order, id, level, to, on: yes }) {
  const v = video(), ad = document.querySelector("#movie_player")?.classList.contains("ad-showing");
  if (order === "tell") tellPhone();
  if (order === "look" && beat) ask("/beat");
  if (order === "use") play(true);
  if (order === "volume") window.postMessage({ jamkeySetVolume: level }, location.origin);
  if (order === "mute") window.postMessage({ jamkeyMute: yes }, location.origin);
  if (order === "seek" && v && !ad && beat?.id === id) v.currentTime = to;
  if (order === "pause") v?.pause();
  if (order === "restart" && v && !ad) v.currentTime = 0;
  if (order === "play" || order === "restart") start();
  if (order !== "open") return;
  const here = () => new URLSearchParams(location.search).get("v"), from = here();
  clearTimeout(arriving); // on to another one already
  window.postMessage({ jamkeyOpen: id }, location.origin);
  arriving = setTimeout(() => {
    if (here() === id) { if (video()?.paused) start(); }
    else if (here() === from) location.assign(`/watch?v=${id}`); // YouTube didn't move
  }, 3000);
}

function render(b) {
  shown = b;
  if (b.status === "notbeat" || (b.status === "offline" && !BEAT.test(beat?.title))) return void (badge.hidden = true); // the settings sheet can still use it
  const ready = b.status === "ready", busy = b.status === "listening" || !!b.opening, inLive = b.voices > 0;
  badge.hidden = false;
  badge.classList.toggle("busy", busy);
  badge.style.setProperty("--dot", !b.voices && !b.opening ? "#7b818c" : "#f0b43c");
  select.hidden = !["ready", "listening", "failed"].includes(b.status);
  select.value = value(b.key);
  for (const o of select.options) {
    const [mode, root] = o.value.split(":");
    const name = root && keyName([b.key, b.written].find((k) => k?.note && value(k) === o.value) ?? { root, mode });
    if (name && o.text !== name) o.text = name;
  }
  select.options[select.length - 1].disabled = !ready;
  bpm.textContent = b.bpm ? `${b.bpmGuess ? "~" : ""}${bpmText(b.bpm)} BPM` : "";
  next.hidden = !ready || !(b.options?.length > 1);
  live.hidden = b.status !== "offline" || b.opening;
  jam.hidden = ["offline", "error"].includes(b.status); // the jams come from the helper too
  retry.hidden = b.status !== "failed";
  renderGet();
  // While recording, the button stays whatever happens: it's how you stop.
  rec.hidden = !(recording || inLive);
  dot.hidden = ready && inLive;
  star.hidden = !recording;
  renderMic();
  renderRecording();
  const problem =
    Date.now() < notice.until ? notice.say() :
    b.status === "offline" ? b.opening ? t("Opening Ableton…") : t("jamkey needs Ableton") :
    b.status === "error" ? t("jamkey: reload this page") :
    b.voices === null || b.voices === undefined ? t("Ableton isn't answering") :
    project ? t("“{project}” is open in Ableton: its key stays", { project: project.length > 40 ? project.slice(0, 39).trimEnd() + "…" : project }) :
    !inLive ? t("No AutoTune with Key and Scale in this set") :
    busy ? t("Finding the key…") :
    b.status === "failed" ? t("Couldn't find the key, pick it here") :
    "";
  const slip = b.bpmWritten ? t("The video says {written} BPM. jamkey hears {bpm} and trusts itself.", { written: bpmText(b.bpmWritten), bpm: bpmText(b.bpm) }) : "";
  // A key written on YouTube needs no comment. The tooltip still says where it's from.
  writeWithLink(note, problem || slip || (b.source === "description" ? "" : source(b)), (path) => chrome.runtime.sendMessage({ path: "/open", body: { path } }).catch(() => {}));
  badge.title = [bpm.textContent, slip, problem || source(b)].filter(Boolean).join(" · ");
  place();
}

function renderMic() {
  mic.hidden = !singers.length || singers.length > 4 || !!project || rec.hidden;
  if (mic.children.length !== singers.length) mic.replaceChildren(...singers.map(() => document.createElement("button")));
  singers.forEach(({ name, armed }, i) => {
    const button = mic.children[i], who = name.replace(/^\d+\s+/, ""); // Live shows "2 Nova" for the second track
    if (button.textContent !== who) button.textContent = who;
    button.ariaPressed = String(armed);
    button.title = armed ? t("{who} is singing. Click to turn the mic off in Ableton.", { who }) : t("Give the mic to {who}", { who });
  });
}
mic.addEventListener("click", async (e) => {
  const i = [...mic.children].indexOf(e.target);
  if (i < 0) return;
  const name = singers[i].armed ? null : singers[i].name;
  singers = singers.map((s) => ({ ...s, armed: s.name === name }));
  renderMic();
  const b = (await chrome.runtime.sendMessage({ path: "/singer", body: { name } }).catch(() => null)) ?? {};
  // Without a sound card, Live doesn't arm anything.
  if (name && b.singers && !b.singers.some((s) => s.armed)) notice = { say: () => t("No mic in Ableton. Is the sound card connected?"), until: Date.now() + 6000 };
  hearRecording(b);
});
star.addEventListener("click", async () => {
  star.classList.remove("done");
  const b = await chrome.runtime.sendMessage({ path: "/star" }).catch(() => ({}));
  if (!b.recording) return;
  star.classList.add("done");
  setTimeout(() => star.classList.remove("done"), 1500);
});
let missed = 0; // how many times in a row nobody answered
// Tracks may be armed in Ableton itself, and Ableton may open another set, even while it covers Chrome.
setInterval(async () => {
  if (!on || (beat ? badge.hidden && !shown?.was : !mini) || !(heard() || (beat && document.visibilityState === "visible")) || (["offline", "error"].includes(shown?.status) && !shown.was)) return;
  const b = await chrome.runtime.sendMessage({ path: "/status" }).catch(() => null);
  if (!b) return;
  if (b.status !== "offline") {
    missed = 0;
    if (shown?.was) shown = shown.was;
    return hearRecording(b); // it knows whether this tab's beat is the one to play again
  }
  // It's also silent for a moment when Live opens another set. Longer, and Live is closed: the badge says so, until it's back.
  if (++missed > 1 && shown && !underWay.length) render({ status: "offline", opening: b.opening || Date.now() - opening < 180000, was: shown.was ?? shown });
}, 2000);

// The beat's Ableton project, or the beat alone: it goes on if you change beats meanwhile.
const underWay = [];
let opening = -Infinity; // when Live was opening the project: it closes the helper, then starts another one
const DOING = ["making", "opening", "downloading"], working = (job) => DOING.includes(job?.state);
const ARROW = "M12 3.5v11.5M7 10.5l5 5 5-5M4 16.5v1.5a3 3 0 0 0 3 3h10a3 3 0 0 0 3-3v-1.5", CHECK = "m5 12.5 4.5 4.5L19 7.5";
function renderGet() {
  const [, project, again, alone] = menu.options, words = { "/make": t("Making the project…"), "/download": t("Downloading the beat…") };
  get.hidden = jam.hidden;
  if (get.hidden) closeName();
  // A phone may have asked for it too.
  const doing = underWay.at(-1) ?? (working(shown?.making) ? "/make" : working(shown?.download) ? "/download" : null), saved = shown?.download?.state === "saved";
  get.classList.toggle("wait", !!doing);
  get.querySelector("path").setAttribute("d", !doing && (saved || shown?.made) ? CHECK : ARROW);
  get.title = menu.ariaLabel = words[doing] ?? (saved ? t("Beat downloaded") : t("Get this beat"));
  if (menu.matches(":open")) return; // Chrome closes a menu and opens it again when its words are written, even the same ones
  project.text = shown?.made ? t("Open the project") : t("Open in Ableton");
  again.text = t("Make a new one");
  again.hidden = !shown?.made;
  alone.text = saved ? t("Beat downloaded") : t("Download the beat"); // choosing it again says where it is
}
async function fetchBeat(path, again, name) {
  const id = beat?.id, send = (path, body) => chrome.runtime.sendMessage({ path, body: { id, ...body } }).catch(() => ({ status: "error" }));
  const tell = (say) => { notice = { say, until: Date.now() + 10000 }; if (shown && !badge.hidden) render(shown); };
  if (!id) return;
  underWay.push(path);
  renderGet();
  let b = await send(path, { again, name }), told, last;
  const now = () => (path === "/make" ? b.making : b.download) ?? {};
  while (working(now())) {
    last = now().state;
    if (now().state !== "downloading") opening = Date.now();
    if (now().problem && !told) { // it opens, but its beat isn't in your folder
      told = now().problem;
      tell(() => told);
    }
    await new Promise((done) => setTimeout(done, 700));
    b = await send("/beat");
  }
  underWay.splice(underWay.indexOf(path), 1);
  if (b.id && b.id === shown?.id) shown = { ...shown, making: b.making, download: b.download, made: b.made };
  renderGet();
  const { state, folder, problem = b.problem } = now(), during = !!recording;
  if (problem ?? b.error) tell(() => problem ?? (b.error === "not found" ? t("Restart Ableton Live to finish updating jamkey.") : t("That didn't work. Details are in helper.log.")));
  else if (state === "saved") tell(() => t("The beat is in {folder}", { folder }));
  else if (!state && last === "downloading") tell(() => t("The download was cut short: Ableton closed or opened another set. Try again."));
  else if (state === "made") tell(() => (during ? t("Open it after the jam: the project is in {folder}", { folder }) : t("The project is in {folder}", { folder })));
  play(); // the menu may have changed, or Live be opening the set
}

// A new project's name, with the beat's already there. For this beat only: another one closes the field.
let again = false, held = null; // held: the key that closed it, until it's up
function askName(fresh) {
  again = fresh;
  field.value = shown.suggested;
  field.hidden = false;
  badge.classList.add("naming");
  place();
  field.select();
  requestAnimationFrame(() => field.hidden || root.activeElement === field || field.select()); // the menu may have kept the keyboard
}
function closeName() {
  field.hidden = true;
  badge.classList.remove("naming");
}
field.addEventListener("blur", () => document.hasFocus() && closeName()); // a click elsewhere, not another app
// YouTube has a shortcut on nearly every key, and can't tell that you're typing in here. Nothing gets to the page.
for (const type of ["keydown", "keypress", "keyup", "beforeinput", "input", "compositionstart", "compositionupdate", "compositionend", "copy", "cut", "paste"])
  addEventListener(type, (e) => {
    const typing = !field.hidden && root.activeElement === field && e.target === host;
    if (!typing && !(held && e.code === held)) return;
    e.stopImmediatePropagation();
    if (!typing) e.preventDefault();
    if (type === "keyup") held = null;
    if (!typing || type !== "keydown" || e.isComposing || e.keyCode === 229) return; // Return may be about an accent
    if (e.key !== "Enter" && e.key !== "Escape") return;
    e.preventDefault();
    held = e.code;
    const name = field.value;
    closeName();
    if (e.key === "Enter") fetchBeat("/make", again, name);
  }, true);

async function ask(path, extra = {}) {
  const id = here()?.id;
  if (!id || !on) return;
  clearTimeout(timer);
  let b;
  try { b = await chrome.runtime.sendMessage({ path, body: { id, ...extra } }); } catch { b = { status: "error" }; }
  if (here()?.id !== id || !b || !on) return; // moved on to another beat, or turned off
  if (b.status === "offline" && Date.now() - opening < 180000) b.opening = true;
  if (working(b.making)) opening = Date.now();
  if (beat) render(b); // the small player has no badge
  if (b.status === "listening" || b.checking) timer = setTimeout(() => ask("/beat"), 700);
  else if (!underWay.length && (working(b.making) || working(b.download))) timer = setTimeout(() => ask("/beat"), 1000); // asked for from a phone, or before this page was reloaded
  // Ableton opened later, or still loading the set: keep trying while this tab is on screen. Not with a project open: the next set comes with another helper.
  else if (b.status === "offline" || (b.status === "ready" && !b.voices && !b.project)) timer = setTimeout(play, 4000);
  if (path === "/play" && b.run) helper = b; // this helper has the beat now
  hearRecording(b);
}

const about = () => { const { title, author, description } = here(); return { title, author, description }; };
const play = (force = false, again = false) => {
  // Live may cover Chrome, but a playing beat is the one we hear.
  if (heard() ? here() : beat && document.visibilityState === "visible") ask("/play", { ...about(), force: force === true, again });
};
const choose = (v) => {
  const [mode, i] = v.split(":");
  if (beat) ask("/choose", { ...about(), mode, ...(mode !== "chromatic" && { root: Number(i) }) }); // a helper that has just started may not know the beat yet
};
const tryNext = () => {
  const options = shown?.options?.map(value);
  if (shown?.status === "ready" && options?.length > 1) choose(options[(options.indexOf(value(shown.key)) + 1) % options.length]);
};

window.addEventListener("message", (e) => {
  if (e.source !== window || !e.data) return;
  if ("jamkeyNext" in e.data) { upNext = e.data.jamkeyNext; tellPhone(); }
  if ("jamkeyVolume" in e.data) { volume = e.data.jamkeyVolume; tellPhone(); }
  if ("jamkeyAd" in e.data) { tellPhone(); tellPosition(); }
  if (!("jamkey" in e.data)) return;
  const old = here(), now = e.data.jamkey, still = !now && e.data.still;
  if (old && old.id !== now?.id && !still) tellPosition(true);
  mini = still ? old : null;
  beat = now;
  tellPhone();
  tellPosition();
  shown = null;
  clearTimeout(timer);
  closeName();
  badge.hidden = true;
  play();
});
document.addEventListener("visibilitychange", () => play());
document.addEventListener("play", (e) => e.target.matches?.("#movie_player video") && play(), true); // back to this tab's beat
document.addEventListener("keydown", (e) => {
  if (on && e.altKey && !e.shiftKey && e.code === "KeyK" && !e.metaKey && !e.ctrlKey) { e.preventDefault(); tryNext(); }
});
select.addEventListener("change", () => {
  if (select.value !== "again") return choose(select.value);
  select.value = value(shown?.key);
  play(true, true);
});
menu.addEventListener("change", () => {
  const wanted = menu.value;
  menu.value = "";
  if (wanted === "/download") return fetchBeat(wanted);
  const fresh = wanted === "again", making = underWay.includes("/make");
  if (making || (shown?.made && !fresh) || !shown?.suggested) fetchBeat("/make", fresh); // nothing to name, or an older jamkey
  else askName(fresh);
});
// After a click, give the keyboard back to YouTube: Space should pause the beat, not reopen this menu.
for (const list of [select, menu]) {
  list.addEventListener("mousedown", () => {
    list.classList.add("mouse");
    let opened = false;
    const watch = () => {
      if (list.matches(":open")) opened = true;
      else if (opened) return list.blur();
      if (list.classList.contains("mouse")) requestAnimationFrame(watch);
    };
    requestAnimationFrame(watch);
  });
  list.addEventListener("blur", () => list.classList.remove("mouse"));
}
spot.addEventListener("mousedown", (e) => e.target.closest("button, a") && e.preventDefault());
next.addEventListener("click", tryNext);
retry.addEventListener("click", () => play(true));
live.addEventListener("click", async () => {
  render({ ...shown, opening: true });
  await chrome.runtime.sendMessage({ path: "/live" }).catch(() => {});
  play(); // and again until it answers
});
browse.addEventListener("click", () => chrome.runtime.sendMessage({ path: "/browse" }).catch(() => render({ status: "error" })));
rec.addEventListener("click", async () => {
  if (rec.disabled) return;
  rec.disabled = true;
  rec.classList.add("wait");
  const before = recording; // another answer may say it stopped before this one does
  let b;
  try { b = await chrome.runtime.sendMessage({ path: "/record", body: { on: !recording } }); } catch { b = { status: "error" }; }
  rec.disabled = false;
  rec.classList.remove("wait");
  if (b.recording === undefined) render(b); // no helper any more
  else hearRecording(b, true, before);
});
const turn = (value) => {
  on = value;
  tellPhone(on ? {} : { gone: true });
  if (on) return play();
  clearTimeout(timer);
  badge.hidden = true;
  if (here()) chrome.runtime.sendMessage({ path: "/stop", body: { id: here().id } }).catch(() => {});
};
// The settings sheet asks about this tab's video, and may say it's a beat after all.
chrome.runtime.onMessage.addListener((msg, _sender, respond) => {
  if (msg.order) return void (on && obey(msg));
  if (msg.use) play(true);
  respond({ notBeat: on && !!beat && shown?.id === beat.id && shown.status === "notbeat" ? beat.title : null });
});
chrome.storage.onChanged.addListener((c) => {
  if (c.on) turn(c.on.newValue);
  if (c.phone) { phone = c.phone.newValue; tellPhone(); }
});
chrome.storage.local.get({ phone: false }).then((s) => { phone = s.phone; tellPhone(); });
onLanguage(() => {
  if (!on) return;
  changed = Date.now();
  if (shown && !badge.hidden) render(shown);
  if (notice.problem) chrome.runtime.sendMessage({ path: "/status" }).then((b) => b && hearRecording(b), () => {});
});
languageReady.finally(() => chrome.storage.local.get({ on: true }).then((s) => s.on && turn(true)));
window.postMessage({ jamkeyReady: true }, location.origin); // in case page.js spoke first
