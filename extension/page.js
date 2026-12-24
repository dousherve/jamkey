// Runs inside YouTube's page to read the title and description of the video on screen.
(() => {
  let last = "", beat = "", still = false, lastNext = "", lastVolume = null, lastAd = false, loud = 50, since = 0;
  // What YouTube plays next, for the phone page: its Next button says so.
  const checkNext = () => {
    const button = document.querySelector("#movie_player .ytp-next-button"), link = button?.getAttribute("href");
    const id = (link && new URL(link, location.href).searchParams.get("v")) || "", title = (id && button.dataset.tooltipText) || "";
    if (id + title === lastNext) return; // the title may come after the link
    lastNext = id + title;
    window.postMessage({ jamkeyNext: id ? { id, title } : null }, location.origin);
  };
  // YouTube's own volume, from 0 to 100, whoever changed it.
  const player = () => document.getElementById("movie_player");
  const checkVolume = () => {
    const p = player(), volume = p?.getVolume ? (p.isMuted() ? 0 : Math.round(p.getVolume())) : null;
    if (volume === lastVolume) return;
    if (lastVolume && Date.now() - since > 1000) loud = lastVolume; // it stayed there: not just passed while sliding
    lastVolume = volume;
    since = Date.now();
    window.postMessage({ jamkeyVolume: volume }, location.origin);
  };
  const setVolume = (volume) => {
    const p = player();
    if (!p?.setVolume) return;
    p.setVolume(volume);
    if (volume && p.isMuted()) p.unMute();
    checkVolume();
  };
  const mute = (on) => {
    const p = player();
    if (!p?.mute) return;
    if (on) p.mute();
    else { const level = p.getVolume() || loud; p.unMute(); p.setVolume(level); } // slid down to 0: back to where it was before (YouTube says 5)
    checkVolume();
  };
  // During an ad, the video on screen isn't the beat: its position means nothing.
  const checkAd = () => {
    const ad = !!player()?.classList.contains("ad-showing");
    if (ad !== lastAd) window.postMessage({ jamkeyAd: lastAd = ad }, location.origin);
  };
  // Go to another beat the way YouTube does it, without loading the page again: Chrome then lets it play.
  const open = (id) => {
    const endpoint = { commandMetadata: { webCommandMetadata: { url: `/watch?v=${id}`, webPageType: "WEB_PAGE_TYPE_WATCH", rootVe: 3832 } }, watchEndpoint: { videoId: id } };
    document.querySelector("ytd-app")?.dispatchEvent(new CustomEvent("yt-navigate", { bubbles: true, composed: true, detail: { endpoint } }));
  };
  const check = () => {
    checkNext();
    checkVolume();
    checkAd();
    const id = location.pathname === "/watch" ? new URLSearchParams(location.search).get("v") : null;
    if (id && id === last) return;
    const d = (id || beat) && player()?.getPlayerResponse?.()?.videoDetails;
    if (!id) { // the beat may go on in YouTube's small player
      const before = still;
      still = !!beat && d?.videoId === beat;
      if (!still) beat = "";
      if (id !== last || still !== before) window.postMessage({ jamkey: last = id, still }, location.origin);
      return;
    }
    if (d?.videoId !== id) return; // still loading, or an old video's details
    last = beat = id;
    window.postMessage({ jamkey: { id, title: d.title, author: d.author, description: d.shortDescription || "" } }, location.origin);
  };
  setInterval(check, 300);
  document.addEventListener("yt-navigate-finish", check);
  window.addEventListener("message", (e) => {
    if (e.source !== window) return;
    if (e.data?.jamkeyReady) { last = lastNext = ""; lastVolume = null; check(); }
    if (/^[\w-]{11}$/.test(e.data?.jamkeyOpen)) open(e.data.jamkeyOpen);
    if (Number.isInteger(e.data?.jamkeySetVolume)) setVolume(e.data.jamkeySetVolume);
    if (typeof e.data?.jamkeyMute === "boolean") mute(e.data.jamkeyMute);
  });
})();
