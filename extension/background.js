// Web pages can't reach the helper, so the badge asks through here.
const PATHS = new Set(["/play", "/beat", "/choose"]);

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
