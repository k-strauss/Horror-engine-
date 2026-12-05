# Étape 6 — Viewport 3D, caméra et premier rendu OpenGL

## Objectif

Afficher les premiers maillages de l'étape 5 dans un véritable viewport 3D OpenGL 3.3 core et permettre de naviguer dans la scène avec une caméra d'éditeur.

## Nouveaux modules

- `engine/editor/camera.py` : caméra orbitale, matrices de vue et projection, zoom, orbite et déplacement.
- `engine/editor/viewport.py` : système moteur qui parcourt la scène active, transmet les maillages au renderer et traite les contrôles.
- `engine/renderer/mesh_renderer.py` : shaders GLSL 330, compilation, VAO/VBO/EBO, cache GPU, grille et dessin triangulé.
- `tests/test_editor_camera.py` : tests de caméra sans création de fenêtre.
- `docs/ETAPE_06_VIEWPORT_CAMERA.md` : cette documentation.

## Contrôles du viewport

| Action | Commande |
|---|---|
| Orbiter autour de la cible | Maintenir le bouton central de la souris et déplacer |
| Zoom avant/arrière | Molette |
| Déplacer la cible à gauche/droite | A / D |
| Avancer/reculer | W / S |
| Monter/descendre | E / Q |
| Fermer le moteur | Échap |

## Architecture du rendu

Le `ViewportSystem` est un `EngineSystem`. Il dépend du `SceneSystem` et utilise le `MeshRenderer`.

Le renderer :
1. compile les shaders GLSL 330 au démarrage ;
2. téléverse les sommets et indices dans des buffers OpenGL ;
3. configure les VAO et attributs de position/normale ;
4. met en cache les ressources GPU par instance de maillage ;
5. dessine une grille de référence puis les objets actifs ;
6. supprime ses buffers, VAO et programme shader avant la fermeture du contexte.

Les matrices sont envoyées en column-major, conformément à `Matrix4.to_opengl()`. Les normales sont transformées avec la matrice inverse-transposée du modèle. Les maillages personnalisés sans normales reçoivent des normales calculées à partir des triangles au téléversement.

## Démarrer

Sur Windows avec des pilotes OpenGL 3.3 :

```powershell
python -m pip install -r requirements.txt
python main.py
```

Le démarrage ouvre une scène de démonstration avec un sol, un cube et une sphère.

## Vérifications automatisées

```powershell
python -m compileall -q engine tests main.py
python -m unittest discover -s tests -v
```

Les tests couvrent les calculs de caméra, les limites du zoom, les matrices et les déplacements. La CI valide également la compilation Python et tous les tests des étapes précédentes.

## Limites connues

- Le viewport occupe encore toute la fenêtre : l'interface d'éditeur avec panneaux et hiérarchie sera construite ensuite.
- Le rendu est un rendu de base éclairé par une lumière directionnelle fixe, pas encore un pipeline PBR.
- Les matériaux, textures, ombres, brouillard et éclairages configurables ne sont pas encore implémentés.
- Le bouton central et les touches sont implémentés ; le drag orbital devra être vérifié sur une machine Windows avec une souris réelle.
- La CI Linux vérifie syntaxe et tests unitaires mais ne prouve pas le fonctionnement du pilote OpenGL ni l'affichage sur le PC de l'utilisateur.

## Suite

La suite du projet pourra construire l'interface de l'éditeur (hiérarchie, inspecteur, sélection, gizmos) sur ce viewport fonctionnel.
