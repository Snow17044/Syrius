# Ronrondex 🐈 🌿

**En ligne : <https://ronrondex.vercel.app>**

Un pokédex tout doux pour collectionner **les chats** et **les endroits merveilleux**.
Chaque photo reçoit un **pourcentage de 0 à 100 %**, que tu choisis avec un curseur.

## Ce qu'il sait faire

- 📷 Prendre une photo (ou la choisir dans la galerie) ; elle est réduite automatiquement pour ne pas remplir le téléphone
- 🐈 / 🌿 Ranger la trouvaille en **Chat** ou en **Endroit**, avec un numéro de dex (#001, #002…)
- 💯 Lui donner un **pourcentage de 0 à 100** en faisant tourner un **cadran rond** du doigt (ou avec − / +), avec un palier :
  Tout doux (0–19) · Mignon (20–39) · Joli (40–59) · Superbe (60–79) · Merveilleux (80–94) · **Légendaire ✨ (95–100)**
- 📝 Un nom, le lieu, la date et un petit mot
- 🔎 Filtrer (Tout / Chats / Endroits), chercher, trier par n°, par % ou par date
- 📊 Le nombre de trouvailles et la moyenne des pourcentages en haut
- 💾 Exporter / importer une sauvegarde (menu ⋯), pour changer de téléphone (fiches et sport)

## Sport (onglet 🏃 en bas)

- **5 séances guidées**, chill et sans matériel : Réveil du chat (6 min), Balade découverte (20 min, avec un moment pour chasser les chats et les beaux endroits), Yoga tout doux, Renfo tranquille, Cardio doux
- Un **minuteur rond** pour chaque étape, avec la consigne, l'étape suivante, pause / précédent / suivant, une voix qui annonce les exercices et des petits bips (désactivables). L'écran reste allumé pendant la séance
- À la fin : « J'ai croisé un chat ou un endroit » ouvre directement l'ajout d'une trouvaille
- **Objectif de la semaine** (nombre de séances, réglable) en cercle, les 7 jours en petits ronds, les minutes de la semaine et les **jours d'affilée** 🔥
- **Noter une activité** faite ailleurs : marche, course, vélo, natation, yoga, renfo, danse…
- 📴 Marche sans internet et s'installe comme une appli (« Ajouter à l'écran d'accueil »)
- 🌙 Thème clair ou sombre selon le téléphone

**Vie privée :** tout reste sur le téléphone (stockage du navigateur). Rien n'est envoyé nulle part.
Pense à exporter une sauvegarde de temps en temps : si tu effaces les données du navigateur, le dex est effacé aussi.

## Le mettre en ligne (gratuit, sur Vercel)

1. Sur <https://vercel.com> → **Add New… → Project** → choisis le dépôt **Syrius**.
2. **Root Directory** → `ronrondex` · **Framework Preset** → *Other* (aucune commande de build).
3. **Deploy**. Ouvre le lien sur ton téléphone, puis menu du navigateur → **Ajouter à l'écran d'accueil**.

## L'essayer sur l'ordinateur

```bash
cd ronrondex && python3 -m http.server 8000
# puis ouvrir http://localhost:8000
```
