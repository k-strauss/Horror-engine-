# Étape 24 — Audit et consolidation

## Périmètre et méthode

Audit réalisé sur la branche `develop/engine-roadmap-native-core` à partir de l'arborescence Git, des modules gameplay/IA/physique/audio/scène/éditeur, du sérialiseur JSON, des tests présents et des exécutions GitHub Actions. Il s'agit d'un audit de code et de CI : il ne remplace pas une validation visuelle sur GPU réels ni un test Windows interactif.

## Résultats vérifiés

- Les étapes 1 à 23 disposent de leurs documents de référence dans `docs/`; le README récapitule leurs fonctions et limites.
- La sérialisation des scènes est centralisée dans `engine/scene/serialization.py`, version courante 8.
- Le chargeur accepte explicitement les versions 1 à 8 et rejette les versions inconnues ainsi que les composants non sérialisés.
- L'écriture JSON est atomique (fichier temporaire, flush/fsync, remplacement) et des limites de taille, profondeur, objets et sommets sont appliquées.
- Les modules de gameplay exposent joueur, interactions, inventaire, IA, santé et navigation.
- La branche a déjà passé les jobs Python, extension Python/C++ et tests C++ du workflow natif. Le run le plus récent au moment de cet audit est vert.
- Un cycle d'import du paquet gameplay a été corrigé par chargement paresseux dans `engine/gameplay/__init__.py`.

## Consolidation effectuée

- Validation explicite de l'état de l'inventaire avant les opérations et la sérialisation.
- Nouvelle méthode `InventoryComponent.set_limits()` : empêche de réduire les emplacements ou de modifier la taille des piles au point d'invalider les objets stockés.
- Tests supplémentaires sur les versions de scène 1 à 7 (compatibilité historique ; v8 ajoute la navigation), les limites d'inventaire, les identifiants/quantités invalides et les données JSON malformées.
- Ajout d'un profiler CPU à fenêtre glissante : temps de frame, update, render, moyenne, médiane, p95, maximum et mémoire Python si tracemalloc est actif.

## Dépendances et contrats

- Python reste responsable de l'éditeur, des outils, du scripting et du fallback.
- C++20 reste facultatif et limité aux traitements CPU mesurables, avec API de frontière explicite et fallback Python.
- Les systèmes gameplay communiquent via composants et systèmes moteur ; le sérialiseur est la frontière de persistance.
- Les erreurs de données invalides doivent être levées explicitement : pas de suppression silencieuse de composants ou d'items.

## Points non mesurés / réserves

- Le nombre de draw calls n'est pas encore exposé par un compteur central fiable : l'architecture de rendu doit ajouter un compteur au point d'émission des commandes.
- La mémoire Python n'est disponible que si `tracemalloc` a été activé avant l'échantillon ; la mémoire GPU n'est pas exposée.
- Pas de benchmark de performance de référence comparable sur plusieurs GPU/CPU dans cette étape.
- La validation OpenGL, audio, capture souris et contrôleur Windows reste manuelle.
- La couverture documentaire des étapes n'est pas une preuve que chaque interaction de l'éditeur a été testée visuellement.

## Matrice de contrôle des étapes antérieures

| Étape | Contrôle source / test | Réserve principale |
|---|---|---|
| 1–8 | Structure, noyau, scènes et sérialisation | Matériel graphique à vérifier |
| 9–11 | Création, sélection et gizmos | Manipulation 3D visuelle |
| 12–18 | Matériaux, lumières, ombres et post-traitement | Références GPU et qualité visuelle |
| 19 | Sources et mixage audio | Périphériques et spatialisation réels |
| 20 | Colliders AABB, corps rigides et raycasts | Stabilité physique en scènes complexes |
| 21 | Contrôleur FPS et interactions | Contrôleur Windows, souris, pentes/escaliers |
| 22 | IA, perception, bruit et A* | Navigation manuelle, pas de navmesh |
| 23 | Inventaire, ramassage, clés, portes, JSON v8 (inventaire introduit en v7) | Pas d'UI grille/containers/progression séparée |

## Critères de sortie

- Tests Python et C++ verts dans CI.
- Versions JSON 1 à 7 couvertes par des tests de chargement.
- Inventaire impossible à corrompre par une réduction de capacité via l'API dédiée.
- Mesures CPU disponibles sans dépendance GPU.
- Les limites matérielles et les métriques absentes sont documentées.

## Conclusion

L'audit et la consolidation logicielle de base sont réalisés. La validation matérielle et les mesures draw calls/GPU restent explicitement ouvertes ; elles ne sont pas déclarées terminées.
