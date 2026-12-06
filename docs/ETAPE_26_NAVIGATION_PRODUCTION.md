# Étape 26 — Navigation de production multi-niveaux

## Livrables implémentés

- `NavigationWorld` construit un graphe XZ multi-couches depuis les `BoxColliderComponent` marqués `NavigationSurfaceComponent`.
- Les surfaces exposent un identifiant de région et une pente maximale déclarée ; les requêtes peuvent limiter les régions autorisées.
- Les `NavigationObstacleComponent` et les colliders de corps rigides sont pris en compte comme obstacles statiques du bake.
- Rayon et hauteur d'agent, pas vertical maximal et pente maximale globale configurables.
- Connexions entre étages au moyen de `NavigationLinkComponent` (porte, escalier spécial, saut, ascenseur), à sens unique ou bidirectionnel et avec coût.
- Obstacles runtime ajoutables/supprimables ; invalidation des chemins en cache dans la zone affectée.
- Cache de requêtes, reconstruction complète via `rebuild()` et révision de navigation.
- Requêtes asynchrones via `find_path_async()`, avec pool de travailleurs et fermeture contrôlée.
- Sérialisation des composants de navigation dans le format de scène v8 ; les scènes v1 à v7 restent lisibles.
- Tests couvrant bake, obstacles, invalidation, étages, liens, régions, asynchronisme et sérialisation.

## Exemple

```python
from engine.gameplay import (
    NavigationWorld, NavigationSurfaceComponent,
    NavigationObstacleComponent, NavigationLinkComponent,
)
from engine.physics import BoxColliderComponent
from engine.math import Vector3

# Sur un GameObject représentant le sol :
floor.add_component(BoxColliderComponent(Vector3(20, .2, 20)))
floor.add_component(NavigationSurfaceComponent("couloir"))

# Sur un objet bloquant :
cabinet.add_component(BoxColliderComponent(Vector3(1, 2, 1)))
cabinet.add_component(NavigationObstacleComponent(dynamic=False))

world = NavigationWorld(scene, cell_size=.5, agent_radius=.3, agent_height=1.8)
path = world.find_path(player.world_position, exit.world_position)
future = world.find_path_async(player.world_position, exit.world_position)
path_async = future.result()
world.close()
```

Un escalier ou une liaison entre deux étages se déclare avec `NavigationLinkComponent(start, end, bidirectional=True)` sur un objet de scène. Les extrémités sont locales à cet objet et sont converties en coordonnées monde au bake.

## Limites techniques connues

- Le bake actuel utilise les boîtes axis-aligned des colliders, pas les triangles des `MeshComponent`. Les surfaces inclinées réelles et le navmesh polygonal ne sont donc pas encore générés.
- Les pentes sont contrôlées par les métadonnées de surface et les différences de hauteur entre cellules ; elles ne sont pas estimées à partir de normales de triangles.
- Les obstacles dynamiques fournis par l'API runtime sont des AABB ; pour refléter une modification de collider dans la scène, appeler `rebuild()`.
- La construction est une grille multi-couches, pas encore un bake incrémental en tâche de fond. Les requêtes sont asynchrones, mais le bake initial/rebuild reste synchrone.
- Les liens représentent les escaliers/portes/sauts explicitement placés par le concepteur ; ils ne sont pas détectés automatiquement.
- Validation visuelle de scènes complexes, profilage de grandes cartes et tests sur matériel cible à compléter dans l'étape 36.

## Critères de vérification

- Tests automatisés de la grille multi-couches et des chemins.
- Tests d'obstacles statiques/dynamiques et de l'invalidation du cache.
- Tests de liens inter-étages, filtres de régions, appels asynchrones.
- Aller-retour de sérialisation JSON v8 et compatibilité des versions antérieures.
