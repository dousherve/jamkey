# Enregistrer une jam

[English](../recording.md)

Un clic pour enregistrer toute la jam, ce que jamkey garde, où il le range, et quelles cartes son marchent.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/recording-dark.webp">
  <img alt="Pendant l'enregistrement, le badge montre un point qui clignote avec la durée, Nova et Juno qui chantent, une étoile et le bouton pour les jams." src="images/recording-light.webp">
</picture>

Clique une fois sur le point rouge, puis change de prod autant que tu veux : c'est un seul enregistrement, sans coupure. La durée s'affiche dans le badge, et l'icône de jamkey dans la barre d'outils indique REC. Reclique sur le point pour arrêter.

Quand c'était bon, clique sur l'étoile : tu retrouveras ce moment dans la [page Jams](jams.md).

Tu peux commencer pendant que jamkey cherche encore la tonalité. Rien ne s'enregistre sur les pistes de Live.

**Pas encore essayé avec une vraie carte son.** L'enregistrement n'a été testé qu'avec une doublure, un programme qui joue le rôle de la carte. Avant une jam qui compte, enregistre une minute et réécoute. Puis [raconte comment ça s'est passé](https://github.com/dousherve/jamkey/issues), avec le nom de ta carte, en français si tu veux.

## Bon à savoir

- Pour entendre la prod et l'enregistrer, la sortie son du Mac doit être la carte son.
- jamkey enregistre **un seul micro**, peu importe qui chante. Les noms dans le badge disent à qui c'est le tour. Avec deux micros branchés, seul celui que tu as choisi dans les réglages est enregistré.
- Ta voix est enregistrée pendant toute la jam, même quand tous les micros sont coupés dans Live, pour que tu puisses tout réécouter. Les [projets](jams.md#ouvrir-dans-ableton), eux, ne prennent que ce qui a été chanté avec un micro allumé.
- Ouvrir un autre set dans Live n'interrompt pas l'enregistrement. Fermer Live l'arrête en une minute environ, et jamkey te le dit quand Live est rouvert, si tu as laissé la page YouTube ouverte. Mettre le Mac en veille ne compte pas comme fermer Live. Désactiver jamkey dans Chrome l'arrête tout de suite.
- Sur une vidéo qui n'est pas une prod, il n'y a pas de badge. Pour arrêter l'enregistrement de là, clique sur l'icône de jamkey, puis sur **Arrêter**.
- Si la carte son se débranche ou si quelque chose plante, ce qui a été enregistré jusque-là est gardé. Si l'enregistrement est bloqué quand tu l'arrêtes, jamkey y met fin après 10 secondes environ et garde la jam.

## Où ça va

Chaque jam est un dossier dans `~/Music/jamkey` (ou le dossier que tu as choisi), qui porte la date et l'heure :

| Fichier | Ce qu'il y a dedans |
|---|---|
| `voice.wav` | le micro, sans AutoTune |
| `heard.wav` | ce que le Mac joue dans la carte son : la prod, et ta voix avec AutoTune quand sa piste est armée. Seulement si la carte a un [loopback](#quelle-carte-son) |
| `prods.txt` | les prods dans l'ordre, avec l'heure, la tonalité, le BPM, le lien, et qui était armé dans Live |
| `Prods` | les prods elles-mêmes, en WAV. Ça se désactive dans les [réglages](settings.md#jams) |
| `lyrics.txt` | ce qui a été chanté sur chaque prod, avec le moment et qui chantait. `lyrics.json`, c'est pareil, pour la page Jams |
| `log.jsonl` | les prods dans le moindre détail, avec la position exacte dans chacune. La page Jams en a besoin |
| `notes.json` | le nom de la jam, tes notes et tes étoiles de la page Jams |

Après trois heures environ à 48 kHz, l'enregistrement continue dans `heard 2.wav` et `voice 2.wav`, sans rien perdre.

**La place sur le disque.** Compte 1,5 Go par heure à 48 kHz (0,5 sans loopback), plus 30 Mo environ par prod (70 en qualité maximale). Il faut 5 Go libres pour commencer, et jamkey s'arrête quand il en reste moins de 2.

**jamkey ne supprime jamais une jam de lui-même**, seulement si tu le demandes : dans la [page Jams](jams.md#supprimer), une jam ou une de ses prods peut aller à la corbeille. Tu peux aussi enlever ou renommer les dossiers toi-même.

**Les prods** se téléchargent en arrière-plan, en 10 secondes environ chacune. Si tu fermes Live avant la fin, jamkey termine quand tu rouvres Live, si c'est dans la journée qui suit.

## Quelle carte son

jamkey enregistre n'importe quelle carte son ou n'importe quel micro que macOS voit, à la fréquence d'échantillonnage où ils sont réglés : il n'y touche jamais. Branche la carte, et c'est bon. Pour en choisir une autre, ou dire dans quelle entrée est le micro, voir [Enregistrement](settings.md#enregistrement) dans les réglages.

Un **loopback**, c'est une paire d'entrées qui n'existent pas sur la façade de la carte : elles portent ce que le Mac joue, pour qu'on puisse l'enregistrer aussi. C'est comme ça que jamkey obtient `heard.wav`.

| Ta carte | Quoi faire |
|---|---|
| Scarlett 4th Gen, toutes | rien |
| Scarlett 3rd Gen 4i4, 8i6, 18i8 et 18i20 | rien, jusqu'à 48 kHz |
| Vocaster One et Two | rien |
| Une autre carte avec un loopback | choisis ses entrées dans les réglages, une fois, sous **Ce que tu entends**. Le mode d'emploi de la carte dit lesquelles |
| Sans loopback : Scarlett Solo et 2i2 3rd Gen et plus anciennes, la plupart des petites cartes, n'importe quel micro | rien, mais il n'y a pas de `heard.wav` |

- **À une fréquence d'échantillonnage élevée :** à 88,2 et 96 kHz, une 18i8 ou une 18i20 3rd Gen ressemble à une plus ancienne. Choisis les entrées dans les réglages : 11 et 12 sur la 18i8, 9 et 10 sur la 18i20. Au-dessus, les cartes 3rd Gen n'ont peut-être plus de loopback.
- **Si le loopback arrive avec le micro :** certaines cartes le mélangent dans l'entrée du micro. Désactive ça, sinon la prod se retrouve dans `voice.wav`.
- **Sans loopback,** tout le reste marche. Dans la page Jams et dans les fichiers partagés, tu entends la voix seule, sans la prod ni AutoTune. Dans un projet Ableton, les voix sont placées là où Chrome disait que la prod en était, ce qui peut être à quelques centièmes de seconde près : décale-les si ça s'entend.

jamkey a été fait pour une Scarlett 2i2 4th Gen. Ce qu'il sait des cartes Focusrite vient de leurs modes d'emploi : aucune n'a encore été essayée en vrai, même pas celle-là. Si la tienne ne s'enregistre pas comme cette page le dit, [signale-le](https://github.com/dousherve/jamkey/issues) avec le nom de la carte.
