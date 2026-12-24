# Si ça ne marche pas

[English](../troubleshooting.md)

Tous les messages de jamkey, et quoi faire. Cherche celui que tu vois.

Si rien ici ne t'aide, regarde les [journaux](#les-journaux), ou [signale le problème sur GitHub](https://github.com/dousherve/jamkey/issues), en français si tu veux.

- [La tonalité](#la-tonalité)
- [L'enregistrement](#lenregistrement)
- [Les projets et les téléchargements](#les-projets-et-les-téléchargements)
- [Les jams et les paroles](#les-jams-et-les-paroles)
- [Le téléphone](#le-téléphone)
- [Les journaux](#les-journaux)

Pour Live, le nom français vient en premier, et le nom anglais entre parenthèses.

## La tonalité

| Ce que tu vois | Quoi faire |
|---|---|
| **jamkey** n'est pas dans le menu **Surface de contrôle** (**Control Surface**) de Live | Quitte Live et rouvre-le. Si tu as déplacé la bibliothèque utilisateur de Live (User Library) depuis que tu as installé jamkey, réinstalle-le : c'est là qu'il se met. |
| Rien de jamkey sur YouTube | Si la vidéo n'a pas été reconnue comme une prod, clique sur l'icône de jamkey, puis sur **L'utiliser**. Sinon, vérifie que l'icône est verte, puis recharge la page. Vérifie que jamkey est activé dans `chrome://extensions`. |
| « jamkey a besoin d'Ableton » | Clique sur **Ouvrir Ableton**. Si Live est déjà ouvert, vérifie que **jamkey** est choisi dans **Réglages > Tempo & MIDI** (**Settings > Tempo & MIDI**). Si c'est le cas, regarde les [journaux](#les-journaux). |
| « Impossible de l'ouvrir d'ici… » | Live doit être dans le dossier Applications, ou avoir déjà lancé jamkey une fois. Sinon, réinstalle jamkey. |
| « Ableton ne répond pas » | Live est sûrement encore en train de charger le set, ou affiche une question. jamkey continue d'essayer. |
| « Pas d'AutoTune avec Key et Scale dans ce set » | [Affiche Key et Scale](install.md#afficher-key-et-scale) sur chaque AutoTune. S'ils y sont déjà, ouvre une fois la fenêtre d'AutoTune : avant ça, Live ne donne pas toujours les noms de ses menus. Si AutoTune manque dans le set, vérifie qu'**Audio Units v2** (**Use Audio Units v2**) est activé dans **Réglages > Plug-Ins** (**Settings > Plug-Ins**). |
| “« … » est ouvert dans Ableton : sa tonalité reste”, avec le nom de ton projet | Ouvre un nouveau set dans Live pour refaire une jam. Si c'est déjà un nouveau set, il y a un clip audio dans ton template : enlève-le et enregistre à nouveau le template. |
| « Pas trouvée, choisis-la ici » | YouTube refuse parfois le téléchargement. Clique sur **Réessayer**, ou choisis la tonalité toi-même. Si ça continue, attends quelques minutes : jamkey récupère une version plus récente de l'outil qui télécharge. Ensuite, [mets jamkey à jour](install.md#mettre-à-jour). |
| « jamkey : recharge la page » | L'extension a été mise à jour ou rechargée. Recharge l'onglet YouTube. |
| Chrome a encore la version d'avant après une mise à jour | Avec Live ouvert et sans enregistrement en cours, ferme les réglages de jamkey et la page Jams, puis change d'onglet : l'extension redémarre en 10 secondes environ. Sinon, clique sur la flèche qui recharge jamkey dans `chrome://extensions`. |
| « Redémarre Ableton Live pour finir la mise à jour de jamkey. » | Quitte Live et rouvre-le : il utilise encore la version d'avant. |
| « Pas de micro dans Ableton. Carte son branchée ? » | Live ne peut pas armer une piste sans carte son. Branche-la, et choisis-la dans **Réglages > Audio** (**Settings > Audio**), dans Live. |

## L'enregistrement

| Ce que tu vois | Quoi faire |
|---|---|
| « Branche une carte son pour enregistrer… » | Branche-la, puis clique encore sur le point rouge. Pour prendre le micro du Mac, ou celui d'un casque, choisis-le dans les [réglages](settings.md#enregistrement). |
| « Connecte … pour enregistrer… », avec le nom d'une carte ou d'un micro | C'est celui que tu as choisi dans les réglages. Connecte-le, ou choisis **Automatique**. |
| « Impossible d'utiliser la carte son », « La carte son ne répond pas » | Débranche-la et rebranche-la. Dans les réglages, vérifie l'entrée où est ton micro : à une fréquence d'échantillonnage élevée, certaines cartes en ont moins. |
| « Le micro ne capte rien… » | macOS bloque le micro. Autorise Ableton Live dans **Réglages Système > Confidentialité et sécurité > Micro**, puis redémarre Live. S'il est déjà autorisé, vérifie dans les réglages de jamkey l'entrée où est ton micro. |
| « Pas assez de place sur le disque pour enregistrer », « Le disque est presque plein… » | Il faut 5 Go libres pour commencer, et jamkey s'arrête quand il en reste moins de 2. |
| « L'enregistrement s'est arrêté tout seul… » | Tout ce qui a été enregistré jusque-là est gardé. Relance. |
| « Impossible d'écrire dans … » | Choisis un autre dossier, ou branche le disque où il est. Si macOS demande si Live peut accéder au dossier, accepte. |
| Il n'y a pas de `heard.wav` | Ta carte n'a pas de loopback, ou jamkey ne la connaît pas : voir [quelle carte son](recording.md#quelle-carte-son). |
| `heard.wav` est silencieux | Choisis la carte son comme sortie son du Mac. Avec une Scarlett 4th Gen, vérifie dans Focusrite Control 2 que Loopback est dans son mode de départ, Audio Capture. |

## Les projets et les téléchargements

| Ce que tu vois | Quoi faire |
|---|---|
| « Impossible de télécharger la prod depuis YouTube… » | YouTube refuse parfois, puis accepte juste après. Si ça continue, attends quelques minutes : jamkey récupère une version plus récente de l'outil qui télécharge. Ensuite, [mets jamkey à jour](install.md#mettre-à-jour). |
| « Téléchargement interrompu… » | Live a été fermé, ou a ouvert un autre set, avant la fin. Réessaie. |
| « Un autre projet est en cours de création… » | Un seul à la fois. Réessaie dans un instant. |
| « Il n'y a pas de template dans User Library > Templates, dans Ableton » | Ajoute celui de jamkey avec [`--template yes`](install.md#répondre-à-lavance). Ou, dans Live, ouvre le set d'où tu veux partir, et choisis **Fichier > Sauvegarder Set Live comme modèle…** (**File > Save Live Set As Template…**). |
| “Le template « … » n'est plus là…” | Il a été renommé, déplacé ou supprimé. Clique sur l'icône de jamkey et choisis un autre **Template**. |
| « jamkey n'a rien ajouté : ce projet a déjà des clips… », dans Live | Ton template a des clips sur ses pistes audio. Enlève-les, enregistre le template, et crée un nouveau projet. |
| « jamkey n'a pas pu finir ce projet… », dans Live | L'audio est dans le dossier `Samples` du projet : tu peux le glisser toi-même dans Live. La raison est dans [le journal de Live](#les-journaux). |
| « Ableton n'a pas pu ouvrir le projet… » | Ouvre-le depuis le dossier indiqué dans le message. |
| « Le disque est plein… » | Fais de la place, puis réessaie. Rien ne reste à moitié fait. |

## Les jams et les paroles

| Ce que tu vois | Quoi faire |
|---|---|
| « Ouvre Ableton pour voir tes jams. » | C'est la partie de jamkey qui tourne avec Live qui les lit. Clique sur **Ouvrir Ableton**. |
| « Pas encore enregistré. Ouvre Ableton… » | Ton nom, ta note ou ton étoile attend Live. Laisse la page ouverte en attendant. |
| Pas de menu **Paroles** sur la page Jams | Une ligne à cet endroit dit ce qui manque. Si ce sont les outils de ligne de commande, lance `xcode-select --install` dans le Terminal, puis réinstalle jamkey et redémarre Live. |
| « Impossible d'écrire les paroles… » | La première fois, macOS peut avoir besoin d'Internet pour télécharger la langue. Choisis **Désactivées** dans le menu **Paroles**, puis à nouveau ta langue. La raison est dans `helper.log`. |
| « Aucun mot reconnu. » | Quelqu'un a chanté, mais aucun mot n'a été compris. Vérifie la langue dans le menu **Paroles**. |
| « Cette jam est en cours d'enregistrement. Arrête-la d'abord. » | Clique sur le point rouge pour l'arrêter, puis supprime-la. |
| « Rien n'a été supprimé : impossible de mettre à la corbeille… » | jamkey ne supprime jamais rien définitivement. Certains disques, comme ceux du réseau, n'ont pas de corbeille : enlève toi-même le dossier de la jam dans le Finder. |
| « Rien n'a été supprimé : le disque est trop plein… », « … impossible de faire la copie pour la corbeille… » | Une copie de la prod va dans la corbeille avant qu'elle soit effacée. Fais de la place et réessaie. Sinon, la raison est dans `helper.log`. |
| « Une partie seulement a été supprimée… » | Supprime-la encore pour finir. Le disque est peut-être plein ou débranché : la raison est dans `helper.log`. |

## Le téléphone

| Ce que tu vois | Quoi faire |
|---|---|
| Le téléphone ne trouve pas la page | Vérifie qu'il est sur le même Wi-Fi que le Mac, pas en 4G ou 5G ni sur un réseau invité, et que Live est ouvert. Si le coupe-feu du Mac est activé, autorise les connexions entrantes pour Python ou Ableton Live dans **Réglages Système > Réseau > Coupe-feu**. |
| « En attente d'Ableton » | Live est fermé ou en train d'ouvrir un set, ou le téléphone a quitté le Wi-Fi. La page revient toute seule. |
| « Pas connecté » | Le code a changé. Sur le Mac, clique sur l'icône de jamkey, puis sur **Contrôle par téléphone**, et scanne le nouveau. |
| « Chrome attend un clic… » | Chrome ne laisse pas un onglet jouer du son tant que tu n'y as pas cliqué. Clique une fois n'importe où sur la page YouTube. |
| « Ouvre d'abord YouTube dans Chrome sur le Mac » | Le téléphone lit les prods dans un onglet YouTube sur le Mac : ouvres-en un. |
| « Impossible d'ouvrir le port … pour les téléphones », sur le Mac | Un autre programme l'utilise. Redémarre Live. Si ça reste, redémarre le Mac. |
| « La recherche n'a pas marché. Le Mac est bien connecté à Internet ? » | Vérifie la connexion du Mac. Si elle marche, [mets jamkey à jour](install.md#mettre-à-jour). |

## Les journaux

- `~/Library/Application Support/jamkey/helper.log` : la partie de jamkey qui trouve les tonalités, enregistre et télécharge. Il recommence à zéro à chaque set ouvert dans Live. On y lit `ready` une fois qu'elle a démarré.
- `~/Library/Preferences/Ableton/Live <version>/Log.txt` : le journal de Live. Cherches-y `jamkey`.

Ils sont en anglais, et peuvent contenir les titres de tes prods, tes dossiers et les noms de tes pistes. Relis-les avant de les envoyer à qui que ce soit.
