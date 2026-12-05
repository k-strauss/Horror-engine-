# Étape 2 — Gestion centrale des systèmes

## Objectif

Donner au noyau une architecture extensible : les systèmes (entrée, scène, rendu, audio, physique, outils d'éditeur, etc.) seront enregistrés auprès du moteur et recevront les événements, mises à jour et appels de rendu sans que le noyau dépende de leur implémentation.

## Fichiers ajoutés

- `engine/core/events.py` : bus d'événements avec abonnement, désabonnement et diffusion.
- `engine/core/system.py` : interface commune `EngineSystem` et cycle de vie.
- `engine/core/system_manager.py` : enregistrement, ordre de priorité, initialisation, dispatch et arrêt inverse.
- `tests/test_events.py` : tests du bus d'événements.
- `tests/test_system_manager.py` : tests du cycle de vie et du rollback.
- `tests/test_config.py` : tests de validation de la configuration.
- `.github/workflows/tests.yml` : vérifications automatiques sur GitHub Actions.

## Fichiers améliorés

- `engine/core/engine.py` : le noyau orchestre maintenant les systèmes et diffuse les événements `input.pygame` et `engine.update`.
- `engine/core/config.py` : validation renforcée des paramètres.
- `engine/core/__init__.py` : exports publics des interfaces centrales.

## Cycle de vie d'un système

1. Créer une classe qui hérite de `EngineSystem`.
2. Définir un `name` unique et éventuellement une `priority` (plus petit = exécuté plus tôt).
3. L'enregistrer avec `engine.register_system(mon_systeme)` avant `engine.run()`.
4. Le moteur appelle `initialize(engine)` après la création du contexte OpenGL.
5. À chaque image, le système reçoit les événements, `update(delta_time)`, puis `render()`.
6. À l'arrêt, `shutdown()` est appelé dans l'ordre inverse.

## Exemple d'utilisation

```python
from engine.core import Engine, EngineSystem

class JournalSystem(EngineSystem):
    name = "journal"
    priority = 10

    def initialize(self, engine):
        print("Journal prêt")

    def update(self, delta_time):
        pass

    def shutdown(self):
        print("Journal arrêté")

engine = Engine()
engine.register_system(JournalSystem())
engine.run()
```

## Bus d'événements

```python
engine.events.subscribe("scene.loaded", ma_fonction)
engine.events.emit("scene.loaded", {"scene": "niveau_01"})
engine.events.unsubscribe("scene.loaded", ma_fonction)
```

Les noms d'événements sont des chaînes non vides. Les abonnés sont appelés sur une copie de la liste, et une erreur d'un abonné est journalisée sans bloquer les autres abonnés.

## Vérification

Depuis la racine du dépôt :

```powershell
python -m pip install -r requirements.txt
python -m compileall -q engine tests main.py
python -m unittest discover -s tests -v
```

GitHub Actions exécute également ces vérifications à chaque push ou pull request vers `main`.

## Garanties et limites

- Les noms de systèmes doivent être uniques.
- Les systèmes sont exécutés par priorité croissante, puis par nom.
- Il est interdit d'enregistrer un système après le démarrage.
- Si l'initialisation d'un système échoue, les systèmes précédemment initialisés sont arrêtés dans l'ordre inverse.
- Si un système échoue pendant son propre `initialize`, il doit libérer lui-même les ressources partiellement acquises avant de relancer l'erreur.
- Le bus d'événements n'est pas un système multithread : les callbacks sont exécutés dans le thread principal.
- Cette étape ne crée pas encore le viewport, les objets, les scènes ou l'interface graphique.
