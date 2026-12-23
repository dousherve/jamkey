const $ = (s, from = document) => from.querySelector(s);
const PLAY = "M4 2.2v11.6L13.5 8z", PAUSE = "M3.5 2.5h3v11h-3zM9.5 2.5h3v11h-3z";
const clock = (s) => [s / 3600, (s / 60) % 60, s % 60].map(Math.floor).map((n, i) => (i ? String(n).padStart(2, "0") : n)).join(":").replace(/^0:0?/, "");
const plain = (track) => track.replace(/^\d+\s+/, ""); // Live shows "2 LH" for the second track
const css = (name) => getComputedStyle(document.documentElement).getPropertyValue(name);

async function post(path, body = {}) {
  try {
    const r = await fetch("http://127.0.0.1:47810" + path, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
    return r.headers.get("Content-Type").startsWith("audio/") ? await r.blob() : await r.json();
  } catch {
    return null; // Ableton is closed, and the helper with it
  }
}

let jams = null, onlyStarred = false, writes = false; // writes: the helper can write lyrics, and it's on
const FEW = 4; // lines of lyrics under a beat, before you ask for all of them
const unfolded = new Set(), shapes = new Map(), drawn = new Map(); // what drawing a jam again has to keep

// One beat plays at a time.
const audio = new Audio();
let playing = null; // { jam, id } of what's loaded, and its card's functions

function message(text, button = false) {
  $("#message").hidden = !text;
  $("#message p").textContent = text;
  $("#message button").hidden = !button;
}
$("#message button").addEventListener("click", async () => {
  message("Opening Ableton… Your jams show up here when it's ready.");
  await chrome.runtime.sendMessage({ path: "/live" });
});

async function load() {
  const answer = await post("/jams");
  if (!answer?.jams) {
    const { live } = await chrome.storage.session.get("live");
    const opening = live && !live.failed && Date.now() - live.at < 90000;
    if (jams === null) message(answer ? "Restart Ableton Live to finish updating jamkey." : opening ? "Opening Ableton… Your jams show up here when it's ready." : "Open Ableton to see your jams.", !answer && !opening);
    return;
  }
  const before = writes;
  writes = !!answer.canWrite && !!answer.lyrics;
  $(".language").hidden = !answer.canWrite; // an older jamkey still running in Live, or an older macOS
  $(".language select").value = answer.lyrics ?? "";
  if (writes === before && JSON.stringify(answer.jams) === JSON.stringify(jams)) return;
  jams = answer.jams;
  draw();
}
$(".language select").addEventListener("change", async (e) => {
  await post("/settings", { lyrics: e.target.value || null });
  load();
});

// Searching. Accents, capitals and punctuation don't count, and a word can be cut short.
const folded = new Map();
function fold(text) {
  if (!folded.has(text)) {
    let out = " ";
    const from = [0]; // where each letter was in the text
    for (let i = 0; i < text.length; i++) {
      const letter = text[i].normalize("NFD").replace(/\p{M}/gu, "").toLowerCase().replace("œ", "oe").replace("æ", "ae").replace(/[^\p{L}\p{N}]/gu, " ");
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
  const about = [jam.name, beat.title, beat.author, beat.key ? keyName(beat.key) : "", beat.note].join(" ");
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
  message(wanted.length ? "" : words.length ? `Nothing found for “${$(".search").value.trim()}”${onlyStarred ? " in starred beats" : ""}.${jams.some((j) => j.lyricsState === "writing") ? " Some lyrics are still being written." : ""}`
    : onlyStarred ? "No starred beats yet. Click a star here, or on the badge while you record." : "No jams yet. Click the red dot on a beat's badge to record one.");
  // Only redraw what changed: you may be listening.
  const before = new Map(drawn);
  drawn.clear();
  $("main").replaceChildren(...wanted.map((j) => {
    const now = JSON.stringify([j, words, writes, j.beats.map((b) => b.hits && [...b.hits])]);
    const same = before.get(j.id)?.now === now ? before.get(j.id) : { now, el: drawJam(j, words) };
    drawn.set(j.id, same);
    return same.el;
  }));
}
let typing;
$(".search").addEventListener("input", () => { clearTimeout(typing); typing = setTimeout(() => jams && draw(), 100); });

function drawJam(jam, words) {
  const el = $("#jam").content.cloneNode(true).firstElementChild;
  const date = new Date(jam.start);
  const name = $(".name", el);
  name.placeholder = date.toLocaleDateString("en-GB", { weekday: "long", day: "numeric", month: "long", ...(date.getFullYear() !== new Date().getFullYear() && { year: "numeric" }) });
  name.value = jam.name;
  name.classList.toggle("hit", words.some((w) => has(jam.name, w)));
  name.addEventListener("change", () => { jam.name = name.value.trim(); keep(jam, { name: jam.name }); });
  name.addEventListener("keydown", (e) => e.key === "Enter" && name.blur());
  const singers = [...new Set(jam.beats.flatMap((b) => b.singers))].map(plain);
  $(".soft", el).textContent = [(jam.name ? name.placeholder + ", " : "") + date.toLocaleTimeString("en-GB", { hour: "2-digit", minute: "2-digit" }), clock(jam.length) + " long", singers.join(" and ")].filter(Boolean).join(" · ");
  $(".show", el).addEventListener("click", () => post("/show", { jam: jam.id }));
  // Starred first, then the ones you sang on most. The others are folded away.
  const good = (b) => b.starred || b.sung >= 3 || words.length;
  const sorted = [...jam.beats].sort((a, b) => b.starred - a.starred || b.sung - a.sung);
  $(".beats", el).replaceChildren(...sorted.filter(good).map((b) => drawBeat(jam, b, words)));
  const rest = jam.beats.filter((b) => !good(b)), fold = $("details", el);
  fold.hidden = !rest.length;
  $("summary", el).textContent = `${rest.length} beat${rest.length > 1 ? "s" : ""} without singing`;
  fold.addEventListener("toggle", () => fold.open && fold.children.length === 1 && fold.append(...rest.map((b) => drawBeat(jam, b, words))));
  return el;
}

const keep = async (jam, change) => {
  const saved = await post("/note", { jam: jam.id, ...change });
  if (saved?.id) jams = jams.map((j) => (j.id === saved.id ? saved : j));
};

function drawBeat(jam, beat, words) {
  const el = $("#beat").content.cloneNode(true).firstElementChild, key = `${jam.id} ${beat.id}`;
  write($(".title", el), $(".title", el).title = beat.title, words);
  const who = beat.singers.map(plain).join(" and ");
  const author = document.createElement("span");
  write(author, beat.author ? ` · ${beat.author}` : "", words);
  $(".soft", el).append([beat.key ? keyName(beat.key) : "Chromatic", beat.bpm && `${beat.bpm} BPM`, beat.sung >= 1 ? `${who || "Voice"} for ${clock(beat.sung)}` : ""].filter(Boolean).join(" · "), author);

  const star = $(".star", el);
  star.ariaPressed = String(beat.starred);
  star.addEventListener("click", () => {
    beat.starred = !beat.starred;
    star.ariaPressed = String(beat.starred);
    keep(jam, { id: beat.id, star: beat.starred });
  });
  const note = $(".note", el);
  note.value = beat.note;
  note.classList.toggle("hit", words.some((w) => has(beat.note, w)));
  note.addEventListener("change", () => { beat.note = note.value.trim(); keep(jam, { id: beat.id, note: beat.note }); });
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
    const bars = Math.floor(w / 3), at = (list, i) => Math.max(...list.slice(Math.floor((i * list.length) / bars), Math.max(Math.floor(((i + 1) * list.length) / bars), Math.floor((i * list.length) / bars) + 1)));
    for (let i = 0; i < bars; i++) {
      const bar = (size, color) => { const t = Math.max(2, (size / 100) * h); c.fillStyle = color; c.beginPath(); c.roundRect(i * 3, (h - t) / 2, 2, t, 1); c.fill(); };
      bar(at(shape.heard, i), css("--wave"));
      if (at(shape.sung, i)) bar(at(shape.voice, i) * 0.8, css("--green"));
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
  }).observe(el);

  // Listening.
  const play = $(".play", el);
  const mine = () => playing?.jam === jam.id && playing.id === beat.id;
  const show = () => {
    const on = mine() && !audio.paused, loaded = mine() && !playing.loading;
    $("path", play).setAttribute("d", on ? PAUSE : PLAY);
    play.ariaLabel = on ? "Pause" : "Play";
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
      if (!(blob instanceof Blob)) { playing = null; return problem(blob?.problem ?? "Open Ableton to listen to your jams."); }
      URL.revokeObjectURL(audio.src);
      audio.src = URL.createObjectURL(blob);
      playing.loading = false;
    }
    if (from !== undefined) audio.currentTime = from;
    await audio.play().catch(() => {});
    playing?.show();
  };

  // The lyrics: a few lines, which follow what you hear, or all of them.
  const lines = beat.lyrics ?? [], several = new Set(lines.map((l) => l.singer)).size > 1, more = $(".more", el), copy = $(".copy", el);
  const rows = lines.map((l) => {
    const row = document.createElement("button"), [at, name, text] = ["soft", "who", "words"].map((c) => { const s = document.createElement("span"); s.className = c; return s; });
    row.className = "line";
    row.title = "Listen from here";
    at.textContent = clock(l.at);
    write(text, l.text, words);
    row.append(at, ...(several ? [name] : []), text);
    row.addEventListener("click", () => listen(Math.max(0, l.at - 0.15)));
    return row;
  });
  const hits = beat.hits ?? new Set(), few = hits.size ? hits.size === lines.length : lines.length <= FEW + 1;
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
      if (several) $(".who", row).textContent = lines[i].singer === before ? "" : plain(lines[i].singer ?? "");
      before = lines[i].singer;
    });
    more.hidden = few;
    more.textContent = all ? "Show fewer" : `Show all ${lines.length} lines`;
  };
  more.addEventListener("click", () => { unfolded.delete(key) || unfolded.add(key); show(); });
  copy.addEventListener("click", async () => {
    const text = lines.map((l, i) => (several && l.singer !== lines[i - 1]?.singer ? `${i ? "\n" : ""}${plain(l.singer ?? "")}:\n` : "") + l.text).join("\n");
    copy.textContent = await navigator.clipboard.writeText(text).then(() => "Copied", () => "Couldn't copy");
    setTimeout(() => { copy.textContent = "Copy"; }, 1500);
  });
  const state = beat.sung < 1 || !writes ? "" : jam.lyricsState === "writing" ? "Writing the lyrics…" : jam.lyricsState === "failed" ? "Couldn't write the lyrics. Details are in helper.log." : !lines.length && beat.sung >= 3 ? "No words heard." : "";
  $(".lyrics", el).hidden = !lines.length && !state;
  $(".lyrics", el).classList.toggle("several", several);
  $(".lyrics", el).style.setProperty("--who", `${Math.min(12, Math.max(...lines.map((l) => plain(l.singer ?? "").length)) + 1)}ch`);
  $(".lines", el).append(...rows);
  $(".tools p", el).textContent = state;
  copy.hidden = !lines.length;
  follow(null);

  play.addEventListener("click", () => (mine() && !audio.paused ? audio.pause() : listen(selection?.[0])));
  if (mine()) { playing.show = show; show(); }

  // Click to listen from there, drag to choose a passage.
  let selection = null, from = null;
  let ready = null; // a file to send, when Chrome wants another click first
  const make = $(".make", el), again = $(".again", el), share = $(".share", el);
  const place = (e) => { const box = wave.getBoundingClientRect(); return Math.min(1, Math.max(0, (e.clientX - box.left) / box.width)) * beat.length; };
  const choose = (value) => {
    if (value !== selection) ready = null;
    selection = value;
    chosen.hidden = !value;
    if (value) { chosen.style.left = `${(100 * value[0]) / beat.length}%`; chosen.style.width = `${(100 * (value[1] - value[0])) / beat.length}%`; }
    make.textContent = value ? `Open ${clock(value[0])} to ${clock(value[1])} in Ableton` : beat.project ? "Open the project" : "Open in Ableton";
    again.hidden = !!value || !beat.project;
    share.textContent = share.disabled ? "Making the file…" : ready ? "Send" : value ? "Share this part" : "Share";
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

  const problem = (text) => { $(".problem", el).hidden = !text; writeWithLink($(".problem", el), text ?? "", (path) => post("/open", { path })); };
  const open = async (fresh) => {
    problem();
    audio.pause();
    make.disabled = again.disabled = true;
    make.textContent = beat.project && !fresh && !selection ? "Opening…" : "Making the project…";
    const answer = await post("/project", { jam: jam.id, id: beat.id, ...(selection && { start: selection[0], end: selection[1] }), ...(fresh && { again: true }) });
    make.disabled = again.disabled = false;
    if (answer?.project) beat.project = true;
    else problem(answer?.problem ?? (answer ? "That didn't work. Details are in helper.log." : "Open Ableton first, then try again."));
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
    if (!made?.name) return problem(made?.problem ?? (!made ? "Open Ableton first, then try again." : made.error === "not found" ? "Restart Ableton Live to finish updating jamkey." : "That didn't work. Details are in helper.log."));
    saved.hidden = false;
    writeWithLink(saved, `Saved in ${made.folder}`, (path) => post("/open", { path }));
    if (selection !== part) return; // you're already on another passage
    // Chrome refuses to share "audio/mp4", the usual type of an .m4a.
    if (sound instanceof Blob) send({ files: [new File([sound], made.name, { type: "audio/x-m4a" })], folder: made.folder });
    else post("/open", { path: made.folder });
  });
  make.addEventListener("click", () => open(false));
  again.addEventListener("click", () => open(true));
  choose(null);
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
load();
// Another jam may have ended, its lyrics be written, or Ableton opened. Not while you're typing or choosing, or a file is being made.
setInterval(() => document.visibilityState === "visible" && !document.activeElement?.matches(".name, .note") && $(".chosen:not([hidden]), .foot button:disabled") === null && load(), 3000);
