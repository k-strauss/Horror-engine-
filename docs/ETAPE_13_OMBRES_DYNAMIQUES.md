# Étape 13 — Ombres dynamiques et éclairage réaliste

## Objectif

Ajouter des ombres portées calculées sur le GPU et mises à jour à chaque image, sans remplacer le renderer PBR de l'étape 12.

## Fonctionnalités livrées

- Shadow mapping directionnel avec une texture de profondeur dédiée de 2048 × 2048.
- Passe de profondeur séparée : les maillages actifs de la scène sont rendus depuis le point de vue de la lumière.
- Mise à jour à chaque frame : les déplacements, rotations et changements d'échelle des objets modifient leurs ombres sans précalcul.
- Filtrage PCF 3 × 3 dans le shader PBR pour atténuer l'aspect crénelé des bords.
- Biais de profondeur et polygon offset pour réduire l'auto-ombrage et les artefacts de surface.
- Volume orthographique centré sur la cible de la caméra d'édition ; sa taille s'adapte à la distance de la caméra.
- Les objets désactivés, leurs branches inactives et les composants maillage désactivés ne participent pas à la passe d'ombres.
- Case **Ombres dynamiques** dans la barre des outils pour activer/désactiver les ombres à la volée.
- Libération du framebuffer, de la texture de profondeur et du shader d'ombres à l'arrêt du renderer.
- Calcul matriciel indépendant d'OpenGL dans `engine/renderer/shadows.py`, couvert par des tests unitaires.

## Utilisation

1. Lancer `python main.py`.
2. Créer un sol, un mur et plusieurs objets 3D qui se chevauchent ou se placent les uns près des autres.
3. Garder une lumière directionnelle active (ou utiliser l'éclairage directionnel de secours du moteur).
4. Vérifier la case **Ombres dynamiques** dans la barre inférieure.
5. Déplacer, tourner ou redimensionner les objets : la carte de profondeur est recalculée et les ombres suivent les transformations.
6. Décocher **Ombres dynamiques** pour comparer le rendu sans ombres.

## Limites techniques connues

- Les ombres portées sont calculées uniquement pour la première lumière directionnelle active (ou la direction de secours). Les huit lumières ponctuelles continuent d'éclairer, mais ne projettent pas encore d'ombres.
- Une seule carte d'ombres directionnelle est utilisée. Les ombres de sources ponctuelles nécessiteront une cubemap et six vues de profondeur.
- Le volume d'ombre est orthographique et centré sur la cible de la caméra d'édition. Les objets très éloignés de cette zone ne peuvent pas projeter d'ombre dans la carte courante.
- La carte est recalculée chaque image en 2048² : le coût GPU augmente avec le nombre de maillages visibles et la complexité des scènes.
- Le filtrage PCF 3 × 3 adoucit les contours, mais ce n'est pas une vraie pénombre physique.
- Les textures albedo avec transparence ne découpent pas encore la géométrie de la passe de profondeur ; les maillages projettent leur silhouette complète.
- Pas encore de cascaded shadow maps, d'ombres translucides, de light baking ou d'occlusion ambiante.
- Les tests CI vérifient les calculs, la syntaxe et les tests unitaires, mais ne peuvent pas garantir la compilation réelle des shaders ni la qualité visuelle sur tous les pilotes OpenGL.

## Fichiers principaux

- `engine/renderer/shadows.py` : calcul de la matrice lumière orthographique.
- `engine/renderer/mesh_renderer.py` : framebuffer profondeur, shader de profondeur, passe d'ombres, PCF et libération GPU.
- `engine/editor/viewport.py` : collecte des maillages actifs et mise à jour des ombres à chaque frame.
- `engine/editor/editor_state.py` : préférence d'activation.
- `engine/editor/ui.py` : case **Ombres dynamiques**.
- `tests/test_shadows.py` : tests de matrices et de validation.
- `tests/test_editor_state.py` : test du réglage d'activation.

## Vérification

```powershell
python -m compileall -q engine tests main.py
python -m unittest discover -s tests -v
python main.py
```

La dernière commande est nécessaire pour contrôler le rendu réel sur une machine disposant d'un contexte OpenGL 3.3.
