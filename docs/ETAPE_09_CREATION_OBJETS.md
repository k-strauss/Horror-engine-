# Étape 9 — Création d'objets et prefabs

## Objectif

Permettre de construire rapidement une scène depuis le panneau Hiérarchie, sans devoir écrire du Python. Cette étape ajoute une primitive cylindrique et une fabrique de modèles simples réutilisables.

## Objets disponibles

| Bouton | Résultat |
|---|---|
| Cube | Cube centré avec normales plates et UV |
| Sphère | Sphère UV |
| Cylindre | Cylindre fermé avec côtés et deux faces |
| Sol | Plan horizontal de grande taille |
| Mur | Volume rectangulaire vertical |
| Porte | Prefab composé de montants, traverse, panneau et poignée |
| Lumière | Repère visuel composé d'un support, d'une ampoule et de rayons |
| Caméra | Repère visuel composé d'un boîtier, d'un objectif et d'un viseur |
| Monstre | Prototype humanoïde composé d'un torse, d'une tête, des yeux, des bras et des jambes |

Les objets composés utilisent la hiérarchie parent/enfants. Chaque pièce visible possède un MeshComponent : elle peut être rendue, sélectionnée et transformée indépendamment. Déplacer le parent déplace tout le prefab.

## Utilisation dans l'éditeur

1. Démarrer l'application avec `python main.py`.
2. Dans le panneau **Hiérarchie**, descendre jusqu'à **CRÉER UN OBJET**.
3. Cliquer sur le bouton correspondant à l'objet voulu.
4. Le nouvel objet est ajouté à la scène et sélectionné automatiquement.
5. Le déplacer, le tourner ou modifier son échelle avec les outils déjà disponibles.
6. Sauvegarder la scène avec les boutons de fichiers de scène de l'étape 8.

Les objets sont créés à des positions de départ décalées en grille pour limiter leur superposition immédiate. Il reste possible de les repositionner avec l'inspecteur et les gizmos.

## API Python

```python
from engine.editor.object_factory import create_editor_object
from engine.scene import Scene, SceneSerializer

scene = Scene("Niveau horreur")
scene.add_object(create_editor_object("floor"))
scene.add_object(create_editor_object("door", index=1))
scene.add_object(create_editor_object("monster", index=2))
SceneSerializer.save(scene, "projects/niveau_horreur.json")
```

Types acceptés : `cube`, `sphere`, `cylinder`, `floor`, `wall`, `door`, `light`, `camera`, `monster`. Un type inconnu ou un index invalide déclenche une erreur explicite.

## Détails techniques

- `engine/geometry/primitives.py` : ajout de `create_cylinder(radius, height, segments)`.
- `engine/editor/object_factory.py` : construction des neuf catégories d'objets.
- `engine/editor/ui.py` : boutons de création et sélection automatique.
- `tests/test_geometry.py` : validation de la topologie, des bornes et des normales du cylindre.
- `tests/test_object_factory.py` : couverture des catégories, prefabs, erreurs et aller-retour JSON.

La création ne dépend pas d'un contexte OpenGL : les maillages sont construits en mémoire CPU, puis le renderer existant les envoie au GPU au moment du rendu.

## Limites connues et prochaines étapes

- **Lumière** et **Caméra** sont actuellement des repères géométriques. Ils ne pilotent pas encore l'éclairage ni une caméra de jeu.
- **Monstre** est un mannequin de blocage : aucun squelette, animation, matériau spécial, comportement ou intelligence artificielle.
- Les matériaux, textures, collisions, portes interactives et composants de lumière/caméra seront ajoutés dans les étapes dédiées.
- Le picking reste basé sur les boîtes englobantes ; les pièces d'un prefab se sélectionnent individuellement depuis la vue ou la hiérarchie.
- Le renderer actuel applique encore un éclairage directionnel simple et uniforme.

## Vérification

Commandes à lancer sur Windows :

```powershell
python -m compileall -q engine tests main.py
python -m unittest discover -s tests -v
python main.py
```

Les tests automatisés valident la création et la sérialisation des objets. Ils ne remplacent pas un essai visuel sur un PC Windows disposant d'un pilote OpenGL 3.3.
