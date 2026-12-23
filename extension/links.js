// Messages end with the folder they talk about, as in "Saved in ~/Music/jamkey": make it a link that opens it in the Finder.
function writeWithLink(el, text, open) {
  if (el.written === text) return; // written again every few seconds: keep the link you may be clicking
  el.written = text;
  const [, words, path] = text.match(/^(.*? in )([~/].*)$/) ?? [, text, ""];
  el.replaceChildren(...(words ? [words] : []));
  if (!path) return;
  const link = document.createElement("a");
  link.href = "#";
  link.title = "Open in the Finder";
  link.textContent = path;
  link.addEventListener("click", (e) => { e.preventDefault(); e.stopPropagation(); open(path); });
  el.append(link);
}
