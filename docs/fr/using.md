# Utiliser jamkey

[English](../using.md)

Au quotidien : changer de prod, corriger une tonalité, passer le micro, et créer un projet à partir de n'importe quelle prod.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/badge-dark.webp">
  <img alt="Sous le titre d'une prod : Sol♯ mineur, 142 BPM et une flèche. À côté du bouton J'aime : un point rouge, Nova et Juno qui chantent, et un bouton pour les jams." src="images/badge-light.webp">
</picture>

Ici, les formes grises remplacent la page de YouTube.

- **Sous le titre :** la tonalité, le BPM, et une flèche pour [récupérer la prod](#récupérer-une-prod-avec-ou-sans-projet).
- **À côté du bouton J'aime :** le badge, avec le point rouge pour [enregistrer](recording.md), les noms de ceux qui chantent, et tes [jams](jams.md).

S'il n'y a pas assez de place, le badge passe sur la ligne de la tonalité. Quand tu descends dans la page, les deux flottent en bas à gauche.

Ces pages donnent les noms des boutons en français. S'ils sont en anglais chez toi, change la [langue](settings.md#langue).

## Au quotidien

- **Changer de prod :** ouvres-en une autre, c'est tout. La tonalité suit la prod qui joue dans l'onglet que tu regardes.
- **Ouvrir Live :** quand il est fermé, clique sur **Ouvrir Ableton** sur la page d'une prod, ou sur **Ouvrir** dans le panneau de jamkey, derrière son icône dans la barre d'outils de Chrome. La tonalité se règle dès que ton set est chargé.
- **Activer ou désactiver jamkey :** clique sur son icône dans la barre d'outils de Chrome et sers-toi de l'interrupteur, ou appuie sur Option+Maj+K. Icône verte : activé. Icône grise : désactivé. Dans ce cas, il n'affiche rien sur YouTube et ne le suit plus : AutoTune garde sa tonalité du moment. Un téléphone autorisé peut toujours choisir une tonalité, allumer un micro ou enregistrer. Le raccourci se change dans `chrome://extensions/shortcuts`.

## La tonalité

- **Ce n'est pas la bonne :** clique sur **Pas la bonne ?** ou appuie sur Option+K pour essayer la suivante sur la liste des plus probables. Ce bouton est là quand jamkey a trouvé la tonalité à l'écoute. Ou choisis celle que tu veux dans le menu. jamkey retient ton choix pour cette prod. Pour revenir en arrière, choisis **Oublier et chercher à nouveau**, en bas du menu.
- **Un point gris ou orange à côté de la tonalité :** elle n'est pas encore réglée dans Live. Le texte à côté dit pourquoi.
- **Dièse ou bémol :** une tonalité écrite sur YouTube reste comme son auteur l'a écrite, par exemple Si♭ mineur. Celles que jamkey trouve à l'écoute, ou que tu choisis toi-même, sont en dièses. Pour AutoTune, c'est la même note.
- **BPM :** `~` veut dire que jamkey l'a trouvé à l'écoute. Quand il est écrit, jamkey le vérifie quand même, quelques secondes après l'ouverture de la prod. Si elle est clairement à un autre BPM, jamkey affiche celui qu'il entend, et te le dit. Le tempo de Live ne le suit que si tu l'actives dans les [réglages](settings.md).
- **Rien ne s'affiche sur une prod :** jamkey n'a pas reconnu la vidéo comme une prod, alors il n'a touché à rien. Clique sur son icône dans la barre d'outils, puis sur **L'utiliser**.

L'écoute prend environ 5 secondes. Elle ne tombe pas toujours juste : l'erreur la plus courante, c'est une tonalité à une note près, et **Pas la bonne ?** essaie aussi celles-là.

## Qui est au micro

Le badge montre tes pistes de voix, celles qui ont AutoTune, jusqu'à quatre. Clique sur un nom pour armer sa piste dans Live et couper les autres. Clique encore dessus pour couper le micro. Si tu armes une piste dans Live, le badge suit.

Sur des enceintes, coupe le micro quand personne ne chante, sinon gare au larsen.

## Récupérer une prod, avec ou sans projet

Pas besoin d'enregistrer une jam pour travailler sur une prod. Clique sur la flèche à côté du BPM :

- **Ouvrir dans Ableton :** télécharge la prod, crée un projet à partir de ton template et l'ouvre. La prod est sur la première piste sans AutoTune, et Live a déjà le bon tempo et la bonne tonalité. Si jamkey est sûr de l'endroit où commencent les mesures de la prod, elles tombent sur celles de Live. L'audio est dans le dossier `Samples` du projet, et `Beat.txt` donne le nom du beatmaker et le lien. Quand le projet est prêt dans Live, la prod se met en pause sur YouTube.
- **Télécharger la prod :** enregistre seulement la prod, en WAV. Clique sur le dossier dans le message pour la voir dans le Finder.

Bon à savoir :

- jamkey demande comment appeler le projet, et propose le nom de la prod, trouvé dans le titre de la vidéo : « Falling » pour `(FREE) R&B Type Beat - "Falling"`. Appuie sur Entrée pour le garder, tapes-en un autre, ou appuie sur Échap pour annuler. Le fichier de la prod et `Beat.txt` gardent le titre entier.
- Ça prend quelques secondes, et la flèche clignote en attendant. Tu peux déjà changer de prod. Ensuite, elle devient une coche. Choisis **Prod téléchargée** dans le menu pour voir où est le fichier.
- Live peut demander s'il faut sauvegarder le set ouvert. C'est toi qui vois. La prod continue de jouer jusqu'à ta réponse.
- Si jamkey cherche encore la tonalité, le projet l'attend. S'il n'en trouve pas, le projet n'en a pas.
- Dans les deux cas, la prod va dans `~/Music/jamkey/Prods`, ou dans le dossier choisi dans les réglages. C'est toi qui l'as demandée, alors jamkey ne la supprime jamais.
- **Qualité :** Moyenne ou Maximale, dans les [réglages](settings.md#prods-téléchargées). Les deux partent du meilleur son que YouTube propose. YouTube compresse tout ce qu'il reçoit : si tu achètes la prod, le WAV du beatmaker reste meilleur.
- Si tu as déjà créé un projet avec cette prod, le menu propose **Ouvrir le projet**. **En refaire un** est juste en dessous.
- Pendant que tu enregistres, le projet est créé mais ne s'ouvre pas : ça couperait AutoTune en pleine prise. Ouvre-le après la jam, dans le même menu.
- **Sauvegarde le projet dans Live pour garder ce que tu y changes.** La page [Tes jams](jams.md#ouvrir-dans-ableton) en dit plus sur ces projets.

Une prod gratuite ne l'est pas toujours pour sortir un morceau : voir [Avant de sortir un morceau](licenses.md#avant-de-sortir-un-morceau).
