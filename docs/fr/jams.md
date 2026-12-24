# Tes jams

[English](../jams.md)

Une page pour réécouter tes jams, retrouver une phrase, partager un passage, ou l'ouvrir dans Ableton.

Clique sur le dernier bouton du badge, ou sur l'icône de jamkey dans la barre d'outils de Chrome, puis sur **Voir tes jams**. Live doit être ouvert.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/jams-dark.webp">
  <img alt="La page Jams. Une jam appelée Vendredi, tard a une flèche pour la replier, une corbeille et le bouton Afficher dans le Finder. Elle a deux prods, chacune avec une forme d'onde où la voix est en vert, le début des paroles, une corbeille, une étoile, une note, et les boutons Partager et Ouvrir dans Ableton." src="images/jams-light.webp">
</picture>

- **Ce que tu vois :** tes jams, la dernière en premier, avec les prods sur lesquelles tu as chanté. Les favorites passent devant, et celles où personne n'a chanté sont repliées, sauf si elles ont une étoile ou une note. La voix est en vert dans la forme d'onde.
- **Écouter :** clique sur le bouton de lecture, ou n'importe où dans la forme d'onde. Tu entends ce que tu entendais en direct, si ta carte son a un [loopback](recording.md#quelle-carte-son).
- **Paroles :** ce qui a été chanté est écrit sous chaque prod, avec le nom de qui chante si vous étiez plusieurs dans la jam. Un trait vertical sous un nom veut dire que c'est toujours la même personne qui chante. Clique sur une ligne pour écouter à partir de là. Voir [Les paroles](lyrics.md).
- **Chercher :** dans les paroles, les titres, les noms et les notes. Les accents et les majuscules ne comptent pas, et le début d'un mot suffit. Si rien ne contient tous tes mots, tu as les lignes les plus proches.
- **Étoile, nom, note :** mets une étoile aux prods qui te plaisent, clique sur la date d'une jam pour lui donner un nom, et ajoute une note sous n'importe quelle prod. **Favorites**, en haut, ne montre que celles avec une étoile.
- **Replier :** la flèche à côté du nom d'une jam cache ses prods, et ça reste comme ça la fois d'après. Clique dessus en gardant Option appuyée pour replier ou déplier toutes les jams. La recherche et **Favorites** montrent toujours ce qu'elles trouvent.
- **Afficher dans le Finder :** ouvre le dossier de la jam. Voir [ce qu'il y a dedans](recording.md#où-ça-va).

## Supprimer

Clique sur la petite corbeille, puis sur **Supprimer** pour confirmer. Live doit être ouvert.

- **Une jam :** la corbeille à côté de son nom. Tout son dossier va à la corbeille du Mac. Pour la récupérer, fais glisser le dossier de la corbeille vers celui des jams, `~/Music/jamkey` au départ.
- **Une prod dans une jam :** la corbeille sur sa carte. Ce qui a été enregistré à chaque fois qu'elle a joué est effacé de `voice.wav` et de `heard.wav`, et elle disparaît des paroles et de `prods.txt`, avec son étoile, sa note, et son fichier dans le dossier `Prods` de la jam. Les autres prods ne changent pas. Avant ça, une copie va à la corbeille : un dossier avec le nom de la prod et celui de la jam, où il y a le son, la prod, et la note et les paroles dans `Beat.txt`. Tu peux l'écouter, mais pas la remettre dans la jam.
- **La dernière prod d'une jam :** toute la jam va à la corbeille. Celles qui sont repliées sous « prods sans voix » comptent aussi.

La place sur le disque se libère quand tu vides la corbeille. Tes projets Ableton, les fichiers dans `Shared` et les prods de ton dossier `Prods` à toi restent toujours. Mais si tu as glissé toi-même des fichiers d'une jam dans un set, ce set en a besoin : dans Live, fais d'abord **Fichier > Réunir et sauvegarder** (**File > Collect All and Save**).

La jam en cours d'enregistrement ne peut pas être supprimée : arrête-la d'abord.

## Partager

**Partager** crée un petit `.m4a` de ce que tu entendais, prod et voix, et ouvre le menu de partage du Mac pour l'envoyer. Pour ne partager qu'un passage, sélectionne-le d'abord en glissant dans la forme d'onde.

Si le bouton devient **Envoyer**, c'est que le fichier a été un peu long à faire : clique dessus pour ouvrir le menu. Les fichiers restent dans `~/Music/jamkey/Shared`.

## Ouvrir dans Ableton

**Ouvrir dans Ableton** demande un nom, crée un projet à partir de ton template et l'ouvre. Pour ne prendre qu'un passage, sélectionne-le d'abord en glissant dans la forme d'onde.

Dans le projet :

- la prod entière est sur la première piste sans AutoTune, et Live a déjà le bon tempo et la bonne tonalité. Si jamkey est sûr de l'endroit où commencent les mesures de la prod, elles tombent sur celles de Live
- chaque voix est sur la piste qui était armée, sans AutoTune incrusté dedans, pile en place sur la prod
- ce qui a été dit quand tous les micros étaient coupés n'y est pas, mais tu peux toujours l'écouter dans la page Jams. Si aucun micro n'a été allumé de toute la jam, tu as tout
- si tu as chanté plusieurs fois sur la même partie, c'est la dernière qu'on entend, et chaque passage est là comme prise : fais un clic droit sur l'en-tête de la piste et choisis **Afficher lignes de prise** (**Show Take Lanes**)
- l'audio est dans le dossier `Samples` du projet, et `Beat.txt` donne le nom du beatmaker et le lien

Bon à savoir :

- **Sauvegarde le projet dans Live pour garder ce que tu y changes.** Si tu le fermes sans le sauvegarder, jamkey le remplit à nouveau la prochaine fois que tu l'ouvres. Une fois sauvegardé, jamkey n'y touche plus jamais.
- **Ouvrir le projet** ouvre le dernier set que tu as sauvegardé dans le dossier du projet, quel que soit son nom. **En refaire un** est à côté.
- Pendant que tu enregistres, le projet est créé mais ne s'ouvre pas : ça couperait AutoTune en pleine prise.
- Tant qu'un projet est ouvert, lancer des prods sur YouTube ne change ni sa tonalité ni son tempo. C'est vrai pour tous les sets sauvegardés, pas seulement ceux que jamkey a créés.
- Le template est celui choisi dans les [réglages](settings.md#jams), ou sinon le set le plus récent dans `User Library > Templates`, le dossier de Live, dont le nom ne contient pas « backup ». S'il a des clips sur ses pistes audio, jamkey n'ajoute rien au projet, et le dit dans Live.
- Les moments où la prod tournait à une autre vitesse s'écoutent dans la page Jams, mais ne vont pas dans le projet.
- Les projets vont dans `~/Music/jamkey/Projects`. Ça se change dans les réglages.
