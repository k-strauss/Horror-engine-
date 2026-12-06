# HORROR ENGINE — Roadmap technique après l'étape 26

Ce document transforme les limites connues des étapes 1 à 23 en lots de développement vérifiables. Une fonctionnalité n'est considérée terminée qu'après tests automatisés, validation dans l'éditeur et vérification sur une machine cible lorsque le GPU, l'audio ou Windows sont concernés.

## Principes d'architecture

- **C++20** pour les chemins critiques CPU : navigation, physique, animation, gestion des entités et traitements de données volumineux.
- **Python 3.11+** conservé pour l'éditeur, les outils, les scripts, l'itération rapide et la compatibilité des projets existants.
- **OpenGL 3.3 minimum**, avec backend graphique isolé afin de pouvoir ajouter Vulkan ou Direct3D 12 sans réécrire le gameplay.
- **pybind11 facultatif** pour relier les modules C++ à Python. Le moteur doit rester utilisable avec les implémentations Python de secours.
- Formats de scène versionnés, migrations explicites et tests de compatibilité. Ne jamais ignorer silencieusement un composant inconnu.
- Pas de réécriture globale en C++ : migrer un sous-système seulement si un profilage démontre un bénéfice et si une API stable existe.

## Phase 1 — Fondations professionnelles

Le socle existant des étapes 1 à 26 est consolidé : gestionnaire de projets, base d'assets, import glTF/GLB statique, GUID de maillage dans les scènes et interface d'import. Les réserves de production restent listées dans [le rapport de phase 1](PHASE_1_FONDATIONS.md).

- Gestionnaire de projets : manifeste versionné, création/ouverture, dossiers Assets/Scenes/Builds et chemins confinés au projet.
- Base d'assets : scan, GUID stables, classification indicative, SHA-256, import de fichiers et index persistant.
- Import glTF 2.0 / GLB v2 des primitives triangulées statiques, facteurs PBR et GUID conservés dans les scènes.
- Les fonctionnalités historiques (éditeur, scènes, rendu, audio, physique, gameplay et navigation) sont conservées.
- Gestionnaire, base d'assets, import glTF/GLB statique et résolution GUID intégrés à l'éditeur. Restent les formats avancés, le cache persistant/asynchrone et les validations GPU/Windows ; voir le rapport de phase 1.

## Lots de développement

### 24 — Audit et consolidation (prérequis) — réalisé, avec réserves matérielles
- Cartographier les dépendances, cycles d'import, allocations et coûts CPU/GPU.
- Établir des scènes de référence et des tests de non-régression pour les étapes 1 à 23.
- Vérifier le chargement/sauvegarde JSON v1 à v7 et les migrations.
- Ajouter des mesures de temps de frame, mémoire, draw calls et nombre d'entités.
- Définir les contrats des interfaces natives et les conventions d'erreur.
- État : audit source/CI et migrations JSON 1–7 documentés ; tests de non-régression renforcés ; collecteur CPU/mémoire Python ajouté. Les draw calls, la mémoire GPU et les scènes de référence sur GPU réels restent à instrumenter/valider manuellement.

### 25 — Noyau natif C++ et navigation — réalisé, benchmark matériel restant
- Bibliothèque C++20 indépendante du rendu.
- A* avec voisins 4/8 directions, prévention configurable du corner-cutting et coûts de terrain/diagonaux configurables.
- Pont pybind11 optionnel et repli Python automatique.
- Tests C++/Python du même contrat, comparaison de chemins quand l'extension est disponible.
- Benchmark reproductible avec graine fixe, échauffement, médiane et p95 ; la CI vérifie son exécution, sans seuil de performance lié à la machine.
- État : API et tests réalisés. Le benchmark comparatif sur machines cibles et l'optimisation par profilage restent à mener lors de l'étape 36.

### 26 — Navigation de production — réalisé sur base de colliders, réserves géométriques
- Grille XZ multi-couches construite depuis des BoxCollider marqués comme surfaces marchables ; régions filtrables.
- Obstacles statiques et runtime, rayon/hauteur d'agent, limites de pas et de pente déclarée.
- Requêtes asynchrones, cache et invalidation locale, reconstruction complète.
- Navigation multi-étages via liens explicites (escaliers, portes, sauts, ascenseurs).
- Réserves : bake polygonal depuis triangles MeshComponent, estimation réelle des normales/pentes, bake incrémental en arrière-plan et validation de grandes scènes restent à faire.

### Phase 2 — systèmes immersifs et IA : partiellement réalisée
- Directeur d'horreur : tension normalisée lissée depuis la menace IA et les bruits récents ; scintillement de lampes, brouillard et mix musique/ambiance adaptatifs.
- Perception auditive des monstres atténuée par les obstacles physiques ; progression suspicion → recherche corrigée pour les bruits persistants.
- Sérialisation des composants de scintillement au format de scène v9 ; compatibilité des scènes v1 à v8 conservée.
- Rapport détaillé : [Phase 2](PHASE_2_REALISME_HORREUR.md).

### 27 — IA avancée — socle Behavior Tree livré, systèmes avancés à réaliser
- Framework Behavior Tree (Selector/Sequence/Condition/Action) et sélection intégrée des états de monstre : attaque, poursuite, recherche, suspicion, patrouille.
- Progression de l'enquête sonore corrigée et couverte par tests.
- Perception sensorielle découplée (vision, audition, toucher, mémoire), Utility AI, éditeur visuel et débogueur : à réaliser.
- Planification d'actions, états persistants, coordination de groupe et rôles.
- Niveaux de détail IA, budgets CPU et mises à jour échelonnées.
- Tests déterministes, rejeu des décisions et outils de diagnostic.

### 28 — Animation et créatures
- Import squelettes/animations, blend trees, state machines, retargeting.
- Root motion optionnel, IK pieds/mains, ragdoll et transitions de mort.
- Animation faciale simple, événements synchronisés avec audio et gameplay.
- LOD animation et culling.

### 29 — Gameplay et inventaire
- UI d'inventaire, drag-and-drop, équipement, raccourcis et conteneurs.
- Interactions configurables, puzzles, serrures, codes, objectifs et quêtes.
- Sauvegarde de progression distincte des fichiers de scène.
- Système de checkpoints, reprise et gestion des états de mort.

### 30 — Physique native
- Profilage du solveur actuel avant migration.
- C++20 pour broadphase, narrowphase et solveur si le profilage le justifie.
- Colliders orientés, capsule, sphère, convexes et meshes statiques.
- CCD, joints, matériaux physiques, couches de collision et requêtes spatiales.
- Déterminisme raisonnable, tests de stabilité et scènes de torture.
- Évaluer une bibliothèque éprouvée (Jolt ou Bullet) avant de maintenir un solveur maison.

### 31 — Audio immersif
- Backend audio séparé du gameplay.
- Occlusion/obstruction par géométrie, zones acoustiques et réverbération.
- HRTF/binaural si le backend et les licences le permettent.
- Propagation et priorisation des voix, streaming et mélange dynamique.
- Outils de visualisation des sources et volumes acoustiques.

### 32 — Rendu moderne
- Matériaux PBR cohérents, maps normal/roughness/metallic/AO et gestion sRGB.
- IBL avec convolution irradiance et préfiltrage spéculaire.
- Ombres multi-lumières, cascaded shadow maps et filtrage réglable.
- SSAO/GTAO, profondeur de champ, motion blur et correction colorimétrique.
- Volumétrie avec reprojection temporelle et budgets adaptatifs.
- Render graph, gestion des ressources GPU et profils de qualité.
- Validation visuelle sur GPU réels ; comparer les images de référence.

### 33 — Pipeline d'assets et projets — fondations ajoutées, intégration à poursuivre
- Gestionnaire de projets et base d'assets locale avec GUID, classification et empreintes : première implémentation ajoutée en phase 1.
- Import glTF/GLB statique, dépendances externes confinées, GUID dans les scènes, résolution à l'ouverture et cache mémoire indexé par SHA-256 : livrés.
- glTF complet, FBX, conversion/cache persistant des textures et sons, packaging, import asynchrone, annulation/rétablissement et autosave : à réaliser.

### 34 — Runtime autonome — à réaliser
- Séparer clairement éditeur, runtime et modules communs.
- Démarrage sans dépendance à Dear ImGui ou aux outils de développement.
- Chargement d'un build, gestion des scènes, configuration, logs et crash reports.
- API de jeu stable et système de plugins contrôlé.

### 35 — Export Windows — à réaliser
- Builds x64 reproductibles, dépendances embarquées et installateur/ZIP.
- Profils Debug/Development/Release, symboles et versionnement.
- Tests sur Windows propre, GPU intégré et GPU dédié.
- Signature et distribution seulement après validation des exigences de publication.

### 36 — Qualité et performances — à réaliser
- CI multi-plateforme, tests unitaires/intégration et tests de migration.
- Sanitizers C++, analyse statique, couverture et fuzzing des fichiers de scène.
- Benchmarks CPU/GPU, budgets de frame et tests avec beaucoup d'entités.
- Tests manuels documentés pour OpenGL, audio, contrôleurs et Windows.
- Politique de compatibilité et notes de version.

### 37 — Première version publique — à réaliser
- Gel des fonctionnalités, correction des bugs bloquants et audit sécurité.
- Documentation utilisateur, tutoriels et projet d'exemple.
- Démo jouable, captures, notes de version et procédure de support.
- Critères de sortie : aucun bug bloquant connu, builds reproductibles et validation sur machines cibles.

## Critères de validation de chaque lot

1. Tests unitaires et intégration réussis.
2. Pas de régression des formats de scènes antérieurs.
3. Scène de démonstration vérifiée.
4. Mesures avant/après pour toute optimisation.
5. Documentation des limites restantes.
6. CI verte ; les fonctions dépendant du matériel sont aussi testées manuellement.

## État

Les étapes 1 à 23 sont déclarées implémentées dans le README historique ; les étapes 24 et 25 ont été consolidées sur la branche de développement, avec les réserves matérielles décrites dans leurs rapports. L'étape 26 dispose désormais d'une première implémentation multi-couches basée sur les colliders. La phase 1 dispose du gestionnaire de projets, de la base d'assets, d'un importeur glTF/GLB statique, de GUID persistés, d'un résolveur de références et d'un cache mémoire à invalidation SHA-256. Les validations de production listées dans son rapport restent obligatoires. La phase 2 a reçu un premier lot concret (directeur de tension, éclairage vacillant, audition avec occlusion), sans atteindre la parité avec un moteur AAA. Les étapes 27 à 32 restent à réaliser au-delà des systèmes de base et du correctif de perception sonore. La Phase 3 a une première chaîne de packaging de données, documentée dans [PHASE_3_SORTIE.md](PHASE_3_SORTIE.md), mais les étapes 34 à 37 restent à réaliser. L'étape 33 est partiellement engagée. Les réserves matérielles des étapes 24 à 26 demeurent à valider.
