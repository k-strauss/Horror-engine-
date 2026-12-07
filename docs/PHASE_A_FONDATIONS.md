# HORROR ENGINE — Étape A : audit et fondations consolidées

> État vérifié sur la branche `develop/engine-roadmap-native-core`. Ce document distingue les fondations effectivement présentes des travaux encore nécessaires. Il ne certifie pas la maturité commerciale du moteur.

## Résultat de cette tranche

- [x] Cartographie initiale des modules et des points d'entrée.
- [x] Contrat d'architecture cible et règles de dépendance.
- [x] Manifeste projet v2 avec identifiant de projet stable.
- [x] Migration automatique projet v1 → v2 avec sauvegarde binaire exacte avant réécriture.
- [x] Validation stricte des métadonnées de la base d'assets.
- [x] Conservation d'un GUID d'asset lors d'un déplacement/renommage si la correspondance par taille + SHA-256 est unique.
- [x] Tests de régression ajoutés pour ces cas.
- [x] Graphe de dépendances d'assets JSON/GUID avec références manquantes et détection de cycles (DFS itératif, auto-références incluses).
- [x] Références GUID optionnelles pour maillages, textures PBR et sources audio ; résolution GUID→chemin à l'ouverture du Runtime.
- [ ] Références GUID généralisées à tous les types d'assets et composants (polices, environnements, matériaux autonomes, scripts, scènes et dépendances binaires restent à intégrer).
- [ ] Autosave, récupération après crash et migrations de scènes explicites par version.
- [x] Outil reproductible de benchmark CPU/mémoire Python (index assets, graphe, chargement et sérialisation de scène).
- [ ] Mesures GPU/VRAM et rendu sur cartes réelles ; la mesure CPU/mémoire native complète reste également à compléter.
- [ ] Scènes de benchmark représentatives versionnées dans le dépôt.

## 1. Cartographie observée

| Domaine | Emplacement actuel | État observé |
|---|---|---|
| Boucle et orchestration | `engine/core/` | Cœur Python présent ; pas encore un runtime autonome |
| Scènes et objets | `engine/scene/` | Hiérarchie, composants et sérialisation JSON versionnée |
| Mathématiques et géométrie | `engine/math/`, `engine/geometry/` | Modules Python utilisés par l'éditeur et les systèmes |
| Assets | `engine/assets/` | Index local GUID/SHA-256, import glTF/GLB initial, résolution/cache |
| Projets | `engine/project/` | Création/ouverture sans dépendance graphique, manifeste v2 |
| Physique | `engine/physics/` | Simulation simplifiée, colliders AABB et broadphase |
| Gameplay | `engine/gameplay/` | Joueur, interactions, inventaire, IA et navigation |
| Audio | `engine/audio/`, `engine/scene/audio.py` | Audio présent, acoustique avancée incomplète |
| Rendu/éditeur | modules de rendu et d'éditeur | Python/OpenGL, dépendance à l'environnement graphique |
| Natif | `native/` | Noyau C++20 de navigation et binding pybind11 optionnel |
| Packaging | `engine/build/`, `tools/package_project.py` | Archive reproductible des données, pas d'exécutable autonome |

### Points d'entrée et dépendances

- `main.py` est le point d'entrée de l'application actuelle.
- Les tests Python sont lancés par `python -m unittest discover -s tests -v`.
- Le sous-projet `native/` est compilé avec CMake et testé par CTest.
- La CI sépare les tests Python, le noyau C++20 et l'extension Python native.
- La séparation stricte Core / Runtime / Editor n'est pas encore réalisée : elle constitue la prochaine priorité structurelle.

Cette cartographie est une lecture de l'arborescence et des contrats existants, pas une analyse statique exhaustive de chaque graphe d'import.

## 2. Contrat d'architecture

### Dépendances autorisées

```text
Platform ─────┐
              v
Core <──── Runtime ─────> Renderer
 ^              ^
 |              |
 Editor ────────┘
 Build/Export assemble Runtime + ressources cuites
 Tools/SDK expose les API publiques et outils
```

Règles :
1. Core ne dépend ni de l'éditeur, ni d'OpenGL, ni d'ImGui.
2. Runtime ne dépend jamais des panneaux, inspecteurs, gizmos ou outils Editor.
3. Editor peut utiliser Core et les API du Runtime pour Play-in-Editor.
4. Renderer dépend de contrats Core/Platform, pas des widgets de l'éditeur.
5. Build/Export orchestre le Runtime et le pipeline d'assets ; il ne réimplémente pas leur logique.
6. Les dépendances natives doivent être optionnelles ou explicitement déclarées selon la plateforme.
7. Les cycles entre modules sont interdits ; les interfaces partagées sont placées dans Core.

### Cycle de vie attendu

```text
Create/Configure → Initialize → Load Project/Scene
      → Run (Input → FixedUpdate → Update → Render/Audio)
      → Stop → Release resources → Shutdown
```

Chaque étape devra être idempotente ou refuser explicitement un état invalide. Les ressources GPU/audio devront être détruites sur leur contexte/thread propriétaire. Le Runtime devra pouvoir s'arrêter même après une erreur de chargement.

### Erreurs, logs et ownership

- Les entrées utilisateur et fichiers sont validés à la frontière du module.
- Les erreurs de données sont explicites ; aucun composant inconnu ne doit être supprimé silencieusement.
- Les écritures persistantes sont atomiques et les migrations sauvegardent l'original avant modification.
- Les handles de ressources doivent être invalidables ; les pointeurs bruts ne traversent pas les frontières de modules.
- Les opérations coûteuses (hash, import, cuisson) devront être annulables et déplacées hors du thread UI.
- Les logs devront porter niveau, sous-système, contexte projet/scène et horodatage.

## 3. Formats et compatibilité

| Donnée | Format actuel | Règle |
|---|---|---|
| Projet | JSON dans `project.horror`, v2 | ID UUID persistant, version entière, settings objet |
| Scène | JSON `horror_engine_scene`, v10 | Versions 1 à 10 acceptées ; v10 ajoute les GUID texture/audio, les versions précédentes restent lisibles |
| Base assets | JSON `.horror_assets.json`, v1 | GUID, chemin relatif, type, taille, SHA-256, mtime |
| Package projet | ZIP avec manifeste et hashes | Archive de données uniquement, pas un runtime |

### Migration projet v1 → v2

- Le chargeur reconnaît le manifeste v1.
- Il crée un UUID de projet.
- Il écrit une copie binaire exacte sous `project.horror.v1-<sha256 court>.bak`.
- Il réécrit ensuite le manifeste au format v2 de façon atomique.
- Le nouvel identifiant est conservé aux ouvertures suivantes.
- Les versions futures et identifiants invalides sont refusés explicitement.

### Identité des assets

Le chemin est une localisation, pas l'identité persistante. L'index conserve désormais les GUID existants lors d'un renommage/déplacement si et seulement si la paire (taille, SHA-256) correspond à un seul ancien asset et un seul nouveau fichier. En cas de doublons de contenu, le système ne devine pas : il attribue de nouveaux GUID. Les références de scène doivent encore être migrées vers une couverture GUID complète.

## 4. Politique technologique et performances

| Usage | Technologie retenue | Justification |
|---|---|---|
| Hot paths CPU, physique, animation, jobs | C++20 | Contrôle mémoire, coût prévisible, optimisation et outillage natif |
| Binding natif | pybind11 tant que l'éditeur reste Python | Réutiliser le code C++ sans réécrire l'application |
| Éditeur et itération gameplay actuelle | Python 3.11+ | Vitesse de développement et tests |
| Données de projet/scènes | JSON versionné | Lisible, diffable, facile à valider et migrer |
| Build natif | CMake | Génération multi-plateforme et intégration CTest |
| Rendu actuel | OpenGL | Conserver le backend existant jusqu'à une mesure démontrant la nécessité d'un autre backend |

Aucune technologie n'est « la plus rapide » dans tous les cas. C++20 ne doit être introduit dans un sous-système qu'après profilage et définition d'une interface testable. Une réécriture générale en C++ augmenterait fortement le coût et le risque sans démontrer de gain. Vulkan/D3D12 ne sont pas un objectif immédiat : un renderer correct, mesuré et maintenable est prioritaire.

## 5. Validation et critères de sortie de l'étape A

L'étape A complète exige encore :
- un graphe de dépendances et un rapport d'assets manquants/cycliques ;
- des références GUID cohérentes pour textures, audio, matériaux et scènes ;
- des migrations de scène explicites version par version, avec fixtures historiques ;
- une validation de schéma centralisée pour les manifests et les données persistantes ;
- des fixtures de projet/scène simples, lourdes, audio, IA et éclairage ;
- un benchmark CPU/mémoire reproductible et des mesures GPU sur matériel réel ;
- une matrice de compatibilité Python/C++/OS et une politique de versions de dépendances.

Ne pas déclarer l'étape A « validée » avant que ces critères et la CI soient satisfaits.

## 6. Risques et décisions ouvertes

- Le rendu et les shaders n'ont pas encore de validation visuelle automatisée sur GPU.
- Les références de ressources restent mixtes : GUID pour certains modèles, chemins pour plusieurs autres types.
- Les données JSON doivent être protégées contre les tailles excessives et les migrations destructrices.
- Le cache d'assets est encore principalement mémoire ; pas de cache de cuisson versionné sur disque.
- L'analyse de dépendances ne couvre que les champs JSON connus ; les formats binaires et les références arbitraires de scripts restent hors analyse.
- L'import glTF n'est pas encore une implémentation complète de glTF 2.0.
- Le runtime dépendant de l'éditeur reste le risque architectural principal.

## 7. Dépendances d'assets — première livraison

`AssetDependencyGraph` analyse les références de type GUID et les champs JSON de chemins connus (`texture_path`, `sound_path`, `asset_path`, etc.). Il construit des arêtes GUID→GUID, signale les références introuvables et détecte les cycles. Il s'agit d'une première analyse statique : elle ne remplace pas encore un graphe exhaustif couvrant tous les formats binaires, scripts et dépendances implicites.

## 8. Benchmark CPU/mémoire

Depuis la racine du dépôt :

```bash
python tools/benchmark_foundations.py ./MonProjet --iterations 5
```

Le script produit un rapport JSON comprenant la plateforme, la version de Python, les temps moyens/médians/min/max et le pic mémoire tracé pour l'indexation, le graphe, le chargement et la sérialisation. Il ne mesure pas le GPU ni toute la mémoire native.

## 9. Prochaine étape

Le Runtime headless initial est maintenant disponible dans `engine/runtime` (voir `docs/PHASE_B_RUNTIME.md`). Les GUID texture/audio sont sérialisés et résolus automatiquement. Les critères non cochés ci-dessus restent des conditions de clôture de A.
