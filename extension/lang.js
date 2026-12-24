// English and French, for the badge, the settings sheet, the Jams page and the service worker.
// English is in the code: t("Saved in {folder}", { folder }). Its French is here.
// Ordinary spaces: the ones French wants before ? ! : ; and inside « » are made non-breaking below.
const FRENCH = {
  // Keys
  "{note} Minor": "{note} mineur",
  "{note} Major": "{note} majeur",
  "Chromatic": "Chromatique",
  // Everywhere
  "Jams": "Jams",
  "Browse your jams": "Voir tes jams",
  "Open in the Finder": "Ouvrir dans le Finder",
  "Open Ableton": "Ouvrir Ableton",
  "Restart Ableton Live to finish updating jamkey.": "Redémarre Ableton Live pour finir la mise à jour de jamkey.",
  "Saved in {folder}": "Enregistré dans {folder}",
  // The toolbar icon
  "jamkey is on": "jamkey est activé",
  "jamkey is off": "jamkey est désactivé",
  // The badge
  "from the description": "trouvée dans la description",
  "heard in the audio": "trouvée à l'écoute",
  "picked by you": "choisie par toi",
  "Who's singing": "Qui est au micro",
  "That was good: find it again in your jams": "C'était bon : retrouve ce moment dans tes jams",
  "Key sent to AutoTune": "Tonalité envoyée à AutoTune",
  "Wrong key?": "Pas la bonne ?",
  "Try the next likely key (Option+K)": "Essayer l'autre tonalité probable (Option+K)",
  "Try again": "Réessayer",
  "Forget and find again": "Oublier et chercher à nouveau",
  "Stop recording": "Arrêter l'enregistrement",
  "Record this jam": "Enregistrer la jam",
  "Jam saved": "Jam enregistrée",
  "jamkey needs Ableton": "jamkey a besoin d'Ableton",
  "Opening Ableton…": "Ouverture d'Ableton…",
  "jamkey: reload this page": "jamkey : recharge la page",
  "Ableton isn't answering": "Ableton ne répond pas",
  "The video says {written} BPM. jamkey hears {bpm} and trusts itself.": "La vidéo dit {written} BPM. jamkey entend {bpm} et se fait confiance.",
  "“{project}” is open in Ableton: its key stays": "« {project} » est ouvert dans Ableton : sa tonalité reste",
  "No AutoTune with Key and Scale in this set": "Pas d'AutoTune avec Key et Scale dans ce set",
  "Finding the key…": "Recherche de la tonalité…",
  "Couldn't find the key, pick it here": "Pas trouvée, choisis-la ici",
  "{who} is singing. Click to turn the mic off in Ableton.": "{who} est au micro. Clique pour couper le micro dans Ableton.",
  "Give the mic to {who}": "Passer le micro à {who}",
  "No mic in Ableton. Is the sound card connected?": "Pas de micro dans Ableton. Carte son branchée ?",
  "Get this beat": "Récupérer la prod",
  "Download the beat": "Télécharger la prod",
  "Beat downloaded": "Prod téléchargée",
  "Project name": "Nom du projet",
  "Return makes the project, Escape cancels": "Entrée crée le projet, Échap annule",
  "Downloading the beat…": "Téléchargement de la prod…",
  "The beat is in {folder}": "La prod est dans {folder}",
  "The download was cut short: Ableton closed or opened another set. Try again.": "Téléchargement interrompu : Ableton s'est fermé ou a ouvert un autre set. Réessaie.",
  "The project is in {folder}": "Le projet est dans {folder}",
  "Open it after the jam: the project is in {folder}": "À ouvrir après la jam : le projet est dans {folder}",
  // The settings sheet
  "On · {keys} to switch": "Activé · {keys} pour changer",
  "Off · {keys} to switch": "Désactivé · {keys} pour changer",
  "Turning off stops the recording": "Désactiver coupe l'enregistrement",
  "Language": "Langue",
  "Recording": "Enregistrement",
  "Stop": "Arrêter",
  "Saving…": "Sauvegarde…",
  "Not detected as a beat": "Pas reconnu comme une prod",
  "Use it": "L'utiliser",
  "Open": "Ouvrir",
  "The settings show up here when it's ready.": "Les réglages s'afficheront ici dès qu'il sera prêt.",
  "It couldn't be opened from here. Open it yourself, or install jamkey again.": "Impossible de l'ouvrir d'ici. Ouvre-le toi-même, ou réinstalle jamkey.",
  "It's open, but jamkey isn't on in it. In Live, check Settings > Tempo & MIDI.": "Il est ouvert, mais jamkey n'y est pas activé. Dans Live, regarde Réglages > Tempo & MIDI.",
  "Open it to sync keys and change the settings.": "Ouvre-le pour synchroniser la tonalité et changer les réglages.",
  "Set Live's tempo": "Régler le tempo de Live",
  "To the beat's BPM, even an estimate (~)": "Sur le BPM de la prod, même estimé (~)",
  "Remembered keys": "Tonalités mémorisées",
  "{n} beat": "{n} prod",
  "{n} beats": "{n} prods",
  "Forget all": "Tout oublier",
  "Sure? Forget all": "Vraiment tout ?",
  "Sound card or mic": "Carte son ou micro",
  "Automatic": "Automatique",
  "None connected": "Rien de branché",
  "Not connected": "Non connecté",
  "Mic plugged into": "Micro branché sur",
  "Input {n}": "Entrée {n}",
  "What you hear": "Ce que tu entends",
  "If it has a loopback": "Si ta carte a un loopback",
  "Not recorded": "Non enregistré",
  "Inputs {n} and {next}": "Entrées {n} et {next}",
  "Save in": "Enregistrer dans",
  "Change": "Changer",
  "Change the folder for your jams": "Changer le dossier de tes jams",
  "Change the folder for Ableton projects": "Changer le dossier des projets Ableton",
  "Change the folder for downloaded beats": "Changer le dossier des prods téléchargées",
  "Save the beats too": "Garder aussi les prods",
  "In the jam's folder, after 10 seconds": "Dans le dossier de la jam, après 10 s",
  "Ableton projects in": "Projets Ableton dans",
  "Template": "Template",
  "For new projects": "Nouveaux projets",
  "The latest": "Le plus récent",
  "Put the beat on the grid": "Caler la prod sur la grille",
  "In new projects": "Dans les nouveaux projets",
  "It's gone, choose another": "Il n'est plus là, choisis-en un autre",
  "Downloaded beats": "Prods téléchargées",
  "Delete": "Supprimer",
  "Quality": "Qualité",
  "Medium": "Moyenne",
  "Highest": "Maximale",
  "WAV, 44.1 kHz, 16-bit\n11 MB a minute": "WAV, 44,1 kHz, 16 bits\n11 Mo par minute",
  "WAV, 48 kHz, 32-bit float\n23 MB a minute": "WAV, 48 kHz, 32 bits flottants\n23 Mo par minute",
  "Never the ones you download": "Jamais celles que tu télécharges",
  "Once the key is found": "Dès la tonalité trouvée",
  "After 7 days": "Après 7 jours",
  "After 30 days": "Après 30 jours",
  "After 90 days": "Après 90 jours",
  "Never": "Jamais",
  "Keep in": "Garder dans",
  "Control from a phone": "Contrôle par téléphone",
  "Not working": "Problème",
  "On": "Activé",
  "Settings": "Réglages",
  "On the same Wi-Fi. Turn it off when you're not at home.": "Sur le même Wi-Fi. Désactive-le quand tu n'es pas chez toi.",
  "Scan with the phone's camera": "Scanne avec l'appareil photo du téléphone",
  "Whoever has this code can control jamkey until you click Disconnect.": "Avec ce code, on peut contrôler jamkey jusqu'à ce que tu cliques sur Déconnecter.",
  "QR code": "Code QR",
  "{n} phone": "{n} téléphone",
  "{n} phones": "{n} téléphones",
  "Disconnect": "Déconnecter",
  // The Jams page
  "Jams · jamkey": "Jams · jamkey",
  "Search lyrics, titles, names and notes": "Chercher des paroles, un titre, un nom, une note",
  "Search": "Chercher",
  "The language you sing in": "La langue dans laquelle tu chantes",
  "Lyrics": "Paroles",
  "Lyrics need macOS 26 or later and a Mac with an Apple chip. Everything else works.": "Il faut macOS 26 ou plus récent et un Mac avec une puce Apple pour avoir les paroles. Tout le reste marche.",
  "Lyrics need Apple's command line tools. In Terminal, run xcode-select --install, then install jamkey again.": "Il manque les outils de ligne de commande d'Apple pour avoir les paroles. Dans le Terminal, lance xcode-select --install, puis réinstalle jamkey.",
  "French": "Français",
  "English": "Anglais",
  "Spanish": "Espagnol",
  "German": "Allemand",
  "Italian": "Italien",
  "Portuguese": "Portugais",
  "Off": "Désactivées",
  "Show": "Afficher",
  "All": "Toutes",
  "Starred": "Favorites",
  "Star": "Favorite",
  "Loading your jams…": "Chargement de tes jams…",
  "Opening Ableton… Your jams show up here when it's ready.": "Ouverture d'Ableton… Tes jams s'afficheront ici dès qu'il sera prêt.",
  "Open Ableton to see your jams.": "Ouvre Ableton pour voir tes jams.",
  "Nothing has all these words. The closest lines:": "Rien ne contient tous ces mots. Les lignes les plus proches :",
  "Nothing found for “{words}”.": "Rien trouvé pour « {words} ».",
  "Nothing found for “{words}” in starred beats.": "Rien trouvé pour « {words} » dans les favorites.",
  "Some lyrics are still being written.": "Des paroles sont encore en cours d'écriture.",
  "No starred beats yet. Click a star here, or on the badge while you record.": "Pas encore de favorites. Clique sur une étoile ici, ou sur celle du badge pendant que tu enregistres.",
  "No jams yet. Click the red dot on a beat's badge to record one.": "Pas encore de jam. Clique sur le point rouge du badge d'une prod pour en enregistrer une.",
  "Name of this jam": "Nom de la jam",
  "Show in Finder": "Afficher dans le Finder",
  "{time} long": "durée {time}",
  "Beats of this jam": "Prods de cette jam",
  "Fold (Option-click: all jams)": "Replier (Option + clic : toutes les jams)",
  "Unfold (Option-click: all jams)": "Déplier (Option + clic : toutes les jams)",
  "{n} beat without singing": "{n} prod sans voix",
  "{n} beats without singing": "{n} prods sans voix",
  "{who} for {time}": "{who} pendant {time}",
  "Voice": "Voix",
  "Play": "Écouter",
  "Pause": "Pause",
  "Click to listen from here, drag to choose a passage": "Clique pour écouter à partir d'ici, glisse pour choisir un passage",
  "Open Ableton to listen to your jams.": "Ouvre Ableton pour écouter tes jams.",
  "Listen from here": "Écouter à partir d'ici",
  "Show all {n} lines": "Voir les {n} lignes",
  "Show fewer": "Réduire",
  "Copy": "Copier",
  "Copied": "Copié",
  "Couldn't copy": "Copie impossible",
  "Writing the lyrics…": "Écriture des paroles…",
  "Couldn't write the lyrics. Details are in helper.log.": "Impossible d'écrire les paroles. Les détails sont dans helper.log.",
  "No words heard.": "Aucun mot reconnu.",
  "Delete this jam": "Supprimer cette jam",
  "Delete this beat from the jam": "Supprimer cette prod de la jam",
  "Delete “{name}”?": "Supprimer « {name} » ?",
  "The whole jam goes to the Trash, with its lyrics and notes.": "Toute la jam va à la corbeille, avec ses paroles et ses notes.",
  "It's the last beat of this jam, so the whole jam goes to the Trash, with its lyrics and notes.": "C'est la dernière prod de cette jam : toute la jam va donc à la corbeille, avec ses paroles et ses notes.",
  "Everything recorded over this beat ({time} in all) is erased from the jam, with its lyrics, star and note. A copy goes to the Trash first.": "Tout ce qui a été enregistré sur cette prod ({time} en tout) est effacé de la jam, avec ses paroles, son étoile et sa note. Une copie va d'abord à la corbeille.",
  "Ableton projects and shared files stay.": "Les projets Ableton et les fichiers partagés restent.",
  "Cancel": "Annuler",
  "Deleting…": "Suppression…",
  "Add a note": "Ajouter une note",
  "Not saved yet. Open Ableton, and leave this page open until then.": "Pas encore enregistré. Ouvre Ableton, et laisse cette page ouverte en attendant.",
  "Note": "Note",
  "Share": "Partager",
  "Share this part": "Partager ce passage",
  "Making the file…": "Création du fichier…",
  "Send": "Envoyer",
  "Make a new one": "En refaire un",
  "Open in Ableton": "Ouvrir dans Ableton",
  "Open {from} to {to} in Ableton": "Ouvrir de {from} à {to} dans Ableton",
  "Open the project": "Ouvrir le projet",
  "Opening…": "Ouverture…",
  "Making the project…": "Création du projet…",
  "That didn't work. Details are in helper.log.": "Ça n'a pas marché. Les détails sont dans helper.log.",
  "Open Ableton first, then try again.": "Ouvre d'abord Ableton, puis réessaie.",
};

// Chrome's own language, until you choose one in the settings sheet.
const CHROME = chrome.i18n.getUILanguage().startsWith("fr") ? "fr" : "en";
const language = async () => (await chrome.storage.local.get({ lang: CHROME })).lang;
let lang = CHROME;

// A value called {note} is a key's. In the code it's "G#" or "Bb"; people see G♯ and B♭, or Sol♯ and Si♭ in French.
const NOTE_NAMES = { C: "Do", D: "Ré", E: "Mi", F: "Fa", G: "Sol", A: "La", B: "Si" };
const noteName = (note, to) => (to === "fr" ? NOTE_NAMES[note[0]] : note[0]) + note.slice(1).replace("#", "♯").replace("b", "♭");
const french = (words) => words.replace(/ (?=[?!:;»])|(?<=«) /g, "\u00a0");
const t = (words, values = {}, to = lang) => (to === "fr" ? french(FRENCH[words] ?? words) : words).replace(/\{(\w+)\}/g, (_, name) => (name === "note" ? noteName(values.note, to) : values[name]));
// "1 beat", "2 beats". French says "0 prod".
const count = (n, one, many) => t(new Intl.PluralRules(lang).select(n) === "one" ? one : many, { n });
const listed = (names) => new Intl.ListFormat(lang === "fr" ? "fr" : "en-GB").format(names);

// Write words() somewhere on the page: its text, or its title, ariaLabel, placeholder… It's written again when the
// language changes, or when you call what this returns.
function say(node, words, where = "textContent", put = (text) => { node[where] = text; }) {
  const write = () => put(words());
  (node.said ??= {})[where] = write;
  write();
  return write;
}
function* inside(root) {
  const walker = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT | NodeFilter.SHOW_TEXT);
  do yield walker.currentNode; while (walker.nextNode());
}
// The texts written in the HTML. A template's are translated in each copy.
function translate(root) {
  for (const node of [...inside(root)]) {
    if ((node.parentElement ?? node).translate === false) continue; // translate="no": the names of the languages
    if (node.nodeType === Node.TEXT_NODE) {
      const all = node.data, words = all.trim();
      if (words in FRENCH) say(node, () => all.replace(words, () => t(words)), "data");
    } else {
      for (const [name, where] of [["title", "title"], ["aria-label", "ariaLabel"], ["placeholder", "placeholder"]]) {
        const words = node.getAttribute?.(name);
        if (words in FRENCH) say(node, () => t(words), where);
      }
    }
  }
}

const followers = [];
// Called when the language changes, once the texts written with say() have.
const onLanguage = (follow) => followers.push(follow);
const pages = []; // what's on screen: a document, or the badge
function change(to) {
  if (to === lang) return;
  lang = to;
  for (const page of pages) for (const node of inside(page)) for (const write of Object.values(node.said ?? {})) write();
  for (const follow of followers) follow();
}
chrome.storage.onChanged.addListener((changes) => changes.lang && change(changes.lang.newValue ?? CHROME));
const languageReady = language().then(change);

// Keep this page, or the badge, in the chosen language from now on.
function speak(page) {
  const html = page.documentElement ?? page.host;
  const tag = () => { html.lang = lang; };
  pages.push(page);
  translate(page);
  tag();
  onLanguage(tag);
  if (page !== document) return;
  html.style.visibility = "hidden"; // no flash of the other language
  languageReady.finally(() => { html.style.visibility = ""; });
}
