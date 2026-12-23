// Web pages can't reach the helper, so the badge asks through here.
const PATHS = new Set(["/play", "/beat", "/choose", "/stop", "/position", "/record"]);

const ask = async (path, body = {}) => {
  let answer;
  try {
    const r = await fetch("http://127.0.0.1:47810" + path, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    answer = await r.json();
  } catch {
    answer = { status: "offline" };
  }
  showRecording(!!answer.recording);
  return answer;
};
chrome.runtime.onMessage.addListener((msg, sender, respond) => {
  if (msg.path === "/folder" && sender.origin === location.origin) return void chooseFolder(msg.body);
  if (!PATHS.has(msg.path)) return;
  ask(msg.path, msg.body).then(respond);
  return true;
});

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
  chrome.action.setTitle({ title: on ? "jamkey is on" : "jamkey is off" });
};
chrome.commands.onCommand.addListener(async () => chrome.storage.local.set({ on: !(await isOn()) }));
chrome.storage.onChanged.addListener(({ on }) => {
  if (!on) return;
  paint(on.newValue);
  if (!on.newValue) ask("/record", { on: false }); // the pill is gone, and its stop button with it
});
chrome.runtime.onStartup.addListener(() => {}); // Chrome forgets the icon when it quits: wake up and paint it again
isOn().then(paint);
ask("/status");
