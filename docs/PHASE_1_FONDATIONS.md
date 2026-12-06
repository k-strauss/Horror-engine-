# Phase 1 — Fondations du moteur professionnel

## Objectif

Disposer d'un socle cohérent pour créer, éditer, sauvegarder et exécuter des scènes 3D d'horreur. Cette phase consolide les systèmes déjà présents et ajoute les briques de gestion de projet et de ressources. Elle ne prétend pas livrer à elle seule une parité visuelle ou fonctionnelle avec Unity ou Unreal Engine.

## Inventaire vérifié sur la branche

| Domaine | État du dépôt | Réserve principale |
|---|---|---|
| Boucle moteur, événements, systèmes et métriques | Présent | Validation OpenGL réelle sur plusieurs GPU |
| Mathématiques 3D, transforms et hiérarchie | Présent | Tests de scènes complexes et performances |
| Éditeur, viewport, sélection, inspecteur et gizmos | Présent | Ergonomie et validation Windows manuelle |
| Sérialisation de scènes versionnée v1–v9 | Présent | Migrations supplémentaires et tests de charge |
| Géométrie procédurale et matériaux | Présent | Import de formats 3D externes |
| Rendu OpenGL, éclairage, ombres et post-traitement | Présent | PBR/IBL encore simplifiés, validation visuelle GPU |
| Audio 3D et effets | Présent | Occlusion et acoustique avancée non incluses |
| Physique et contrôleur joueur | Présent | Solveur simplifié, formes et joints avancés à venir |
| IA de base et navigation | Présent | Navigation polygonale mesh et validation grande scène |
| Inventaire et interactions de base | Présent | Interface et systèmes de progression avancés |
| Gestion de projets | Ajoutée dans cette consolidation | Intégrée au panneau Hiérarchie (création/ouverture) |
| Base d'assets | Ajoutée dans cette consolidation | glTF/GLB géométrie statique ajouté ; cache et résolveur GUID à développer |

## Nouvelles fondations livrées

### Gestion de projets

- Création d'un projet avec manifeste project.horror.
- Dossiers conventionnels Assets/, Scenes/ et Builds/.
- Ouverture et validation stricte du format et de la version.
- Panneau de l'éditeur pour créer/ouvrir un projet et afficher l'index des assets.
- Résolution des chemins confinée à la racine du projet.
- Écriture atomique du manifeste afin d'éviter les fichiers partiellement écrits.

### Base d'assets

- Indexation récursive sans suivre les liens symboliques.
- GUID stables par chemin d'asset et conservation des GUID lors des rescans.
- Classification indicative des textures, environnements, maillages, sons, polices, shaders, scènes et données.
- Empreinte SHA-256, taille et date de modification pour détecter les changements.
- Import avec copie atomique et refus d'écrasement.
- Import glTF 2.0 / GLB v2 : buffers, positions, normales, UV0, indices et principaux facteurs PBR.
- GUID d'asset persistés sur les MeshComponent et dans les scènes, avec index source/primitive pour les modèles multi-primitives.
- Résolution des GUID à l'ouverture du projet et rechargement de la géométrie depuis Assets.
- Cache mémoire borné, indexé par GUID et SHA-256 ; une modification du fichier source entraîne un nouvel import au prochain scan/résolution.
- Import depuis l'éditeur avec création des objets dans la scène active.
- Copie contrôlée des buffers et images externes référencés par les fichiers glTF/GLB, en conservant les chemins relatifs et en refusant les URI sortant du dossier source.
- Validation des chemins pour empêcher les sorties du dossier projet.
- Métadonnées versionnées dans .horror_assets.json.

## Validation automatisée

Les tests couvrent création/ouverture de projets, manifestes corrompus ou incompatibles, traversée de chemins, indexation, GUID stables, empreintes, import glTF/GLB, résolution de références, invalidation par SHA-256 et base d'assets corrompue. Ils sont exécutés par le job Python de la CI via unittest discover.

## Travail restant avant de qualifier la phase de « prête production »

1. Remplacer progressivement la géométrie embarquée dans le JSON par des références GUID seules, avec migration et stratégie de secours pour les scènes anciennes.
2. Étendre l'import glTF aux nœuds/transforms, skins, animations, tangentes, morph targets, images bufferView et extensions ; ajouter import FBX/HDR/EXR.
3. Ajouter un cache persistant de conversion, déduplication physique des fichiers importés et rechargement asynchrone ; le cache actuel est mémoire et le scan reste synchrone.
4. Intégrer un ECS si les profils et les besoins du gameplay le justifient ; l'architecture actuelle est fondée sur GameObject/Component et ne doit pas être présentée comme un ECS natif.
5. Valider le rendu, l'audio, les contrôleurs et les performances sur machines Windows et GPU réels.
6. Produire des scènes de référence et mesurer CPU/GPU/mémoire avant toute optimisation.

## Conclusion

Les systèmes historiques des étapes 1 à 26 constituent déjà une base fonctionnelle importante. Cette consolidation ajoute le cycle de vie des projets et un premier catalogue d'assets indépendant du contexte graphique. La phase 1 est **consolidée côté code et tests automatisables**, mais elle n'est pas déclarée « sans erreur » ni équivalente à Unity/Unreal : les validations matérielles et les intégrations listées ci-dessus restent des critères de sortie obligatoires.
