# Les réglages

[English](../settings.md)

À quoi sert chaque réglage de jamkey, et sur quoi il est au départ.

Clique sur l'icône de jamkey dans la barre d'outils de Chrome. À part l'interrupteur et la langue, les réglages ont besoin que Live soit ouvert. Clique sur le chemin d'un dossier pour l'ouvrir dans le Finder.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/settings-dark.webp">
  <img alt="Le panneau de jamkey, avec son interrupteur et quatre groupes : téléphone, tempo et tonalités ; Enregistrement ; Jams ; Prods téléchargées. La langue est en bas." src="images/settings-light.webp" width="340">
</picture>

- **Contrôle par téléphone :** voir [Contrôler jamkey avec un téléphone](phone.md).
- **Régler le tempo de Live :** désactivé au départ. Une fois activé, chaque nouvelle prod met le tempo de Live sur son BPM, et les delays synchronisés suivent. Si tu changes le tempo dans Live, il reste jusqu'à la prod suivante. Un BPM estimé peut être faux.
- **Tonalités mémorisées :** le nombre de prods dont jamkey connaît la tonalité. **Tout oublier** oublie aussi celles que tu as choisies toi-même. La prod en cours garde la sienne jusqu'à ce que tu en ouvres une autre.

## Enregistrement

- **Carte son ou micro :** ce qui enregistre tes jams. **Automatique** prend une Scarlett s'il y en a une, sinon la carte son branchée qui a le plus d'entrées. Il ne prend jamais le micro du Mac, celui d'un iPhone, d'un casque ou d'une webcam : si c'est ce que tu veux, choisis-le ici. Si celle que tu as choisie n'est pas connectée, jamkey te le dit et n'enregistre rien d'autre à la place.
- **Micro branché sur :** l'entrée de la carte où est ton micro, la 1 au départ (la 2 sur une Scarlett Solo 4th Gen, la 5 sur une Vocaster : c'est là qu'est leur micro). jamkey la retient pour chaque carte.
- **Ce que tu entends :** les entrées où arrive le loopback de ta carte. Seulement pour les cartes que jamkey ne connaît pas et qui ont plus de deux entrées. Voir [Quelle carte son](recording.md#quelle-carte-son).

Un changement fait pendant un enregistrement compte pour le suivant.

## Jams

- **Voir tes jams :** ouvre la [page Jams](jams.md).
- **Enregistrer dans :** où vont les nouvelles jams, `~/Music/jamkey` au départ. Celles que tu as déjà restent où elles sont, et la page Jams ne montre que celles de ce dossier.
- **Garder aussi les prods :** activé au départ. Chaque prod qui joue 10 secondes ou plus pendant que tu enregistres est gardée dans le dossier de la jam. jamkey ne supprime jamais celles-là de lui-même.
- **Projets Ableton dans :** où **Ouvrir dans Ableton** crée ses projets, depuis une jam ou depuis YouTube, `~/Music/jamkey/Projects` au départ.
- **Template :** le set d'où partent les nouveaux projets, même ceux que tu crées dans la page Jams ou sur un téléphone. Au départ, c'est le plus récent dans `User Library > Templates`, le dossier de Live. Si tu en as plusieurs, choisis ici. Les sets avec « backup » dans leur nom ne sont pas dans la liste. S'il n'y en a qu'un, il n'y a rien à choisir, alors le réglage est caché.
- **Caler la prod sur la grille :** activé au départ. Dans les nouveaux projets, la première mesure de la prod commence sur une barre de mesure de Live, le plus souvent la mesure 2, et les voix se décalent avec elle. Désactivé, la prod commence au tout début du projet, qui est prêt quelques secondes plus tôt. Voir [Où va la prod dans un projet](how-it-works.md#où-va-la-prod-dans-un-projet).

## Prods téléchargées

- **Garder dans :** où vont les prods, `~/Music/jamkey/Prods` au départ. Les fichiers portent le titre de la vidéo, prêts à glisser dans Live.
- **Qualité :** pour toutes les prods que jamkey garde pour toi : celles que tu télécharges, celles de tes projets, et celles gardées avec tes jams. Celles que tu as déjà ne changent pas : pour en reprendre une dans une autre qualité, supprime d'abord son fichier.
  - **Moyenne**, au départ : un WAV en 44,1 kHz et 16 bits, le format habituel des prods. Environ 11 Mo par minute, donc 30 Mo pour la plupart des prods.
  - **Maximale :** un WAV en 48 kHz, la fréquence habituelle de YouTube, en 32 bits flottants. Les pics au-dessus de 0 dB ne sont pas écrêtés, et beaucoup de prods qui tapent fort en ont. Environ 23 Mo par minute, donc 70 Mo pour la plupart des prods. La différence s'entend à peine.
- **Supprimer :** seulement pour les prods téléchargées pour trouver leur tonalité, jamais pour celles que tu télécharges toi-même. Quand la tonalité d'une prod n'est pas écrite sur YouTube, jamkey en télécharge une petite version, 1 Mo à peu près, pour l'écouter. Il la supprime dès la tonalité trouvée, sauf si tu choisis de la garder 7, 30 ou 90 jours, ou pour toujours : là, il garde un `.m4a` d'environ 3 Mo, quelle que soit la qualité au-dessus.

jamkey ne supprime que les prods qu'il a gardées pour trouver leur tonalité. Télécharge, renomme ou déplace une de celles-là, ou sers-t'en dans Live, et elle est à toi pour de bon : jamkey voit le fichier `.asd` que Live met à côté.

## Langue

En bas du panneau : **English** ou **Français**. Au départ, c'est le français si Chrome est en français, et l'anglais sinon.

Les onglets YouTube et la page Jams changent tout de suite, et les messages dans Live aussi, à partir de la prod ou du projet qui suit. Les noms de dossiers et de fichiers sont les mêmes dans les deux langues. En français, les notes aussi changent : G♯ Minor devient Sol♯ mineur. AutoTune, lui, affiche toujours G#.

La langue dans laquelle tu chantes est un autre réglage, dans la [page Jams](lyrics.md). Au départ, c'est la première langue de ton Mac si jamkey sait l'écrire, et l'anglais sinon. Les téléphones ont [la leur](phone.md#bon-à-savoir).
