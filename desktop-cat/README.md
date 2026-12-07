# Moustache — le chat qui vit sur ton Bureau Windows

Un **vrai chat** (filmé, pas dessiné) vit au-dessus de ta barre des tâches. Il se promène, joue avec ta souris,
se laisse attraper… et **range les fichiers de ton Bureau** pendant qu'un vinyle tourne.

## Les chats au choix (clic droit → Choisir le chat)
| Chat | Ce qu'il fait |
|---|---|
| **Bengal** (tacheté) | Se promène le long de l'écran, fait des allers-retours pour ranger, suit ta souris |
| **Chaton tigré** | Marche, s'assoit, se couche, se roule par terre |
| **Roux** | Reste assis là où tu le poses et regarde partout |
| **Maine Coon** | Grand chat roux à poils longs, reste assis là où tu le poses |

Les chats viennent de vraies vidéos sur fond vert, libres d'utilisation (Pixabay) ; le fond a été retiré
avec `outils/preparer_chats.py` (voir `outils/sources.json` pour les vidéos d'origine).

## L'installer
1. Télécharge **Moustache.exe** depuis la page *Releases* du dépôt (`moustache-latest`).
2. Double-clique dessus. Si Windows dit « Windows a protégé votre ordinateur » :
   **Informations complémentaires → Exécuter quand même** (l'appli n'est pas signée, c'est normal).

## Jouer avec lui
| Geste | Ce qu'il fait |
|---|---|
| Clic sur le chat | Il ronronne ♥ |
| Choisir le chat (clic droit) | Bengal, chaton, roux ou Maine Coon |
| Attraper et glisser | Il pendouille, puis retombe sur ses pattes |
| Double-clic | Il range le Bureau |
| **Clic droit** | Son menu : ranger, annuler, jouer, dormir, taille, lancer avec Windows, cacher, quitter |
| Clic sur le vinyle | Lecture / pause de ta musique (il te demande le dossier la première fois) |
| Glisser le vinyle | Le déplacer |

Quand la musique joue, Moustache va parfois s'asseoir à côté de la platine pour écouter ♪.

## Le rangement
- Chaque fichier du Bureau part dans un dossier du Bureau : **Images, Documents, Musique, Vidéos,
  Archives, Installateurs, Code, Autres**.
- Il ne touche **jamais** aux raccourcis, aux dossiers, aux fichiers cachés ou en cours de téléchargement.
- Il te montre la liste et demande la permission avant de commencer.
- **Annuler le dernier rangement** (clic droit) remet tout exactement où c'était.
- Option « Ranger tout seul toutes les heures » (désactivée au départ).

Réglages et historique : `%APPDATA%\Moustache`.
