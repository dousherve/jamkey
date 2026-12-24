const $ = (s, from = document) => from.querySelector(s);
const PLAY = "M4 2.2v11.6L13.5 8z", PAUSE = "M3.5 2.5h3v11h-3zM9.5 2.5h3v11h-3z";
const clock = (s) => [s / 3600, (s / 60) % 60, s % 60].map(Math.floor).map((n, i) => (i ? String(n).padStart(2, "0") : n)).join(":").replace(/^0:0?/, "");
const duration = (s) => { // clock is for a moment, this for how long: "1 h 5 min", "6 min 12 s", "37 s"
  const h = Math.floor(s / 3600), m = Math.floor(s / 60) % 60;
  return [h && `${h}\u00a0h`, m && `${m}\u00a0min`, !h && (s % 60 >= 1 || !m) && `${Math.floor(s % 60)}\u00a0s`].filter(Boolean).join("\u00a0");
};
// Whether somebody sang on a beat. Its card, its place on the page and its lyrics all go by this.
const sang = (beat) => beat.sung >= 1 || beat.lyrics?.length > 0;
const plain = (track) => track.replace(/^\d+\s+/, ""); // Live shows "2 Nova" for the second track
speak(document);

async function post(path, body = {}) {
  try {
    const r = await fetch("http://127.0.0.1:47810" + path, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ ...body, lang }) });
    return r.headers.get("Content-Type").startsWith("audio/") ? await r.blob() : await r.json();
  } catch {
    return null; // Ableton is closed, and the helper with it
  }
}

let jams = null, onlyStarred = false, writes = false, lack, canDelete = false; // writes: the helper can write lyrics, and it's on. lack: what it would need. canDelete: not an older one
const FEW = 4; // lines of lyrics under a beat, before you ask for all of them
const unfolded = new Set(), opened = new Set(), shapes = new Map(), drawn = new Map(); // what drawing a jam again has to keep

// The jams you folded, remembered in Chrome. While you search or look at the starred ones, all are open.
let shut = new Set(), filtering = false;
const remembered = chrome.storage.local.get({ foldedJams: [] }).then((s) => { shut = new Set(s.foldedJams); });
const remember = () => chrome.storage.local.set({ foldedJams: [...shut] });
chrome.storage.onChanged.addListener(({ foldedJams }) => { // this page may be open twice
  if (!foldedJams) return;
  shut = new Set(foldedJams.newValue ?? []);
  for (const { fold } of drawn.values()) fold();
});

// One beat plays at a time.
const audio = new Audio();
let playing = null; // { jam, id } of what's loaded, and its card's functions

function message(words, button = false) { // words() gives the text, none hides it
  say($("#message p"), words);
  $("#message").hidden = !$("#message p").textContent;
  $("#message button").hidden = !button;
}
$("#message button").addEventListener("click", async () => {
  message(() => t("Opening Ableton… Your jams show up here when it's ready."));
  await chrome.runtime.sendMessage({ path: "/live" });
});

// What you type or star is sent again until the helper has it: Ableton may be closed, or opening another set.
const unsaved = new Map(); // the newest of each: { "jam beat what": { jam, id, change, wrong } }
const cards = new Map(); // { "jam beat": shows there what isn't saved yet, and why }
let edits = 0, saving = null;
const withUnsaved = (list) => list.map((jam) => [...unsaved.values()].filter((u) => u.jam === jam.id).reduce((j, { id, change: { name, star, note } }) =>
  id ? { ...j, beats: j.beats.map((b) => (b.id === id ? { ...b, starred: star ?? b.starred, note: note ?? b.note } : b)) } : { ...j, name }, jam));
function keep(jam, change, id) {
  const key = `${jam.id} ${id} ${Object.keys(change)}`;
  unsaved.delete(key); // so that it goes last: an older one may be on its way
  unsaved.set(key, { jam: jam.id, id, change });
  edits++;
  jams = withUnsaved(jams);
  save();
}
const save = () => (saving ??= (async () => {
  for (const [key, u] of unsaved) {
    const answer = await post("/note", { jam: u.jam, id: u.id, ...u.change });
    if (!answer) {
      for (const each of unsaved.values()) each.wrong = () => t("Not saved yet. Open Ableton, and leave this page open until then.");
      break;
    }
    if (!answer.id) u.wrong = () => answer.problem ?? t("That didn't work. Details are in helper.log.");
    else {
      if (unsaved.get(key) === u) unsaved.delete(key);
      jams = withUnsaved(jams.map((j) => (j.id === answer.id ? { ...answer, beats: answer.beats.filter((b) => j.beats.some((x) => x.id === b.id)) } : j))); // it may be from before a beat was deleted
    }
  }
  saving = null;
  for (const show of cards.values()) show();
})());
function showUnsaved(jam, id, problem) {
  let told = false;
  const show = () => {
    const wrong = [...unsaved.values()].find((u) => u.jam === jam.id && u.id === id && u.wrong)?.wrong;
    if (wrong || told) problem(wrong);
    told = !!wrong;
  };
  cards.set(`${jam.id} ${id}`, show);
  show();
}
addEventListener("beforeunload", (e) => unsaved.size && e.preventDefault()); // Chrome asks first
const typing = () => !!document.activeElement?.matches(".name, .note, .project");

async function load() {
  await remembered;
  if (unsaved.size) await save(); // before anything is drawn again
  const known = edits, answer = await post("/jams");
  if (!answer?.jams) {
    const { live } = await chrome.storage.session.get("live");
    const opening = live && !live.failed && Date.now() - live.at < 180000;
    if (jams === null) message(() => (answer ? t("Restart Ableton Live to finish updating jamkey.") : opening ? t("Opening Ableton… Your jams show up here when it's ready.") : t("Open Ableton to see your jams.")), !answer && !opening);
    return;
  }
  if (jams && (edits !== known || typing())) return; // since we asked. Next time, then
  const gone = [...shut].filter((id) => answer.jams.every((j) => j.id !== id));
  if (gone.length && answer.jams.length) { // none at all: their disk may only be unplugged
    for (const id of gone) shut.delete(id);
    remember();
  }
  const before = writes;
  canDelete = !!answer.canDelete;
  writes = !!answer.canWrite && !!answer.lyrics;
  $(".language").hidden = !answer.canWrite; // an older jamkey still running in Live, or an older macOS
  $(".language select").value = answer.lyrics ?? "";
  if (answer.lack !== lack) { // only then: you may be copying what it says
    lack = answer.lack;
    $("#lack").hidden = !lack;
    say($("#lack"), () => (lack === "tools" ? t("Lyrics need Apple's command line tools. In Terminal, run xcode-select --install, then install jamkey again.") : t("Lyrics need macOS 26 or later and a Mac with an Apple chip. Everything else works.")));
  }
  const fresh = withUnsaved(answer.jams);
  if (writes === before && JSON.stringify(fresh) === JSON.stringify(jams)) return;
  jams = fresh;
  still(draw);
}
// What you're looking at stays where it is on the screen, even when a beat comes out above it.
function still(change) {
  const seen = scrollY > 0 && [...document.querySelectorAll("[data-key]")].map((el) => [el.dataset.key, el.getBoundingClientRect()]).find(([, box]) => box.height && box.bottom > 0);
  change();
  const now = seen && [...document.querySelectorAll("[data-key]")].find((el) => el.dataset.key === seen[0])?.getBoundingClientRect();
  if (now?.height) scrollBy(0, now.top - seen[1].top);
}
$(".language select").addEventListener("change", async (e) => {
  await post("/settings", { lyrics: e.target.value || null });
  load();
});

// Deleting a jam, or a beat of a jam, once you've said yes.
const question = $("#delete"), sure = $(".danger", question);
let asked = null; // { jam, id, whole }: id is a beat's, whole when the jam goes with it
const sayDelete = say(sure, () => (sure.disabled ? t("Deleting…") : t("Delete")));
function wrongDelete(words) {
  $(".problem", question).hidden = !words;
  say($(".problem", question), words ?? (() => ""));
}
function askDelete(jam, beat) {
  const all = jams.find((j) => j.id === jam.id) ?? jam; // a search may only show some of its beats
  const last = beat && all.beats.length < 2;
  asked = { jam: jam.id, id: beat?.id, whole: !beat || last };
  say($("h2", question), () => t("Delete “{name}”?", { name: beat?.title ?? (jam.name || day(new Date(jam.start))) }));
  say($(".what", question), () => (last ? t("It's the last beat of this jam, so the whole jam goes to the Trash, with its lyrics and notes.") : !beat ? t("The whole jam goes to the Trash, with its lyrics and notes.")
    : t("Everything recorded over this beat ({time} in all) is erased from the jam, with its lyrics, star and note. A copy goes to the Trash first.", { time: duration(beat.length) })));
  wrongDelete();
  question.showModal();
}
$(".cancel", question).addEventListener("click", () => question.close());
question.addEventListener("cancel", (e) => sure.disabled && e.preventDefault()); // Escape
sure.addEventListener("click", async () => {
  if (!canDelete) return wrongDelete(() => t("Restart Ableton Live to finish updating jamkey."));
  const { jam, id, whole } = asked, goes = (x) => x?.jam === jam && (whole || x.id === id);
  const busy = (on) => { sure.disabled = $(".cancel", question).disabled = on; sayDelete(); };
  wrongDelete();
  busy(true);
  if (goes(playing)) audio.pause();
  await saving; // a note may be on its way
  const answer = await post("/delete", { jam, id: id ?? null });
  busy(false);
  if (!answer?.deleted) {
    wrongDelete(() => answer?.problem ?? (answer ? t("That didn't work. Details are in helper.log.") : t("Open Ableton first, then try again.")));
    if (!question.open) question.showModal(); // Chrome lets a second Escape close it
    return;
  }
  edits++; // a list asked for before this still has it
  if (goes(playing)) {
    playing = null;
    URL.revokeObjectURL(audio.src);
    audio.removeAttribute("src");
    audio.load();
  }
  for (const [key, u] of unsaved) if (goes(u)) unsaved.delete(key);
  for (const kept of [cards, shapes, unfolded]) for (const key of [...kept.keys()]) if (key === `${jam} ${id}` || (whole && key.startsWith(`${jam} `))) kept.delete(key);
  if (whole) opened.delete(jam);
  jams = whole ? jams.filter((j) => j.id !== jam) : jams.map((j) => (j.id === jam ? { ...j, beats: j.beats.filter((b) => b.id !== id) } : j));
  question.close();
  draw();
});

// Searching. Accents, capitals and punctuation don't count, and a word can be cut short. Notes keep their sign: F# isn't F, B♭ is Bb.
const folded = new Map();
function fold(text) {
  if (!folded.has(text)) {
    let out = " ";
    const from = [0]; // where each letter was in the text
    for (let i = 0; i < text.length; i++) {
      let letter = ({ "♯": "#", "♭": "b" }[text[i]] ?? text[i]).normalize("NFD").replace(/\p{M}/gu, "").toLowerCase().replace("œ", "oe").replace("æ", "ae").replace(/[^\p{L}\p{N}#]/gu, " ");
      if (letter === "#") letter = / ([a-g]|do|re|mi|fa|sol|la|si)$/.test(out) ? "# " : " "; // F#m is F#, then m
      out += letter;
      for (let k = 0; k < letter.length; k++) from.push(i);
    }
    folded.set(text, { plain: out, from });
  }
  return folded.get(text);
}
const has = (text, word) => fold(text).plain.includes(" " + word);
const searched = () => fold($(".search").value).plain.split(" ").filter(Boolean);

// Text with the searched words marked.
function write(el, text, words) {
  const { plain, from } = fold(text), hit = Array(text.length).fill(false);
  for (const word of words)
    for (let i = plain.indexOf(" " + word); i >= 0; i = plain.indexOf(" " + word, i + 1)) hit.fill(true, from[i + 1], from[i + word.length] + 1);
  el.replaceChildren();
  for (let i = 0, j; i < text.length; i = j) {
    for (j = i + 1; j < text.length && hit[j] === hit[i]; j++);
    const part = hit[i] ? document.createElement("mark") : document.createTextNode("");
    part.textContent = text.slice(i, j);
    el.append(part);
  }
}

// The lines of a beat that have these words, or null if neither they nor the beat do.
function look(jam, beat, words) {
  // "la" and "si" are words before they're notes: a key's French name only counts when you're looking for a key.
  const wantsKey = /[#♯♭]|(^|\s)(min(eur|or)?|maj(eur|or)?)(\s|$)/i.test($(".search").value), key = beat.key ? `${keyName(beat.key, "en")} ${wantsKey ? keyName(beat.key, "fr") : ""}` : "";
  const about = [jam.name, beat.title, beat.author, key, beat.note].join(" ");
  const left = words.filter((w) => !has(about, w)), lines = beat.lyrics ?? [], hits = new Set();
  const all = (text) => left.every((w) => has(text, w)), some = (text) => words.some((w) => has(text, w));
  lines.forEach((l, i) => all(`${l.text} ${plain(l.singer ?? "")}`) && some(l.text) && hits.add(i));
  // What you remember may go over two lines.
  for (let i = 1; i < lines.length; i++) if (!hits.has(i - 1) && !hits.has(i) && all(`${lines[i - 1].text} ${lines[i].text}`)) hits.add(i - 1).add(i);
  return hits.size || all(beat.singers.map(plain).join(" ")) ? hits : null;
}

// When nothing has all the words: some may have been written wrong, or remembered wrong.
function closest(beats, words) {
  const total = words.join("").length, score = (l) => words.filter((w) => has(l.text, w)).join("").length / total;
  const best = Math.max(0, ...beats.flatMap((b) => (b.lyrics ?? []).map(score)));
  if (best < 0.5) return [];
  return beats.map((b) => ({ ...b, hits: new Set(b.lyrics?.flatMap((l, i) => (score(l) >= best ? [i] : []))) })).filter((b) => b.hits.size);
}

function draw() {
  const words = searched();
  filtering = onlyStarred || words.length > 0;
  const among = jams.map((j) => ({ ...j, beats: j.beats.filter((b) => !onlyStarred || b.starred) }));
  const pick = (choose) => among.map((j) => ({ ...j, beats: choose(j) })).filter((j) => j.beats.length);
  let wanted = onlyStarred ? pick((j) => j.beats) : among, near = false;
  if (words.length) {
    wanted = pick((j) => j.beats.map((b) => ({ ...b, hits: look(j, b, words) })).filter((b) => b.hits));
    if (!wanted.length && words.length > 1) {
      const found = closest(among.flatMap((j) => j.beats.map((b) => ({ ...b, jam: j.id }))), words);
      wanted = pick((j) => found.filter((b) => b.jam === j.id));
      near = wanted.length > 0;
    }
  }
  $("#hint").hidden = !near;
  const found = wanted.length > 0, asked = { words: $(".search").value.trim() }, starred = onlyStarred, writing = jams.some((j) => j.lyricsState === "writing");
  message(() => (found ? "" : words.length ? (starred ? t("Nothing found for “{words}” in starred beats.", asked) : t("Nothing found for “{words}”.", asked)) + (writing ? ` ${t("Some lyrics are still being written.")}` : "")
    : starred ? t("No starred beats yet. Click a star here, or on the badge while you record.") : t("No jams yet. Click the red dot on a beat's badge to record one.")));
  // Only redraw what changed: you may be listening.
  const before = new Map(drawn);
  drawn.clear();
  $("main").replaceChildren(...wanted.map((j) => {
    const now = JSON.stringify([j, words, writes, j.beats.map((b) => b.hits && [...b.hits])]);
    const same = before.get(j.id)?.now === now ? before.get(j.id) : { now, ...drawJam(j, words) };
    same.fold();
    drawn.set(j.id, same);
    return same.el;
  }));
}
let soon;
$(".search").addEventListener("input", () => { clearTimeout(soon); soon = setTimeout(() => jams && draw(), 100); });

// "Wednesday 23 December", "Mercredi 23 décembre", "Vendredi 1er janvier"
function day(date) {
  const text = date.toLocaleDateString(lang === "fr" ? "fr-FR" : "en-GB", { weekday: "long", day: "numeric", month: "long", ...(date.getFullYear() !== new Date().getFullYear() && { year: "numeric" }) });
  return text[0].toUpperCase() + (lang === "fr" ? text.slice(1).replace(/\b1 /, "1er ") : text.slice(1));
}
const hour = (date) => date.toLocaleTimeString(lang === "fr" ? "fr-FR" : "en-GB", { hour: "2-digit", minute: "2-digit" });

function drawJam(jam, words) {
  const el = $("#jam").content.cloneNode(true).firstElementChild;
  $("header", el).dataset.key = jam.id;
  translate(el);
  const date = new Date(jam.start);
  const name = $(".name", el);
  say(name, () => day(date), "placeholder");
  name.value = jam.name;
  name.classList.toggle("hit", words.some((w) => has(jam.name, w)));
  name.addEventListener("change", () => { jam.name = name.value.trim(); keep(jam, { name: jam.name }); });
  name.addEventListener("keydown", (e) => e.key === "Enter" && name.blur());
  const singers = [...new Set(jam.beats.flatMap((b) => b.singers))].map(plain);
  const sayAbout = say($(".soft", el), () => [(jam.name ? `${day(date)}, ` : "") + hour(date), t("{time} long", { time: duration(jam.length) }), listed(singers), el.classList.contains("shut") && count(jam.beats.length, "{n} beat", "{n} beats")].filter(Boolean).join(" · "));
  $(".show", el).addEventListener("click", () => post("/show", { jam: jam.id }));
  // Folded, it's only hidden: what's playing or being made goes on. Waveforms load when they can be seen.
  const arrow = $(".arrow", el), sayArrow = say(arrow, () => (shut.has(jam.id) ? t("Unfold (Option-click: all jams)") : t("Fold (Option-click: all jams)")), "title");
  const fold = () => {
    const on = shut.has(jam.id) && !filtering;
    el.classList.toggle("shut", on);
    arrow.hidden = filtering;
    arrow.ariaExpanded = String(!on);
    sayArrow();
    sayAbout();
  };
  arrow.addEventListener("click", (e) => {
    const change = shut.has(jam.id) ? "delete" : "add", at = arrow.getBoundingClientRect().top;
    for (const { id } of e.altKey ? jams : [jam]) shut[change](id);
    remember();
    for (const each of drawn.values()) each.fold();
    scrollBy(0, arrow.getBoundingClientRect().top - at); // the arrow stays under the mouse
  });
  $(".bin", el).addEventListener("click", () => askDelete(jam));
  // Starred first, then the ones you sang on most. Those with nothing to come back to are folded away.
  const good = (b) => b.starred || b.note || sang(b) || words.length;
  const sorted = [...jam.beats].sort((a, b) => b.starred - a.starred || b.sung - a.sung);
  $(".beats", el).replaceChildren(...sorted.filter(good).map((b) => drawBeat(jam, b, words)));
  const rest = jam.beats.filter((b) => !good(b)), others = $("details", el);
  others.hidden = !rest.length;
  say($("summary", el), () => count(rest.length, "{n} beat without singing", "{n} beats without singing"));
  const unfold = () => others.children.length === 1 && others.append(...rest.map((b) => drawBeat(jam, b, words)));
  others.addEventListener("toggle", () => { opened[others.open ? "add" : "delete"](jam.id); if (others.open) unfold(); });
  if (opened.has(jam.id) && rest.length) { // as it was before it was drawn again
    unfold();
    others.open = true;
  }
  const problem = $(".problem", el);
  showUnsaved(jam, undefined, (words) => { problem.hidden = !words; say(problem, words ?? (() => "")); });
  return { el, fold };
}

function drawBeat(jam, beat, words) {
  const el = $("#beat").content.cloneNode(true).firstElementChild, key = el.dataset.key = `${jam.id} ${beat.id}`;
  translate(el);
  write($(".title", el), $(".title", el).title = beat.title, words);
  const about = document.createTextNode("");
  say(about, () => [beat.key ? keyName(beat.key) : t("Chromatic"), beat.bpm && `${bpmText(beat.bpm)} BPM`, beat.sung >= 1 ? t("{who} for {time}", { who: listed(beat.singers.map(plain)) || t("Voice"), time: duration(beat.sung) }) : sang(beat) && listed(beat.singers.map(plain))].filter(Boolean).join(" · "), "data");
  const author = document.createElement("span");
  write(author, beat.author ? ` · ${beat.author}` : "", words);
  $(".soft", el).append(about, author);

  const star = $(".star", el);
  star.ariaPressed = String(beat.starred);
  star.addEventListener("click", () => {
    beat.starred = !beat.starred;
    star.ariaPressed = String(beat.starred);
    keep(jam, { star: beat.starred }, beat.id);
  });
  $(".bin", el).addEventListener("click", () => askDelete(jam, beat));
  const note = $(".note", el);
  note.value = beat.note;
  note.classList.toggle("hit", words.some((w) => has(beat.note, w)));
  note.addEventListener("change", () => { beat.note = note.value.trim(); keep(jam, { note: beat.note }, beat.id); });
  note.addEventListener("keydown", (e) => e.key === "Enter" && note.blur());

  // The waveform: what was heard, with the voice on top in green.
  const wave = $(".wave", el), canvas = $("canvas", el), head = $(".head", el), chosen = $(".chosen", el);
  for (const at of beat.stars) {
    const mark = document.createElement("div");
    mark.className = "mark";
    mark.style.left = `${(100 * at) / beat.length}%`;
    mark.innerHTML = '<svg viewBox="0 0 24 24"><path d="m12 3 2.8 5.7 6.2.9-4.5 4.4 1.1 6.2-5.6-3-5.6 3 1.1-6.2L3 9.6l6.2-.9z"/></svg>';
    wave.append(mark);
  }
  let shape = shapes.get(key);
  const paint = () => {
    const w = canvas.clientWidth, h = canvas.clientHeight, c = canvas.getContext("2d");
    if (!shape?.heard?.length || !w) return;
    canvas.width = w * devicePixelRatio;
    canvas.height = h * devicePixelRatio;
    c.scale(devicePixelRatio, devicePixelRatio);
    // Chrome before 160 or so can't draw with light-dark(): ask for the colour it gives here.
    const [wave, green] = ["--wave", "--green"].map((name) => { canvas.style.color = `var(${name})`; return getComputedStyle(canvas).color; });
    const bars = Math.floor(w / 3), at = (list, i) => Math.max(...list.slice(Math.floor((i * list.length) / bars), Math.max(Math.floor(((i + 1) * list.length) / bars), Math.floor((i * list.length) / bars) + 1)));
    for (let i = 0; i < bars; i++) {
      const bar = (size, color) => { const t = Math.max(2, (size / 100) * h); c.fillStyle = color; c.beginPath(); c.roundRect(i * 3, (h - t) / 2, 2, t, 1); c.fill(); };
      bar(at(shape.heard, i), wave);
      if (at(shape.sung, i)) bar(at(shape.voice, i) * 0.8, green);
    }
  };
  new ResizeObserver(paint).observe(canvas);
  matchMedia("(prefers-color-scheme: dark)").addEventListener("change", paint);
  new IntersectionObserver(async ([e], watcher) => {
    if (!e.isIntersecting) return;
    watcher.disconnect();
    shape ??= await post("/wave", { jam: jam.id, id: beat.id });
    if (shape?.heard) shapes.set(key, shape);
    paint();
  }).observe(wave);

  // Listening.
  const play = $(".play", el);
  const mine = () => playing?.jam === jam.id && playing.id === beat.id;
  const sayPlay = say(play, () => (mine() && !audio.paused ? t("Pause") : t("Play")), "ariaLabel");
  const show = () => {
    const on = mine() && !audio.paused, loaded = mine() && !playing.loading;
    $("path", play).setAttribute("d", on ? PAUSE : PLAY);
    sayPlay();
    head.hidden = !loaded;
    if (loaded) head.style.left = `${(100 * audio.currentTime) / beat.length}%`;
    follow(loaded ? audio.currentTime : null);
    if (on && playing.show === show) requestAnimationFrame(show); // not when it was drawn again meanwhile
  };
  const listen = async (from) => {
    if (!mine()) {
      audio.pause();
      const before = playing;
      playing = { jam: jam.id, id: beat.id, show, loading: true };
      before?.show();
      play.disabled = true;
      const blob = await post("/audio", { jam: jam.id, id: beat.id });
      play.disabled = false;
      if (!mine()) return; // another one was clicked meanwhile
      if (!(blob instanceof Blob)) { playing = null; return problem(() => blob?.problem ?? t("Open Ableton to listen to your jams.")); }
      URL.revokeObjectURL(audio.src);
      audio.src = URL.createObjectURL(blob);
      playing.loading = false;
    }
    if (from !== undefined) audio.currentTime = from;
    await audio.play().catch(() => {});
    playing?.show();
  };

  // The lyrics: a few lines, which follow what you hear, or all of them.
  const whose = (l) => plain(l.singer ?? "");
  const lines = beat.lyrics ?? [], several = new Set(jam.beats.flatMap((b) => b.singers)).size > 1, more = $(".more", el), copy = $(".copy", el);
  const rows = lines.map((l) => {
    const row = document.createElement("button"), [at, name, text] = ["soft", "who", "words"].map((c) => { const s = document.createElement("span"); s.className = c; return s; });
    row.className = "line";
    say(row, () => t("Listen from here"), "title");
    at.textContent = clock(l.at);
    write(text, l.text, words);
    row.append(at, ...(several ? [name] : []), text);
    row.addEventListener("click", () => listen(Math.max(0, l.at - 0.15)));
    return row;
  });
  const hits = beat.hits ?? new Set(), few = hits.size ? hits.size === lines.length : lines.length <= FEW + 1;
  const sayMore = say(more, () => (unfolded.has(key) ? t("Show fewer") : t("Show all {n} lines", { n: lines.length })));
  let shown = null;
  const follow = (time) => {
    const now = time === null ? -1 : lines.findLastIndex((l) => l.at - 0.2 <= time), all = unfolded.has(key) || few;
    const first = Math.max(0, Math.min(now - 1, lines.length - FEW)), current = now >= 0 && time < lines[now].end + 0.4 ? now : -1;
    if (shown === (shown = [all, first, current].join())) return;
    let before;
    rows.forEach((row, i) => {
      row.ariaCurrent = i === current ? "true" : null;
      row.hidden = !(all || (hits.size ? hits.has(i) : i >= first && i < first + FEW));
      if (row.hidden) return;
      if (several) { // a line down from the name while it's the same singer
        const name = $(".who", row), same = !!before && lines[i].singer === before;
        name.textContent = same ? "" : whose(lines[i]);
        name.title = whose(lines[i]);
        name.classList.toggle("same", same);
      }
      before = lines[i].singer;
    });
    more.hidden = few;
    sayMore();
  };
  more.addEventListener("click", () => { unfolded.delete(key) || unfolded.add(key); show(); });
  copy.addEventListener("click", async () => {
    const text = lines.map((l, i) => (several && l.singer !== lines[i - 1]?.singer ? `${i ? "\n" : ""}${whose(l)}:\n` : "") + l.text).join("\n");
    copied = await navigator.clipboard.writeText(text).then(() => true, () => false);
    sayCopy();
    setTimeout(() => { copied = null; sayCopy(); }, 1500);
  });
  let copied = null; // for a moment: whether it worked
  const sayCopy = say(copy, () => (copied === null ? t("Copy") : copied ? t("Copied") : t("Couldn't copy")));
  const sings = sang(beat) && writes, state = $(".tools p", el);
  say(state, () => !sings ? "" : jam.lyricsState === "writing" ? t("Writing the lyrics…") : jam.lyricsState === "failed" ? t("Couldn't write the lyrics. Details are in helper.log.") : !lines.length ? t("No words heard.") : "");
  $(".lyrics", el).hidden = !lines.length && !state.textContent;
  $(".lyrics", el).classList.toggle("several", several);
  $(".lyrics", el).style.setProperty("--who", `${Math.min(12, Math.max(...lines.map((l) => whose(l).length)) + 1)}ch`);
  $(".lines", el).append(...rows);
  copy.hidden = !lines.length;
  follow(null);

  play.addEventListener("click", () => (mine() && !audio.paused ? audio.pause() : listen(selection?.[0])));
  if (mine()) { playing.show = show; show(); }

  // Click to listen from there, drag to choose a passage.
  let selection = null, from = null;
  let ready = null; // a file to send, when Chrome wants another click first
  const make = $(".make", el), again = $(".again", el), share = $(".share", el);
  const place = (e) => { const box = wave.getBoundingClientRect(); return Math.min(1, Math.max(0, (e.clientX - box.left) / box.width)) * beat.length; };
  let making = null; // the project: "new", or "old" when it only has to open
  const sayMake = say(make, () => (making ? making === "old" ? t("Opening…") : t("Making the project…") :
    selection ? t("Open {from} to {to} in Ableton", { from: clock(selection[0]), to: clock(selection[1]) }) : beat.project ? t("Open the project") : t("Open in Ableton")));
  const sayShare = say(share, () => (share.disabled ? t("Making the file…") : ready ? t("Send") : selection ? t("Share this part") : t("Share")));
  const choose = (value) => {
    if (value !== selection) ready = null;
    selection = value;
    chosen.hidden = !value;
    if (value) { chosen.style.left = `${(100 * value[0]) / beat.length}%`; chosen.style.width = `${(100 * (value[1] - value[0])) / beat.length}%`; }
    sayMake();
    again.hidden = !!value || !beat.project;
    sayShare();
  };
  wave.addEventListener("pointerdown", (e) => { if (e.button) return; from = place(e); wave.setPointerCapture(e.pointerId); });
  wave.addEventListener("pointermove", (e) => {
    if (from === null) return;
    const to = place(e);
    if (selection || Math.abs(to - from) / beat.length > 0.01) choose([Math.min(from, to), Math.max(from, to)]);
  });
  wave.addEventListener("pointerup", (e) => {
    if (from === null) return;
    const start = from, moved = Math.abs(place(e) - from) / beat.length > 0.01;
    from = null;
    if (moved) return;
    choose(null);
    listen(start);
  });
  wave.addEventListener("pointercancel", () => { from = null; });

  const linked = (node, words) => say(node, words, "link", (text) => writeWithLink(node, text, (path) => post("/open", { path })));
  const problem = (words) => { $(".problem", el).hidden = !words; linked($(".problem", el), words ?? (() => "")); };
  // A new project's name, asked in the place of the note, with the beat's already there.
  const field = $(".project", el);
  let fresh = false;
  const askName = (again) => {
    fresh = again;
    field.value = beat.suggested;
    note.hidden = !(field.hidden = false);
    field.select();
  };
  const closeName = () => { note.hidden = !(field.hidden = true); };
  field.addEventListener("keydown", (e) => {
    if (e.isComposing || e.keyCode === 229) return; // Return may be about an accent
    if (e.key === "Escape") closeName();
    if (e.key === "Enter") open(fresh, field.value);
  });
  field.addEventListener("blur", (e) => document.hasFocus() && e.relatedTarget !== make && closeName());
  const open = async (fresh, name) => {
    closeName();
    problem();
    audio.pause();
    make.disabled = again.disabled = true;
    making = beat.project && !fresh && !selection ? "old" : "new";
    sayMake();
    const answer = await post("/project", { jam: jam.id, id: beat.id, ...(selection && { start: selection[0], end: selection[1] }), ...(fresh && { again: true }), name });
    make.disabled = again.disabled = false;
    making = null;
    if (answer?.project) beat.project = true;
    else problem(() => answer?.problem ?? (answer ? t("That didn't work. Details are in helper.log.") : t("Open Ableton first, then try again.")));
    choose(selection);
  };
  // The Mac's own share menu: AirDrop, Messages, Mail… Chrome only opens it just after a click, so when the
  // file took too long, the button becomes "Send". If it's refused even then, or there's no menu: the Finder.
  const send = async ({ files, folder }, again) => {
    ready = null;
    choose(selection);
    try {
      again ||= !navigator.canShare?.({ files });
      await navigator.share({ files });
    } catch (e) {
      if (e.name === "AbortError") return; // you closed the menu
      if (again) return post("/open", { path: folder });
      ready = { files, folder };
      choose(selection);
    }
  };
  share.addEventListener("click", async () => {
    problem();
    if (ready) return send(ready, true);
    const part = selection, saved = $(".saved", el);
    saved.hidden = share.disabled = true;
    choose(part);
    const made = await post("/share", { jam: jam.id, id: beat.id, ...(part && { start: part[0], end: part[1] }) });
    const sound = made?.name && await post("/shared", { name: made.name });
    share.disabled = false;
    choose(selection);
    if (!made?.name) return problem(() => made?.problem ?? (!made ? t("Open Ableton first, then try again.") : made.error === "not found" ? t("Restart Ableton Live to finish updating jamkey.") : t("That didn't work. Details are in helper.log.")));
    saved.hidden = false;
    linked(saved, () => t("Saved in {folder}", { folder: made.folder }));
    if (selection !== part) return; // you're already on another passage
    // Chrome refuses to share "audio/mp4", the usual type of an .m4a.
    if (sound instanceof Blob) send({ files: [new File([sound], made.name, { type: "audio/x-m4a" })], folder: made.folder });
    else post("/open", { path: made.folder });
  });
  make.addEventListener("click", () => {
    if (!field.hidden) open(fresh, field.value);
    else if ((beat.project && !selection) || !beat.suggested) open(false); // nothing to name, or an older jamkey
    else askName(false);
  });
  again.addEventListener("click", () => (beat.suggested ? askName(true) : open(true)));
  choose(null);
  showUnsaved(jam, beat.id, problem);
  return el;
}
audio.addEventListener("pause", () => playing?.show());
audio.addEventListener("ended", () => playing?.show());

for (const [id, value] of [["#all", false], ["#starred", true]])
  $(id).addEventListener("click", () => {
    onlyStarred = value;
    $("#all").ariaPressed = String(!value);
    $("#starred").ariaPressed = String(value);
    if (jams) draw();
  });
addEventListener("keydown", (e) => {
  if (e.code !== "Space" || e.target.matches("input, button, select, summary") || !playing) return;
  e.preventDefault();
  audio.paused ? audio.play().then(playing.show) : audio.pause();
});

// After an update, the extension starts again (background.js), and this page with it: it says what it shows, and comes back to it. Not while you're using it.
let typed = 0, waiting = null;
addEventListener("input", () => { typed = Date.now(); }, true);
const busy = () => unsaved.size > 0 || Date.now() - typed < 5000 || (typing() && document.hasFocus()) || (playing && (playing.loading || !audio.paused)) ||
  $(".project:not([hidden]), .chosen:not([hidden]), .foot button:disabled, .danger:disabled, .wave:active, dialog[open]") !== null;
chrome.runtime.onMessage.addListener(({ order }, sender, respond) => {
  if (order !== "leave") return;
  if (!document.hasFocus() && document.activeElement?.matches(".name, .note")) document.activeElement.blur(); // saves what you typed before going elsewhere
  if (!busy()) return respond({ search: $(".search").value, starred: onlyStarred, unfolded: [...unfolded], open: [...drawn].filter(([, { el }]) => $("details", el).open).map(([id]) => id), y: scrollY });
  waiting ??= setInterval(() => {
    if (busy()) return;
    waiting = clearInterval(waiting);
    chrome.runtime.sendMessage({ path: "/look" }).catch(() => {});
  }, 1000);
  respond(null);
});
let shown = null;
try { shown = JSON.parse(decodeURIComponent(location.hash.slice(1))); } catch {} // opened by hand
if (shown) {
  history.replaceState(null, "", location.pathname);
  $(".search").value = shown.search;
  if (shown.starred) $("#starred").click();
  for (const key of shown.unfolded) unfolded.add(key);
}
languageReady.finally(load).then(() => {
  for (const id of shown?.open ?? []) if (drawn.has(id)) $("details", drawn.get(id).el).open = true;
  if (shown) setTimeout(() => scrollTo(0, shown.y), 100); // once what's unfolded is there
});
// Another jam may have ended, its lyrics be written, or Ableton opened. Not while you're typing or choosing, or a file is being made.
setInterval(() => {
  if (document.visibilityState === "visible" && !typing() && $(".chosen:not([hidden]), .foot button:disabled") === null) load();
  else if (unsaved.size) save();
}, 3000);
