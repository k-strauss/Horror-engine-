# HORROR ENGINE

**HORROR ENGINE est un moteur de création de jeux vidéo 3D spécialisé dans l'horreur. Ce dépôt contient le code du moteur et de son éditeur — ce n'est pas un jeu.**

## Vision du projet

Créer un éditeur 3D Windows autonome permettant aux créateurs de construire, tester et exporter leurs propres jeux d'horreur. Le projet est développé progressivement en Python, Pygame et PyOpenGL.

## État du développement

### Conversation 1 — Noyau et éditeur 3D

- [x] Étape 1 : initialisation du moteur, fenêtre Pygame/OpenGL, boucle principale, événements et arrêt propre.
- [ ] Étapes suivantes : mathématiques 3D, objets, viewport, caméra éditeur, hiérarchie, inspecteur, transformations, scènes et sauvegardes.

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

La première étape ouvre une fenêtre OpenGL sombre et redimensionnable. Le viewport est encore vide : les outils d'édition 3D arrivent dans les étapes suivantes.

## Documentation

- [Étape 1 — Initialisation du moteur](docs/ETAPE_01_INITIALISATION.md)

## Structure actuelle

```text
HORROR-ENGINE/
├── engine/
│   ├── __init__.py
│   └── core/
│       ├── __init__.py
│       ├── config.py
│       └── engine.py
├── docs/
│   └── ETAPE_01_INITIALISATION.md
├── .gitignore
├── main.py
└── requirements.txt
```

## Philosophie de développement

- Code organisé en modules et commenté en français.
- Pas de fonctionnalité fictive : chaque système doit être implémenté et testé.
- Préserver les fonctionnalités existantes lors des évolutions.
- Vérifier les dépendances et la compatibilité Windows avant chaque livraison.

## Licence

Aucune licence open source n'est encore définie. Ne pas redistribuer le code avant clarification de la licence du projet.
