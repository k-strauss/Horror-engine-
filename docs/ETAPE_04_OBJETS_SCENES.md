# Étape 4 — Objets 3D, composants et scènes

## Objectif
Créer la structure de données qui représente un niveau : scènes, objets, transformations locales et hiérarchie parent/enfant. Cette étape prépare l'éditeur et le futur rendu, sans prétendre fournir déjà un viewport graphique.

## Modules ajoutés
- `engine/scene/component.py` : classe de base des composants, état activé/désactivé et hooks d'attachement/détachement.
- `engine/scene/game_object.py` : objet identifié, nommé, actif, transformable, doté de composants et d'enfants.
- `engine/scene/scene.py` : scène, objets racines, recherche par identifiant/nom, parcours hiérarchique, suppression et mise à jour.
- `engine/scene/scene_system.py` : intégration au cycle de vie des systèmes du moteur et gestion de la scène active.
- `engine/scene/__init__.py` : API publique.
- `tests/test_scene.py` : tests des scènes, composants, hiérarchie et mises à jour.

## Utilisation
```python
from engine.math import Transform, Vector3
from engine.scene import Component, GameObject, Scene, SceneSystem

scene = Scene("Laboratoire abandonné")
root = GameObject("Salle", Transform(position=Vector3(0, 0, 0)))
door = GameObject("Porte", Transform(position=Vector3(0, 0, -3)))
root.add_child(door)
scene.add_object(root)

engine.register_system(SceneSystem(scene))
```

Un composant personnalisé peut hériter de `Component`, puis surcharger `on_attach`, `update` et `on_detach`. Les composants sont mis à jour si leur objet et leur composant sont actifs.

## Règles de hiérarchie
- Une scène ne contient directement que des objets racines.
- Un enfant possède un seul parent.
- Les cycles sont refusés.
- Les matrices monde sont calculées récursivement : parent × transformation locale.
- Les objets et composants exposent des vues en lecture seule de leurs listes internes.

## Vérifications
```powershell
python -m compileall -q engine tests main.py
python -m unittest discover -s tests -v
```

## Limites de cette étape
- Pas encore de primitive géométrique ou de mesh rendu.
- Pas encore de viewport 3D, de sélection souris, de gizmos ou d'inspecteur.
- Pas encore de sauvegarde/chargement de scène sur disque.
- Les composants personnalisés ne sont pas sérialisés automatiquement : un format de scène versionné sera conçu dans une étape dédiée.
