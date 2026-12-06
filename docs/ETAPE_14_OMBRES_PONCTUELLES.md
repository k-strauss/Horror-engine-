# Étape 14 — Ombres omnidirectionnelles des lumières ponctuelles

## Objectif

Compléter l'éclairage de l'étape 12 et les ombres directionnelles de l'étape 13 en permettant à une lumière ponctuelle de projeter des ombres dans toutes les directions.

## Fonctionnalités livrées

- Shadow mapping omnidirectionnel par cubemap de profondeur 1024 × 1024.
- Six faces OpenGL (+X, -X, +Y, -Y, +Z, -Z) rendues depuis la position de la lumière.
- Shader de profondeur radial : la distance entre le fragment et la lumière est normalisée par la portée de la source.
- Comparaison de profondeur dans le shader PBR avec quatre échantillons de cubemap et biais dépendant de l'orientation de la surface.
- Une seule cubemap réutilisable : la première lumière ponctuelle active projette les ombres ; les autres continuent d'éclairer sans projeter d'ombre.
- Le calcul des six matrices est indépendant d'OpenGL et couvert par des tests unitaires.
- Case **Ombres ponctuelles** dans la barre des outils, indépendante de la case **Ombres dynamiques**.
- Libération de la texture cubemap, du framebuffer et du shader dédié à l'arrêt du renderer.
- Les objets et branches inactifs ainsi que les composants maillage désactivés sont exclus de la passe de profondeur.

## Utilisation

1. Lancer `python main.py`.
2. Créer une lumière ponctuelle depuis le panneau Hiérarchie.
3. Placer un cube, un mur ou un autre maillage dans sa portée.
4. Placer un deuxième objet de façon à ce qu'il puisse bloquer la lumière entre la source et le premier objet.
5. Vérifier que **Ombres dynamiques** et **Ombres ponctuelles** sont activées.
6. Déplacer la lumière ou les objets : la cubemap est recalculée et les ombres suivent les transformations.
7. Désactiver **Ombres ponctuelles** pour comparer le rendu.

La portée de la lumière sert également de plan lointain de la cubemap. Les objets au-delà de cette portée ne reçoivent pas l'éclairage de la source et ne sont pas représentés dans sa carte d'ombre.

## Limites techniques connues

- Seule la première lumière ponctuelle active projette des ombres. Les autres lumières ponctuelles restent éclairantes, sans ombres.
- Une seule cubemap 1024² est recalculée à chaque frame, avec six rendus de profondeur. Le coût GPU peut devenir important sur les scènes complexes.
- Le filtrage utilise quatre comparaisons de profondeur ; il réduit certains artefacts mais ne produit pas une pénombre physique.
- Les textures albedo transparentes ne découpent pas encore la géométrie dans la passe d'ombres.
- Les ombres directionnelles et ponctuelles utilisent deux passes distinctes ; les deux options peuvent être activées simultanément.
- Pas encore d'ombres pour les lumières spot, de cascaded shadow maps, d'ombres translucides, de light baking ou d'occlusion ambiante.
- Les tests CI valident les matrices, les paramètres, la syntaxe et les tests unitaires. Ils ne créent pas de contexte OpenGL et ne prouvent pas le rendu visuel sur un pilote Windows réel.

## Fichiers principaux

- `engine/renderer/shadows.py` : calcul des six matrices de la cubemap.
- `engine/renderer/mesh_renderer.py` : allocation de la cubemap, shader de profondeur radiale, six passes, comparaison dans le shader PBR et nettoyage GPU.
- `engine/editor/viewport.py` : collecte des maillages actifs, choix de la première lumière ponctuelle et actualisation de la cubemap.
- `engine/editor/editor_state.py` : état d'activation des ombres ponctuelles.
- `engine/editor/ui.py` : case **Ombres ponctuelles**.
- `tests/test_shadows.py` : tests des six matrices et des paramètres.
- `tests/test_editor_state.py` : test du réglage d'activation.

## Vérification

Depuis la racine du dépôt :

```powershell
python -m compileall -q engine tests main.py
python -m unittest discover -s tests -v
python main.py
```

La dernière commande reste indispensable pour vérifier visuellement les ombres sur un PC Windows disposant d'un contexte OpenGL 3.3.
