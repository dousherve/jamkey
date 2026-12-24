// Builds the website: node site/build.mjs <folder>
// The home page is written in both languages in home.html, as [[English||Français]]. The docs are the Markdown files in docs/,
// and docs/fr/ has the same ones in French, under the same names.
// Fails, rather than leave something out, if a file is missing in either language or a link leads nowhere.
import { cpSync, existsSync, mkdirSync, readFileSync, readdirSync, statSync, writeFileSync } from "node:fs";
import { join, resolve } from "node:path";
import { Marked, Renderer } from "./marked/marked.js";

const SITE = "https://jamkey.dousherve.fr", GITHUB = "https://github.com/dousherve/jamkey";
const here = import.meta.dirname, repo = resolve(here, ".."), docs = resolve(process.env.DOCS ?? join(repo, "docs"));
if (!process.argv[2]) throw new Error("Where to? node site/build.mjs <folder>");
const out = resolve(process.argv[2]);
const read = (path) => readFileSync(path, "utf8");
const write = (path, text) => { mkdirSync(join(out, path, ".."), { recursive: true }); writeFileSync(join(out, path), text); };
const copy = (from, to) => cpSync(from, join(out, to), { recursive: true });
const escape = (text) => text.replace(/[&<>"]/g, (c) => `&#${c.charCodeAt()};`);
const plain = (html) => html.replace(/<[^>]+>/g, "").replace(/&(amp|lt|gt|quot|#39);/g, (_, name) => ({ amp: "&", lt: "<", gt: ">", quot: '"', "#39": "'" })[name]);

// French wants a non-breaking space before ? ! : ; and inside « ».
const spaced = (text) => text.replace(/ (?=[?!:;»])|(?<=«) /g, "\u00a0");
const say = (text, lang) => text.replace(/\[\[([^]*?)\|\|([^]*?)\]\]/g, (_, en, fr) => (lang === "fr" ? spaced(fr) : en));
const fill = (text, values) => text.replace(/\{\{(\w+)\}\}/g, (_, name) => values[name]);
const layout = read(join(here, "layout.html"));
// both: the page's addresses in the two languages, and the one for everybody else. The page for a wrong address has none.
function page(path, { lang = "en", title, description, kind, main, both }) {
  const url = `${SITE}/${path.replace(/(index)?\.html$/, "")}`;
  const alternate = Object.entries(both ?? {}).map(([to, at]) => `<link rel="alternate" hreflang="${to}" href="${SITE}${at}">`).join("\n");
  const other = both ? say(`[[<a href="${both.fr}" hreflang="fr" lang="fr">Français</a>||<a href="${both.en}" hreflang="en" lang="en">English</a>]]`, lang) : "";
  // <!--docs-->…<!--/docs--> is for the docs only.
  const part = say(layout, lang).replace(/<!--(\w+)-->([^]*?)<!--\/\1-->/g, (_, only, inside) => (only === kind ? inside : "")).replace('lang="en"', `lang="${lang}"`);
  // A long command breaks after a slash, not in the middle of a word.
  const breaks = main.replace(/<pre>[^]*?<\/pre>/g, (code) => code.replace(/(?<=[\w".])\/(?=\w)/g, "/<wbr>"));
  write(path, fill(part, { url, alternate, other, title: escape(title), description: escape(description), kind, main: breaks }));
}

// The docs, in the order that llms.txt names them.
const llms = read(join(docs, "llms.txt"));
const order = (name) => (llms.indexOf(`docs/${name}.md`) + 1 || Infinity);
const within = (folder) => readdirSync(join(docs, folder)).filter((f) => f.endsWith(".md")).map((f) => f.slice(0, -3));
const names = within("").sort((a, b) => order(a) - order(b) || a.localeCompare(b)), inFrench = within("fr");
for (const name of names) if (!inFrench.includes(name)) throw new Error(`docs/${name}.md has no docs/fr/${name}.md`);
for (const name of inFrench) if (!names.includes(name)) throw new Error(`docs/fr/${name}.md has no docs/${name}.md`);
const address = (name) => `/docs/${name.replace(/(^|\/)index$/, "$1")}`;
const broken = new Set();

function convert(name) {
  const headings = [], seen = {}, lang = name.startsWith("fr/") ? "fr" : "en";
  const marked = new Marked({
    walkTokens(token) {
      if (token.type !== "link" && token.type !== "image" || /^([a-z]+:|#|\/)/i.test(token.href)) return;
      const { pathname, hash } = new URL(token.href, `${SITE}/docs/${name}`), to = pathname.match(/^\/docs\/(.*?)(?:\.md)?$/)?.[1];
      if (lang === "fr" && names.includes(to)) broken.add(`docs/${name}.md: ${token.href} is in French too`);
      token.href = (to ? address(to) : `${GITHUB}/blob/main${pathname}`) + hash;
    },
    renderer: {
      heading({ tokens, depth }) {
        const html = this.parser.parseInline(tokens), text = plain(html);
        const slug = text.toLowerCase().trim().replace(/[^\p{L}\p{M}\p{N}\p{Pc}\- ]/gu, "").replaceAll(" ", "-"); // as GitHub does
        const id = slug in seen ? `${slug}-${++seen[slug]}` : ((seen[slug] = 0), slug);
        headings.push({ id, depth, text });
        return `<h${depth} id="${id}">${html}</h${depth}>\n`;
      },
      table(token) { return `<div class="table">${Renderer.prototype.table.call(this, token)}</div>\n`; },
    },
  });
  // Without its link to the other language, which is for GitHub: here, it's at the top of the page.
  const html = marked.parse(read(join(docs, `${name}.md`)).replace(/^\[(English|Français)\]\(.*\)\n+/m, ""));
  const title = headings.find((h) => h.depth === 1)?.text;
  if (!title) throw new Error(`docs/${name}.md has no title`);
  // What llms.txt says about it, or else its first paragraph.
  const about = llms.split(`docs/${name}.md): `)[1]?.split("\n")[0].replace(/^./, (c) => c.toUpperCase()) ?? plain(html.match(/<p>([^]*?)<\/p>/)?.[1] ?? title).replace(/\s+/g, " ");
  return { name, html: lang === "fr" ? spaced(html) : html, title, sections: headings.filter((h) => h.depth === 2), description: about };
}
if (!names.length) throw new Error(`No docs in ${docs}`);
const lists = {};
for (const lang of ["en", "fr"]) {
  const pages = names.map((name) => convert(lang === "fr" ? `fr/${name}` : name)), docsTitle = say("[[Docs||Doc]]", lang);
  const link = (p) => `<a href="${address(p.name)}">${escape(p.title)}</a>`;
  const list = lists[lang] = pages.map((p) => `<li>${link(p)}</li>`).join("\n");
  const index = { name: lang === "fr" ? "fr/index" : "index", lang, title: docsTitle, description: say("[[How to install and use jamkey.||Comment installer et utiliser jamkey.]]", lang), sections: [],
    html: `<h1>${docsTitle}</h1>\n<dl class="index">${pages.map((p) => `<dt>${link(p)}</dt><dd>${escape(p.description)}</dd>`).join("\n")}</dl>` };
  for (const p of [...pages, index]) {
    const inside = p.sections.length > 1 ? `<ul>${p.sections.map((s) => `<li><a href="#${s.id}">${escape(s.text)}</a></li>`).join("")}</ul>` : "";
    const nav = list.replace(link(p), (a) => a.replace("<a", '<a aria-current="page"') + inside);
    const name = p.name.replace("fr/", ""), en = address(name);
    page(`docs/${p.name}.html`, { lang, title: p === index ? `${docsTitle} · jamkey` : `${p.title} · ${say("[[jamkey docs||doc de jamkey]]", lang)}`, description: p.description, kind: "docs",
      both: { en, fr: address(`fr/${name}`), "x-default": en },
      main: `<article>${p.html}</article>\n<nav id="pages" aria-label="${docsTitle}"><ul>${nav}</ul></nav>` });
  }
}
cpSync(docs, join(out, "docs"), { recursive: true, filter: (f) => statSync(f).isDirectory() || /\.(md|png|jpe?g|gif|svg|webp|avif|mp4)$/i.test(f) });

// A made-up waveform: the voice comes in the second half.
const bar = (i) => 4 + 34 * Math.abs(Math.sin(i * 1.7) * Math.sin(i * 0.21 + 0.6));
const bars = (from, to) => Array.from({ length: to - from }, (_, i) => from + i).map((i) => `M${i * 4 + 2} ${(22 - bar(i) / 2).toFixed(1)}v${bar(i).toFixed(1)}`).join("");
const wave = `<path d="${bars(0, 80)}"/><path class="voice" d="${bars(34, 66)}"/>`, home = read(join(here, "home.html"));
const TITLE = "[[jamkey: AutoTune gets the beat’s key||jamkey : AutoTune prend la tonalité de la prod]]";
const DESCRIPTION = "[[Play a type beat on YouTube, and AutoTune in Ableton Live gets its key. Record the jam, and find the good moments afterwards. Free, for Mac.||Lance une prod sur YouTube, et AutoTune prend sa tonalité dans Ableton Live. Enregistre la jam, et retrouve les bons moments après. Gratuit, sur Mac.]]";
for (const lang of ["en", "fr"]) page(`${lang}/index.html`, { lang, kind: "home", title: say(TITLE, lang), description: say(DESCRIPTION, lang),
  both: { en: "/en/", fr: "/fr/", "x-default": "/" }, main: fill(say(home, lang), { docs: lists[lang], wave }) });
const LOST = `<article><h1>[[There’s nothing here||Il n’y a rien ici]]</h1>
<p>[[The address may have a typo, or the page has moved. Try the <a href="/">home page</a> or the <a href="/docs/">docs</a>.||L’adresse contient peut-être une faute, ou la page a changé de place. Essaie la <a href="/fr/">page d’accueil</a> ou la <a href="/docs/fr/">doc</a>.]]</p></article>`;
// The Caddyfile chooses between the two.
for (const lang of ["en", "fr"]) page(lang === "fr" ? "fr/404.html" : "404.html", { lang, kind: "lost", main: say(LOST, lang),
  title: say("[[Nothing here||Rien ici]] · jamkey", lang), description: say("[[This page doesn’t exist.||Cette page n’existe pas.]]", lang) });

copy(join(here, "static"), ".");
copy(join(repo, "install.sh"), "install.sh");
copy(join(docs, "llms.txt"), "llms.txt");
copy(join(repo, "extension/icons/on.svg"), "icon.svg");
copy(join(repo, "extension/icons/on-32.png"), "favicon.ico"); // for whoever asks without reading the page. It's a PNG: browsers don't mind
copy(join(repo, "helper/home-icon.png"), "apple-touch-icon.png");

// Every link, picture and anchor of every page, and every link in llms.txt.
const target = (path) => [path, `${path}.html`, `${path}/index.html`].map((p) => join(out, p)).find((p) => existsSync(p) && statSync(p).isFile());
const check = (from, href) => {
  const { origin, pathname, hash } = new URL(href, `${SITE}/${from.replace(/\.html$/, "")}`);
  if (origin !== SITE) return;
  const file = pathname === "/" ? join(out, "en/index.html") : target(decodeURI(pathname));
  if (!file || (hash && !read(file).includes(`id="${decodeURIComponent(hash.slice(1))}"`))) broken.add(`${from}: ${href}`);
};
for (const file of readdirSync(out, { recursive: true }).filter((f) => f.endsWith(".html")))
  for (const [, href] of read(join(out, file)).matchAll(/\s(?:href="|src="|srcset="|content="(?=https:))([^"]*)"/g)) check(file, href.replaceAll("&amp;", "&"));
for (const [, href] of llms.matchAll(/\]\(([^)\s]+)\)/g)) check("llms.txt", href);
if (broken.size) throw new Error(`Links that lead nowhere:\n${[...broken].join("\n")}`);
console.log(`Built ${names.length} docs pages and the home page, in both languages, in ${out}`);
