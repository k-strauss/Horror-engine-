# HORROR ENGINE — Plan directeur complet

> Plan de développement vers un moteur 3D autonome orienté horreur, utilisable par des développeurs externes. Ce document décrit les travaux à faire ; il ne signifie pas que les fonctionnalités non cochées existent déjà.

## 1. Objectif et définition de terminé

L'objectif est une chaîne complète : créer un projet, éditer une scène, importer des ressources, programmer le jeu, le tester, le sauvegarder, générer un build et lancer ce build sur une machine qui ne possède pas l'éditeur.

Une étape n'est validée que lorsque :
- le code est intégré et relu ;
- les tests unitaires et d'intégration passent ;
- les anciens formats pris en charge sont testés ou migrés ;
- une scène de démonstration vérifie le comportement ;
- les erreurs et limites connues sont documentées ;
- la CI est verte ;
- les fonctions GPU, audio et Windows sont également vérifiées sur du matériel réel.

Statuts à utiliser : À faire, En cours, Implémenté, Validé CI, Validé matériel, Bloqué. Compiler ne suffit pas pour déclarer une étape terminée.

## 2. État de départ

Les étapes historiques 1 à 23 couvrent les fondations Python/Pygame/OpenGL : boucle, événements, mathématiques, scènes et composants, géométrie, viewport, interface, sérialisation, gizmos, matériaux, éclairage, ombres, IBL, skybox, effets, audio, physique AABB, contrôleur FPS, IA de base et inventaire.

Les lots 24 à 26 ont ajouté un audit et des métriques CPU/mémoire, un noyau C++20 de navigation A* avec binding facultatif et fallback Python, ainsi qu'une navigation multi-couches basée sur les colliders. Les fondations de projet comprennent aussi une base d'assets GUID/SHA-256, un premier import glTF/GLB statique et un packaging ZIP de données.

Réserves connues :
- le ZIP de projet n'est pas un exécutable autonome ;
- un Runtime headless initial existe, mais il n'a pas encore de renderer, d'input ni de build autonome ;
- l'import glTF est limité et les autres pipelines sont incomplets ;
- la physique est principalement AABB avec un solveur simplifié ;
- les animations squelettiques, IK et ragdolls restent à construire ;
- le rendu doit être validé visuellement sur GPU réels ;
- l'acoustique et l'audio spatial avancé restent incomplets ;
- profiler GPU, débogueur complet et distribution restent à construire ;
- la CI ne prouve pas la compatibilité avec tous les PC Windows.

## 3. Architecture cible et règles

### Couches
1. **Core** : temps, événements, cycle de vie, scènes, composants, ressources, sérialisation, jobs et logs.
2. **Runtime** : exécution d'un jeu sans l'éditeur, scènes, configuration, entrées, sauvegardes, audio et rendu.
3. **Editor** : viewport, hiérarchie, inspecteur, outils de scène, ressources, animation, audio, UI et débogage.
4. **Renderer** : backend isolé, ressources GPU, passes, shaders, éclairage et post-traitement.
5. **Platform** : fenêtres, entrées, fichiers, threads, audio, contrôleurs et intégration système.
6. **Build/Export** : validation, cuisson des ressources, empaquetage du runtime et des données, profils et génération des exécutables.
7. **Tools/SDK** : API publique, scripts, plugins, documentation, exemples et tests.

### Règles non négociables
- Le runtime ne dépend jamais de l'éditeur, des inspecteurs, gizmos ou Dear ImGui.
- Les modules ont des interfaces explicites et sont testables isolément.
- C++ est utilisé pour les chemins critiques après profilage ; pas de réécriture globale sans preuve.
- Scènes, projets, ressources et sauvegardes ont des formats versionnés et des migrations explicites.
- Les ressources sont référencées par GUID stable ; les chemins ne sont pas leur identité persistante.
- Les dépendances natives, licences et plateformes supportées sont documentées.
- Les projets existants ne sont jamais cassés silencieusement.

## 4. Programme de développement

### Avancement vérifié — Étapes A et B (tranches livrées)

- A : manifeste v2/migration non destructive, index GUID/SHA-256, graphe JSON/GUID itératif (auto-cycles inclus), GUID de maillage/texture/audio et résolution de ressources. A reste ouverte : GUID de tous les types, migrations de scènes explicites, autosave/récupération et benchmarks CPU/GPU.
- B : Runtime headless, boucle à pas fixe, gestionnaire de systèmes avec rollback, sauvegardes versionnées par UUID projet, CLI et résolution automatique des GUID de maillage/texture/audio. B reste ouverte : séparation Core complète, renderer/input/audio, transitions, streaming/jobs, état arbitraire des scripts, exécutable Windows et validation machine propre.
- Détails : `docs/PHASE_A_FONDATIONS.md` et `docs/PHASE_B_RUNTIME.md`.


### Avancement vérifié — Étape A (fondations livrées en partie)

Les ajouts récents couvrent aussi :
- graphe de dépendances JSON/GUID avec références manquantes, auto-références et parcours itératif adapté aux graphes profonds ;
- GUID optionnels de textures et de sons en plus des GUID de maillages ;
- résolution des GUID de textures/audio dans le Runtime ;
- format de scène v10, avec lecture rétrocompatible des versions 1 à 9.

**A n'est pas encore validée** : GUID de tous les types d'assets, migrations explicites et fixtures historiques de scènes, validation exhaustive des schémas, autosave/récupération crash et benchmarks reproductibles CPU/mémoire/GPU restent à réaliser. Voir `docs/PHASE_A_FONDATIONS.md`.


L'ordre ci-dessous est l'ordre recommandé d'exécution. Les numéros historiques 27 à 37 sont conservés comme références aux lots déjà documentés.

### PHASE A — Consolider les fondations

**A1. Audit et contrats (lots 24–26, consolidation)**
- Cartographier modules, imports, dépendances, points d'entrée et cycle de vie.
- Définir les interfaces Core, Editor, Runtime, Renderer, Platform et Build.
- Définir conventions d'erreur, logs, événements, ownership et arrêt.
- Créer scènes de référence : petite, lourde, IA, audio et éclairage.
- Mesurer temps CPU, mémoire, objets, appels de rendu et mémoire GPU si disponible.
- Vérifier les migrations de scènes et les tests existants.
**Sortie :** architecture documentée et baseline de tests/performance reproductible.

**A2. Pipeline d'assets (lot 33, suite)**
- GUID persistants pour toutes les ressources et références de scène.
- Détection des GUID dupliqués, fichiers manquants, références cassées et dépendances cycliques.
- Graphe de dépendances, cache disque versionné et invalidation par empreinte.
- Import asynchrone, annulation, réimport et paramètres d'import par type.
- Résolution sûre des chemins, confinée au projet.
**Tests :** déplacer/renommer une ressource sans casser ses références ; réimporter sans dupliquer les GUID.

**A3. Formats de projet et scènes**
- Stabiliser les schémas de projet, scènes, composants et paramètres.
- Validation avant chargement, migrations version par version et sauvegarde avant migration.
- Gérer composants inconnus, références invalides, versions futures et erreurs partielles.
- Sauvegarde atomique, autosave et récupération après fermeture anormale.
**Sortie :** fixtures pour chaque version supportée ; aucune perte silencieuse de données.

### PHASE B — Runtime autonome (priorité structurante, lot 34)

**B1. Séparer Editor et Runtime**
- Créer un paquet runtime sans dépendance aux panneaux d'édition.
- Déplacer les contrats partagés vers Core.
- Retirer toute importation d'ImGui, inspecteurs et outils d'édition depuis le runtime.
- Ajouter un point d'entrée de jeu distinct de l'éditeur.
**Tests :** démarrage sans modules Editor/ImGui ; arrêt propre sans éditeur.

**B2. Boucle d'exécution**
- Définir l'ordre input, fixed update, update, animation, physique, audio et rendu.
- Charger/décharger scènes, gérer transitions et scènes persistantes.
- Pause, reprise, pas-à-pas, time scale, perte de focus et arrêt.
- Logs runtime, exceptions et ressources manquantes avec erreurs explicites.
**Tests :** scènes successives, pause/reprise, perte de focus, arrêt pendant chargement et exception scriptée.

**B3. Sauvegardes de jeu**
- Séparer progression du jeu et sérialisation des scènes d'édition.
- Identifiants persistants d'objets et composants sauvegardables.
- Slots, métadonnées, versions, migrations et validation.
- Écriture atomique et récupération de sauvegarde corrompue.
- API de sauvegarde pour les scripts.
**Tests :** sauvegarder/recharger inventaire, portes, progression et état IA.

**B4. API publique runtime**
- API stable pour scènes, objets, composants, événements, temps, entrées, audio, physique et ressources.
- Documenter contrats, erreurs et cycle de vie.
- Exemple de jeu construit uniquement avec cette API.
**Sortie :** un jeu de démonstration fonctionne sans utiliser les modules privés de l'éditeur.

### PHASE C — Éditeur de production

**C1. Gestionnaire de projets**
- Créer, ouvrir, dupliquer, migrer et fermer les projets.
- Projets récents, validation et diagnostic des projets invalides.
- Préférences, layouts, raccourcis et récupération de session.

**C2. Édition de scènes**
- Hiérarchie avec recherche, filtres, multi-sélection et glisser-déposer.
- Inspecteur généré depuis les composants avec validation des propriétés.
- Ajouter, supprimer, dupliquer et renommer objets et composants.
- Undo/redo transactionnel sur toutes les opérations.
- Copier/coller, snapping, groupes et outils de transformation.
- Play/Pause/Step avec restauration de l'état d'édition après Play.

**C3. Prefabs et variantes**
- Créer des prefabs depuis un objet ou une hiérarchie.
- Instancier plusieurs occurrences.
- Overrides, réinitialisation et propagation des modifications.
- Variantes/héritage avec conflits explicites.
**Tests :** modifier un prefab source sans écraser les overrides des instances.

**C4. Viewport et outils de niveau**
- Caméras perspective/orthographique, vues standard et focus sélection.
- Picking précis, gizmos, snapping, alignement et mesures.
- Gizmos visuels pour lumières, audio, colliders, navigation et zones gameplay.
- Plusieurs vues et Play-in-Editor.

**C5. Navigateur de ressources**
- Prévisualisation, recherche, filtres, favoris et tags.
- Import, réimport, renommage et déplacement contrôlés.
- Afficher dépendances, erreurs et usages d'une ressource.
- Drag-and-drop vers scènes et inspecteurs.

### PHASE D — Importation et cuisson du contenu

**D1. Modèles 3D**
- Compléter glTF 2.0 : scènes, nœuds, meshes, matériaux, textures, skinning, animations et morph targets.
- Gérer unités, axes, normales, tangentes et transformations.
- FBX seulement si une bibliothèque fiable et sa licence sont acceptables ; sinon documenter glTF comme format de production.
- Détecter fichiers invalides et tailles excessives.

**D2. Textures et environnements**
- PNG/JPEG/TGA et formats compressés adaptés à la plateforme.
- HDR/EXR, mipmaps, normal maps, sRGB/linéaire et compression GPU.
- Paramètres d'import et réimport non destructif.

**D3. Audio et autres contenus**
- Import WAV/OGG/MP3 selon codecs et licences disponibles.
- Compression, streaming, boucles, métadonnées et waveform.
- Import polices, images UI, sous-titres et données de localisation.

**D4. Cook/build des ressources**
- Convertir les sources en formats runtime optimisés.
- Dédupliquer, compresser et regrouper les dépendances.
- Générer manifeste avec hashes, versions et plateforme cible.
- Exclure les sources inutiles selon profil.
- Vérifier la reproductibilité de deux builds identiques.

### PHASE E — Rendu 3D

**E1. Renderer et ressources GPU**
- Isoler OpenGL derrière une interface backend.
- Centraliser création/destruction GPU et respecter le thread graphique.
- Gestion shaders, erreurs, cache et rechargement.
- Compteurs draw calls, triangles, changements d'état et mémoire GPU.

**E2. Matériaux PBR**
- Modèle metallic-roughness cohérent.
- Maps albedo, normal, roughness, metallic, AO et emissive.
- Gestion correcte des espaces colorimétriques.
- IBL diffus et spéculaire préfiltré.
- Transparence, alpha test et double-face.

**E3. Lumières et ombres**
- Multiples lumières avec budgets et priorités.
- Cascaded shadow maps pour lumière directionnelle.
- Ombres ponctuelles/spot avec budgets explicites.
- Biais, filtrage, résolution et distances réglables.
- Scènes de référence et validation visuelle.

**E4. Post-traitement**
- Graphe de passes documenté.
- HDR, exposition, tonemapping et bloom.
- SSAO/GTAO, correction colorimétrique, profondeur de champ et motion blur optionnels.
- Brouillard volumétrique avec budgets de qualité.
- Reprojection temporelle seulement si ghosting et stabilité sont testés.
- Profils Low/Medium/High.

**E5. Optimisation**
- Frustum/occlusion culling, LOD, instancing et batching.
- Streaming et budgets mémoire GPU.
- Mesures CPU/GPU séparées et résolution dynamique optionnelle.
**Sortie :** budgets mesurés sur configurations matérielles définies, pas de promesse universelle de FPS.

### PHASE F — Physique et navigation (lot 30)

**F1. Choix technique**
- Profiler le système existant et établir scènes de torture.
- Comparer intégration d'une bibliothèque éprouvée (Jolt/Bullet) et solveur maison.
- Vérifier licences, plateformes, binding et maintenance avant décision.
- Isoler API physique du gameplay et du renderer.

**F2. Simulation**
- Sphères, capsules, boîtes orientées, convex hull et meshes statiques.
- Broadphase, narrowphase robuste et solveur itératif.
- CCD, friction, restitution, masse et inertie.
- Couches, filtres, triggers, raycasts, shapecasts et overlaps.
- Joints, contraintes et ragdolls.
- Tests stabilité, déterminisme raisonnable et longue durée.

**F3. Navigation**
- Bake navmesh depuis géométrie réelle, pas seulement boîtes.
- Agents avec rayon, hauteur, pente, pas et évitement dynamique.
- Liens portes, escaliers, sauts et ascenseurs.
- Recalcul local, requêtes asynchrones et visualisation du bake.

### PHASE G — Animation et personnages (lot 28)

**G1. Squelettes et clips**
- Squelettes hiérarchiques, skinning GPU/CPU et import clips.
- Lecture, vitesse, boucle, événements et retargeting de base.
- Poses et morph targets.

**G2. Contrôleur**
- State machines, blend trees 1D/2D et couches.
- Masques de squelette, transitions et paramètres.
- Synchronisation animation/gameplay/audio.
- Éditeur visuel et inspection des états.

**G3. IK et physique de personnage**
- IK pieds/mains, contraintes et regard.
- Root motion optionnel.
- Ragdoll et transitions animation/physique.
- LOD, culling et budgets CPU.

### PHASE H — Audio et acoustique (lot 31)

**H1. Backend**
- Backend audio séparé du gameplay.
- Sources 2D/3D, buses, snapshots, effets et mixage.
- Streaming, priorité des voix et préchargement.
- API événements audio et gestion des périphériques.

**H2. Acoustique d'horreur**
- Atténuation et panoramique validés.
- Occlusion/obstruction par géométrie.
- Zones acoustiques, réverbération et transitions de pièces.
- Propagation, murs et priorités.
- HRTF/binaural si qualité, plateforme et licence le permettent.
- Visualisation des sources et volumes acoustiques.

### PHASE I — Gameplay, UI, scripting et IA

**I1. Scripting**
- Choisir une stratégie maintenable : Python isolé, langage compilé ou hybride.
- API stable, cycle de vie, événements, exceptions et logs.
- Rechargement à chaud si sûr.
- Débogage, inspection et sandbox avec limites explicites.
- Exemples et tests d'API.

**I2. UI de jeu**
- Canvas 2D, ancres, layouts et scaling.
- Texte, polices, images, boutons, sliders, menus et animations UI.
- Entrées souris/clavier/manette.
- Accessibilité, safe areas, résolution et localisation.
- Éditeur visuel et prévisualisation.

**I3. Gameplay réutilisable (lot 29)**
- Événements/signaux et interactions.
- Inventaire UI, équipement, conteneurs et objets.
- Puzzles, portes, objectifs, quêtes, checkpoints et sauvegardes.
- Contrôleurs FPS/TPS, caméras, dégâts, mort et respawn.

**I4. IA d'horreur (lot 27 et phase 2)**
- Perception vision/audition/toucher et mémoire.
- Behavior Trees, Utility AI et planification.
- Navigation, évitement, recherche, poursuite et coordination.
- Directeur de tension/peur configurable.
- Événements dynamiques, rythme et outils de débogage IA.
- Rejeu déterministe et budgets CPU.

### PHASE J — Réseau et plateformes (après le socle solo)

**J1. Multijoueur**
- Transport, sessions et modèle d'autorité serveur/client.
- Réplication, synchronisation, interpolation et prédiction.
- RPC, événements, déconnexion/reconnexion.
- Sécurité des données client non fiables.
- Tests latence, perte de paquets et désynchronisation.
Ne pas bloquer la première version solo sur le multijoueur.

**J2. Plateformes**
- Abstraction clavier/souris/manette, remappage et vibrations.
- Builds Windows d'abord, puis Linux/macOS selon ressources.
- Consoles uniquement avec accès développeur, SDK et conformité requis.

### PHASE K — Débogage, performances, plugins et sécurité (lot 36)

**K1. Profilers**
- Profiler CPU par système, frame timeline et allocations.
- Profiler GPU et captures de passes.
- Profilers physique, IA, audio et streaming.
- Compteurs, marqueurs, export de sessions et crash reports.

**K2. Qualité**
- Tests unitaires, intégration, end-to-end et non-régression.
- Sanitizers, analyse statique, couverture et fuzzing des fichiers de projet.
- Stress tests, longues sessions et mémoire.
- Tests visuels par images de référence.
- Tests audio/périphériques et matrice OS/GPU/pilotes supportés.

**K3. Plugins et SDK**
- API d'extension versionnée.
- Chargement/déchargement contrôlé et permissions.
- Modèles de plugins, exemples et compatibilité de versions.

**K4. Sécurité et licences**
- Valider archives et chemins, prévenir path traversal et contenus malveillants.
- Inventaire dépendances, licences, notices et SBOM.
- Ne pas exécuter automatiquement du contenu importé ou des scripts non fiables.

### PHASE L — Build, export et publication (lots 35 et 37)

**L1. Build autonome**
- Runtime compilé/packagé sans l'éditeur.
- Profils Debug, Development et Release.
- Cook des assets, scène de démarrage, configuration et plugins autorisés.
- Manifeste de build, hashes, symboles et versionnement.
- ZIP portable puis installateur si nécessaire.

**L2. Machine propre**
- Installer/lancer sur Windows sans Python ni dépendances de développement.
- Tester GPU intégré/dédié, résolutions et périphériques audio.
- Tester chemins avec accents/espaces, droits limités et absence de réseau.
- Vérifier sauvegardes, contrôleurs et arrêt propre.
- Vérifier que l'éditeur n'est pas requis.

**L3. Distribution**
- Versionnement, notes de version et signatures si nécessaires.
- Installateur, désinstallation et mises à jour.
- Licence du moteur, notices et politique de support.
- Canal de bugs, archivage des builds et rollback.

**L4. Première version publique**
- Gel des fonctionnalités et correction des bugs bloquants/critiques.
- Documentation, tutoriels et projet complet d'exemple.
- Démo jouable créée sans modifier le moteur.
- Limites connues et configurations supportées publiées.
**Critère :** un utilisateur externe peut créer, construire et lancer un jeu depuis une installation propre.

## 5. Ordre de priorité concret

1. Consolider contrats, formats et ressources (A).
2. Séparer et livrer un runtime minimal (B).
3. Rendre l'éditeur fiable : Play-in-Editor, undo/redo et prefabs (C).
4. Terminer le pipeline glTF/assets et le cook (D).
5. Livrer tôt un premier build Windows autonome (L1–L2), même avec les fonctions graphiques actuelles.
6. Renforcer physique, animation, audio et rendu (E–H) par incréments testés.
7. Compléter scripting, UI, gameplay et IA (I).
8. Profiler, sécuriser, documenter et ouvrir l'extension (K).
9. Multijoueur et plateformes supplémentaires seulement si le produit le justifie (J).
10. Publier après démonstrateur et tests sur machines propres (L).

Le runtime et l'export minimal doivent arriver tôt : ils révèlent les dépendances cachées de l'éditeur et évitent de construire des fonctions impossibles à livrer.

## 6. Jalons vérifiables

**Jalon 1 — Runtime minimal :** un processus sans éditeur charge une scène, reçoit les entrées, met à jour les systèmes, rend la scène et s'arrête proprement.

**Jalon 2 — Premier jeu autonome :** une petite expérience avec scène, joueur, interaction, audio et condition de victoire est exportée et lancée sur une machine propre.

**Jalon 3 — Workflow éditeur :** création projet, import modèle, construction de scène, édition composants, Play, retour édition et sauvegarde sans perte.

**Jalon 4 — Vertical slice horreur :** un niveau court démontre éclairage, audio spatial, IA, animation, interactions, sauvegarde et performances mesurées.

**Jalon 5 — SDK utilisable :** un développeur externe crée un projet, utilise l'API documentée, débogue et exporte sans modifier le moteur.

**Jalon 6 — Version publique :** runtime/installateur, documentation, licences, exemple, builds reproductibles, tests matériels et procédure de maintenance.

## 7. Hors périmètre de la première version

Ne pas bloquer la première version sur la parité complète Unity/Godot, Vulkan/D3D12, terrain AAA, multijoueur avancé, consoles, tous les formats propriétaires, marketplace ou photoréalisme universel. Ces extensions viennent après une chaîne de création et d'export fiable.

## 8. Définition finale de réussite

HORROR ENGINE atteint son premier objectif de moteur indépendant lorsque l'éditeur et le runtime sont séparés, que les projets et ressources sont fiables, que les scènes et scripts fonctionnent, qu'un build autonome reproductible est généré, que ce build fonctionne sur une machine propre sans éditeur ni environnement de développement, et qu'un jeu de démonstration complet est créé avec les outils publics.

La comparaison avec Unity ou Godot devra ensuite se faire domaine par domaine, sur des projets et mesures reproductibles.
