# HORROR ENGINE

**HORROR ENGINE est un moteur de création de jeux vidéo 3D spécialisé dans l'horreur. Ce dépôt contient le moteur et son éditeur — ce n'est pas un jeu.**

## Vision

Créer un éditeur 3D Windows autonome permettant aux créateurs de construire, tester et exporter leurs propres jeux d'horreur. Le projet est développé progressivement en Python, Pygame et PyOpenGL.

## État du développement

### Conversation 1 — Noyau et éditeur 3D

- [x] Étape 1 : initialisation Pygame/OpenGL, fenêtre, boucle principale et arrêt propre.
- [x] Étape 2 : bus d'événements, interface commune des systèmes, gestionnaire de cycle de vie, orchestration, tests unitaires et CI.
- [x] Étape 3 : bibliothèque mathématique 2D/3D, vecteurs, matrices 4×4, projections, caméra, quaternions et transformations.
- [ ] Étapes suivantes : objets, scènes, viewport 3D, caméra éditeur, hiérarchie, inspecteur, gizmos et sauvegardes.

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

## Tests

```powershell
python -m compileall -q engine tests main.py
python -m unittest discover -s tests -v
```

GitHub Actions exécute automatiquement ces vérifications sur les push et pull requests vers `main`.

## Documentation

- [Étape 1 — Initialisation du moteur](docs/ETAPE_01_INITIALISATION.md)
- [Audit technique de l'étape 1](docs/AUDIT_ETAPE_01.md)
- [Étape 2 — Gestion centrale des systèmes](docs/ETAPE_02_GESTION_CENTRALE.md)
- [Étape 3 — Mathématiques 3D](docs/ETAPE_03_MATHEMATIQUES_3D.md)

## Structure actuelle

```text
HORROR-ENGINE/
├── .github/workflows/tests.yml
├── docs/
│   ├── AUDIT_ETAPE_01.md
│   ├── ETAPE_01_INITIALISATION.md
│   ├── ETAPE_02_GESTION_CENTRALE.md
│   └── ETAPE_03_MATHEMATIQUES_3D.md
├── engine/
│   ├── core/
│   └── math/
│       ├── math_utils.py
│       ├── matrix4.py
│       ├── quaternion.py
│       ├── transform.py
│       ├── vector2.py
│       ├── vector3.py
│       └── vector4.py
├── tests/
├── main.py
├── requirements.txt
└── .gitignore
```

## Philosophie

- Code organisé en modules et commenté en français.
- Pas de fonctionnalité fictive : chaque système doit être implémenté et testé.
- Préserver les fonctionnalités existantes lors des évolutions.
- Distinguer les tests automatisés des vérifications graphiques sur un vrai PC.

## Licence

Aucune licence open source n'est encore définie. Ne pas redistribuer le code avant clarification de la licence du projet.
