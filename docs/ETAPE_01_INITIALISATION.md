# Étape 1 — Initialisation du moteur

## Objectif

Mettre en place le point d'entrée de HORROR ENGINE, créer une fenêtre Windows redimensionnable avec un contexte OpenGL 3.3, gérer les événements système et exécuter une boucle principale stable.

## Fichiers ajoutés

- `main.py` : point d'entrée de l'application.
- `engine/core/config.py` : configuration et validation des paramètres.
- `engine/core/engine.py` : initialisation Pygame/OpenGL, événements, Delta Time, rendu de base et arrêt propre.
- `engine/core/__init__.py` : exports du noyau.
- `engine/__init__.py` : package moteur.
- `requirements.txt` : dépendances du noyau.

## Installation locale (Windows)

1. Installer Python 3.11 ou 3.12 en 64 bits.
2. Ouvrir un terminal dans le dossier du dépôt.
3. Créer un environnement virtuel :

   ```powershell
   py -3.11 -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

4. Installer les dépendances :

   ```powershell
   python -m pip install --upgrade pip
   pip install -r requirements.txt
   ```

5. Démarrer le noyau :

   ```powershell
   python main.py
   ```

## Contrôles actuellement disponibles

- Échap : fermer le moteur.
- Bouton de fermeture Windows : fermer le moteur.
- Redimensionnement : adapter le viewport OpenGL à la fenêtre.

## Ce qui doit être visible

Une fenêtre sombre intitulée « HORROR ENGINE — Éditeur 3D ». À cette étape, le viewport est volontairement vide : la grille, la caméra d'édition, les objets 3D et les panneaux de l'éditeur seront ajoutés aux étapes suivantes.

## Vérifications à effectuer sur le PC

- [ ] Les dépendances s'installent sans erreur.
- [ ] `python main.py` ouvre la fenêtre.
- [ ] La fenêtre peut être redimensionnée.
- [ ] La fenêtre se ferme avec Échap.
- [ ] La fenêtre se ferme avec le bouton Windows.
- [ ] Le terminal affiche la version OpenGL et le nom du renderer graphique.

## Limites connues de cette étape

- Aucun objet 3D n'est encore affiché.
- Aucun panneau d'éditeur n'est encore construit.
- Aucun système de scène ou de sauvegarde n'est encore branché.
- Le contexte OpenGL 3.3 dépend de la prise en charge du pilote graphique installé.
- Les tests graphiques doivent être exécutés sur une machine disposant d'un environnement d'affichage et de pilotes OpenGL adaptés.

Cette étape constitue le socle technique ; elle ne prétend pas livrer l'éditeur complet.
