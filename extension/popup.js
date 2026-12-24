const $ = (s) => document.querySelector(s);
const on = $("#on"), keep = $("#keep"), quality = $("#quality"), forget = $("#forget"), switches = [$("#tempo"), $("#jamBeats"), $("#grid")], folders = document.querySelectorAll("[data-folder]");
let recording = null; // when the recording started
speak(document);
// An update waits until this is closed (background.js). Chrome may put that script to sleep meanwhile.
const stay = () => chrome.runtime.connect().onDisconnect.addListener(stay);
stay();

// The switch is Chrome's. Everything else belongs to the helper, which runs while Ableton is open.
async function ask(path, body = {}) {
  let answer;
  try {
    const r = await fetch("http://127.0.0.1:47810" + path, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ ...body, lang }) });
    answer = await r.json();
  } catch {
    answer = null;
  }
  show(answer);
}

function show(answer) {
  const known = !!answer && "remembered" in answer;
  $("main").hidden = !known || phoneOpen;
  $("#phoneView").hidden = !known || !phoneOpen;
  $("#message").hidden = known || !answer;
  $("#message").textContent = t("Restart Ableton Live to finish updating jamkey.");
  offline = !answer;
  showLive();
  recording = answer?.recording ?? null;
  tick();
  if (known) {
    $("#problem").hidden = !answer.problem;
    writeWithLink($("#problem"), answer.problem ?? "", (path) => ask("/open", { path }));
    keep.value = String(answer.keepDays);
    quality.value = answer.quality;
    sayWeight();
    for (const s of switches) s.checked = answer[s.id];
    $("#remembered").textContent = count(answer.remembered, "{n} beat", "{n} beats");
    forget.disabled = !answer.remembered;
    showTemplates(answer);
    calm();
    for (const row of folders) row.querySelector(".path").textContent = answer[row.dataset.folder];
  }
  paint();
}

// Which set new projects start from. Nothing to choose with only one, unless the chosen one is gone.
const template = $("#template");
function showTemplates({ templates = [], template: chosen = null }) {
  const gone = chosen !== null && !templates.includes(chosen), names = gone ? [chosen, ...templates] : templates;
  $("#templateRow").hidden = names.length < 2 && !gone;
  template.replaceChildren(...[null, ...names].map((name) => new Option(name ?? t("The latest"), JSON.stringify(name))));
  template.value = JSON.stringify(chosen);
  $("#templateRow .sub").textContent = gone ? t("It's gone, choose another") : t("For new projects");
}
template.addEventListener("change", () => ask("/settings", { template: JSON.parse(template.value) }));

const clock = (s) => [s / 3600, (s / 60) % 60, s % 60].map(Math.floor).map((n, i) => (i ? String(n).padStart(2, "0") : n)).join(":").replace(/^0:0?/, "");
function tick() {
  $("#recording").hidden = !recording;
  if (recording) $("time").textContent = clock(Math.max(0, Date.now() - recording) / 1000);
}
setInterval(tick, 500);

// Ableton is closed, or on its way.
let offline = false;
async function showLive() {
  const { live } = await chrome.storage.session.get("live");
  const opening = !!live && !live.failed && Date.now() - live.at < 180000;
  $("#live").hidden = !offline;
  $("#live button").hidden = opening;
  $("#liveTitle").textContent = opening ? t("Opening Ableton…") : t("jamkey needs Ableton");
  $("#liveNote").textContent =
    opening ? t("The settings show up here when it's ready.") :
    live?.failed ? t("It couldn't be opened from here. Open it yourself, or install jamkey again.") :
    live?.running ? t("It's open, but jamkey isn't on in it. In Live, check Settings > Tempo & MIDI.") :
    t("Open it to sync keys and change the settings.");
}
$("#live button").addEventListener("click", async () => {
  $("#live button").hidden = true;
  await chrome.runtime.sendMessage({ path: "/live" });
  ask("/settings");
});
setInterval(() => offline && ask("/settings"), 2000);

async function paint() {
  on.checked = (await chrome.storage.local.get({ on: true })).on;
  const key = (await chrome.commands.getAll()).find((c) => c.name === "toggle")?.shortcut;
  $("header img").src = `icons/${on.checked ? "on" : "off"}-128.png`;
  $("#state").textContent = on.checked && recording ? t("Turning off stops the recording") :
    key ? on.checked ? t("On · {keys} to switch", { keys: key }) : t("Off · {keys} to switch", { keys: key }) :
    on.checked ? t("jamkey is on") : t("jamkey is off");
}

on.addEventListener("change", async () => {
  if (!on.checked) { recording = null; tick(); }
  await chrome.storage.local.set({ on: on.checked });
});
chrome.storage.onChanged.addListener(paint);
// A video that isn't a beat shows no badge, so it's here that you can use it anyway, or stop a recording.
async function askTab(msg = {}) {
  const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
  const answer = await chrome.tabs.sendMessage(tab.id, msg).catch(() => null); // not YouTube
  $("#video").hidden = !answer?.notBeat || !!msg.use;
  $("#video .title").textContent = answer?.notBeat ?? "";
}
$("#video button").addEventListener("click", () => askTab({ use: true }));
const stop = $("#recording button"), sayStop = say($("#recording span"), () => (stop.disabled ? t("Saving…") : t("Stop")));
stop.addEventListener("click", async () => {
  stop.disabled = true;
  sayStop();
  await chrome.runtime.sendMessage({ path: "/record", body: { on: false } });
  await ask("/settings");
  stop.disabled = false;
  sayStop();
});
askTab();
$("#browse").addEventListener("click", () => chrome.runtime.sendMessage({ path: "/browse" }).then(() => close()));
quality.addEventListener("change", () => ask("/settings", { quality: quality.value }));
keep.addEventListener("change", () => ask("/settings", { keepDays: JSON.parse(keep.value) }));
for (const s of switches) s.addEventListener("change", () => ask("/settings", { [s.id]: s.checked }));
// Keys picked by hand can't be found again, so ask twice.
const sayForget = say(forget, () => (forget.className ? t("Sure? Forget all") : t("Forget all")));
const sayWeight = say($("[for=quality] .sub"), () => (quality.value === "highest" ? t("WAV, 48 kHz, 32-bit float\n23 MB a minute") : t("WAV, 44.1 kHz, 16-bit\n11 MB a minute")));
const calm = () => { forget.className = ""; sayForget(); };
forget.addEventListener("click", () => {
  if (forget.className) return ask("/forget");
  forget.className = "sure";
  sayForget();
});
forget.addEventListener("blur", calm);
for (const row of folders) {
  const which = row.dataset.folder;
  row.querySelector(".path").addEventListener("click", (e) => { e.preventDefault(); ask("/open", { which }); });
  // The dialog closes this sheet, so the service worker waits for the answer and opens it again.
  row.querySelector(".change").addEventListener("click", () => chrome.runtime.sendMessage({ path: "/folder", body: { which } }));
  say(row.querySelector(".change"), () => (which === "jams" ? t("Change the folder for your jams") : which === "projects" ? t("Change the folder for Ableton projects") : t("Change the folder for downloaded beats")), "ariaLabel");
}
// What records your jams (helper/cards.py). A card may be plugged in while you're here, so ask from time to time.
const cardName = $("#cardName"), mic = $("#mic"), loopback = $("#loopback");
let cardShown, cardAsked = 0;
async function askCard(body = {}) {
  const mine = ++cardAsked;
  let answer;
  try {
    const r = await fetch("http://127.0.0.1:47810/card", { method: "POST", body: JSON.stringify(body) });
    answer = await r.json();
  } catch {}
  if (mine !== cardAsked || !answer) return; // you changed something meanwhile
  if (cardShown === (cardShown = lang + JSON.stringify(answer))) return; // leave an open menu alone
  const { card, cards, using } = answer, fill = (select, values, value, name) => {
    select.closest(".row").hidden = !values.length;
    select.replaceChildren(...values.map((v) => new Option(name(v), JSON.stringify(v))));
    select.value = JSON.stringify(value);
  };
  $("#card").hidden = !cards;
  if (!cards) return; // the helper of before an update
  fill(cardName, [null, ...cards, ...(card === null || cards.includes(card) ? [] : [card])], card, (name) => name ?? t("Automatic"));
  $("[for=cardName] .sub").textContent = using ? (card ? "" : using) : card ? t("Not connected") : t("None connected");
  fill(mic, answer.mics.length > 1 ? answer.mics : [], answer.mic, (n) => t("Input {n}", { n }));
  fill(loopback, answer.loopbacks.length ? [null, ...answer.loopbacks] : [], answer.loopback, (n) => (n ? t("Inputs {n} and {next}", { n, next: n + 1 }) : t("Not recorded")));
  mic.dataset.of = using;
}
cardName.addEventListener("change", () => askCard({ card: JSON.parse(cardName.value) }));
for (const s of [mic, loopback]) s.addEventListener("change", () => askCard({ of: mic.dataset.of, [s.id]: JSON.parse(s.value) }));
setInterval(() => offline || askCard(), 5000);
// The page for phones (helper/phone.py): its switch, code and phones are behind one row, so the sheet needs no scrolling.
const phone = $("#phone");
async function askPhone(body = {}) {
  let answer;
  try {
    const r = await fetch("http://127.0.0.1:47810/phone", { method: "POST", body: JSON.stringify({ ...body, lang }) });
    answer = await r.json();
  } catch {}
  if (!answer || !("on" in answer)) return;
  phone.checked = answer.on;
  chrome.storage.local.set({ phone: answer.on }); // the service worker and the tabs start listening
  const phones = answer.phones ?? 0, working = answer.on && !answer.problem, connected = count(phones, "{n} phone", "{n} phones");
  $("#phoneRow .sub").textContent = !answer.on ? "" : answer.problem ? t("Not working") : phones ? connected : t("On");
  $("#phoneCode").hidden = !working;
  $("#phones").hidden = !working || !phones;
  $("#phones div").textContent = connected;
  $("#phoneProblem").hidden = !answer.problem;
  $("#phoneProblem").textContent = answer.problem ?? "";
  if (!answer.code) return;
  const n = answer.code.length;
  $("#code").setAttribute("viewBox", `0 0 ${n} ${n}`);
  $("#code path").setAttribute("d", answer.code.flatMap((row, y) => [...row.matchAll(/1+/g)].map((m) => `M${m.index} ${y}h${m[0].length}v1h-${m[0].length}z`)).join(""));
}
let phoneOpen = false;
function openPhone(open) {
  phoneOpen = open;
  $("main").hidden = open;
  $("#phoneView").hidden = !open;
  $(open ? "#back" : "#phoneRow").focus();
}
$("#phoneRow").addEventListener("click", () => openPhone(true));
$("#back").addEventListener("click", () => openPhone(false));
phone.addEventListener("change", () => askPhone({ on: phone.checked }));
$("#disconnect").addEventListener("click", () => askPhone({ disconnect: true }));
setInterval(() => offline || askPhone(), 2000);
// Yours, or Chrome's until you choose. Every tab follows.
const languages = document.querySelectorAll("#language button");
const showLanguage = () => { for (const b of languages) b.ariaPressed = String(b.lang === lang); };
for (const b of languages) b.addEventListener("click", () => chrome.storage.local.set({ lang: b.lang }));
onLanguage(() => { showLanguage(); ask("/settings"); askPhone(); askCard(); }); // the helper's messages too
showLanguage();
languageReady.finally(() => { paint(); ask("/settings"); askPhone(); askCard(); });
addEventListener("focus", () => { ask("/settings"); askCard(); });
