# Comment jamkey marche

[English](../how-it-works.md)

Les trois parties de jamkey, ce qu'il envoie sur Internet, et où il range ses fichiers.

Ces trois parties tournent sur ton Mac et se parlent entre elles :

1. **L'extension Chrome** (`extension/`) lit le titre et la description de la vidéo, affiche la tonalité sur YouTube, et contient le panneau des réglages et la page Jams.
2. **L'assistant** (`helper/`) est un petit programme en Python. Il trouve la tonalité, enregistre, télécharge, écrit les paroles et crée les projets. Il ne tourne que quand Live est ouvert.
3. **Le script de contrôle** (`live/jamkey/`) tourne dans Ableton Live. Il démarre et arrête l'assistant, règle Key et Scale sur chaque AutoTune, arme la piste de la personne qui chante, et remplit les projets.

## D'une prod à AutoTune

1. Tu ouvres une vidéo. L'extension envoie son titre et sa description à l'assistant.
2. L'assistant décide si c'est une prod : un titre avec des mots comme « type beat » ou « instrumental », ou une tonalité écrite quelque part.
3. Il cherche la tonalité dans le texte : « Key: F#m », « 140 BPM C minor », « Fa mineur » et plein d'autres façons de l'écrire.
4. S'il n'y en a pas, il télécharge une petite version du son et l'écoute avec [Essentia](https://essentia.upf.edu), une bibliothèque du Music Technology Group, à Barcelone. Il compare cinq façons de reconnaître une tonalité, et garde les autres réponses pour **Pas la bonne ?**. Si le BPM n'est pas écrit non plus, il le trouve en même temps : il cherche le tempo que toute la prod suit, du début à la fin. S'il n'y en a pas, ce n'est qu'une estimation.
5. Il envoie la tonalité au script de contrôle, qui change Key et Scale sur tous les AutoTune qui les affichent.
6. L'assistant retient la tonalité pour la prochaine fois.

## Comment une jam se cale

Pendant que tu enregistres, jamkey note où en était la prod sur YouTube, et à quel moment de l'enregistrement. Avec un loopback, il compare ensuite ce que la carte son a entendu avec la prod elle-même, pour placer ta voix pile au bon endroit. C'est comme ça qu'un projet peut avoir la prod propre et la voix sans effet, et sonner quand même comme ce que vous avez joué.

## Où va la prod dans un projet

Une prod commence rarement pile sur son premier « 1 ». Quand il crée un projet, jamkey écoute où sont les mesures de la prod avec le petit modèle de [Beat This!](https://github.com/CPJKU/beat_this), de l'université Johannes Kepler de Linz, et trouve la première à quelques millièmes de seconde près. La prod commence alors un peu plus tard, pour que ce « 1 » tombe au début d'une mesure : en général la mesure 2, ou la mesure 1 s'il y est déjà. Les voix bougent avec elle.

S'il n'est pas sûr, la prod commence au tout début du projet.

## Quand le BPM écrit est faux

Les beatmakers font aussi des fautes de frappe. Quand une prod est ouverte depuis 3 secondes, jamkey l'écoute pour vérifier son BPM, une seule fois par prod. Si celui qui est écrit n'a rien à voir avec ce qu'il entend, comme 189 pour une prod à 89, il affiche celui qu'il entend sur YouTube et sur le téléphone, avec un petit mot, et s'en sert pour le tempo de Live et dans les projets. La moitié ou le double, ce n'est pas une erreur : le BPM écrit reste.

## Ce qu'il envoie sur Internet

jamkey n'a ni compte, ni serveur qui ramasse quoi que ce soit. Il se sert d'Internet pour ça :

- **YouTube :** pour télécharger le son d'une prod, pour trouver sa tonalité ou vérifier son BPM et quand tu demandes la prod, et pour chercher depuis la page du téléphone. Le téléphone charge aussi les images des prods depuis YouTube.
- **Apple :** macOS peut télécharger une langue, la première fois que tu veux des paroles dans cette langue.
- **L'installation :** elle télécharge jamkey et les outils dont il a besoin, depuis GitHub et PyPI, là où sont les paquets Python.
- **PyPI :** jamkey met à jour yt-dlp, l'outil avec lequel il télécharge, parce que YouTube change souvent. Il en cherche un plus récent une fois par jour, et quand YouTube refuse une prod. Si tu as celui de Homebrew, il n'y touche pas, et prend le sien si YouTube le refuse.

Ta voix, tes jams et tes paroles restent sur ton Mac.

## Ce qui écoute sur ton Mac

| Port | Qui peut s'en servir |
|---|---|
| TCP 47810, sur ce Mac seulement | l'assistant. Il ne répond qu'aux demandes de l'extension jamkey. Une page web ne peut pas se faire passer pour elle |
| UDP 47811, sur ce Mac seulement | le script de contrôle dans Live |
| TCP 47812, sur le réseau local | la [page du téléphone](phone.md), seulement quand tu l'as activée. Chaque demande est signée avec le secret du code QR, qui lui-même n'est jamais envoyé. La connexion n'est pas chiffrée |

## Où sont les choses

| Où | Quoi |
|---|---|
| `~/Library/Application Support/jamkey` | jamkey lui-même |
| … `settings.json` | tes réglages |
| … `beats.json` | les tonalités mémorisées |
| … `phone.json`, `phone-list.json` | le secret des téléphones, et les dernières prods que leur page a montrées |
| … `recording.json` | seulement là pendant un enregistrement |
| … `helper.log` | le [journal](troubleshooting.md#les-journaux) de l'assistant |
| … `env-…` | Python et ce dont jamkey a besoin, sauf ce qui vient de Homebrew |
| `Remote Scripts/jamkey`, dans la bibliothèque utilisateur de Live (User Library) | le script de contrôle |
| `~/Library/Application Support/Google/Chrome/NativeMessagingHosts/com.jamkey.live.json` | permet à l'extension d'ouvrir Live |
| `~/Music/jamkey` | tes jams, tes prods, tes projets et les fichiers partagés, sauf si tu as choisi d'autres dossiers |

Pour travailler sur le code, voir [Travailler sur jamkey](contributing.md).
