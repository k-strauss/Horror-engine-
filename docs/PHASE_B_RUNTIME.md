# HORROR ENGINE — Étape B : Runtime autonome, première tranche

## Livré

- Paquet `engine.runtime` séparé du noyau fenêtre OpenGL de l'éditeur.
- Import du paquet Runtime sans importer OpenGL ni initialiser pygame/SDL.
- Ouverture d'un projet existant et résolution des chemins confinée à sa racine.
- Chargement/validation d'une scène JSON avec le sérialiseur versionné existant (versions 1 à 10).
- Résolution automatique des GUID de modèles, textures PBR et sons à l'ouverture de scène ; rescan explicite via `refresh_assets()`.
- Boucle à pas fixe, accumulateur, delta maximal et plafond de sous-pas pour éviter le spiral of death.
- Cycle de vie explicite CREATED → INITIALIZED → RUNNING → STOPPING → STOPPED / FAILED.
- Gestionnaire de systèmes Runtime avec priorité, initialize/start/fixed_update/update/stop/shutdown et rollback incluant les systèmes dont l'initialisation ou le démarrage partiel échoue.
- Callbacks de mise à jour et de libération, avec arrêt en ordre inverse.
- Sauvegarde de la scène via écriture atomique du sérialiseur existant.
- Slots de sauvegarde versionnés, liés à l'UUID du projet, protégés contre la traversée de chemin et écrits atomiquement.
- Lanceur CLI headless : `python tools/run_project.py <Projet> --validate`.
- Exécution bornée pour smoke tests : `python tools/run_project.py <Projet> --frames 120`.

## Architecture actuelle

```text
GameRuntime (Python orchestration)
  ├── ProjectManager / EngineProject
  ├── Scene / SceneSerializer (versions 1–10)
  ├── AssetDatabase / AssetResolver (GUID mesh/texture/audio)
  ├── RuntimeSystemManager (priorités et rollback)
  ├── SaveGameStore (slots versionnés)
  └── fixed-step simulation
```

Le Runtime ne réutilise pas `engine.core.Engine`, car celui-ci initialise actuellement Pygame et OpenGL. Les exports de `engine.scene` sont désormais chargés à la demande afin d'éviter de charger les composants spécialisés lors du simple import du Runtime.

## Limites importantes

Cette livraison est un **runtime headless minimal**, pas encore un lanceur de jeu final :
- Pas de fenêtre de jeu, backend de rendu, input device ni présentation d'images.
- Le chargement de scène réutilise encore un sérialiseur qui connaît des composants Gameplay/Physics ; la séparation de ces contrats vers Core est à poursuivre.
- Le rescan automatique a lieu au premier chargement de scène ; les modifications ultérieures des assets nécessitent `refresh_assets()`.
- Pas de scène persistante multi-level, transitions, streaming ou rechargement à chaud.
- Les slots capturent actuellement l'état sérialisable de la scène ; les données externes (profil joueur, variables arbitraires de scripts, progression cloud) nécessitent encore un système de données de jeu dédié.
- Pas de système de plugins ni de gestionnaire de ressources GPU/audio.
- Pas de build exécutable autonome ni d'export Windows.
- Le cœur de la boucle est Python ; les chemins critiques devront migrer en C++20 après profiling et interface stable. Le noyau natif C++20 existant couvre actuellement la navigation A*, pas la boucle Runtime.

## Critères pour terminer B

1. Extraire les interfaces Scene/Component/Resource et les contrats de cycle de vie dans Core sans dépendance Editor.
2. Étendre le gestionnaire de systèmes Runtime aux événements, tâches asynchrones et dépendances explicites entre systèmes.
3. Brancher Input, Audio et Renderer derrière interfaces, avec un backend headless conservé pour tests.
4. Ajouter transitions de scènes, états persistants, sauvegardes de données de jeu arbitraires et migrations de sauvegardes.
5. Intégrer le chargement/streaming d'assets asynchrone et handles invalidables.
6. Compiler une boucle de simulation C++20 mesurée si les benchmarks démontrent un besoin ; conserver l'API Python comme couche d'orchestration/outillage.
7. Construire un exécutable autonome Windows x64, puis tester sur une machine propre sans Python ni éditeur.
8. Tests d'intégration longue durée, reprise après erreur et profiling CPU/mémoire.

## Validation CI de référence

Révision de code validée : `2ce1ad67b6bd27e5a28330c841e8a6a141953b0c`.
- Suite Python : **294 tests réussis, 1 ignoré**.
- Noyau C++20 : compilation réussie, **100 % des tests CTest**.
- Extension pybind11 : compilation réussie, **8 tests réussis**.
- Environnement : GitHub Actions Linux ; pas de validation Windows/GPU matériel.

Rapport : https://github.com/k-strauss/Horror-engine-/actions/runs/47822762181

## Commandes

Depuis la racine du dépôt :

```bash
python tools/run_project.py ./MonProjet --validate
python tools/run_project.py ./MonProjet --frames 120
python -m unittest tests.test_runtime -v
```
