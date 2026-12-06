# HORROR ENGINE

**HORROR ENGINE est un moteur de création de jeux vidéo 3D spécialisé dans l'horreur. Ce dépôt contient le moteur et son éditeur — ce n'est pas un jeu.**

## Vision

Créer un éditeur 3D Windows autonome permettant aux créateurs de construire, tester et exporter leurs propres jeux d'horreur. Le projet est développé progressivement en Python, Pygame, PyOpenGL et Dear ImGui.

## État du développement

### Conversation 1 — Noyau et éditeur 3D

- [x] Étape 1 : initialisation Pygame/OpenGL, fenêtre, boucle principale et arrêt propre.
- [x] Étape 2 : bus d'événements, systèmes, cycle de vie, orchestration, tests et CI.
- [x] Étape 3 : bibliothèque mathématique 2D/3D, vecteurs, matrices, projections, caméra, quaternions et transformations.
- [x] Étape 4 : GameObjects, composants, scènes, hiérarchie parent/enfant et matrices monde.
- [x] Étape 5 : maillages triangulés, bornes 3D, normales, UV, cube, plan, sphère UV et MeshComponent.
- [x] Étape 6 : viewport OpenGL 3.3, shaders, buffers GPU, grille 3D, caméra orbitale et navigation.
- [x] Étape 7 : interface Dear ImGui, hiérarchie, inspecteur, création/suppression d'objets, sélection par clic, surbrillance et axes de gizmo.
- [x] Étape 8 : sauvegarde/chargement JSON des scènes, hiérarchie, transformations, maillages et contrôles de validation.
- [x] Étape 9 : création dans l'éditeur de cubes, sphères, cylindres, sols, murs, portes, repères de lumière/caméra et prototype de monstre.
- [x] Étape 10 : gestionnaire de sélection simple/multiple, Ctrl + clic, désélection, contours filaires et suppression groupée.
- [x] Étape 11 : gizmos améliorés, modes visuels Déplacer/Tourner/Échelle, repères Local/Monde, accrochage et calculs de manipulation testés.
- [x] Étape 12 : matériaux PBR simplifiés, textures albedo UV, lumières ponctuelles/directionnelles, inspecteur et sauvegarde JSON v2 compatible v1.
- [x] Étape 13 : ombres directionnelles dynamiques par shadow mapping 2048², passe de profondeur GPU, filtrage PCF 3 × 3, actualisation par frame et interrupteur dans l'éditeur.
- [x] Étape 14 : ombres omnidirectionnelles pour la première lumière ponctuelle active, cubemap de profondeur 1024² (six faces), profondeur radiale, filtrage multi-échantillons et réglage séparé dans l'éditeur.
- [x] Étape 15 : éclairage indirect IBL par environnement cubemap, chargement de panoramas équirectangulaires PNG/JPG, génération des six faces et mipmaps, éclairage diffus ambiant, réflexions spéculaires approximées et réglages dans l'éditeur.
- [x] Étape 16 : affichage du panorama en skybox cubemap, brouillard atmosphérique de distance avec couleur et portée réglables, contrôles dans l'éditeur et nettoyage des ressources GPU.
- [x] Étape 17 : particules GPU d'ambiance (poussière, fumée, braises), vignettage et grain cinématographique en overlay, réglages dans l'éditeur, simulation déterministe testée et nettoyage OpenGL.
- [x] Étape 18 : pipeline HDR avec framebuffer couleur/profondeur redimensionnable, extraction des hautes lumières, bloom flouté en deux passes, composition tonemappée, brouillard volumétrique ray-marché avec profondeur et réglages dans l'éditeur.
- [x] Étape 19 : système audio Pygame, sources audio 2D/3D, atténuation et panoramique stéréo, boucles d'ambiance, bus SFX/AMBIANCE/MUSIC, musique, lecture ponctuelle, écho PCM WAV, inspecteur et sauvegarde audio (format introduit en JSON v3, conservé depuis en v4).
- [x] Étape 20 : physique 3D à pas fixe, gravité, corps rigides dynamiques/cinématiques, colliders AABB, collisions, impulsions, rebond, frottement simplifié, déclencheurs, raycasts et inspecteur physique ; scènes JSON v4 compatibles v1/v2/v3.
- [x] Étape 21 : mode de jeu FPS, caméra première personne, déplacements AZERTY/QWERTY, sprint, saut, capture souris, raycast d'interaction, portes ouvrables, objets activables, HUD et sauvegarde JSON v5 compatible v1 à v4.
- [x] Étape 22 : IA des monstres (patrouille, suspicion, recherche, poursuite, attaque), perception visuelle, audition, santé, navigation A* sur grille XZ et sauvegarde JSON v6.
- [x] Étape 23 : inventaire à emplacements et piles, objets ramassables, clés, portes verrouillées, consommation optionnelle des clés, inspecteur et sauvegarde JSON v8 compatible v1 à v7 (inventaire introduit en v7).

### Conversations suivantes

- [x] Étape 24 : audit de code et CI, consolidation des migrations et mesures CPU/mémoire ; réserves GPU/Windows documentées.
- [x] Étape 25 : noyau C++20, A* pondéré, binding pybind11 facultatif, fallback Python et benchmark reproductible.
- [x] Étape 26 : navigation multi-couches depuis colliders, régions, obstacles runtime, cache, requêtes asynchrones et liens inter-étages ; bake polygonal depuis les meshes encore à faire.

- Ombres des lumières ponctuelles supplémentaires, cascaded shadow maps, vrais panoramas HDR haute dynamique, convolution d'irradiance/préfiltrage spéculaire complet, maps de normales et de rugosité, brouillard volumétrique, profondeur de champ, motion blur, SSAO, brouillard volumétrique haute qualité à résolution adaptative, temporal reprojection et pipeline d'éclairage global.
- IA des ennemis, navigation et systèmes de gameplay d'horreur.
- Compilation du moteur Windows et export des jeux créés.

## Démarrer (Windows)

Prérequis : Python 3.11 ou 3.12 (64 bits), pilotes graphiques compatibles OpenGL 3.3.

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
python main.py
```

Le moteur ouvre une scène de démonstration et ses panneaux : Hiérarchie à gauche (avec commandes de fichiers de scène), Inspecteur à droite et outils de transformation en bas.

## Utiliser l'éditeur

- **Sélection** : clic sur un objet dans la vue 3D ou dans le panneau Hiérarchie ; Ctrl + clic ajoute/retire des objets ; clic dans le vide désélectionne tout.
- **Caméra** : bouton central + souris pour orbiter ; molette pour zoomer.
- **Panneau Hiérarchie** : créer les dix catégories d'objets (cube, sphère, cylindre, sol, mur, porte, lumière ponctuelle, lumière directionnelle, caméra, monstre), supprimer la sélection, sauvegarder ou charger une scène JSON.
- **Inspecteur** : renommer, activer/désactiver, modifier position, quaternion de rotation, échelle, matériau PBR et paramètres des lumières.
- **Outils** : choisir Déplacer, Tourner ou Échelle ; choisir X, Y, Z ou XYZ. Les poignées changent selon le mode : flèches, anneaux ou poignées d'échelle.
- **Repère** : Local oriente les axes selon l'objet et sa hiérarchie ; Monde utilise les axes globaux. Le gizmo d'échelle reste en repère local pour éviter de promettre une échelle monde non uniforme incorrecte.
- **Accrochage** : option désactivée par défaut ; lorsqu'elle est activée, le déplacement s'aligne sur 0,25 unité, la rotation sur 15° et l'échelle sur 0,1.
- **Ombres dynamiques** : activées par défaut ; la carte directionnelle est recalculée à chaque image. La case dans la barre inférieure permet de les désactiver.
- **Ombres ponctuelles** : activées par défaut ; la première lumière ponctuelle active projette des ombres dans toutes les directions via une cubemap 1024² et six passes de profondeur. La case dédiée permet de les désactiver. Les autres lumières ponctuelles éclairent sans projeter d'ombre.
- **Éclairage environnemental IBL** : activé par défaut avec un environnement procédural sombre. Dans la barre Outils, saisir le chemin d'un panorama PNG/JPG équirectangulaire (largeur au moins deux fois la hauteur), puis cliquer sur **Charger IBL**. L'intensité est réglable entre 0 et 5. Le panorama est converti en cubemap 64² avec mipmaps ; il alimente l'éclairage ambiant diffus et les réflexions spéculaires approximées. Ce pipeline accepte des images LDR, pas encore les fichiers HDR/EXR pleine dynamique.
- **Skybox** : activé par défaut ; affiche la cubemap de l'environnement autour de la scène, sans suivre la translation de la caméra. Le bouton « Afficher le skybox » permet de masquer le fond sans couper l'IBL.
- **Brouillard atmosphérique** : activé par défaut, appliqué aux surfaces éclairées selon leur distance à la caméra. La couleur RGB, le début et la fin du brouillard sont réglables dans le panneau Outils. Il s'agit d'un brouillard de distance (pas d'un brouillard volumétrique avec rayons lumineux).
- **Particules d'ambiance** : poussière, fumée ou braises flottantes, dessinées en points GPU transparents et occultées par la profondeur de la scène. Réglages : activation, style et quantité de 0 à 1000 (100 par défaut). Pour garder de bonnes performances, commencer autour de 100 à 250.
- **Pipeline HDR** : rendu de la scène dans un framebuffer RGBA16F avec texture de profondeur, puis composition plein écran et tone mapping. Le framebuffer est recréé lorsque la taille du viewport change.
- **Bloom** : extraction des hautes lumières puis flou gaussien séparable horizontal/vertical à résolution réduite. Intensité réglable dans l'éditeur.
- **Brouillard volumétrique** : ray marching écran de 20 échantillons, reconstruction de position monde depuis la profondeur, densité avec variation spatiale et contribution directionnelle approximative. Réglages d'activation et de densité.
- **Vignettage et grain** : overlay cinématographique de l'étape 17 conservé après la composition HDR.
- **Clavier** : W/E/R choisissent le mode ; X/Y/Z/T choisissent l'axe ; flèches et Page précédente/suivante ajustent l'objet sélectionné. Lorsque rien n'est sélectionné, WASD et Q/E pilotent la caméra.
- **Échap** : fermer le moteur.

La sélection 3D utilise les boîtes englobantes des maillages. Les objets sélectionnés reçoivent un contour filaire ; le dernier sélectionné reste la cible principale des outils. Les axes du gizmo sont manipulables par glisser-déposer. En rotation, l'angle est calculé dans le plan de l'écran ; ce n'est pas encore une intersection rayon-plan 3D. La sélection triangle par triangle reste à développer.

## Sauvegarder et charger une scène

Dans le panneau Hiérarchie, saisir un chemin tel que `projects/ma_scene.json`, puis utiliser **Sauvegarder** ou **Charger**. La sauvegarde JSON v7 conserve les GameObjects, leurs identifiants, transformations, hiérarchie, maillages, matériaux (couleur, métallique, rugosité, émission, texture et tiling UV), composants de lumières, audio, physique et gameplay (joueur/interactions, IA monstres, santé, inventaires, objets ramassables et serrures). Les anciennes scènes v1 à v6 restent lisibles. Les composants non pris en charge sont signalés au lieu d'être perdus silencieusement. Voir [Étape 8 — Sauvegarde et chargement](docs/ETAPE_08_SAUVEGARDE_SCENES.md).

## Étape 22 — IA des monstres et navigation

- Ajouter un composant **IA de monstre** depuis l'Inspecteur, puis régler les vitesses, la portée de vue, le champ de vision, l'ouïe et la portée d'attaque.
- Ajouter un composant **Points de vie** au joueur et aux ennemis. Les attaques diminuent la santé et respectent un délai de récupération.
- États IA : patrouille, suspicion, recherche, poursuite et attaque. La perception visuelle utilise un champ de vision et un raycast pour vérifier les obstacles.
- Les bruits peuvent être envoyés avec `MonsterAISystem.report_noise(position, loudness)` ; le contrôleur FPS signale automatiquement les déplacements à pied et en sprint.
- `NavigationGrid` fournit une grille XZ et une recherche A* à quatre directions. Pour l'utiliser, créer une grille et la passer à `MonsterAISystem(..., navigation_grid=grille)`, puis marquer les cellules d'obstacles avec `set_blocked(x, z)`. Sans grille, le monstre se déplace directement vers sa cible.
- Les paramètres IA et les points de vie sont sauvegardés dans les scènes JSON v6 ; les versions v1 à v5 restent lisibles. Depuis l'étape 23, le format JSON v7 conserve également l'inventaire, les objets ramassables et les verrous ; les versions v1 à v6 restent lisibles.
- Limites actuelles : navigation A* sur grille configurée manuellement (pas de génération automatique depuis les meshes), pas de navigation multi-étages ni d'escalier/pente, pas de comportement de groupe, pas d'animation ou d'attaque visuelle, pas de système de mort/respawn, dégâts abstraits via HealthComponent.

Documentation : [Étape 22 — IA des monstres et navigation](docs/ETAPE_22_IA_MONSTRES_NAVIGATION.md).

## Étape 23 — Inventaire, objets ramassables et portes verrouillées

- Ajouter un composant **Inventaire** au joueur depuis l'Inspecteur. L'inventaire gère des emplacements et des piles.
- Ajouter **Objet ramassable** à un objet de la scène, puis renseigner un identifiant stable, par exemple `cle_laboratoire`.
- Ajouter **Verrou de porte** à une porte interactive et saisir le même identifiant dans « Clé requise ».
- En mode FPS, viser l'objet et appuyer sur **E** pour le récupérer. Le HUD affiche le contenu de l'inventaire.
- Appuyer sur **E** devant la porte pour la déverrouiller, puis une seconde fois pour l'ouvrir. La clé peut être consommée au déverrouillage.
- Les composants sont sauvegardés en JSON v7 ; les scènes v1 à v6 restent lisibles.

Limites : inventaire sans grille d'icônes, poids, équipement ou conteneurs ; pas de serrures à code/puzzles ; colliders AABB.

Documentation : [Étape 23 — Inventaire, clés et portes verrouillées](docs/ETAPE_23_INVENTAIRE_CLES_PORTES.md).
## Audio et ambiance

- **Sources audio** : sélectionner un objet, puis utiliser « Ajouter une source audio » dans l'Inspecteur. Indiquer un chemin de fichier audio (WAV, OGG ou MP3 selon les codecs SDL_mixer disponibles).
- **Audio 3D** : la source suit la position monde de son objet ; le volume diminue avec la distance et le son est panoramiqué à gauche/droite par rapport à la caméra de l'éditeur.
- **Boucles d'ambiance** : cocher « Lecture en boucle » et choisir le bus AMBIANCE. Les sons ponctuels utilisent le bus SFX.
- **Musique** : panneau « MIXAGE AUDIO » dans les Outils : saisir le chemin, cliquer sur « Lire musique » ou « Arrêter musique ». Le canal musique est indépendant des sources 3D.
- **Mixage** : régler les volumes général, effets, ambiances et musique.
- **Écho WAV** : régler « Écho WAV » sur une source pour ajouter des répétitions simples à un fichier WAV PCM 16 bits stéréo 44,1 kHz. Les autres formats sont lus normalement sans ce traitement.
- **API** : `AudioSystem.play_one_shot(path, volume, position)`, `AudioSystem.play_music(path, volume, loops)` et `AudioSystem.stop_music()`.
- **Périphérique absent** : le moteur continue sans audio et affiche un avertissement au lieu de planter.
- **Sauvegarde** : les chemins, volumes, boucles, distances, bus et réglages d'écho des sources audio sont conservés dans le format de scène JSON v7. Les formats v1 à v6 restent lisibles.

L'écho est un effet de répétition simple, pas une réverbération de pièce par convolution. Le système ne comporte pas encore de zones acoustiques, d'occlusion par les murs, de HRTF binaural ou de propagation acoustique physique. Les chemins relatifs sont résolus depuis le dossier de travail courant.

API Python :

```python
from engine.scene import SceneSerializer
SceneSerializer.save(scene, "projects/ma_scene.json")
scene = SceneSerializer.load("projects/ma_scene.json")
```

## Utiliser les primitives 3D

```python
from engine.geometry import MeshComponent, create_cube, create_cylinder, create_plane, create_uv_sphere
from engine.scene import GameObject, Scene

scene = Scene("Laboratoire abandonné")
floor = GameObject("Sol")
floor.add_component(MeshComponent(create_plane(size=12)))
crate = GameObject("Caisse")
crate.add_component(MeshComponent(create_cube(size=1.5)))
marker = GameObject("Repère sphérique")
marker.add_component(MeshComponent(create_uv_sphere(radius=0.25)))
column = GameObject("Colonne")
column.add_component(MeshComponent(create_cylinder(radius=0.4, height=3.0)))
scene.add_object(floor)
scene.add_object(crate)
scene.add_object(marker)
scene.add_object(column)
```

## Tests

```powershell
python -m compileall -q engine tests main.py
python -m unittest discover -s tests -v
```

GitHub Actions exécute automatiquement ces vérifications sur les push et pull requests vers main.

## Documentation

- [Étape 1 — Initialisation](docs/ETAPE_01_INITIALISATION.md)
- [Audit de l'étape 1](docs/AUDIT_ETAPE_01.md)
- [Étape 2 — Gestion centrale](docs/ETAPE_02_GESTION_CENTRALE.md)
- [Étape 3 — Mathématiques 3D](docs/ETAPE_03_MATHEMATIQUES_3D.md)
- [Étape 4 — Objets et scènes](docs/ETAPE_04_OBJETS_SCENES.md)
- [Étape 5 — Géométrie 3D](docs/ETAPE_05_GEOMETRIE_3D.md)
- [Étape 6 — Viewport et caméra](docs/ETAPE_06_VIEWPORT_CAMERA.md)
- [Étape 7 — Interface de l'éditeur](docs/ETAPE_07_INTERFACE_EDITEUR.md)
- [Étape 8 — Sauvegarde et chargement](docs/ETAPE_08_SAUVEGARDE_SCENES.md)
- [Étape 9 — Création d'objets et prefabs](docs/ETAPE_09_CREATION_OBJETS.md)
- [Étape 10 — Gestionnaire de sélection](docs/ETAPE_10_GESTION_SELECTION.md)
- [Étape 11 — Gizmos de transformation](docs/ETAPE_11_GIZMOS_TRANSFORMATION.md)
- [Étape 12 — Matériaux, textures et éclairage](docs/ETAPE_12_MATERIAUX_TEXTURES_ECLAIRAGE.md)
- [Étape 13 — Ombres dynamiques](docs/ETAPE_13_OMBRES_DYNAMIQUES.md)
- [Étape 14 — Ombres des lumières ponctuelles](docs/ETAPE_14_OMBRES_PONCTUELLES.md)
- [Étape 15 — Éclairage environnemental IBL](docs/ETAPE_15_ENVIRONNEMENT_IBL.md)
- [Étape 16 — Skybox et brouillard atmosphérique](docs/ETAPE_16_SKYBOX_BROUILLARD.md)
- [Étape 17 — Particules et effets visuels](docs/ETAPE_17_PARTICULES_EFFETS_VISUELS.md)
- [Étape 18 — Pipeline HDR, bloom et brouillard volumétrique](docs/ETAPE_18_PIPELINE_HDR_BLOOM_VOLUMETRIQUE.md)
- [Étape 19 — Système audio et spatialisation 3D](docs/ETAPE_19_SYSTEME_AUDIO_3D.md)
- [Étape 20 — Physique 3D](docs/ETAPE_20_PHYSIQUE_3D.md)
- [Étape 21 — Joueur et interactions](docs/ETAPE_21_JOUEUR_INTERACTIONS.md)
- [Étape 22 — IA des monstres et navigation](docs/ETAPE_22_IA_MONSTRES_NAVIGATION.md)
- [Étape 23 — Inventaire, clés et portes verrouillées](docs/ETAPE_23_INVENTAIRE_CLES_PORTES.md)

## Structure actuelle

```text
HORROR-ENGINE/
├── .github/workflows/tests.yml
├── docs/
├── engine/
│   ├── core/
│   ├── editor/
│   ├── renderer/
│   ├── physics/
│   ├── gameplay/
│   │   ├── ai_components.py
│   │   ├── ai_system.py
│   │   └── navigation.py
│   ├── material.py
│   ├── geometry/
│   ├── math/
│   └── scene/
├── tests/
├── main.py
├── requirements.txt
└── .gitignore
```

## Philosophie

- Code modulaire et documenté en français.
- Pas de fonctionnalité fictive : chaque système doit être implémenté et testé.
- Préserver les fonctionnalités existantes lors des évolutions.
- Distinguer les tests automatisés des vérifications graphiques sur un vrai PC.

## Licence

Aucune licence open source n'est encore définie. Ne pas redistribuer le code avant clarification de la licence.


## Noyau natif C++ (accélération facultative)

Le premier sous-système natif est la navigation A* sur grille. Le moteur conserve un repli Python : l'extension C++ est utilisée lorsqu'elle est compilée et importable, sinon l'algorithme Python continue de fonctionner. Cela évite de rendre l'installation standard dépendante d'un compilateur C++.

### Construire et tester le noyau C++ (Linux/macOS/Windows)

Prérequis : CMake 3.20+ et un compilateur C++20 (Visual Studio 2022, Clang ou GCC récent).

```powershell
cmake -S native -B build/native -DHORROR_BUILD_PYTHON=OFF -DHORROR_BUILD_TESTS=ON
cmake --build build/native --config Release
ctest --test-dir build/native -C Release --output-on-failure
```

### Construire l'extension Python facultative

```powershell
python -m pip install -r requirements-native.txt
$pybind = python -m pybind11 --cmakedir
cmake -S native -B build/native-python -DCMAKE_PREFIX_PATH=$pybind -DHORROR_BUILD_PYTHON=ON
cmake --build build/native-python --config Release
```

Placer le module compilé `_horror_native` dans un emplacement présent dans `PYTHONPATH` (ou dans le paquet moteur) pour activer automatiquement l'accélération. Sans module, le backend Python reste utilisé.

Le code C++ se trouve dans `native/`. Il est isolé de l'éditeur et du rendu : les prochaines migrations devront suivre le même principe, avec une API testable et un fallback tant que le port natif n'est pas validé.

## Noyau natif et benchmark A*

L'étape 25 ajoute un A* C++20 avec coûts de terrain, déplacement en 4/8 directions, prévention configurable des diagonales à travers les coins et fallback Python. Voir [documentation étape 25](docs/ETAPE_25_NOYAU_NATIF_NAVIGATION.md). Benchmark reproductible : `python benchmarks/benchmark_navigation.py --size 128 --density 0.16 --seed 20261206 --warmup 3 --iterations 25`.

## Audit et mesures de performance

Le lot 24 ajoute un collecteur léger accessible par `engine.metrics` (temps frame/update/render, moyenne, médiane, p95, maximum, compteurs, jauges et mémoire Python si `tracemalloc` est actif). Exemple : `engine.metrics.snapshot()`. Les compteurs draw calls et la mémoire GPU doivent encore être raccordés au backend de rendu ; voir [Audit étape 24](docs/AUDIT_ETAPE_24.md).

## Roadmap technique

Le plan complet des travaux après les étapes 1 à 23 est documenté dans [ROADMAP_TECHNIQUE.md](docs/ROADMAP_TECHNIQUE.md). Il couvre l'audit, la navigation et l'IA avancées, l'animation, la physique, l'audio, le rendu, le pipeline d'assets, le runtime autonome, l'export Windows et la stabilisation.


## Packaging d'un projet

Un bundle ZIP portable (projet, scènes, assets et manifeste SHA-256) peut être créé après validation de la scène par défaut :

```powershell
python tools/package_project.py .\MonProjet --profile release
```

Le résultat est placé dans `Builds/` du projet par défaut. Pour choisir une destination : `--output .\dist\MonProjet.zip`. Les profils disponibles sont `development` et `release`. Ce ZIP est un **bundle de données de projet**, pas encore un exécutable autonome du jeu : le runtime indépendant de l'éditeur et les exports Windows restent à réaliser.
