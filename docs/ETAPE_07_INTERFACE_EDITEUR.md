# Étape 7 — Interface de l'éditeur 3D

## Objectif
Faire évoluer le viewport technique vers un premier éditeur utilisable : hiérarchie de scène, sélection, inspecteur et outils de transformation.

## Fonctionnalités ajoutées
- **Hiérarchie** : panneau Dear ImGui affichant les objets racines et leurs enfants. Cliquer sur un élément sélectionne l'objet.
- **Création** : bouton « + Cube » qui ajoute une primitive à la scène et la sélectionne.
- **Suppression** : bouton qui supprime l'objet sélectionné et sa sous-hiérarchie.
- **Inspecteur** : renommage, activation/désactivation, édition de la position et de l'échelle, affichage des composants et du quaternion de rotation.
- **Outils** : modes Déplacer (W), Tourner (E) et Échelle (R), sélection des axes X/Y/Z/XYZ.
- **État partagé** : la sélection est vérifiée à chaque image ; un objet supprimé ou remplacé est automatiquement désélectionné.

## Commandes
- Clic dans la vue 3D ou dans la hiérarchie : sélectionner.
- Bouton central + souris : orbiter ; molette : zoom.
- Boutons W/E/R du panneau : choisir le mode.
- Boutons X/Y/Z/XYZ : choisir l'axe.
- Flèches et Page précédente/suivante : ajuster la transformation au clavier (lorsqu'un objet est sélectionné).
- Bouton + Cube : créer une primitive ; Supprimer : retirer l'objet sélectionné.

## Dépendance
Dear ImGui via imgui[pygame] fournit les panneaux OpenGL. Elle est ajoutée dans requirements.txt. L'interface est rendue après le viewport.

## Vérifications
Les tests unitaires couvrent la sélection, la validation de scène, les modes/axes, les déplacements et les limites d'échelle. La CI vérifie aussi la compilation Python et les tests de toutes les étapes précédentes.

## Limites connues
- Le picking direct dans la vue 3D utilise les boîtes englobantes des maillages ; ce n'est pas encore une sélection triangle par triangle.
- La rotation est affichée dans l'inspecteur sous forme de quaternion, mais sa poignée circulaire manipulable à la souris reste à développer.
- L'agencement dockable, les icônes et les fenêtres personnalisables seront améliorés.
- La CI Linux ne valide pas le rendu réel sur un GPU Windows. Il faut lancer le programme sur un PC Windows avec OpenGL 3.3 pour confirmer le comportement du pilote et de l'interface.

## Lancer sous Windows
1. Activer l'environnement virtuel.
2. Installer les dépendances avec pip install -r requirements.txt.
3. Démarrer avec python main.py.
