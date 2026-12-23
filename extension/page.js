// Runs inside YouTube's page to read the title and description of the video on screen.
(() => {
  let last = "";
  const check = () => {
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
  window.addEventListener("message", (e) => { if (e.source === window && e.data?.jamkeyReady) { last = ""; check(); } });
})();
