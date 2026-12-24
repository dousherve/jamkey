const french = document.documentElement.lang === "fr";

for (const pre of document.querySelectorAll("pre")) {
  const button = document.createElement("button"), code = pre.querySelector("code");
  const name = (text) => { button.textContent = text; };
  name(french ? "Copier" : "Copy");
  button.addEventListener("click", async () => {
    try {
      await navigator.clipboard.writeText(code.textContent.trimEnd());
      name(french ? "Copié" : "Copied");
      setTimeout(name, 1500, french ? "Copier" : "Copy");
    } catch { getSelection().selectAllChildren(code); } // ready for Cmd+C
  });
  const box = document.createElement("div");
  box.className = "code";
  pre.replaceWith(box);
  box.append(pre, button);
}
