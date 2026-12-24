importScripts("lang.js");

// Web pages can't reach the helper, so the badge asks through here.
const PATHS = new Set(["/play", "/beat", "/choose", "/stop", "/position", "/record", "/status", "/singer", "/star", "/open", "/player", "/make", "/download"]);
const HELPER = "http://127.0.0.1:47810";

const ask = async (path, body = {}, updating = false) => {
  let answer;
  try {
    const r = await fetch(HELPER + path, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ ...body, lang: await language() }),
    });
    answer = await r.json();
    chrome.storage.session.remove("live");
    if (phone) listen();
  } catch {
    const { live } = await chrome.storage.session.get("live");
    answer = { status: "offline", opening: !!live && !live.failed && Date.now() - live.at < 180000 };
  }
  const offline = answer.status === "offline";
  if ("recording" in answer || offline) showRecording(!!answer.recording, offline); // some answers don't say
  if (answer.recording === null && !updating) look();
  return answer;
};

// The installer puts new files in the extension's folder, but Chrome still runs the old ones: start again with the new ones.
// Look when something happens in Chrome, at most every 10 seconds. What's in the way may be over in a moment: a page that's closing still counts as open.
const RUNNING = chrome.runtime.getManifest().version;
let looking = null, next = 0, tries = 0;
const look = () => {
  tries = 3;
  looking ??= setTimeout(async function now() {
    const blocked = await update().then(() => false, () => true);
    next = Date.now() + (blocked ? 2000 : 10000);
    looking = blocked && --tries > 0 ? setTimeout(now, 2000) : null;
  }, Math.max(300, next - Date.now()));
};
chrome.runtime.onConnect.addListener((popup) => popup.onDisconnect.addListener(look)); // it's closed
chrome.tabs.onActivated.addListener(look);
chrome.tabs.onCreated.addListener(look);
chrome.tabs.onRemoved.addListener(look);
chrome.windows.onFocusChanged.addListener((id) => id !== chrome.windows.WINDOW_ID_NONE && look());

const contexts = (type) => chrome.runtime.getContexts({ contextTypes: [type] });
// Throws when it isn't the moment.
const update = async () => {
  const file = (path) => fetch(chrome.runtime.getURL(path)); // throws when it isn't there
  const { version, background, action, content_scripts: scripts } = await (await file("manifest.json")).json();
  if (version === RUNNING) return;
  if ((await chrome.storage.local.get("tried")).tried === version) return; // it did start again, and Chrome kept the old one
  for (const path of [background.service_worker, action.default_popup, "jams.html", ...scripts.flatMap((s) => s.js)]) await file(path);
  const calm = async () => {
    // Offline isn't enough: what records goes on while Live opens another set.
    if (choosing || (await contexts("POPUP")).length || (await ask("/status", {}, true)).recording !== null) throw Error("busy");
  };
  await calm();
  // The Jams pages would close. Each one says what it shows, or that it's busy: then it calls again when it's done (jams.js).
  const pages = [];
  for (const { tabId: tab } of await contexts("TAB")) {
    const shows = await chrome.tabs.sendMessage(tab, { order: "leave" });
    if (!shows) throw Error("busy");
    pages.push({ tab, shows });
  }
  await chrome.storage.local.set({ tried: version, parked: { at: Date.now(), pages } });
  try {
    // Their tabs stay where they are if they show something else meanwhile. Not about:blank: from here, it would still be ours.
    for (const { tab } of pages) {
      if (!(await chrome.tabs.sendMessage(tab, { order: "leave" }))) throw Error("busy");
      await chrome.tabs.update(tab, { url: "chrome://newtab/" });
    }
    for (let n = 0; (await contexts("TAB")).length; n++) {
      if (n > 20) throw Error("open");
      await new Promise((done) => setTimeout(done, 100));
    }
    await calm();
  } catch (e) {
    await new Promise((done) => setTimeout(done, 500)); // the last one may still be leaving
    await chrome.storage.local.remove("tried");
    await comeBack();
    throw e;
  }
  chrome.runtime.reload();
};
const comeBack = async () => {
  const { parked, tried } = await chrome.storage.local.get({ parked: null, tried: null });
  if (tried === RUNNING) await chrome.storage.local.remove("tried");
  if (!parked) return;
  await chrome.storage.local.remove("parked");
  if (Date.now() - parked.at > 60000) return; // that tab may be another one by now
  const open = (await contexts("TAB")).map((c) => c.tabId);
  for (const { tab, shows } of parked.pages) if (!open.includes(tab)) chrome.tabs.update(tab, { url: `${chrome.runtime.getURL("jams.html")}#${encodeURIComponent(JSON.stringify(shows))}` }).catch(() => {}); // closed meanwhile
};
comeBack();

chrome.runtime.onMessage.addListener((msg, sender, respond) => {
  if (msg.path === "/folder" && sender.origin === location.origin) return void chooseFolder(msg.body);
  if (msg.path === "/look") return void look(); // the Jams page is no longer busy
  if (msg.path === "/live") {
    openLive().then(() => ask("/status")).then(respond);
    return true;
  }
  if (msg.path === "/browse") {
    browse().then(respond);
    return true;
  }
  if (!PATHS.has(msg.path)) return;
  if (msg.path === "/player") return void tell({ ...msg.body, tab: sender.tab.id });
  ask(msg.path, msg.body).then(respond);
  return true;
});

// A phone can control jamkey (helper/phone.py). What it wants done on YouTube waits at the helper: one open question
// brings it here at once, even while Live covers Chrome, and each tab does what's meant for it.
let phone = false, listening = false, run;
// What the tabs are playing, told one at a time: an old answer arriving last would put the previous beat back.
let telling = Promise.resolve();
const tell = (body) => (telling = telling.then(() => ask("/player", body)));
const listen = async () => {
  if (listening) return;
  listening = true;
  let tries = 0;
  while (await isOn()) {
    try {
      const asked = Date.now(), answer = await (await fetch(HELPER + "/orders", { method: "POST", body: JSON.stringify({ run }) })).json();
      tries = 0;
      if (phone !== !!answer.on) await chrome.storage.local.set({ phone: phone = !!answer.on });
      if (!phone) break;
      if (answer.run !== run) { // a new helper doesn't know the tabs yet
        run = answer.run;
        for (const { id } of await chrome.tabs.query({})) chrome.tabs.sendMessage(id, { order: "tell" }).catch(() => {});
      }
      else if (!answer.orders.length && Date.now() - asked < 500) await new Promise((done) => setTimeout(done, 1500)); // it should have waited
      for (const msg of answer.orders) chrome.tabs.sendMessage(msg.tab, msg).catch(() => tell({ tab: msg.tab, gone: true }));
    } catch { // Ableton is opening another set, or it's closed: then the alarm looks again from time to time
      if (!phone || ++tries > 20) break;
      await new Promise((done) => setTimeout(done, 1500));
    }
  }
  listening = false;
};
chrome.tabs.onRemoved.addListener((tab) => phone && tell({ tab, gone: true }));

// The Jams page: the one already open, else a new tab next to this one.
const browse = async () => {
  const url = chrome.runtime.getURL("jams.html");
  const open = (await chrome.runtime.getContexts({ contextTypes: ["TAB"] })).find((c) => c.documentUrl?.startsWith(url));
  if (open) {
    await chrome.tabs.update(open.tabId, { active: true });
    await chrome.windows.update(open.windowId, { focused: true });
    return;
  }
  const [tab] = await chrome.tabs.query({ active: true, lastFocusedWindow: true });
  await chrome.tabs.create({ url, ...(tab && { windowId: tab.windowId, index: tab.index + 1, openerTabId: tab.id }) });
};

// Ableton is closed, and the helper with it: Chrome starts a small script that opens it (open_live.sh).
const openLive = async () => {
  const live = { at: Date.now() };
  await chrome.storage.session.set({ live });
  const answer = await chrome.runtime.sendNativeMessage("com.jamkey.live", {}).catch(() => ({}));
  await chrome.storage.session.set({ live: { ...live, running: !!answer.running, failed: !answer.opened } });
};

// The Mac's folder dialog closes the settings sheet: bring it back afterwards, with the answer.
let choosing = false;
const chooseFolder = async (body) => {
  choosing = true;
  let answer = await ask("/folder", body);
  while (answer.choosing) {
    await new Promise((done) => setTimeout(done, 500));
    answer = await ask("/settings");
  }
  await chrome.action.openPopup().catch(() => {}); // still open, or Chrome isn't in front any more
  choosing = false;
};

// "REC" on the toolbar icon, wherever you are in Chrome. The alarm notices when Live is closed meanwhile, or back with another set: the recording may still be going on.
const showRecording = (recording, offline) => {
  chrome.action.setBadgeText({ text: recording ? "REC" : "" });
  chrome.action.setBadgeBackgroundColor({ color: "#ff0033" });
  chrome.action.setBadgeTextColor({ color: "#ffffff" });
  if (recording) chrome.alarms.get("recording").then((a) => a || chrome.alarms.create("recording", { periodInMinutes: 0.5 }));
  else if (!offline) chrome.alarms.clear("recording");
};
chrome.alarms.onAlarm.addListener(() => ask("/status"));

// On or off, in every tab at once: from the settings sheet or the shortcut.
const isOn = async () => (await chrome.storage.local.get({ on: true })).on;
const paint = (on) => {
  const name = on ? "on" : "off";
  chrome.action.setIcon({ path: Object.fromEntries([16, 32, 48, 128].map((s) => [s, `icons/${name}-${s}.png`])) });
  chrome.action.setTitle({ title: on ? t("jamkey is on") : t("jamkey is off") });
};
chrome.commands.onCommand.addListener(async () => chrome.storage.local.set({ on: !(await isOn()) }));
const watchPhone = () => {
  if (phone) chrome.alarms.get("phone").then((a) => a || chrome.alarms.create("phone", { periodInMinutes: 0.5 }));
  else chrome.alarms.clear("phone");
  listen();
};
chrome.storage.onChanged.addListener(({ on, phone: turned }) => {
  if (turned) { phone = !!turned.newValue; watchPhone(); }
  if (on?.newValue && phone) listen();
  if (!on) return;
  paint(on.newValue);
  if (!on.newValue) ask("/record", { on: false }); // the pill is gone, and its stop button with it
});
chrome.runtime.onStartup.addListener(() => {}); // Chrome forgets the icon when it quits: wake up and paint it again
languageReady.then(isOn).then(paint);
onLanguage(() => isOn().then(paint));
chrome.storage.local.get({ phone: false }).then((s) => { phone = s.phone; watchPhone(); });
ask("/status");
