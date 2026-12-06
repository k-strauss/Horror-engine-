# Phase 2 — Réalisme, immersion et systèmes horrifiques

## Fonctionnalités ajoutées dans cette campagne

### Import de modèles glTF 2.0 / GLB

- Lecture des conteneurs GLB v2 et des documents glTF JSON.
- Buffers BIN, buffers externes confinés au dossier du modèle et data URI.
- Accessors typés avec offsets, strides et normalisation des entiers.
- Positions, normales, UV0 et indices de triangles.
- Génération de normales lorsque le fichier n'en fournit pas.
- Matériaux metallic-roughness : couleur de base, métallique, rugosité, émission et chemin de texture baseColor lorsque l'image est externe.
- Import depuis l'éditeur dans le dossier Assets/Models.
- GUID d'asset persisté sur chaque MeshComponent et dans les scènes ; les anciennes scènes sans GUID restent lisibles.

### IA de monstres — Behavior Trees et progression de perception

- Framework Behavior Tree réutilisable : Selector, Sequence, Condition, Action et statuts Success/Failure/Running.
- Le choix d'état des monstres est piloté par un arbre : attaque, poursuite, perte de vue/recherche, suspicion auditive et patrouille.
- Le timer de suspicion n'est pas réinitialisé par le même bruit persistant ; la recherche peut progresser.
- Tests unitaires de flux de contrôle et test de régression de la perception sonore.


- Un bruit persistant ne réinitialise plus le chronomètre de suspicion à chaque frame.
- Une investigation sonore passe désormais de suspicion à recherche au lieu de rester bloquée en suspicion tant que le bruit est encore audible.
- Test de régression couvrant ce scénario temporel.

### Directeur d'horreur runtime

- Mesure de menace normalisée depuis la proximité du joueur et l'état de l'IA.
- Montée et relâchement exponentiels pour éviter les variations brutales.
- Réaction aux bruits récents publiés par le système IA.
- Composant de scintillement déterministe pour les lumières ponctuelles.
- Intensité de scintillement pilotée par la tension de scène et restauration de l'intensité de base à l'arrêt.
- Brouillard renderer adaptatif : portée et couleur se contractent avec la tension, puis retrouvent leurs valeurs initiales à l'arrêt.
- Mix audio adaptatif : musique progressivement atténuée et bus AMBIANCE renforcé selon la tension ; les volumes initiaux sont restaurés à l'arrêt.
- Graine par lampe pour des variations reproductibles en tests et en relecture.

## Limites techniques explicites

- L'importeur ne prétend pas importer toute la spécification glTF : animations, skins, morph targets, extensions, primitives non triangulées, textures embarquées par bufferView et plusieurs attributs UV ne sont pas encore pris en charge.
- Le maillage importé est converti en géométrie CPU puis sérialisé dans le fichier de scène ; le GUID assure la traçabilité, mais le rechargement de géométrie à partir du GUID et le cache d'import restent à développer.
- La texture baseColor est référencée si elle est externe ; le pipeline GPU actuel ne fournit pas encore toutes les maps normal/metallic/roughness/AO ni la convolution IBL complète.
- Le directeur module le volume de la musique et le bus AMBIANCE, mais ne compose pas de musique procédurale, de couches audio dynamiques ni de météo.
- Le flicker et le brouillard adaptatif sont des effets de gameplay/éclairage ; ils ne remplacent pas un système de lumière volumétrique ni un éclairage global dynamique.
- Les validations GPU/Windows et les mesures de performance sur scènes massives doivent être exécutées sur les machines cibles.

## Suite nécessaire vers une qualité AAA

1. glTF complet : nœuds, transformations, skins, animations, tangentes, morph targets et images embarquées.
2. Cache asynchrone d'import, déduplication par empreinte, références GUID résolues à l'ouverture et rechargement à chaud.
3. PBR multi-textures, normal mapping, IBL préfiltrée, ombres cascades et render graph.
4. GI temps réel, SSR, volumétrie temporelle, brouillard local et post-traitement HDR complet.
5. Audio occlusif, zones acoustiques, réverbération et spatialisation binaurale.
6. Behavior Trees/Utility AI, mémoire sensorielle persistante, coordination, perception visuelle plus robuste, planification et navigation polygonale.
7. Animation squelettique, IK, ragdoll, LOD et streaming de grandes scènes.
8. Tests visuels comparatifs et benchmarks sur GPU et CPU réels.

Cette phase ajoute des systèmes concrets et testables mais ne constitue pas une parité avec Unity/Unreal ni une certification de rendu AAA.
