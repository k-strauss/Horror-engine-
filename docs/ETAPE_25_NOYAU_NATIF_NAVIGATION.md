# Étape 25 — Noyau natif C++20 et navigation A*

## Livrables

- Bibliothèque C++20 indépendante du rendu, compilable seule avec CMake.
- Recherche A* sur grille avec 4 ou 8 directions.
- Prévention du passage en diagonale entre deux obstacles, configurable.
- Coût diagonal configurable et coût de traversée par cellule (1 à 1000).
- Validation des dimensions, cellules, coûts et options.
- Binding pybind11 facultatif ; si l'extension n'est pas présente, repli Python automatique.
- Même contrat de déplacement et de coûts dans les deux backends.
- Tests C++ actifs même en configuration Release et tests Python pour obstacles, coûts et diagonales.
- Benchmark reproductible avec graine fixe, échauffement, médiane et p95.

## API Python

```python
from engine.gameplay.navigation import NavigationGrid
from engine.math import Vector3

grid = NavigationGrid(width=64, depth=64)
grid.set_blocked(12, 12)
grid.set_cost(15, 15, 4.0)  # terrain quatre fois plus coûteux
path = grid.find_path(
    Vector3(0.5, 0, 0.5),
    Vector3(40.5, 0, 40.5),
    allow_diagonal=True,
    prevent_corner_cutting=True,
)
```

Le chemin renvoyé exclut la cellule de départ et inclut la destination. Les coûts sont appliqués à la cellule d'arrivée de chaque déplacement. Les coûts sont supérieurs ou égaux à 1 afin de conserver une heuristique A* admissible.

## Compiler

```bash
cmake -S native -B build/native -DHORROR_BUILD_TESTS=ON
cmake --build build/native --config Release
ctest --test-dir build/native --build-config Release --output-on-failure
```

Pour construire l'extension Python, installer pybind11 puis configurer CMake avec `-DCMAKE_PREFIX_PATH="$(python -m pybind11 --cmakedir)"`.

## Benchmark reproductible

```bash
python benchmarks/benchmark_navigation.py --size 128 --density 0.16 --seed 20261206 --warmup 3 --iterations 25
```

Le rapport JSON indique le backend réellement utilisé, la taille, la densité, la graine, le nombre de cellules et les temps médian/p95/min/max. Les temps ne sont pas comparés à un seuil CI car ils dépendent du matériel et de la charge de la machine.

## Limites

- Navigation encore sur grille régulière XZ ; pas de génération depuis les meshes/colliders.
- Pas de requêtes asynchrones, cache/invalidation de chemins ou navigation multi-étages.
- Le binding reçoit les obstacles et coûts depuis Python à chaque requête ; un objet natif persistant sera pertinent lors de l'étape 26.
- Le benchmark mesure la requête de bout en bout côté Python, et non uniquement le noyau C++.
