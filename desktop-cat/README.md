# Minou, le chat de bureau qui retrouve tes fichiers

Un petit chat roux vit au-dessus de ta barre des tâches. Il cligne des yeux, suit ta souris, se promène,
fait la sieste… et surtout **retrouve tes fichiers** quand tu lui demandes en français (ou en anglais) :

- « Où est le papier que je lisais ? »
- « le PDF de biologie »
- « mes photos d'hier »
- « la présentation de cette semaine »

Tout reste sur ton PC : Minou ne se connecte jamais à Internet.

## Installer (Windows)

1. Va dans **Releases** → **Minou, le chat de bureau (Windows)** et télécharge **Minou.exe**.
2. Double-clique dessus. Si Windows affiche « Windows a protégé votre ordinateur », clique sur
   **Informations complémentaires** puis **Exécuter quand même** (le fichier n'est pas signé, c'est normal).

## Utiliser

| Action | Effet |
|---|---|
| Clic sur le chat | Ouvre la bulle : tape ta question puis Entrée |
| **Ctrl + Alt + M** (partout) | Ouvre la bulle directement |
| Clic sur un résultat | Ouvre le fichier (Entrée sur le champ vide = ouvre le 1er) |
| « Dossier » | Montre le fichier dans l'Explorateur |
| Glisser le chat | Le déplacer où tu veux |
| Frotter la souris sur lui | Il ronronne ♥ |
| Clic droit | Sieste, promenade, **lancement au démarrage de Windows**, quitter |

## Comment il cherche

Il regarde les fichiers ouverts récemment (dossier « Récents » de Windows) et ceux de ton Bureau,
Documents, Téléchargements, Images, Vidéos, Musique et OneDrive. Il comprend le type (« pdf », « photo »,
« présentation »…), la date (« tout à l'heure », « hier », « cette semaine ») et les mots du nom du fichier,
même avec une petite faute de frappe.

## Pour les développeurs

```
python minou.py                       # lancer depuis les sources (Python 3.10+)
python recherche.py "le pdf d'hier"   # tester la recherche dans le terminal
python -m pytest test_recherche.py
```

`Minou.exe` est construit automatiquement par GitHub (`.github/workflows/minou-windows.yml`).
