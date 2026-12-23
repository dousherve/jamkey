importScripts("lang.js");

// Web pages can't reach the helper, so the badge asks through here.
const PATHS = new Set(["/play", "/beat", "/choose", "/stop", "/position", "/record", "/status", "/singer", "/star", "/open"]);

const ask = async (path, body = {}) => {
  let answer;
  try {
    const r = await fetch("http://127.0.0.1:47810" + path, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ ...body, lang: await language() }),
    });
    answer = await r.json();
    chrome.storage.session.remove("live");
  } catch {
    const { live } = await chrome.storage.session.get("live");
    answer = { status: "offline", opening: !!live && !live.failed && Date.now() - live.at < 90000 };
  }
  showRecording(!!answer.recording);
  return answer;
};
chrome.runtime.onMessage.addListener((msg, sender, respond) => {
  if (msg.path === "/folder" && sender.origin === location.origin) return void chooseFolder(msg.body);
  if (msg.path === "/live") {
    openLive().then(() => ask("/status")).then(respond);
    return true;
  }
  if (msg.path === "/browse") {
    browse().then(respond);
    return true;
  }
  if (!PATHS.has(msg.path)) return;
  ask(msg.path, msg.body).then(respond);
  return true;
});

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
const chooseFolder = async (body) => {
  let answer = await ask("/folder", body);
  while (answer.choosing) {
    await new Promise((done) => setTimeout(done, 500));
    answer = await ask("/settings");
  }
  chrome.action.openPopup().catch(() => {}); // still open, or Chrome isn't in front any more
};

// "REC" on the toolbar icon, wherever you are in Chrome. The alarm notices when Live is closed meanwhile.
const showRecording = (recording) => {
  chrome.action.setBadgeText({ text: recording ? "REC" : "" });
  chrome.action.setBadgeBackgroundColor({ color: "#ff0033" });
  chrome.action.setBadgeTextColor({ color: "#ffffff" });
  if (recording) chrome.alarms.get("recording").then((a) => a || chrome.alarms.create("recording", { periodInMinutes: 0.5 }));
  else chrome.alarms.clear("recording");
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
chrome.storage.onChanged.addListener(({ on }) => {
  if (!on) return;
  paint(on.newValue);
  if (!on.newValue) ask("/record", { on: false }); // the pill is gone, and its stop button with it
});
chrome.runtime.onStartup.addListener(() => {}); // Chrome forgets the icon when it quits: wake up and paint it again
languageReady.then(isOn).then(paint);
onLanguage(() => isOn().then(paint));
ask("/status");
