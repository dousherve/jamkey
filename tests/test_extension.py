"""The extension's real scripts, in Node, with a pretend Chrome, page, clock and helper. No internet, no browser. test_phone.py uses it for the phone page."""
import json, pathlib, shutil, subprocess, sys
ROOT = pathlib.Path(__file__).parent.parent

RIG = r"""
const fs = require("fs"), vm = require("vm"), assert = require("assert");
// An element that accepts anything. What a script looks for in it is always there: the same one for the same selector.
class El {
  constructor(tag = "div") { Object.assign(this, { tagName: tag, nodeType: 1, children: [], options: [], parts: {}, on: {}, attributes: {}, dataset: {}, hidden: false, value: "", data: "", textContent: "", className: "", clientWidth: 0, offsetWidth: 0, paused: true, readyState: 0, currentTime: 0, playbackRate: 1 });
    const names = new Set(), style = {}; this.style = { setProperty: (k, v) => { style[k] = v; }, getPropertyValue: (k) => style[k] };
    this.classList = { add: (x) => names.add(x), remove: (x) => names.delete(x), contains: (x) => names.has(x), toggle: (x, on = !names.has(x)) => (on ? names.add(x) : names.delete(x), on) }; }
  querySelector(s) { return s.includes(":not(") ? null : (this.parts[s] ??= Object.assign(new El(s), { parentNode: this })); }
  querySelectorAll() { return []; }
  get content() { return { cloneNode: () => ({ firstElementChild: new El() }) }; }
  get firstChild() { return this.children[0] ?? (this.first ??= new El()); }
  get lastChild() { return this.children.at(-1) ?? this.firstChild; }
  get isConnected() { return true; } get length() { return this.options.length; }
  add(x) { this.options.push(x); } append(...x) { this.children.push(...x); if (this.tagName === "select") this.options.push(...x); } replaceChildren(...x) { this.children = x; }
  addEventListener(type, f) { (this.on[type] ??= []).push(f); }
  fire(type, more = {}) { for (const f of this.on[type] ?? []) f({ target: this, currentTarget: this, preventDefault() { this.prevented = true; }, stopPropagation() {}, stopImmediatePropagation() {}, ...more }); }
  setAttribute(k, v) { this.attributes[k] = v; } getAttribute(k) { return this.attributes[k] ?? null; }
  attachShadow() { return Object.assign(new El(), { host: this }); }
  getBoundingClientRect() { return { left: 0, top: 0, right: 0, bottom: 0, width: 0, height: 0 }; }
  matches(s) { return this.is === s || s.split(", ").includes(this.tagName); }
  closest() { return null; } before() {} remove() {} focus() {} select() {} blur() {} showModal() { this.open = true; } close() { this.open = false; } load() {} removeAttribute(k) { delete this[k]; } getContext() { return {}; } play() { this.paused = false; return Promise.resolve(); } pause() { this.paused = true; }
}
const settle = async () => { for (let i = 0; i < 6; i++) await new Promise(setImmediate); };
// One world: a page or the service worker. answer(path, body) is the helper; it throws when it's closed.
function world(answer) {
  let now = 1.7e12, timers = [], n = 0;
  const sent = [], events = new El(), stored = { on: true }, session = {}, changes = [], heard = [], alarms = {};
  const later = (f, ms = 0, every) => { timers.push({ id: ++n, at: now + ms, f, every }); return n; };
  const drop = (id) => { timers = timers.filter((x) => x.id !== id); };
  const area = (of) => ({ get: async (k) => (typeof k === "string" ? { [k]: of[k] } : { ...k, ...of }), remove: async (k) => { delete of[k]; },
    set: async (v) => { const c = Object.fromEntries(Object.entries(v).filter(([k, x]) => of[k] !== x).map(([k, newValue]) => [k, { newValue }])); Object.assign(of, v); w.writes++; if (of === stored && Object.keys(c).length) for (const f of changes) f(c); } });
  const request = async (path, body) => { sent.push({ path, at: now, ...body }); const a = await answer(path, body ?? {}); return a === undefined ? {} : a; };
  const document = Object.assign(new El(), { nodeType: 9, visibilityState: "visible", activeElement: null, documentElement: new El("html"), body: new El("body"), hasFocus: () => true, createElement: (t) => new El(t), createTextNode: () => new El("text"), createTreeWalker: (root) => ({ currentNode: root, nextNode: () => false }) });
  class Clock extends Date { constructor(...a) { a.length ? super(...a) : super(now); } static now() { return now; } }
  class Watcher { constructor(f) { this.f = f; } observe() {} disconnect() {} }
  const w = { sent, stored, session, events, document, alarms, messages: heard, writes: 0, tabs: {}, manifest: async () => ({ json: async () => ({ version: "1.0" }) }), file: async () => ({}), rec: "",
    run: (...files) => { for (const f of files) vm.runInContext(fs.readFileSync(f, "utf8"), context, { filename: f }); return settle(); }, eval: (code) => vm.runInContext(code, context),
    of: (...paths) => sent.filter((x) => paths.includes(x.path)), forget: () => { sent.length = 0; },
    // The clock moves by itself between two timers; what they started ends first.
    wait: async (ms) => { const end = now + ms; for (await settle(); ;) { const next = timers.filter((x) => x.at <= end).sort((a, b) => a.at - b.at || a.id - b.id)[0]; if (!next) break; now = Math.max(now, next.at); if (next.every) next.at = now + next.every; else drop(next.id); next.f(); await settle(); } now = end; } };
  const reply = async (r) => { if (r instanceof Blob) return { headers: new Map([["Content-Type", "audio/wav"]]), blob: async () => r }; return { status: 200, ok: true, headers: new Map([["Content-Type", "application/json"]]), json: async () => r }; };
  const context = vm.createContext({ console, document, URL, URLSearchParams, Intl, Blob, File: class {}, TextEncoder, crypto, AbortSignal: { timeout() {} }, Date: Clock, Node: { TEXT_NODE: 3 }, NodeFilter: { SHOW_ELEMENT: 1, SHOW_TEXT: 4 }, Option: function (text, value) { return Object.assign(new El("option"), { text, value }); }, Audio: El, ResizeObserver: Watcher, IntersectionObserver: Watcher,
    setTimeout: (f, ms) => later(f, ms), setInterval: (f, ms) => later(f, ms, ms), clearTimeout: drop, clearInterval: drop, requestAnimationFrame: (f) => later(f, 16), matchMedia: () => new El(), getComputedStyle: () => ({}), innerHeight: 900, scrollBy() {}, scrollY: 0, devicePixelRatio: 1, screen: {}, localStorage: {},
    location: { pathname: "/", search: "", hash: "#secret", origin: "https://www.youtube.com", href: "https://www.youtube.com/" }, navigator: { language: "en" }, CustomEvent: class {},
    addEventListener: (t, f) => events.addEventListener(t, f), postMessage: (data) => { heard.push(data); events.fire("message", { source: vm.runInContext("globalThis", context), data }); }, importScripts: (f) => vm.runInContext(fs.readFileSync("extension/" + f, "utf8"), context),
    fetch: (url, o) => url === "manifest.json" ? w.manifest() : !o ? w.file(url) : request(new URL(url, "http://mac").pathname, JSON.parse(o.body)).then(reply),
    chrome: { i18n: { getUILanguage: () => "en" }, storage: { local: area(stored), session: area(session), onChanged: { addListener: (f) => changes.push(f) } },
      runtime: { sendMessage: ({ path, body }) => request(path, body).catch(() => ({ status: "offline" })), onMessage: { addListener: (f) => { w.message = f; } }, onStartup: { addListener() {} }, onConnect: { addListener: (f) => { w.connects = f; } }, connect: () => ({ onDisconnect: { addListener() {} } }), getURL: (x) => x, getManifest: () => ({ version: "1.0" }), getContexts: async () => [] },
      windows: { WINDOW_ID_NONE: -1, onFocusChanged: { addListener: (f) => { w.focus = f; } } },
      action: { setBadgeText: ({ text }) => { w.rec = text; }, setBadgeBackgroundColor() {}, setBadgeTextColor() {}, setIcon() {}, setTitle() {} }, commands: { onCommand: { addListener() {} } },
      alarms: { get: async (k) => alarms[k], create: (k, v) => { alarms[k] = v; }, clear: (k) => { delete alarms[k]; }, onAlarm: { addListener: (f) => { w.alarm = f; } } }, tabs: { ...Object.fromEntries(["onActivated", "onCreated", "onRemoved"].map((on) => [on, { addListener: (f) => (w.tabs[on] ??= []).push(f) }])), query: async () => [], sendMessage: async () => {} } } });
  context.window = context; w.context = context; return w;
}
// The helper, as far as the extension can tell. Live starts another one with every set: again().
function helper(more = {}) {
  let runs = 1;
  const h = { up: true, run: "run1", current: null, voices: 2, project: null, open: null, recording: null, beats: {}, ...more,
    again: () => { Object.assign(h, { up: true, run: `run${++runs}`, current: null, beats: {}, project: null, open: null, voices: 2 }); },
    status: () => ({ recording: h.recording, recordProblem: null, singers: [{ name: "Nova", armed: false }], project: h.project, open: h.open, run: h.run, current: h.current }),
    answer: (path, body) => { if (!h.up) throw Error("closed"); if (path === "/play") { h.current = body.id; h.beats[body.id] = { status: "ready", key: { root: 5, mode: "minor" }, bpm: 142.5, source: "description", voices: h.voices }; }
      return body.id && path !== "/position" ? { status: "unknown", ...h.beats[body.id], id: body.id, making: null, download: null, ...h.more?.(path, body), ...h.status() } : h.status(); } };
  return h;
}
// A YouTube tab with the badge.
const A = "a".repeat(11), B = "b".repeat(11);
async function tab(h) {
  const w = world(h.answer), made = w.document.createElement; w.document.createElement = (t) => Object.assign(made(t), { attachShadow() { const root = new El(); for (const s of ["select", ".get select"]) { root.querySelector(s).tagName = "select"; } for (let i = 0; i < 4; i++) root.querySelector(".get select").options.push(new El("option")); return Object.assign(root, { host: this }); } });
  w.video = Object.assign(w.document.querySelector("#movie_player video"), { is: "#movie_player video", readyState: 4 }); w.badge = (s) => w.eval("root").querySelector(s);
  w.does = (type) => { w.document.fire(type, { target: w.video }); return settle(); };
  w.url = (id) => Object.assign(w.context.location, id ? { pathname: "/watch", search: "?v=" + id } : { pathname: "/", search: "" });
  w.shows = (id, still) => { w.context.postMessage({ jamkey: id ? { id, title: id[0] + " type beat", author: "Me", description: "Key: F minor" } : null, still }); return settle(); };
  w.starts = async (id, t = 0) => { w.url(id); Object.assign(w.video, { paused: false, currentTime: t }); await w.shows(id); await w.does("play"); };
  await w.run("extension/lang.js", "extension/shared.js", "extension/content.js"); return w;
}
"""

def node(code, rig=True):
    """Runs a test written in JavaScript."""
    if not shutil.which("node"): return print("skipped: no node")
    p = subprocess.run(["node", "-"], input=(RIG if rig else "") + "(async () => {" + code + "\n})().then(() => process.exit(0), (e) => { console.error(e); process.exit(1); });", capture_output=True, text=True, cwd=ROOT, timeout=60)
    assert p.returncode == 0, (p.stderr or p.stdout)[:1500]

JAMS = r"""
  // The helper's jams on disk. The page must show, and the disk must get, the newest of what was typed.
  const beat = (id, more) => ({ id, title: `${id[0]} type beat`, author: "Me", key: null, bpm: 142.5, singers: [], sung: 5, stars: [], length: 60, lyrics: [], starred: false, note: "", suggested: "x", project: false, ...more });
  let up = true, full = false, slow = null, gone = false, answer = {}; const jam = { id: "jam1", start: 0, length: 60, name: "", lyricsState: null, beats: [beat(A), beat(B)] }, copy = (x) => JSON.parse(JSON.stringify(x));
  const w = world(async (path, body) => {
    const then = gone ? [] : [copy(jam)]; if (slow) await slow(path, body); if (!up) throw Error("closed");
    if (path === "/note") { if (full) return { error: "[Errno 28] No space left on device" }; const b = jam.beats.find((b) => b.id === body.id); if (b) { b.note = body.note ?? b.note; b.starred = body.star ?? b.starred; } else jam.name = body.name; return copy(jam); }
    if (path === "/delete") { if (answer.problem) return { problem: answer.problem }; gone = !body.id || jam.beats.length < 2; jam.beats = jam.beats.filter((b) => b.id !== body.id); return { deleted: true }; }
    if (path === "/audio") return new Blob(["sound"], { type: "audio/wav" });
    return path === "/jams" ? { jams: then, lyrics: "fr", canWrite: true, canDelete: true, ...answer } : {};
  });
  const card = () => w.document.querySelector("main").children[0], beats = () => card().querySelector(".beats").children, on = (id) => beats().find((x) => x.querySelector(".title").title[0] === id[0]), note = (id) => on(id).querySelector(".note"), wrong = (el) => { const p = el.querySelector(".problem"); return p.hidden ? "" : p.children.join("") || p.textContent; };
  const type = async (el, text) => { el.value = text; el.fire("change"); await settle(); }, saves = () => w.of("/note").map(({ note, name, star }) => note ?? name ?? star);
  await w.run("extension/lang.js", "extension/shared.js", "extension/jams.js"); await w.wait(100); assert.equal(beats().length, 2);
"""

def test_no_lyrics_here():
    """A Mac that can't write lyrics says why, in place of the menu. The ones brought from another Mac still show."""
    node(JAMS + r"""
      const line = () => (w.document.querySelector("#lack").hidden ? "" : w.document.querySelector("#lack").textContent), menu = () => !w.document.querySelector(".language").hidden;
      assert.equal(line(), ""); assert(menu());
      jam.beats[0].lyrics = [{ at: 1, end: 2, text: "Une ligne", singer: null }];
      for (const [lack, words] of [["mac", /macOS 26.*Everything else works/], ["tools", /command line tools.*xcode-select/], [undefined, /^$/]]) {
        answer = { canWrite: false, lack }; await w.wait(6000); assert.match(line(), words); assert(!menu());
        assert(!on(A).querySelector(".lyrics").hidden); assert.equal(on(B).querySelector(".tools p").textContent, "");
      }
    """)

def test_notes_are_never_lost():
    node(JAMS + r"""
      await type(note(A), "first"); assert.deepEqual([saves(), jam.beats[0].note, wrong(on(A))], [["first"], "first", ""]);
      up = false; await type(note(A), "the best one"); assert.match(wrong(on(A)), /^Not saved yet\. Open Ableton/); assert.equal(wrong(on(B)), "");
      await type(note(A), "the very best"); await type(card().querySelector(".name"), "Friday"); on(B).querySelector(".star").fire("click"); await settle(); assert.match(wrong(card()), /^Not saved yet/); assert.match(wrong(on(B)), /^Not saved yet/);
      let e = { prevented: false }; w.events.fire("beforeunload", { preventDefault() { e.prevented = true; } }); assert(e.prevented); // Chrome asks before closing the page
      w.eval("draw()"); assert.equal(note(A).value, "the very best"); assert.match(wrong(on(A)), /^Not saved yet/); // searching meanwhile draws it again
      await w.wait(7000); w.forget(); up = true; jam.beats[1].lyrics = []; jam.beats[0].sung = 6; await w.wait(3100); // back, with something new to draw
      assert.deepEqual([jam.beats[0].note, jam.name, jam.beats[1].starred], ["the very best", "Friday", true]);
      assert(w.sent.findIndex((x) => x.path === "/note") < w.sent.findIndex((x) => x.path === "/jams")); // before it's drawn
      assert.deepEqual([note(A).value, card().querySelector(".name").value, on(B).querySelector(".star").ariaPressed, wrong(on(A)), wrong(on(B)), wrong(card())], ["the very best", "Friday", "true", "", "", ""]);
      w.forget(); await w.wait(9000); assert.equal(w.of("/note").length, 0); // once
      w.events.fire("beforeunload", { preventDefault() { assert.fail("nothing to lose any more"); } });""")

def test_notes_typed_meanwhile():
    node(JAMS + r"""
      // Another field has the keyboard when the helper comes back: the note is saved, and nothing is drawn under your fingers.
      up = false; await type(note(A), "one"); const field = note(B); field.value = "half a wo"; w.document.activeElement = Object.assign(field, { tagName: ".note" }); up = true; jam.beats[0].sung = 9; await w.wait(3100);
      assert.equal(jam.beats[0].note, "one"); assert.equal(note(B), field); assert.equal(field.value, "half a wo"); w.document.activeElement = null; await type(field, "half a word");
      // The list was asked for before a note was typed, and answers after.
      let go; slow = (path) => path === "/jams" && new Promise((done) => { go = done; }); jam.beats[0].sung = 7; await w.wait(3100); slow = null; await type(note(A), "two"); go(); await settle(); assert.equal(note(A).value, "two"); await w.wait(3100); assert.equal(note(A).value, "two");
      // You started typing while it was on its way.
      slow = (path) => path === "/jams" && new Promise((done) => { go = done; }); jam.beats[0].sung = 8; await w.wait(3100); const f = note(B); f.value = "going on"; w.document.activeElement = Object.assign(f, { tagName: ".note" }); go(); slow = null; await settle(); assert.equal(note(B), f); w.document.activeElement = null;
      // A newer text while the older one is being saved: it goes after, and wins.
      const release = []; slow = (path) => path === "/note" && new Promise((done) => release.push(done)); await type(note(A), "old"); await type(note(A), "new"); assert.equal(release.length, 1); release.shift()(); await settle(); release.shift()(); await settle(); slow = null;
      assert.equal(jam.beats[0].note, "new"); assert.equal(saves().at(-1), "new"); await w.wait(3100); assert.equal(note(A).value, "new");""")

def test_notes_and_a_full_disk():
    node(JAMS + r"""
      slow = (path) => { if (path === "/note") throw Error("closed just then"); }; await type(note(A), "kept"); assert.match(wrong(on(A)), /^Not saved yet/); slow = null; await w.wait(3100); assert.equal(jam.beats[0].note, "kept"); assert.equal(wrong(on(A)), "");""")
    node(JAMS + r"""
      full = true; await type(note(A), "kept"); await type(note(B), "too"); assert.match(wrong(on(A)), /helper\.log/); assert.match(wrong(on(B)), /helper\.log/); w.eval("draw()"); assert.equal(note(A).value, "kept"); full = false; await w.wait(3100); assert.deepEqual(jam.beats.map((b) => b.note), ["kept", "too"]); assert.equal(wrong(on(A)), "");""")

def test_folding():
    node(JAMS + r"""
      const others = ["jam2", "jam3"].map((id) => ({ ...copy(jam), id, beats: [beat(A)] })); answer = { get jams() { return [copy(jam), ...others]; } }; await w.wait(3100);
      const all = () => w.document.querySelector("main").children, arrow = (i) => all()[i].querySelector(".arrow"), shut = () => all().map((el) => Number(el.classList.contains("shut"))).join(""), click = async (i, more) => { arrow(i).fire("click", more); await settle(); }, about = (i) => all()[i].querySelector(".soft").textContent;
      assert.deepEqual([shut(), arrow(0).ariaExpanded, arrow(0).title], ["000", "true", "Fold (Option-click: all jams)"]); assert(!about(0).includes("beats"));
      on(A).querySelector(".play").fire("click"); await settle(); await click(0); assert(w.eval("!audio.paused")); // it goes on
      assert.deepEqual([shut(), arrow(0).ariaExpanded, arrow(0).title, w.stored.foldedJams], ["100", "false", "Unfold (Option-click: all jams)", ["jam1"]]); assert.match(about(0), /1\smin long · 2 beats$/); await click(1); assert.match(about(1), / · 1 beat$/); await click(1);
      jam.beats[0].sung = 9; const before = card(); await w.wait(3100); assert.notEqual(card(), before); assert.equal(shut(), "100"); // drawn again
      // Searching and Starred open them all, and nothing is forgotten.
      const search = async (words) => { w.document.querySelector(".search").value = words; w.document.querySelector(".search").fire("input"); await w.wait(200); };
      await search("a type"); assert.deepEqual([shut(), arrow(0).hidden, about(0).includes("beats")], ["000", true, false]); await search(""); assert.deepEqual([shut(), arrow(0).hidden], ["100", false]);
      for (const j of [jam, ...others]) for (const b of j.beats) b.starred = true; await w.wait(3100); const el = card(); w.document.querySelector("#starred").fire("click"); await settle(); assert.equal(shut(), "000"); assert.equal(card(), el); w.document.querySelector("#all").fire("click"); await settle(); assert.equal(shut(), "100");
      // Option-click: all of them, as the one you clicked.
      await click(1, { altKey: true }); assert.equal(shut(), "111"); await click(2); assert.equal(shut(), "110"); await click(2, { altKey: true }); assert.equal(shut(), "111"); await click(0, { altKey: true }); assert.equal(shut(), "000");
      // The same page in another tab. And a jam that's gone is forgotten, but not when none can be read.
      await w.context.chrome.storage.local.set({ foldedJams: ["jam2", "jam3"] }); assert.equal(shut(), "011"); const list = others.splice(1); await w.wait(3100); assert.deepEqual(w.stored.foldedJams, ["jam2"]);
      answer = { jams: [] }; await w.wait(3100); assert.equal(all().length, 0); assert.deepEqual(w.stored.foldedJams, ["jam2"]); answer = { jams: [copy(jam), ...others, ...list] }; await w.wait(3100); assert.equal(shut(), "010");
      // The page opened again, once Chrome has said what was folded.
      const again = world(async (path) => (path === "/jams" ? { jams: answer.jams } : {})); again.stored.foldedJams = ["jam1"]; await again.run("extension/lang.js", "extension/shared.js", "extension/jams.js"); await again.wait(100); assert.deepEqual(again.document.querySelector("main").children.map((x) => x.classList.contains("shut")), [true, false, false]);""")

def test_a_short_singing():
    """One rule: somebody sang from a second on, or if there are lyrics. Only the others are "without singing", but for a star or a note."""
    node(JAMS + r"""
      const C = "c".repeat(11), fold = () => card().querySelector("details"), under = () => (fold().hidden ? "" : card().querySelector("summary").textContent), shown = () => beats().map((el) => el.querySelector(".title").title[0]).join(""), says = (id) => on(id).querySelector(".soft").children[0].data, state = (id) => on(id).querySelector(".tools p").textContent;
      const line = { at: 1, end: 2, text: "Une ligne", singer: "2 Nova" }, none = { sung: 0, singers: [], lyrics: [], starred: false, note: "" }, set = async (more) => { Object.assign(jam.beats[1], none, more); await w.wait(3100); };
      for (const [more, about] of [[{ sung: 2, singers: ["2 Nova"], lyrics: [line] }, /Nova for 2\u00a0s$/], [{ sung: 1, singers: ["2 Nova"] }, /Nova for 1\u00a0s$/], [{ sung: 0.6, singers: ["2 Nova"], lyrics: [line] }, /BPM · Nova$/], [{ lyrics: [{ ...line, singer: "" }] }, /BPM$/], [{ starred: true }, /BPM$/], [{ note: "for later" }, /BPM$/]]) {
        await set(more); assert.deepEqual([shown().length, under()], [2, ""], JSON.stringify(more)); assert.match(says(B), about); await set({ sung: 0.9 }); assert.deepEqual([shown(), under()], ["a", "1 beat without singing"]);
      }
      // The lyrics say how they're doing from then on too.
      jam.lyricsState = "writing"; await set({ sung: 1, singers: ["2 Nova"] }); assert.equal(state(B), "Writing the lyrics…"); jam.lyricsState = null; await w.wait(3100); assert.equal(state(B), "No words heard."); jam.lyricsState = "writing";
      // Its lyrics are written later: it comes out by itself, and what's open stays so.
      jam.beats.push(beat(C, none)); await set({ sung: 0.9 }); assert.equal(under(), "2 beats without singing"); fold().open = true; fold().fire("toggle"); jam.lyricsState = null; await set({ sung: 0.9, lyrics: [line] }); assert.deepEqual([shown(), under(), fold().open], ["ab", "1 beat without singing", true]);
      await w.context.chrome.storage.local.set({ lang: "fr" }); await settle(); await set({ sung: 2, singers: ["2 Nova"], lyrics: [line] }); assert.match(says(B), /Nova pendant 2\u00a0s$/); assert.equal(under(), "1 prod sans voix"); await set({}); assert.equal(under(), "2 prods sans voix");""")

def test_the_page_stays_still():
    """A beat that comes out above what you're looking at doesn't push it down."""
    node(JAMS + r"""
      const by = [], place = (el, key, top) => ({ dataset: { key }, getBoundingClientRect: () => ({ top, bottom: top + 100, height: 100 }) }); let list = []; w.context.scrollBy = (x, y) => by.push(y); w.document.querySelectorAll = () => list;
      const redraw = async (then) => { const read = w.document.querySelector("main").replaceChildren; w.document.querySelector("main").replaceChildren = function (...x) { read.apply(this, x); list = then; }; jam.beats[0].sung++; await w.wait(3100); w.document.querySelector("main").replaceChildren = read; };
      const was = () => { list = [place(0, "jam1", -300), place(0, "jam1 b", -40), place(0, "jam1 c", 80)]; };
      was(); w.context.scrollY = 500; await redraw([place(0, "jam1", -300), place(0, "jam1 a", -40), place(0, "jam1 b", 210), place(0, "jam1 c", 330)]); assert.deepEqual(by, [250]);
      was(); w.context.scrollY = 0; await redraw([place(0, "jam1 b", 210)]); assert.deepEqual(by, [250]); // at the top, what's new shows
      was(); w.context.scrollY = 500; await redraw([place(0, "jam1 c", 0)]); assert.deepEqual(by, [250]); // deleted meanwhile
    """)

DELETING = JAMS + r"""
  const box = w.document.querySelector("#delete"), press = async (s) => { box.querySelector(s).fire("click"); await settle(); }, bin = async (el) => { el.querySelector(".bin").fire("click"); await settle(); }, says = (s) => box.querySelector(s).textContent, all = () => w.document.querySelector("main").children;
"""

def test_deleting():
    node(DELETING + r"""
      // Nothing without a yes, and it says what goes.
      await bin(on(A)); assert(box.open); assert.equal(says("h2"), "Delete “a type beat”?"); assert.match(says(".what"), /over this beat \(1\smin in all\).*copy goes to the Trash first/); await press(".cancel"); assert(!box.open); assert.equal(w.of("/delete").length, 0);
      await bin(card()); assert.match(says(".what"), /^The whole jam goes to the Trash/); await press(".cancel");
      // A beat that plays, with a note that isn't saved: both go, and nothing brings them back.
      on(A).querySelector(".play").fire("click"); await settle(); assert(w.eval("!audio.paused && !!audio.src")); up = false; await type(note(A), "lost with it"); await type(note(B), "stays"); up = true;
      await bin(on(A)); await press(".danger"); assert.deepEqual(w.of("/delete").map(({ jam, id }) => [jam, id]), [["jam1", A]]); assert(!box.open); assert.deepEqual([beats().length, on(A)], [1, undefined]); assert(w.eval("audio.paused && !audio.src && !playing"));
      await w.wait(7000); assert.deepEqual(saves().slice(-1), ["stays"]); assert.equal(jam.beats[0].note, "stays"); assert(!saves().slice(2).includes("lost with it"));
      // The last one: the whole jam.
      await bin(on(B)); assert.match(says(".what"), /^It's the last beat of this jam, so the whole jam goes/); await press(".danger"); assert.equal(all().length, 0); await w.wait(4000); assert.equal(all().length, 0); assert.match(w.document.querySelector("#message p").textContent, /^No jams yet/);""")
    node(DELETING + r"""
      // A search shows one of its two beats: it isn't the last one. And the whole jam goes in one click too.
      w.document.querySelector(".search").value = "a type"; w.eval("draw()"); assert.equal(beats().length, 1); await bin(on(A)); assert.match(says(".what"), /^Everything recorded over this beat/); await press(".cancel");
      await bin(card()); await press(".danger"); assert.equal(w.of("/delete")[0].id, null); assert.equal(all().length, 0);""")

def test_deleting_and_older_answers():
    node(DELETING + r"""
      // The list was asked for before, and answers after. So does a note.
      let go; slow = (path) => path === "/jams" && new Promise((done) => { go = done; }); jam.beats[1].sung = 7; await w.wait(3100); slow = null; await bin(on(A)); await press(".danger"); assert.equal(beats().length, 1); go(); await settle(); assert.equal(beats().length, 1); await w.wait(3100); assert.equal(beats().length, 1);""")
    node(DELETING + r"""
      // A star that's on its way is let through first, and what the helper says of it doesn't bring the beat back.
      let go; slow = (path) => path === "/note" && new Promise((done) => { go = done; }); on(A).querySelector(".star").fire("click"); await settle(); await bin(on(A)); await press(".danger"); assert.equal(w.of("/delete").length, 0); assert.equal(says(".danger"), "Deleting…"); assert(box.querySelector(".cancel").disabled);
      slow = null; go(); await settle(); assert.equal(w.of("/delete").length, 1); assert.equal(says(".danger"), "Delete"); assert.deepEqual([beats().length, box.open], [1, false]);""")

def test_deleting_that_fails():
    node(DELETING + r"""
      const wrongs = async (words) => { await press(".danger"); assert.match(says(".problem"), words); assert(!box.querySelector(".problem").hidden && box.open && !box.querySelector(".danger").disabled); assert.equal(beats().length, 2); };
      await bin(on(A)); answer = { problem: "This jam is being recorded. Stop it first." }; await wrongs(/^This jam is being recorded/); up = false; await wrongs(/^Open Ableton first/); up = true; answer = {};
      await press(".cancel"); await bin(on(B)); assert(box.querySelector(".problem").hidden); await press(".cancel");
      // An older helper is still running in Live: nothing is asked of it.
      w.forget(); answer = { canDelete: undefined }; await w.wait(3100); await bin(on(A)); await wrongs(/^Restart Ableton Live/); assert.equal(w.of("/delete").length, 0);""")

def test_searching_notes():
    node(JAMS + r"""
      const key = (root, note) => ({ root, mode: "minor", ...(note && { note }) }), all = { "F#": key(6), "F": key(5), "G#": key(8), "G": key(7), "Bb": key(10, "Bb"), "B": key(11) };
      jam.beats = Object.entries(all).map(([n, key], i) => beat(String.fromCharCode(99 + i).repeat(11), { title: `Beat ${i}`, author: "", key, suggested: n })); await w.wait(3100);
      const found = async (words) => { w.document.querySelector(".search").value = words; w.document.querySelector(".search").fire("input"); await w.wait(200); return card() ? beats().map((el) => Object.keys(all)[el.querySelector(".title").title.at(-1)]).sort().join() : ""; };
      for (const [words, want] of Object.entries({ "F#": "F#", "F♯": "F#", "F# minor": "F#", "f#m": "F#", "Fa# mineur": "F#", "Sol♯": "G#", "Sol♯ mineur": "G#", "sol#": "G#", "Sol♯m": "G#", "Bb": "Bb", "B♭": "Bb", "Si♭": "Bb", "B♭ minor": "Bb", "sib mineur": "Bb" })) assert.equal(await found(words), want, words);
      // In a title too, and the letters marked are the right ones.
      const marks = (text, words) => { const el = new El(); w.eval("write")(el, text, w.eval("fold")(words).plain.split(" ").filter(Boolean)); assert.equal(el.children.map((x) => x.textContent).join(""), text); return el.children.filter((x) => x.tagName === "mark").map((x) => x.textContent); };
      assert.deepEqual(marks("Cœur F♯m dark, f# too", "f# dark"), ["F♯", "dark", "f#"]); assert.deepEqual(marks("Étude in B♭ minor", "bb etude"), ["Étude", "B♭"]); assert.deepEqual(marks("Hit #love #1", "love 1"), ["love", "1"]); assert.deepEqual(marks("F♯ Minor", "minor"), ["Minor"]);""")

def test_an_old_bpm_is_found_again():
    node(r"""
      const h = helper(), w = await tab(h), bpm = () => w.badge(".bpm").textContent; let b = { bpm: 103, bpmGuess: true, checking: true }; h.more = () => b;
      await w.starts(A); assert.equal(bpm(), "~103 BPM"); await w.wait(2000); assert.ok(w.of("/beat").length); b = { bpm: 107, bpmGuess: true, checking: false };
      await w.wait(1000); assert.equal(bpm(), "~107 BPM"); w.forget(); await w.wait(20000); assert.equal(w.of("/beat").length, 0);""")

def test_a_slip_of_the_producer():
    node(r"""
      const h = helper(), w = await tab(h), says = () => [w.badge(".bpm").textContent, w.badge(".note").written]; let b = { bpm: 189, checking: true }; h.more = () => b;
      await w.starts(A); assert.deepEqual(says(), ["189 BPM", ""]); b = { bpm: 89, bpmWritten: 189, checking: false }; await w.wait(1000); assert.deepEqual(says(), ["89 BPM", "The video says 189 BPM. jamkey hears 89 and trusts itself."]);
      assert.match(w.badge(".badge").title, /^89 BPM · The video says 189 BPM/);""")

def test_a_new_set_gets_the_key():
    node(r"""
      const h = helper(), w = await tab(h); await w.starts(A); assert.equal(h.current, A); assert.equal(w.badge(".bpm").textContent, "142.5 BPM");
      w.forget(); await w.wait(20000); assert.equal(w.of("/play").length, 0);
      h.again(); await w.wait(30000); assert.equal(w.of("/play").length, 1); assert.equal(h.current, A); // once
      w.forget(); w.document.visibilityState = "hidden"; h.again(); await w.wait(30000); assert.equal(w.of("/play").length, 1); // Live covers Chrome
      // The tab asks while Live is between two sets: still once.
      w.forget(); h.up = false; h.recording = null; await w.wait(6000); h.again(); await w.wait(30000); assert.equal(w.of("/play").length, 1);
      // From a project that was open to a new set, as the README says.
      h.project = "Song"; h.voices = 0; await w.does("play"); w.forget(); await w.wait(20000); assert.equal(w.of("/play").length, 0); assert.match(w.badge(".note").written, /^“Song” is open in Ableton/); h.project = "Long ".repeat(20); await w.wait(3000); assert.equal(w.badge(".note").written, "“" + "Long ".repeat(8).trim() + "…” is open in Ableton: its key stays");
      h.again(); await w.wait(3000); assert.equal(w.of("/play").length, 1); assert.equal(h.current, A); assert.equal(w.badge(".note").written, "");
      w.stored.on = false; w.eval("turn(false)"); w.forget(); h.again(); await w.wait(20000); assert.equal(w.of("/play").length, 0); // turned off""")

def test_live_is_closed():
    """The badge says it by itself, and comes back by itself. Between two sets, it says nothing."""
    node(r"""
      for (const seen of ["playing", "paused", "hidden"]) {
        const h = helper(), w = await tab(h), says = () => w.badge(".note").written; await w.starts(A); await w.wait(9000); assert.equal(says(), ""); assert(w.badge(".live").hidden);
        if (seen === "paused") w.video.paused = true; if (seen === "hidden") w.document.visibilityState = "hidden"; // Live covers Chrome
        h.up = false; await w.wait(1500); h.again(); await w.wait(9000); assert.equal(says(), ""); assert(w.badge(".live").hidden);
        h.up = false; await w.wait(6000); assert.equal(says(), "jamkey needs Ableton", seen); assert(!w.badge(".live").hidden && w.badge(".jam").hidden && w.badge(".get").hidden);
        await w.wait(60000); assert.equal(says(), "jamkey needs Ableton"); h.again(); await w.wait(5000); assert.equal(says(), ""); assert(w.badge(".live").hidden && !w.badge(".jam").hidden); assert.equal(h.current, A);
      }""")

def test_closed_after_a_project():
    node(r"""
      const more = { making: null }, h = helper({ more: () => ({ ...more }) }), w = await tab(h), says = () => w.badge(".note").written; await w.starts(A);
      more.making = { state: "opening" }; w.eval('obey({ order: "look" })'); await w.wait(2000); h.up = false; await w.wait(6000); assert.equal(says(), "Opening Ableton…"); // a big project
      more.making = null; h.again(); h.project = "Dark"; await w.wait(6000); h.up = false; await w.wait(6000); assert.equal(says(), "jamkey needs Ableton"); // it was open, and you quit""")

def test_only_the_tab_that_was_followed():
    node(r"""
      // Two windows side by side: B plays, A is paused.
      const h = helper(), a = await tab(h), b = await tab(h); await a.starts(A); a.video.paused = true; await b.starts(B); await a.wait(2100); await b.wait(2100); a.forget(); b.forget();
      h.again(); await a.wait(10000); assert.equal(a.of("/play").length, 0); assert.equal(h.current, null); await b.wait(10000); await a.wait(10000); assert.deepEqual([a.of("/play").length, b.of("/play").length, h.current], [0, 1, B]);
      // The same while recording, when each tab says where its video is, and finds the helper closed.
      h.recording = 1.7e12; await a.wait(5100); await b.wait(5100); a.forget(); b.forget(); h.up = false; await a.wait(5100); assert.equal(a.of("/play").length, 0); await b.wait(5100); assert(b.of("/play").length); h.again(); h.recording = 1.7e12; await b.wait(5000); await a.wait(10000); assert.equal(a.of("/play").length, 0); assert.equal(h.current, B);""")

def test_a_key_picked_after_a_restart():
    node(r"""
      const h = helper(), w = await tab(h); await w.starts(A); h.again(); w.forget(); w.badge("select").value = "minor:3"; w.badge("select").fire("change"); await settle();
      const [c] = w.of("/choose"); assert.deepEqual([c.root, c.mode, c.title, c.description, c.author], [3, "minor", "a type beat", "Key: F minor", "Me"]); await w.wait(20000); assert.equal(w.of("/play").length, 1);""")

def test_retries():
    node(r"""
      const h = helper({ voices: 0 }), w = await tab(h); await w.starts(A); w.forget(); await w.wait(12100); assert.equal(w.of("/play").length, 3); // no AutoTune yet
      h.voices = 2; await w.wait(4100); w.forget(); await w.wait(20000); assert.equal(w.of("/play").length, 0);
      Object.assign(h, { voices: 0, project: "Song" }); await w.does("play"); w.forget(); await w.wait(40000); assert.equal(w.of("/play").length, 0); assert(w.of("/status").length); // a saved set
      h.voices = null; h.project = null; await w.does("play"); w.forget(); await w.wait(8100); assert.equal(w.of("/play").length, 2); // Live is still loading""")

def test_the_log_follows_the_beat():
    node(r"""
      const h = helper({ recording: 1.7e12 }), w = await tab(h), log = () => w.of("/position").map((x) => [x.id[0], x.playing]); await w.starts(A, 30); await w.wait(5100); w.forget();
      // On to B: A stops when its video goes, and B starts the moment page.js knows it, though its video began before.
      w.url(B); Object.assign(w.video, { readyState: 0 }); await w.does("emptied"); assert.deepEqual(log(), [["a", false]]); w.forget();
      Object.assign(w.video, { readyState: 4, currentTime: 0.2 }); await w.does("playing"); assert.deepEqual(log(), []); // still unknown: not A's
      await w.shows(B); assert.deepEqual(log().at(-1), ["b", true]); assert(!log().some(([id, on]) => id === "a" && on)); assert.equal(w.of("/position").at(-1).t, 0.2);
      // An ad: the beat stops, then goes on, at once.
      const player = w.document.querySelector("#movie_player").classList; w.forget(); player.add("ad-showing"); w.context.postMessage({ jamkeyAd: true }); await settle(); player.remove("ad-showing"); w.context.postMessage({ jamkeyAd: false }); await settle(); assert.deepEqual(log(), [["b", false], ["b", true]]);
      // Home, with the small player: it goes on, and a new set gets its key.
      w.forget(); w.url(null); await w.shows(null, true); await w.wait(15000); assert(log().length >= 4 && log().every(([id, on]) => id === "b" && on), log()); assert(w.badge(".badge").hidden); w.forget(); h.again(); h.recording = 1.7e12; await w.wait(9000); assert.equal(w.of("/play").length, 1); assert.equal(h.current, B); assert(w.badge(".badge").hidden);
      w.forget(); w.video.paused = true; await w.does("pause"); assert.deepEqual(log(), [["b", false]]); w.forget(); await w.does("visibilitychange"); assert.equal(w.of("/play").length, 0); // paused at home: another tab may have its beat
      w.video.paused = false; await w.does("playing"); w.forget(); await w.shows(null, false); assert.deepEqual(log(), [["b", false]]); w.forget(); await w.wait(20000); assert.deepEqual(log(), []); // closed: said at once, and once
      // Home without it.
      await w.starts(A); w.forget(); w.url(null); w.document.parts = { "#movie_player": w.document.parts["#movie_player"] }; const q = w.document.querySelector; w.document.querySelector = function (s) { return s === "#movie_player video" ? null : q.call(this, s); }; await w.shows(null, false); assert.deepEqual(log(), [["a", false]]);""")

def test_what_the_page_says():
    node(r"""
      const w = world(() => ({})), player = w.document.querySelector("#movie_player"), next = w.document.querySelector("#movie_player .ytp-next-button"), said = (k) => w.messages.filter((m) => k in m).map((m) => m[k]?.id ?? m[k] ?? (m.still ? "still" : null)); w.document.getElementById = () => (gone ? null : player);
      let id = A, gone = false; player.getPlayerResponse = () => ({ videoDetails: { videoId: id, title: "x" } }); const go = (v) => Object.assign(w.context.location, v ? { pathname: "/watch", search: "?v=" + v } : { pathname: "/", search: "" });
      go(A); await w.run("extension/page.js"); await w.wait(400); go(null); await w.wait(1000); assert.deepEqual(said("jamkey"), [A, "still"]); go(A); await w.wait(400); go(null); await w.wait(400); id = B; await w.wait(1000); assert.deepEqual(said("jamkey").slice(2), [A, "still", null]);
      id = A; await w.wait(1000); assert.equal(said("jamkey").length, 5); go(A); await w.wait(400); go(null); await w.wait(400); gone = true; await w.wait(1000); assert.deepEqual(said("jamkey").slice(5), [A, "still", null]);
      // Up next: its title may come after its link.
      next.attributes.href = "/watch?v=" + B; await w.wait(400); next.dataset.tooltipText = "Next one"; await w.wait(1000); assert.deepEqual(w.messages.filter((m) => m.jamkeyNext).map((m) => m.jamkeyNext), [{ id: B, title: "" }, { id: B, title: "Next one" }]);""")

def test_a_download_cut_short():
    node(r"""
      let state = { state: "downloading" }; const h = helper(), w = await tab(h), menu = w.badge(".get select"), get = async () => { menu.value = "/download"; menu.fire("change"); await w.wait(1500); }; await w.starts(A); h.more = () => ({ download: state });
      await get(); h.up = false; await w.wait(1000); assert.match(w.badge(".note").written, /^The download was cut short/); w.forget(); h.again(); state = null; await w.wait(9000); assert.equal(w.of("/download").length, 0); // said, not asked again
      state = { state: "downloading" }; await w.wait(9000); await get(); h.again(); state = null; await w.wait(1000); assert.match(w.badge(".note").written, /^The download was cut short/); // the next helper was already there
      await w.wait(20000); state = { state: "downloading" }; await get(); state = { state: "saved", folder: "~/Prods" }; await w.wait(1000); assert.equal(w.badge(".note").written, "The beat is in ~/Prods");""")

def test_the_checkmark():
    """Once the beat is here, whoever asked for it: this page, a phone, or the page before it was reloaded."""
    node(r"""
      const more = { download: null, making: null, made: false }, h = helper({ more: () => ({ ...more }) }), w = await tab(h), get = w.badge(".get"), menu = w.badge(".get select");
      const icon = () => ({ M: "arrow", m: "check" })[get.querySelector("path").getAttribute("d")[0]] + (get.classList.contains("wait") ? ", blinking" : ""), alone = () => menu.options[3].text;
      await w.starts(A); assert.deepEqual([icon(), alone(), get.title], ["arrow", "Download the beat", "Get this beat"]);
      more.download = { state: "downloading" }; menu.value = "/download"; menu.fire("change"); await w.wait(1500); assert.equal(icon(), "arrow, blinking"); // from here
      more.download = { state: "saved", folder: "~/Prods" }; await w.wait(1000); assert.deepEqual([icon(), alone(), get.title], ["check", "Beat downloaded", "Beat downloaded"]);
      more.download = null; await w.starts(B); assert.equal(icon(), "arrow"); // another beat
      more.download = { state: "downloading" }; w.eval('obey({ order: "look" })'); await settle(); assert.deepEqual([icon(), get.title], ["arrow, blinking", "Downloading the beat…"]); // from a phone
      more.download = { state: "saved", folder: "~/Prods" }; await w.wait(1100); assert.equal(icon(), "check"); w.forget(); await w.wait(20000); assert.equal(w.of("/beat").length, 0); // and that's it
      more.download = null; more.making = { state: "making" }; await w.starts(A); assert.equal(icon(), "arrow, blinking"); more.making = null; more.made = true; await w.wait(1100); assert.deepEqual([icon(), get.title], ["check", "Get this beat"]); // a project
      more.made = false; more.download = { state: "downloading" }; await w.starts(B); more.download = { state: "failed", problem: "No" }; await w.wait(1100); assert.equal(icon(), "arrow");""")

def test_an_open_menu_is_left_alone():
    """Chrome closes a menu and opens it again as soon as its words are written, even the same ones."""
    node(r"""
      const more = { made: false }, w = await tab(helper({ more: () => ({ ...more }) })), menu = w.badge(".get select"); await w.starts(A); let written = 0, words = menu.options[1].text;
      for (const o of menu.options) { let text = o.text; Object.defineProperty(o, "text", { get: () => text, set: (x) => { text = x; written++; } }); }
      menu.is = ":open"; more.made = true; w.eval('obey({ order: "look" })'); await w.wait(5000); assert.deepEqual([written, menu.options[1].text], [0, words]);
      menu.is = null; await w.wait(2100); assert.equal(menu.options[1].text, "Open the project");""")

def test_it_pauses_when_the_project_is_ready():
    node(r"""
      const h = helper(), w = await tab(h), paused = () => w.video.paused; await w.starts(A); await w.wait(60000); assert(!paused()); // Live asks whether to save: the old set is still there, and so is its helper
      h.up = false; await w.wait(5000); h.again(); h.project = "Dark"; await w.wait(10000); assert(!paused()); // opened, but the beat isn't in it yet
      h.open = A; await w.wait(2100); assert(paused()); w.video.paused = false; await w.does("play"); await w.wait(30000); assert(!paused()); // once: you may play it again
      await w.starts(B); await w.wait(5000); await w.starts(A); await w.wait(5000); assert(!paused()); // or come back to it
      h.again(); h.project = "Dark 2"; await w.wait(3000); h.open = A; await w.wait(2100); assert(paused()); // a new one, from the same beat
      await w.starts(B); h.again(); h.project = "Dark"; h.open = A; await w.wait(9000); assert(!paused()); // you went on to another beat
      const late = await tab(h); await late.starts(A); await late.wait(9000); assert(!late.video.paused); // a page opened after the project
      h.again(); h.open = B; h.recording = 5; await w.wait(9000); assert(!paused()); h.recording = null; await w.wait(9000); assert(!paused());""")

def test_rec_in_the_toolbar():
    node(r"""
      const h = helper({ recording: 1.7e12 }), w = world((path, body) => (path === "/player" ? {} : path === "/make" ? { problem: "Another project is being made." } : path === "/orders" ? (h.up ? { on: false } : Promise.reject()) : h.answer(path, body)));
      const says = async (path) => { w.message({ path, body: { id: A } }, { tab: { id: 1 } }, () => {}); await settle(); return w.rec; }; await w.run("extension/background.js");
      assert.equal(w.rec, "REC"); assert.equal(await says("/player"), "REC"); assert.equal(await says("/make"), "REC"); assert(w.alarms.recording); h.recording = null; assert.equal(await says("/status"), ""); h.recording = 1; await says("/status"); h.up = false; assert.equal(await says("/status"), "");
      assert(w.alarms.recording); h.again(); h.recording = 1; w.alarm(); await settle(); assert.equal(w.rec, "REC"); h.recording = null; w.alarm(); await settle(); assert.equal(w.rec, ""); assert(!w.alarms.recording); // Live had only opened another set""")

UPDATE = r"""
  // Chrome runs 1.0, and disk is what the installer has put there. pages: what each open Jams page answers, by its tab.
  const h = helper(), w = world(h.answer), { runtime, tabs } = w.context.chrome; let disk = "1.0", missing = null, popup = [], pages = {}, starts = 0, went = []; const JAMS = "jams.html", shows = { search: "é", y: 40 };
  w.manifest = async () => { if (!disk) throw Error("being replaced"); return { json: async () => ({ version: disk, background: { service_worker: "background.js" }, action: { default_popup: "popup.html" }, content_scripts: [{ js: ["content.js"] }] }) }; };
  w.file = async (path) => { if (path === missing) throw Error("not there"); };
  Object.assign(runtime, { reload: () => { starts++; }, getContexts: async ({ contextTypes: [type] }) => (type === "POPUP" ? popup : Object.keys(pages).map((tab) => ({ tabId: +tab }))) });
  tabs.sendMessage = async (tab, { order }) => { assert.equal(order, "leave"); if (!(tab in pages)) throw Error("gone"); return typeof pages[tab] === "function" ? pages[tab]() : pages[tab]; };
  tabs.update = async (tab, { url }) => { went.push([tab, url]); if (url === "chrome://newtab/") delete pages[tab]; else pages[tab] = shows; };
  const happens = (on) => { for (const f of w.tabs[on]) f(1); }, started = async (ms = 11000) => { await w.wait(ms); const n = starts; starts = 0; return n; };
  await w.run("extension/background.js"); await w.wait(11000); w.forget();
"""

def test_starts_again_after_an_update():
    """Chrome runs the files from before until the extension starts again. Never during a jam, nor when we can't know, nor under the popup."""
    node(UPDATE + r"""
      happens("onActivated"); w.focus(3); assert.equal(await started(), 0); assert.equal(w.sent.length, 0); // nothing new: the helper isn't asked
      disk = "1.1"; assert.equal(await started(60000), 0); assert.equal(w.sent.length, 0); w.focus(-1); assert.equal(await started(), 0); // and nothing looks by itself
      const again = async () => { delete w.stored.tried; await w.wait(11000); };
      for (const on of ["onActivated", "onCreated", "onRemoved"]) { happens(on); assert.equal(await started(), 1, on); await again(); }
      w.focus(3); assert.equal(await started(), 1); await again(); w.message({ path: "/status" }, {}, () => {}); assert.equal(await started(), 1); await again();
      const stays = async (why) => { happens("onActivated"); assert.equal(await started(), 0, why); assert.equal(w.stored.tried, undefined, why); };
      h.recording = 1.7e12; await stays("recording"); h.recording = null; h.up = false; await stays("closed, or another set: it may be recording"); h.up = true; disk = null; await stays("being replaced"); disk = "1.1"; missing = "content.js"; await stays("half there"); missing = null;
      let closes; popup = [{}]; w.connects({ onDisconnect: { addListener: (f) => { closes = f; } } }); await stays("the popup"); closes(); await w.wait(400); popup = []; assert.equal(await started(), 1); await again(); // it still counted when it closed
      happens("onActivated"); assert.equal(await started(500), 1); happens("onActivated"); assert.equal(await started(), 0); happens("onActivated"); assert.equal(await started(), 0); // Chrome kept the old one: not again and again
      disk = "1.2"; happens("onActivated"); assert.equal(await started(), 1);""")

def test_the_jams_page_comes_back():
    node(UPDATE + r"""
      disk = "1.1"; const all = { 7: shows, 9: shows }, blank = (tab) => [tab, "chrome://newtab/"], back = (tab) => [tab, `${JAMS}#${encodeURIComponent(JSON.stringify(shows))}`];
      pages = { ...all }; happens("onActivated"); assert.equal(await started(), 1); assert.deepEqual(went, [blank(7), blank(9)]); assert.equal(w.stored.parked.pages.length, 2);
      went = []; await w.eval("comeBack()"); assert.deepEqual(went, [back(7), back(9)]); assert.equal(w.stored.parked, undefined); // what the new version does first
      went = []; w.stored.parked = { at: w.eval("Date.now()") - 61000, pages: [{ tab: 7, shows }] }; delete pages[7]; await w.eval("comeBack()"); assert.deepEqual(went, []); assert.equal(w.stored.parked, undefined); // too late: that tab may be another one
      delete w.stored.tried; pages = { 7: shows, 9: null }; happens("onActivated"); assert.equal(await started(), 0); assert.deepEqual(went, []); // one is busy: none moves
      w.forget(); happens("onActivated"); await w.wait(120000); assert(w.of("/status").length <= 3, "it goes on"); // nor does it go on asking
      pages[9] = shows; w.message({ path: "/look" }, {}, () => {}); assert.equal(await started(), 1); // it says when it's done
      delete w.stored.tried; went = []; let n = 0; pages = { 7: shows, 9: () => (++n === 1 ? shows : null) }; happens("onActivated"); assert.equal(await started(3000), 0); assert.deepEqual(went, [blank(7), back(7)]); assert.equal(w.stored.tried, undefined); // busy at the last moment
      went = []; pages = { 7: () => { h.recording = 1; return shows; } }; happens("onActivated"); assert.equal(await started(), 0); assert.deepEqual(went, [blank(7), back(7)]); // a recording began just then""")
    node(JAMS + r"""
      const leave = () => { let a; w.message({ order: "leave" }, {}, (x) => { a = x; }); return a; }, calls = () => w.of("/look").length, search = w.document.querySelector(".search"), audio = w.eval("audio"); w.context.scrollY = 300;
      const stays = async (why, over) => { w.forget(); assert.equal(leave(), null, why); assert.equal(leave(), null, why); await w.wait(4000); assert.equal(calls(), 0, why); await over(); await w.wait(9000); assert.equal(calls(), 1, why); assert(leave(), why); };
      search.value = "a type"; assert.deepEqual(copy(leave()), { search: "a type", starred: false, unfolded: [], open: [], y: 300 });
      w.events.fire("input"); assert.equal(leave(), null); await w.wait(5100); assert(leave());
      w.document.activeElement = { matches: (s) => s.includes(".note"), blur() {} }; await stays("typing", () => { w.document.activeElement = null; });
      // Left with the cursor in a note: it's saved first.
      w.document.hasFocus = () => false; w.document.activeElement = Object.assign(note(A), { matches: () => true, blur() { this.value = "mine"; this.fire("change"); w.document.activeElement = null; } }); w.forget(); assert.equal(leave(), null); await w.wait(2000); assert.deepEqual(saves(), ["mine"]); assert.equal(calls(), 1); assert(leave()); w.document.hasFocus = () => true;
      full = true; await type(note(A), "unsaved"); await stays("not saved", () => { full = false; }); assert.equal(jam.beats[0].note, "unsaved");
      w.eval("playing = { jam: 'jam1', id: '" + A + "', show() {} }"); audio.paused = false; await stays("listening", () => { audio.paused = true; });""")

def test_orders_without_a_pause():
    node(r"""
      let on = true, quick = true; const w = world((path) => (path === "/orders" ? (quick ? { on, run: "r", orders: [] } : new Promise(() => {})) : {})); w.stored.phone = true; await w.run("extension/background.js"); w.writes = 0;
      await w.wait(15000); const n = w.of("/orders").length; assert(n > 5 && n < 15, n); assert.equal(w.writes, 0);""")

if __name__ == "__main__":
    failed = []
    for n, f in list(globals().items()):
        if n.startswith("test_") and (len(sys.argv) < 2 or n in sys.argv):
            try: f(); print("ok  ", n)
            except (AssertionError, subprocess.TimeoutExpired) as e: failed.append(n); print("FAIL", n, e)
    sys.exit(bool(failed))
