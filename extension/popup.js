const $ = (s) => document.querySelector(s);
const on = $("#on"), keep = $("#keep"), folders = document.querySelectorAll("[data-folder]");
let recording = false;

// The switch is Chrome's. Everything else belongs to the helper, which runs while Ableton is open.
async function ask(path, body = {}) {
  let answer;
  try {
    const r = await fetch("http://127.0.0.1:47810" + path, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
    answer = await r.json();
  } catch {
    answer = null;
  }
  show(answer);
}

function show(answer) {
  const known = !!answer && "keepDays" in answer;
  $("main").hidden = !known;
  $("#message").hidden = known;
  $("#message").textContent = answer ? "Restart Ableton Live to finish updating jamkey." : "Open Ableton Live to change the other settings.";
  if (known) {
    recording = !!answer.recording;
    $("#problem").hidden = !answer.problem;
    $("#problem").textContent = answer.problem ?? "";
    keep.value = String(answer.keepDays);
    for (const row of folders) row.querySelector(".path").textContent = answer[row.dataset.folder];
    // Nothing is kept: the folder doesn't matter for now.
    const beats = $("[data-folder=beats]");
    beats.classList.toggle("off", answer.keepDays === 0);
    beats.inert = answer.keepDays === 0;
  }
  paint();
}

async function paint() {
  on.checked = (await chrome.storage.local.get({ on: true })).on;
  const key = (await chrome.commands.getAll()).find((c) => c.name === "toggle")?.shortcut;
  $("header img").src = `icons/${on.checked ? "on" : "off"}-128.png`;
  $("#state").textContent = on.checked && recording ? "Turning off stops the recording" : (on.checked ? "On" : "Off") + (key ? ` · ${key} to switch` : "");
}

on.addEventListener("change", async () => {
  if (!on.checked) recording = false;
  await chrome.storage.local.set({ on: on.checked });
});
chrome.storage.onChanged.addListener(paint);
keep.addEventListener("change", () => ask("/settings", { keepDays: JSON.parse(keep.value) }));
for (const row of folders) {
  const which = row.dataset.folder;
  row.querySelector(".show").addEventListener("click", () => ask("/open", { which }));
  // The dialog closes this sheet, so the service worker waits for the answer and opens it again.
  row.querySelector(".change").addEventListener("click", () => chrome.runtime.sendMessage({ path: "/folder", body: { which } }));
  for (const [name, verb] of [["show", "Show"], ["change", "Change"]]) row.querySelector("." + name).ariaLabel = `${verb} the ${which} folder`;
}
paint();
ask("/settings");
addEventListener("focus", () => ask("/settings"));
