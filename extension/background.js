// Web pages can't reach the helper, so the badge asks through here.
const PATHS = new Set(["/play", "/beat", "/choose", "/stop"]);

chrome.runtime.onMessage.addListener((msg, _sender, respond) => {
  if (!PATHS.has(msg.path)) return;
  fetch("http://127.0.0.1:47810" + msg.path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(msg.body),
  })
    .then((r) => r.json())
    .then(respond, () => respond({ status: "offline" }));
  return true;
});

// The toolbar icon turns jamkey on and off, in every tab at once.
const isOn = async () => (await chrome.storage.local.get({ on: true })).on;
const paint = (on) => {
  const name = on ? "on" : "off";
  chrome.action.setIcon({ path: Object.fromEntries([16, 32, 48, 128].map((s) => [s, `icons/${name}-${s}.png`])) });
  chrome.action.setTitle({ title: on ? "jamkey is on. Click to turn it off." : "jamkey is off. Click to turn it on." });
};
chrome.action.onClicked.addListener(async () => chrome.storage.local.set({ on: !(await isOn()) }));
chrome.storage.onChanged.addListener(({ on }) => on && paint(on.newValue));
chrome.runtime.onStartup.addListener(() => {}); // Chrome forgets the icon when it quits: wake up and paint it again
isOn().then(paint);
