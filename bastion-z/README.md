# Bastion Z

Jeu PC de gestion de base militaire contre des vagues de zombies de plus en plus grosses.

**Pour jouer :** ouvre `index.html` dans ton navigateur (Chrome, Edge, Firefox). Rien à installer, ça marche hors ligne.
Garde `three.min.js` (le moteur 3D) dans le même dossier. L'ancienne version en 2D vue du dessus reste jouable avec `index-2d.html`.

Le jeu est en **3D** : ombres, cycle jour/nuit, zombies animés, explosions et éclairs.

## Le principe
- **Le jour** : tu construis et améliores ta base avec tes crédits.
- **La nuit** : une vague de zombies attaque. Chaque vague est plus nombreuse et plus résistante.
- Si le **Quartier général** est détruit, c'est perdu. Ton record est sauvegardé.

## Bâtiments
| Touche | Bâtiment | Rôle |
|---|---|---|
| 1 | Mur | Bloque les zombies (ils font le tour ou le cassent) |
| 2 | Mitrailleuse | Tir rapide |
| 3 | Mine | Explose au passage d'un zombie |
| 4 | Raffinerie | Produit des crédits |
| 5 | Canon | Obus explosifs, dégâts de zone (vague 2) |
| 6 | Caserne | Forme des soldats qui patrouillent (vague 3) |
| 7 | Lance-flammes | Courte portée, brûle en cône (vague 4) |
| 8 | Atelier | Répare les bâtiments proches (vague 5) |
| 9 | Tour de sniper | Très longue portée, vise les plus costauds (vague 6) |
| 0 | Tour Tesla | Éclair en chaîne (vague 8) |

Chaque bâtiment s'améliore jusqu'au niveau 3 (touche **U**) et se revend à 60 % (touche **X**).

## Les zombies
Rôdeurs, Coureurs (vague 3), Kamikazes qui explosent (vague 4), Brutes (vague 5), Cracheurs d'acide à distance (vague 7),
et un **Titan** toutes les 10 vagues.

## Commandes
Clic gauche : construire / sélectionner · Clic droit ou Échap : annuler · Espace : lancer la vague plus tôt (bonus) ·
F : vitesse x1/x2/x3 · P : pause · M : son.

Caméra : ZQSD, WASD ou flèches pour se déplacer · clic droit maintenu et glissé pour tourner · molette pour zoomer · R pour recentrer.

## Sur téléphone
Le jeu marche aussi sur téléphone et tablette (mieux à l'horizontale) :
- toucher un bâtiment en bas, puis toucher une case (une 2e fois pour confirmer une tourelle ; les murs et mines se posent directement) ;
- 1 doigt : déplacer la vue · 2 doigts : pincer pour zoomer, tourner pour pivoter ;
- toucher un bâtiment pour l'améliorer ou le vendre ; boutons en haut pour la vague, la vitesse, la pause, le son, recentrer et le plein écran.

## Si ça rame
Le bouton **◐** en haut règle les graphismes : **Auto** (par défaut), **Élevé**, **Moyen** ou **Bas**.
En mode Auto, le jeu baisse tout seul la qualité s'il n'arrive pas à rester fluide.
En **Bas** : pas d'ombres, pas de lumières dynamiques, image moins fine — c'est le plus rapide.
