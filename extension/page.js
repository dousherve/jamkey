// Runs inside YouTube's page to read the title and description of the video on screen.
(() => {
  let last = "", lastNext = "";
  // What YouTube plays next, for the phone page: its Next button says so.
  const checkNext = () => {
    const button = document.querySelector("#movie_player .ytp-next-button"), link = button?.getAttribute("href");
    const id = (link && new URL(link, location.href).searchParams.get("v")) || "";
    if (id === lastNext) return;
    lastNext = id;
    window.postMessage({ jamkeyNext: id ? { id, title: button.dataset.tooltipText || "" } : null }, location.origin);
  };
  // Go to another beat the way YouTube does it, without loading the page again: Chrome then lets it play.
  const open = (id) => {
    const endpoint = { commandMetadata: { webCommandMetadata: { url: `/watch?v=${id}`, webPageType: "WEB_PAGE_TYPE_WATCH", rootVe: 3832 } }, watchEndpoint: { videoId: id } };
    document.querySelector("ytd-app")?.dispatchEvent(new CustomEvent("yt-navigate", { bubbles: true, composed: true, detail: { endpoint } }));
  };
  const check = () => {
    checkNext();
    const id = location.pathname === "/watch" ? new URLSearchParams(location.search).get("v") : null;
    if (id === last) return;
    if (!id) { last = id; return window.postMessage({ jamkey: null }, location.origin); }
    const d = document.getElementById("movie_player")?.getPlayerResponse?.()?.videoDetails;
    if (d?.videoId !== id) return; // still loading, or an old video's details
    last = id;
    window.postMessage({ jamkey: { id, title: d.title, author: d.author, description: d.shortDescription || "" } }, location.origin);
  };
  setInterval(check, 300);
  document.addEventListener("yt-navigate-finish", check);
  window.addEventListener("message", (e) => {
    if (e.source !== window) return;
    if (e.data?.jamkeyReady) { last = lastNext = ""; check(); }
    if (/^[\w-]{11}$/.test(e.data?.jamkeyOpen)) open(e.data.jamkeyOpen);
  });
})();
