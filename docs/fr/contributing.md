# Travailler sur jamkey

[English](../contributing.md)

Signaler un problème, proposer une idée, ou changer le code et lancer les tests.

Les bugs et les idées vont dans [les issues](https://github.com/dousherve/jamkey/issues), en français si tu veux. Pour un bug, dis quel Mac, quel macOS, quel Live, quel AutoTune et quelle carte son tu as, et ce que disent les [journaux](troubleshooting.md#les-journaux). Enlève d'abord tout ce qui est personnel.

En envoyant du code, tu acceptes de le publier sous la licence de jamkey, `AGPL-3.0-only`.

## Se préparer

```sh
git clone https://github.com/dousherve/jamkey.git
cd jamkey
./install.sh
```

Lancé depuis un clone, `install.sh` installe ce dossier-là. Après un changement, relance-le, puis :

- pour `helper/` ou `live/` : redémarre Live. Pour l'assistant seul, ouvrir un autre set suffit
- pour `extension/` : clique sur la flèche qui recharge jamkey dans `chrome://extensions`, et recharge les onglets YouTube. Quand la version change dans `manifest.json`, l'extension se recharge toute seule, une fois par version, quand tu changes d'onglet ou que tu reviens dans Chrome (`update()` dans `background.js`)

Il n'y a rien à compiler, à part le petit outil en Swift pour les paroles, et l'installation s'en charge.

## Comment le code est rangé

### `extension/` : Chrome

| Fichier | Ce qu'il fait |
|---|---|
| `content.js` | ce que tu vois sur YouTube : la tonalité et le badge |
| `page.js` | tourne dans la page de YouTube : lit la vidéo, règle le volume, ouvre une autre prod |
| `background.js` | le service worker : porte les demandes à l'assistant, ouvre Live, affiche REC |
| `popup.html`, `popup.js` | le panneau des réglages |
| `jams.html`, `jams.js` | la page Jams |
| `lang.js` | tous les textes en français. L'anglais est dans le code |
| `shared.js` | ce que les trois ont en commun |
| `_locales/` | les deux textes que Chrome affiche lui-même |

### `helper/` : Python

| Fichier | Ce qu'il fait |
|---|---|
| `server.py` | répond à l'extension, et suit la prod en cours |
| `keyparse.py` | trouve la tonalité et le BPM dans le texte |
| `analyze.py` | les trouve dans le son |
| `bars.py`, `bars.npz` | trouve où commencent les mesures d'une prod, pour un projet ; le modèle avec lequel il écoute |
| `beatname.py` | trouve le nom d'une prod dans son titre |
| `beatfiles.py` | télécharge, garde et supprime les prods |
| `jam.py`, `record.py` | démarrent et arrêtent un enregistrement ; enregistrent la carte son, dans un processus à part |
| `cards.py` | trouve la bonne carte son et ses entrées |
| `jamlog.py` | lit et écrit le journal d'une jam |
| `jambeats.py` | garde les prods d'une jam |
| `library.py` | fait la liste des jams pour la page, et supprime ce que tu lui demandes |
| `sound.py` | trouve la voix, et la cale sur la prod |
| `project.py` | crée le projet Ableton, à partir d'une jam ou d'une prod seule |
| `share.py` | crée les fichiers à envoyer |
| `lyrics.py`, `transcribe.swift` | écrivent les paroles, avec la transcription intégrée à macOS |
| `phone.py`, `phone.html`, `qr.py` | la page pour les téléphones, et son code QR |
| `settings.py` | les réglages, et la fenêtre pour choisir un dossier |
| `lang.py` | les messages de l'assistant en français. Chaque demande dit quelle langue elle veut |
| `ytdlp.py` | trouve yt-dlp, deno et ffmpeg, et met à jour la copie de jamkey |
| `newtemplate.py` | crée un template pour l'installation, à partir de ceux de `templates/` |
| `open_live.sh` | la seule partie qui tourne quand Live est fermé : Chrome la lance pour ouvrir Live |

### `live/jamkey/` : Ableton Live

Un seul fichier, `__init__.py` : le script de contrôle.

### Le reste

- `templates/` : un set Live pour chaque AutoTune
- `install.sh` : installe, met à jour et désinstalle jamkey
- `docs/` : ces pages, qui sont aussi sur [le site](https://jamkey.dousherve.fr/fr/). Ses fichiers à lui sont dans `site/`

## Les tests

Installe d'abord jamkey : la plupart des tests se servent de son Python. Ils font semblant pour tout : cartes son, téléphones, transcription, Chrome, YouTube et Live. Rien n'est enregistré, et tes jams, tes réglages et tes sets à toi ne bougent pas. `test_server.py` a besoin d'Internet, et `test_extension.py` et `test_phone.py` ont besoin de [Node](https://nodejs.org).

```sh
PYTHON=~/Library/"Application Support"/jamkey/venv/bin/python
for test in tests/test_*.py; do "$PYTHON" "$test" || echo "FAILED: $test"; done
```

| Test | Ce qu'il vérifie |
|---|---|
| `test_keyparse.py`, `test_beatname.py` | lire les tonalités, les BPM et les noms dans les titres |
| `test_analyze.py`, `test_bars.py` | trouver un BPM et les mesures à l'écoute, sur des prods inventées |
| `test_server.py` | trouver une tonalité, avec le vrai YouTube |
| `test_jam.py`, `test_cards.py` | l'enregistrement |
| `test_library.py`, `test_project.py` | la page Jams, les projets et les téléchargements |
| `test_delete.py` | supprimer une jam ou une prod d'une jam, avec une fausse corbeille |
| `test_lyrics.py` | les paroles : avec une fausse transcription, puis la vraie sur une phrase parlée |
| `test_phone.py` | la page du téléphone |
| `test_settings.py` | les réglages et les dossiers |
| `test_live.py` | le script de contrôle |
| `test_extension.py` | l'extension |
| `test_install.py`, `test_newtemplate.py` | l'installation, et les templates qu'elle crée |
| `test_ytdlp.py` | choisir yt-dlp et le mettre à jour |
| `test_lang.py` | que chaque texte a son français |

## Le style

- Chaque texte existe en anglais et en français. En français, jamkey dit « tu », et les notes sont Do Ré Mi. Un « beat » est une « prod ».
- Des mots simples et des phrases courtes, dans l'app comme dans ces pages.
- Le moins de dépendances possible.
- jamkey ne supprime jamais une jam, ni une partie d'une jam, de lui-même : seulement quand tu le demandes dans la page Jams, et ça va à la corbeille. Il ne change jamais un set sauvegardé. Il faut que ça reste comme ça.
- Si tu changes ce que l'app fait ou dit, change aussi sa page dans `docs/`.
- Chaque page de `docs/` est aussi en français dans `docs/fr/`, sous le même nom. Si tu changes une page, change les deux langues.
