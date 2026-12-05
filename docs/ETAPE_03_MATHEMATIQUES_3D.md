# Étape 3 — Bibliothèque mathématique 3D

## Objectif
Fournir au moteur ses calculs spatiaux indépendants du rendu : vecteurs, matrices, rotations, transformations et matrices de caméra. La bibliothèque est écrite en Python standard, sans NumPy, pour rester légère et faciliter la future compilation Windows.

## Fichiers ajoutés
- `engine/math/vector2.py` : vecteurs 2D, opérations, produit scalaire, norme et normalisation.
- `engine/math/vector3.py` : vecteurs 3D, produit scalaire/vectoriel, distance, interpolation et directions usuelles.
- `engine/math/vector4.py` : vecteurs homogènes 4D.
- `engine/math/matrix4.py` : matrices 4×4, translation, échelle, rotations, multiplication, transposition, inverse, perspective, orthographique et vue caméra.
- `engine/math/quaternion.py` : rotations par axe-angle, angles d'Euler, multiplication et rotation de vecteurs.
- `engine/math/transform.py` : position, rotation et échelle d'un objet, composition de matrice.
- `engine/math/math_utils.py` : clamp, interpolation, conversions degrés/radians et comparaison.
- `engine/math/__init__.py` : API publique.
- `tests/test_math3d.py` : tests des opérations et cas limites.

## Convention mathématique — importante
- Les matrices sont stockées en Python **ligne par ligne**.
- Les vecteurs sont traités comme des **vecteurs colonnes**.
- La composition s'écrit donc `T @ R @ S` : échelle, puis rotation, puis translation appliquées au point.
- `Matrix4.to_opengl()` convertit explicitement la matrice en 16 valeurs **column-major**, adaptées au transfert OpenGL (`glUniformMatrix4fv`).
- Les angles des fonctions de rotation et des quaternions sont exprimés en **radians**.

## Exemple
```python
import math
from engine.math import Matrix4, Quaternion, Transform, Vector3

position = Vector3(2, 0, 5)
rotation = Quaternion.from_axis_angle(Vector3.UP, math.radians(90))
objet = Transform(position=position, rotation=rotation, scale=Vector3(1, 1, 1))
matrice_modele = objet.matrix()

projection = Matrix4.perspective(math.radians(70), 16 / 9, 0.1, 1000)
vue = Matrix4.look_at(Vector3(0, 2, 8), Vector3.ZERO, Vector3.UP)
```

## Vérifications
```powershell
python -m compileall -q engine tests main.py
python -m unittest discover -s tests -v
```

Les tests couvrent les opérations vectorielles, les divisions interdites par zéro, les matrices identité/inverses/singulières, les projections, la caméra, les quaternions et les transformations.

## Limites assumées
Cette étape ne crée pas encore d'objets dans une scène, de viewport 3D visible, de caméra contrôlable ni de gizmos. Elle fournit les calculs nécessaires pour les étapes suivantes. Les tests mathématiques ne remplacent pas une validation du rendu sur un PC Windows avec un vrai pilote OpenGL.
