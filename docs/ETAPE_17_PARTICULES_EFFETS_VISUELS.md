# Étape 17 — Particules et effets visuels

## Objectif

Ajouter des effets d'ambiance utiles aux scènes d'horreur sans transformer le viewport en système de rendu trop coûteux :

- particules de poussière, fumée et braises ;
- simulation légère et déterministe ;
- rendu transparent sur GPU avec test de profondeur ;
- vignettage et grain cinématographique en overlay ;
- contrôles accessibles depuis le panneau Outils.

## 1. Particules d'ambiance

Le module `engine/renderer/effects.py` contient `Particle` et `ParticleSystem`. La simulation est indépendante d'OpenGL, reproductible avec une graine fixe et testable en Python.

Trois styles sont disponibles :

| Style | Mouvement et apparence |
|---|---|
| Poussière | Petits points pâles qui dérivent lentement |
| Fumée | Particules grises plus larges qui montent doucement |
| Braises | Points orange/rouges qui montent plus vite |

Les particules sont initialisées dans un volume autour de la caméra. Le volume accompagne les déplacements de la caméra, les particules évoluent selon leur vitesse et leur durée de vie, puis réapparaissent lorsqu'elles expirent.

Le renderer transmet les attributs position, taille, couleur et alpha dans un buffer dynamique. Un shader dessine des points doux et transparents. Le test de profondeur permet aux objets de masquer les particules situées derrière eux.

Réglages :
- activation/désactivation ;
- choix du style ;
- quantité de 0 à 1000 ;
- valeur initiale : 100 particules.

Pour commencer, une quantité de 100 à 250 est conseillée. Le nombre maximal n'est pas une garantie de performance sur tous les GPU.

## 2. Effets de post-traitement

Une passe plein écran ajoute :
- un vignettage sombre plus marqué sur les bords ;
- un grain cinématographique animé et subtil.

Les deux intensités sont indépendantes :
- vignettage : 0 à 1 ;
- grain : 0 à 0,25.

La passe est dessinée après la scène et les particules, mais avant le gizmo afin que les outils restent lisibles.

**Limite importante :** il s'agit d'un overlay alpha, pas encore d'un pipeline complet basé sur un framebuffer couleur. Il n'y a pas de bloom, de profondeur de champ, de motion blur, de correction colorimétrique ni de traitement HDR.

## 3. Utilisation dans l'éditeur

Dans le panneau « Outils de transformation », section « EFFETS VISUELS » :

1. Activer « Particules d'ambiance ».
2. Choisir Poussière, Fumée ou Braises.
3. Régler la quantité.
4. Activer « Post-traitement ».
5. Ajuster le vignettage et le grain selon l'ambiance souhaitée.

Pour une scène sombre de laboratoire abandonné, essayer Poussière avec 100 à 180 particules, un vignettage entre 0,35 et 0,55 et un grain discret entre 0,02 et 0,06.

## 4. Fichiers concernés

- `engine/renderer/effects.py` : particules et simulation.
- `engine/renderer/mesh_renderer.py` : shaders, buffers GPU, transparence, vignettage, grain et nettoyage des ressources.
- `engine/renderer/__init__.py` : exports publics `Particle` et `ParticleSystem`.
- `engine/editor/editor_state.py` : réglages et validations.
- `engine/editor/viewport.py` : mise à jour et ordre de rendu des effets.
- `engine/editor/ui.py` : contrôles graphiques.
- `tests/test_effects.py` : simulation, reproductibilité, styles, quantité et validations.
- `tests/test_editor_state.py` : validation des nouveaux réglages.
- `tests/test_material_lighting.py` : valeurs par défaut du renderer.

## 5. Vérification

Depuis la racine du dépôt :

```powershell
python -m compileall -q engine tests main.py
python -m unittest discover -s tests -v
```

Vérifier sur un PC Windows avec OpenGL 3.3 :
- les particules sont visibles et passent derrière les objets occultants ;
- les particules suivent le volume autour de la caméra ;
- les trois styles sont visuellement distincts ;
- la désactivation des particules les retire immédiatement ;
- le vignettage assombrit les bords sans cacher le centre ;
- le grain reste discret ;
- les gizmos et panneaux de l'éditeur restent lisibles.

## 6. Limites et prochaines améliorations

- La fumée est une particule billboard, pas une simulation de fluide ni un volume de fumée.
- Les particules ne sont pas encore des émetteurs attachés à des objets de scène ; elles forment un effet d'ambiance global autour de la caméra.
- Pas encore de collisions, forces physiques, vent paramétrable, sprites/textures de particules ou sauvegarde de systèmes d'émission.
- Le brouillard volumétrique avec ray marching, diffusion de lumière et rayons visibles reste à développer.
- Le post-traitement actuel est un overlay ; le pipeline framebuffer, bloom, profondeur de champ et HDR restent à développer.
- Les tests CI vérifient la logique Python et la compilation syntaxique, mais ne remplacent pas le test visuel réel du renderer OpenGL sur Windows.
