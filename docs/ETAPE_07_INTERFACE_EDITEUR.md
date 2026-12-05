# Étape 7 — Interface de l'éditeur 3D

## Objectif
Faire évoluer le viewport technique vers un premier éditeur utilisable : hiérarchie de scène, sélection, inspecteur et outils de transformation.

## Fonctionnalités ajoutées
- **Hiérarchie** : panneau Dear ImGui affichant les objets racines et leurs enfants. Cliquer sur un élément sélectionne l'objet.
- **Création / suppression** : bouton + Cube ; suppression de l'objet sélectionné et de sa sous-hiérarchie.
- **Inspecteur** : renommage, activation, édition de la position, de la rotation quaternion et de l'échelle ; liste des composants.
- **Sélection 3D** : rayon calculé depuis la caméra et intersection avec les boîtes englobantes monde des maillages. L'objet le plus proche est sélectionné.
- **Surbrillance** : couleur de l'objet sélectionné modifiée et axes X/Y/Z affichés par le gizmo.
- **Outils** : modes Déplacer (W), Tourner (E), Échelle (R) ; axes X/Y/Z/XYZ. Les transformations peuvent être ajustées par les flèches et Page précédente/suivante.
- **État partagé** : la sélection est contrôlée et effacée automatiquement si l'objet n'appartient plus à la scène active.

## Commandes
- Clic dans la vue 3D ou dans la hiérarchie : sélectionner.
- Bouton central + souris : orbiter ; molette : zoom.
- W/E/R : choisir Déplacer / Tourner / Échelle.
- X/Y/Z/T : choisir X / Y / Z / tous les axes.
- Flèches : ajuster X/Z ; Page précédente/suivante : ajuster Y.
- Bouton + Cube : créer une primitive ; Supprimer : retirer l'objet sélectionné.

## Dépendance
Dear ImGui via imgui[pygame] fournit les panneaux OpenGL. Elle est ajoutée dans requirements.txt. L'interface est rendue après le viewport.

## Vérifications
Les tests unitaires couvrent la sélection, la validation de scène, les modes/axes, les transformations et les limites d'échelle. La CI compile aussi tous les modules et exécute les tests de toutes les étapes précédentes.

## Limites connues
- Le picking direct utilise les boîtes englobantes des maillages ; ce n'est pas une sélection triangle par triangle.
- Les axes colorés du gizmo sont visibles, mais les poignées ne sont pas encore manipulables directement à la souris. Les transformations se font via les touches ou l'inspecteur.
- L'agencement dockable, les icônes et les fenêtres personnalisables seront améliorés.
- La CI Linux ne valide pas le rendu réel sur un GPU Windows. Il faut lancer le programme sur un PC Windows avec OpenGL 3.3 pour confirmer le comportement du pilote et de l'interface.

## Lancer sous Windows
1. Activer l'environnement virtuel.
2. Installer les dépendances avec pip install -r requirements.txt.
3. Démarrer avec python main.py.
