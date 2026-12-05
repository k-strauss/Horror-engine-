# HORROR ENGINE

**HORROR ENGINE est un moteur de création de jeux vidéo 3D spécialisé dans l'horreur. Ce dépôt contient le moteur et son éditeur — ce n'est pas un jeu.**

## Vision

Créer un éditeur 3D Windows autonome permettant aux créateurs de construire, tester et exporter leurs propres jeux d'horreur. Le projet est développé progressivement en Python, Pygame et PyOpenGL.

## État du développement

### Conversation 1 — Noyau et éditeur 3D

- [x] Étape 1 : initialisation Pygame/OpenGL, fenêtre, boucle principale et arrêt propre.
- [x] Étape 2 : bus d'événements, systèmes, cycle de vie, orchestration, tests et CI.
- [x] Étape 3 : bibliothèque mathématique 2D/3D, vecteurs, matrices, projections, caméra, quaternions et transformations.
- [x] Étape 4 : GameObjects, composants, scènes, hiérarchie parent/enfant et matrices monde.
- [x] Étape 5 : maillages triangulés, bornes 3D, normales, UV, cube, plan, sphère UV et MeshComponent.
- [ ] Étapes suivantes : viewport 3D, caméra éditeur, hiérarchie visuelle, inspecteur, gizmos et sauvegarde des scènes.

### Conversations suivantes

- Rendu 3D réaliste, matériaux PBR, lumières, ombres et brouillard.
- Physique, audio 3D et systèmes d'horreur.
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

Le noyau ouvre une fenêtre OpenGL sombre. Le viewport 3D et les outils d'édition seront construits dans les étapes suivantes.

## Utiliser les primitives 3D

```python
from engine.geometry import MeshComponent, create_cube, create_plane, create_uv_sphere
from engine.scene import GameObject, Scene

scene = Scene("Laboratoire abandonné")
room_floor = GameObject("Sol")
room_floor.add_component(MeshComponent(create_plane(size=12)))
crate = GameObject("Caisse")
crate.add_component(MeshComponent(create_cube(size=1.5)))
light_marker = GameObject("Repère sphérique")
light_marker.add_component(MeshComponent(create_uv_sphere(radius=0.25)))
scene.add_object(room_floor)
scene.add_object(crate)
scene.add_object(light_marker)
```

Les maillages sont actuellement conservés côté CPU. Le viewport et le transfert vers les buffers OpenGL seront ajoutés ensuite.

## Utiliser le système de scènes

```python
from engine.math import Transform, Vector3
from engine.scene import GameObject, Scene, SceneSystem

scene = Scene("Laboratoire abandonné")
room = GameObject("Salle")
door = GameObject("Porte", Transform(position=Vector3(0, 0, -3)))
room.add_child(door)
scene.add_object(room)

engine.register_system(SceneSystem(scene))
```

## Tests

```powershell
python -m compileall -q engine tests main.py
python -m unittest discover -s tests -v
```

GitHub Actions exécute automatiquement ces vérifications sur les push et pull requests vers `main`.

## Documentation

- [Étape 1 — Initialisation](docs/ETAPE_01_INITIALISATION.md)
- [Audit de l'étape 1](docs/AUDIT_ETAPE_01.md)
- [Étape 2 — Gestion centrale](docs/ETAPE_02_GESTION_CENTRALE.md)
- [Étape 3 — Mathématiques 3D](docs/ETAPE_03_MATHEMATIQUES_3D.md)
- [Étape 4 — Objets et scènes](docs/ETAPE_04_OBJETS_SCENES.md)
- [Étape 5 — Géométrie 3D](docs/ETAPE_05_GEOMETRIE_3D.md)

## Structure actuelle

```text
HORROR-ENGINE/
├── .github/workflows/tests.yml
├── docs/
├── engine/
│   ├── core/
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

Aucune licence open source n'est encore définie. Ne pas redistribuer le code avant clarification de la licence du projet.
