# Installer jamkey

[English](../install.md)

Installer jamkey pas à pas : une dizaine de minutes, surtout de l'attente, et c'est à faire une seule fois.

- [Ce qu'il te faut](#ce-quil-te-faut)
- [1. Installe les fichiers](#1-installe-les-fichiers)
- [2. Règle Live](#2-règle-live)
- [3. Ajoute jamkey à Chrome](#3-ajoute-jamkey-à-chrome)
- [4. Vérifie que ça marche](#4-vérifie-que-ça-marche)
- [Utiliser ton propre template](#utiliser-ton-propre-template)
- [Sur un autre Mac](#sur-un-autre-mac)
- [Mettre à jour](#mettre-à-jour)
- [Désinstaller](#désinstaller)

## Ce qu'il te faut

- **Un Mac.** Avec une puce Apple : macOS 15 ou plus récent. Avec un processeur Intel : macOS 12 ou plus récent. Pour savoir lequel tu as, choisis **menu Apple > À propos de ce Mac** : tu y verras Intel, ou Apple avec un numéro, comme M2.
- **Ableton Live 12.3 ou plus récent.** Le template en a besoin, et les mises à jour de Live 12 sont gratuites. jamkey est fait avec la version 12.4.17 Intro. Les autres versions et éditions n'ont pas été essayées. Pas besoin de Max for Live.
- **AutoTune, AutoTune Advanced ou Auto-Tune Artist**, d'Antares.
- **Google Chrome**, sur le même Mac, version 133 ou plus récente.
- **Pour enregistrer :** une carte son, ou n'importe quel micro. Voir [quelle carte son](recording.md#quelle-carte-son). L'enregistrement n'a pas encore été essayé avec une vraie carte.
- **Pour les paroles :** macOS 26 ou plus récent, une puce Apple, et les outils de ligne de commande d'Apple. Sans ça, tout le reste marche.

Pas besoin de Homebrew. Si tu l'as, avec les dernières versions de yt-dlp, deno et ffmpeg, jamkey s'en sert au lieu de télécharger les siens, et n'y touche jamais.

Sur les Mac Intel avec macOS 15 et 26, chaque version est installée et testée automatiquement, mais personne n'a encore dit comment ça se passe avec Live et Chrome. macOS 12 à 14 n'ont pas été essayés. Si tu as un Mac Intel, [raconte comment ça s'est passé](https://github.com/dousherve/jamkey/issues), en français si tu veux.

## 1. Installe les fichiers

Ouvre le Terminal : appuie sur Cmd+Espace, tape `Terminal` et appuie sur Entrée. Colle cette ligne et appuie sur Entrée :

```sh
curl -fsSL https://jamkey.dousherve.fr/install.sh | bash
```

Cette ligne télécharge un script et le lance. Tu peux [le lire avant](https://github.com/dousherve/jamkey/blob/main/install.sh).

Il télécharge ce dont jamkey a besoin, environ 125 Mo, en quelques minutes. Il ne demande aucun mot de passe, et parle français si c'est la première langue de ton Mac, anglais sinon. La première fois, il te propose aussi un **template**, le set d'où partent tes jams :

- Si tu as déjà des templates dans Live, il demande avant d'en ajouter un, et n'ajoute rien si tu ne dis pas oui. Il ne remplace jamais un des tiens.
- Il trouve quel AutoTune tu as. Si tu en as plusieurs, il demande lequel tu utilises. Si AutoTune n'est là qu'en VST3, il ne peut pas ajouter de template, parce qu'il lui faut l'Audio Unit. Prends alors [un set à toi](#utiliser-ton-propre-template), où le VST3 marche aussi. Ou rouvre l'installateur d'AutoTune, choisis l'Audio Unit (AU), et relance la commande avec [`--template yes`](#répondre-à-lavance).
- Il demande qui chante : un ou deux noms. Les pistes prennent ces noms, et les prises aussi. Si tu appuies juste sur Entrée, elles s'appellent Voice 1 et Voice 2.

Le template s'appelle `jamkey (AutoTune)`, `jamkey (AutoTune Advanced)` ou `jamkey (Auto-Tune Artist)`. Il a une piste pour la prod et une pour chaque voix, avec AutoTune et uniquement des effets de Live.

Pour les paroles, si l'installation dit qu'il manque les outils de ligne de commande d'Apple, lance `xcode-select --install`, puis la commande du dessus une deuxième fois.

### Répondre à l'avance

Tu peux donner les réponses avec la commande, par exemple quand personne n'est là pour les taper :

```sh
curl -fsSL https://jamkey.dousherve.fr/install.sh | bash -s -- --template advanced --singers "Nova, Juno"
```

- `--template` suivi de `autotune`, `advanced`, `artist`, `yes` (le meilleur pour ce Mac) ou `no` (aucun). Ça marche aussi plus tard, pour ajouter un template après une mise à jour ou une fois AutoTune installé.
- `--singers` suivi d'un ou deux noms, entre guillemets droits, séparés par une virgule.
- `--lang` suivi de `en` ou `fr` : la langue à parler, au lieu de celle du Mac.
- `--yes` ne demande rien et prend les réponses habituelles : un template si tu n'en as pas, avec le meilleur AutoTune de ce Mac.

## 2. Règle Live

Quitte Live s'il est ouvert, puis rouvre-le : il ne cherche les nouvelles surfaces de contrôle qu'au démarrage. Ouvre ses réglages avec Cmd+virgule. Ici, le nom français vient en premier, et le nom anglais entre parenthèses, si ton Live est en anglais.

1. **Réglages > Plug-Ins** (**Settings > Plug-Ins**) : active **Audio Units v2** (**Use Audio Units v2**). Le template de l'installation en a besoin. Si Live n'a jamais vu ton AutoTune, il le cherche à ce moment-là, et ça peut durer un peu.
2. **Réglages > Tempo & MIDI** (**Settings > Tempo & MIDI**, ou **Link, Tempo & MIDI** selon la version) : dans le premier menu **Surface de contrôle** (**Control Surface**) libre, choisis **jamkey**. Ne touche pas à l'entrée ni à la sortie à côté.
3. **Réglages > Audio** (**Settings > Audio**) : choisis ta carte son pour l'entrée et pour la sortie.
4. Dans le navigateur de Live, clique sur **Modèles** (**Templates**), fais un clic droit sur celui qui s'appelle **jamkey**, avec le nom de ton AutoTune derrière, et choisis d'en faire le Set par défaut (**Set Default Live Set**). Tous tes nouveaux sets partiront de là. Si tu préfères garder ton template à toi, va plutôt voir [ce qu'il lui faut](#utiliser-ton-propre-template).
5. Choisis **Fichier > Nouveau Set Live** (**File > New Live Set**).

Live retient tout ça.

## 3. Ajoute jamkey à Chrome

À la fin, l'installation ouvre la page des extensions de Chrome, `chrome://extensions`, et le dossier de jamkey dans le Finder.

1. Sur la page, active le **Mode développeur**, en haut à droite.
2. Fais glisser le dossier nommé `extension` du Finder sur la page. Ce dossier-là, pas une copie : Chrome le lit à cet endroit à chaque fois.
3. Recharge les onglets YouTube qui étaient déjà ouverts.
4. Clique sur la pièce de puzzle dans la barre d'outils de Chrome, puis sur la punaise à côté de jamkey, pour garder son icône sous les yeux.

Si ça ne marche pas en faisant glisser, clique sur **Charger l'extension non empaquetée** sur la page, fais glisser le dossier dans la fenêtre qui s'ouvre, et clique sur le bouton pour le sélectionner.

Pour revoir le dossier, colle ça dans le Terminal :

```sh
open -R ~/Library/Application\ Support/jamkey/extension
```

## 4. Vérifie que ça marche

Avec un nouveau set ouvert dans Live, lance une prod sur YouTube. Deux choses apparaissent :

- la tonalité, sur une ligne sous le titre
- un badge à côté du bouton J'aime, avec un point rouge et les noms de tes pistes de voix

**Key** et **Scale** changent sur tous les AutoTune dans Live. Sinon, va voir [Si ça ne marche pas](troubleshooting.md).

jamkey ne change que les nouveaux sets, ceux qui n'ont jamais été enregistrés. Une fois enregistré, un set est un projet : jamkey ne touche plus à sa tonalité, à son tempo ni à ses pistes, et te le dit sur YouTube. Pareil pour un set qui contient déjà de l'audio quand il s'ouvre, même sans nom : c'est peut-être Live qui l'a récupéré après un plantage. Pour refaire une jam, choisis **Fichier > Nouveau Set Live** (**File > New Live Set**).

## Utiliser ton propre template

Tu peux prendre un set à toi, avec tes effets, à la place de celui de l'installation. Voici ce qu'il lui faut :

- **Une piste audio par personne qui chante, avec AutoTune dessus.** Le nom de la piste est celui que tu vois sur YouTube, sur le téléphone et sur les prises. Avec plus de quatre pistes comme ça, la tonalité suit toujours, mais YouTube et le téléphone n'affichent plus les noms.
- **Key et Scale dans le panneau d'AutoTune.** C'est expliqué juste après.
- **Une piste audio sans AutoTune.** Dans les projets que jamkey crée, la prod va sur la première.
- **Aucun clip audio.** S'il y en a un, jamkey prend le set pour un projet et n'y touche pas.

Ensuite, enregistre-le deux fois :

- avec **Fichier > Sauvegarder Set Live comme Set par défaut…** (**File > Save Live Set As Default Set…**), pour que tous tes nouveaux sets partent de lui
- avec **Fichier > Sauvegarder Set Live comme modèle…** (**File > Save Live Set As Template…**), pour que jamkey le trouve quand il crée un projet

Ne mets pas le mot « backup » dans le nom du template : jamkey ignore ceux-là. Si tu as plusieurs templates, jamkey prend le plus récent, ou celui que tu choisis : clique sur l'icône de jamkey dans Chrome, puis choisis dans le menu **Template** des [réglages](settings.md#jams).

### Afficher Key et Scale

jamkey ne peut changer que ce que Live montre dans le panneau du plug-in. Pour chaque AutoTune de ton set :

1. En bas de Live, dans la barre de titre d'AutoTune, clique sur le triangle pour déplier son panneau.
2. Si **Key** et **Scale** y sont déjà, c'est bon pour celui-là.
3. Sinon, clique sur **Configure**, change Key puis Scale dans la fenêtre d'AutoTune, et clique encore sur **Configure**.

Auto-Tune Artist les affiche tout seul. Laisse son option **Learn Scale from MIDI** désactivée, et ne mets aucune note de son clavier en Bypass ou en Remove : il ne lui faut alors que Key et Scale.

Tu peux mélanger les trois versions dans un set, en Audio Units ou en VST3. Elles prennent toutes la même tonalité.

Avec une autre version, comme Auto-Tune Pro, jamkey règle la tonalité dès que Live affiche ses gammes par leur nom. Si ce ne sont que des numéros dans le panneau de Live, il ne change rien plutôt que de deviner : ouvre une fois la fenêtre du plug-in. Aucune autre version n'a été testée.

## Sur un autre Mac

Lance la même commande là-bas, et suis les mêmes étapes. L'installation trouve quel AutoTune a ce Mac et crée le template qui va avec.

Tu peux aussi installer depuis un dossier, par exemple reçu par AirDrop, ou un clone du [dépôt](https://github.com/dousherve/jamkey). Dans le Terminal, tape `bash` et une espace, glisse le fichier `install.sh` du dossier dans la fenêtre, et appuie sur Entrée. Si le Mac demande d'autoriser le Terminal à accéder aux Téléchargements, accepte. Il faut quand même Internet. Tu peux supprimer le dossier après.

Un Mac Intel a tout, sauf les paroles. Celles qui ont été écrites sur un autre Mac s'affichent quand même si tu copies le dossier de la jam.

## Mettre à jour

Lance la même commande. Pendant un enregistrement, elle refuse : arrête-le d'abord.

```sh
curl -fsSL https://jamkey.dousherve.fr/install.sh | bash
```

Elle ne demande rien, et tes réglages, tes jams et tes templates restent comme ils sont. À la fin, elle te dit ce qu'il reste à faire parmi ces étapes :

1. Quitte Live et rouvre-le.
2. Avec Live ouvert, reviens dans Chrome : l'extension redémarre toute seule. Puis recharge tes onglets YouTube.

L'extension attend pendant un enregistrement, quand ses réglages sont ouverts, et quand tu écris, écoutes ou choisis un passage dans la page Jams. Sinon, cette page revient toute seule, là où tu en étais.

Depuis la version 0.23.2 ou une plus ancienne, il y a une étape de plus, pour la dernière fois : dans `chrome://extensions`, clique sur la flèche qui recharge jamkey avant de recharger les onglets.

Si tu as installé depuis un clone, lance `git pull`, puis `./install.sh`.

## Désinstaller

1. Quitte Live.
2. Dans le Terminal :

   ```sh
   curl -fsSL https://jamkey.dousherve.fr/install.sh | bash -s -- uninstall
   ```

3. Dans `chrome://extensions`, clique sur **Supprimer**, sous jamkey.
4. Dans Live, si un menu **Surface de contrôle** (**Control Surface**) affiche encore jamkey dans **Réglages > Tempo & MIDI** (**Settings > Tempo & MIDI**), choisis Aucun (None).

Ça supprime aussi tes réglages de jamkey et les tonalités qu'il avait mémorisées. Tes jams, tes prods et tes projets restent dans `~/Music/jamkey`, ou dans les dossiers que tu as choisis, et tes templates restent dans Live. Supprime-les toi-même si tu n'en veux plus.
