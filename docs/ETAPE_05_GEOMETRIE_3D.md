# Étape 5 — Géométrie 3D et primitives

## Objectif

Donner aux scènes de HORROR ENGINE leurs premières géométries 3D réutilisables. Cette étape prépare le viewport et le renderer, mais ne prétend pas encore afficher les maillages à l'écran.

## Fichiers ajoutés

- `engine/geometry/mesh.py` : `MeshData` et `Bounds3`.
- `engine/geometry/primitives.py` : générateurs de cube, plan et sphère UV.
- `engine/geometry/mesh_component.py` : composant permettant d'associer un maillage à un `GameObject`.
- `engine/geometry/__init__.py` : API publique du module.
- `tests/test_geometry.py` : tests des données, validations, primitives et composants.

## Données d'un maillage

Un `MeshData` contient :
- les positions 3D des sommets ;
- les indices regroupés par triangles ;
- les normales (facultatives pour les maillages personnalisés) ;
- les coordonnées UV (facultatives) ;
- un nom ;
- une boîte englobante calculée à la demande.

Les validations rejettent les indices hors limites, les listes de triangles incomplètes, les attributs de taille incohérente, les valeurs non finies et les normales nulles. Les méthodes `flattened_positions()`, `flattened_normals()` et `flattened_uvs()` préparent les données pour leur futur transfert vers OpenGL.

## Primitives disponibles

```python
from engine.geometry import create_cube, create_plane, create_uv_sphere

cube = create_cube(size=2.0)
floor = create_plane(size=10.0)
sphere = create_uv_sphere(radius=0.5, segments=24, rings=16)
```

- Cube : 24 sommets afin de conserver des normales plates indépendantes sur les six faces.
- Plan : carré horizontal centré à l'origine, orienté vers le haut (+Y).
- Sphère UV : latitude/longitude, normales lissées, coordonnées UV et paramètres de résolution contrôlés.

## Attacher un maillage à une scène

```python
from engine.geometry import MeshComponent, create_cube
from engine.scene import GameObject, Scene

scene = Scene("Niveau de test")
cube_object = GameObject("Cube")
cube_object.add_component(MeshComponent(create_cube()))
scene.add_object(cube_object)
```

Le composant conserve les données CPU. Il ne crée pas encore de VAO/VBO ni de ressource GPU : cette responsabilité appartiendra au renderer de l'étape viewport/rendu.

## Vérifications

```powershell
python -m compileall -q engine tests main.py
python -m unittest discover -s tests -v
```

Les tests couvrent les bornes, les attributs aplatis, les erreurs de validation, les dimensions des primitives, les normales et l'attachement à un objet.

## Limites connues et suite

- Aucun affichage de maillage dans la fenêtre pour l'instant.
- Aucun import OBJ/FBX/glTF pour l'instant.
- Aucun matériau, shader, texture ou éclairage pour l'instant.
- Les maillages sont des données CPU ; la gestion mémoire GPU et le rendu viendront avec le viewport.

La prochaine étape de l'éditeur pourra exploiter ces maillages pour construire le viewport 3D et les outils de caméra.
