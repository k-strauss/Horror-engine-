# Étape 10 — Gestionnaire de sélection

## Objectif

Centraliser la sélection des objets dans `SelectionManager`, prendre en charge plusieurs objets à la fois et garder une indication visuelle claire de la sélection dans la vue 3D et la hiérarchie.

## Fonctionnalités

- Sélection simple par clic dans le viewport ou dans la hiérarchie.
- Sélection multiple avec **Ctrl + clic**.
- **Ctrl + clic** sur un objet déjà sélectionné le retire du groupe.
- Clic simple sur un nouvel objet remplace la sélection précédente.
- Clic simple dans une zone vide du viewport désélectionne tout.
- Le contour filaire des objets sélectionnés est dessiné dans le viewport.
- Les descendants d'un objet parent sélectionné sont mis en évidence : utile pour les prefabs composés.
- Suppression de tous les objets sélectionnés avec le bouton de la hiérarchie ou la touche **Suppr**.
- Nettoyage automatique de la sélection si un objet est supprimé ou si la scène active change.

## Objet principal et sélection multiple

Le dernier objet ajouté à la sélection est l'objet principal. Il reste la cible de l'inspecteur et des outils de transformation existants. La sélection multiple est affichée dans la hiérarchie et chaque objet sélectionné reçoit son contour.

À ce stade, les transformations par inspecteur et gizmo s'appliquent uniquement à l'objet principal ; les autres objets restent sélectionnés. La transformation de groupe sera traitée dans une étape dédiée afin de ne pas présenter une fonction inachevée comme opérationnelle.

## Utilisation

1. Cliquer sur un objet dans la vue ou dans la hiérarchie pour le sélectionner.
2. Maintenir **Ctrl** et cliquer sur d'autres objets pour les ajouter.
3. Maintenir **Ctrl** et recliquer sur un objet sélectionné pour le retirer.
4. Cliquer dans le vide de la vue 3D pour tout désélectionner.
5. Utiliser **Suppr** ou **Supprimer la sélection** pour supprimer le groupe sélectionné.

## API Python

```python
from engine.editor import SelectionManager
from engine.scene import Scene, SceneSystem, GameObject

scene = Scene("Laboratoire")
cube = scene.add_object(GameObject("Cube"))
door = scene.add_object(GameObject("Porte"))
manager = SelectionManager(SceneSystem(scene))

manager.select(cube)
manager.select(door, additive=True)
print(manager.objects)       # Cube et Porte
print(manager.primary.name)  # Porte
manager.deselect(cube)
manager.clear()
```

`EditorState.selected` reste disponible pour la compatibilité avec le code des étapes précédentes ; il représente l'objet principal. `EditorState.selected_objects` expose le groupe complet.

## Fichiers

- `engine/editor/selection_manager.py` : sélection ordonnée, ajout, bascule, désélection, validation et gestion de la cible principale.
- `engine/editor/editor_state.py` : intégration avec l'état existant et compatibilité de l'API.
- `engine/editor/viewport.py` : Ctrl + clic, désélection dans le vide, contours et suppression groupée.
- `engine/renderer/mesh_renderer.py` : rendu filaire du contour.
- `engine/editor/ui.py` : synchronisation de la hiérarchie, état multi-sélection et suppression groupée.
- `tests/test_selection_manager.py` et `tests/test_editor_state.py` : couverture automatisée.

## Vérification

```powershell
python -m compileall -q engine tests main.py
python -m unittest discover -s tests -v
python main.py
```

Les tests unitaires valident les règles de sélection. Le contour OpenGL et l'interaction réelle souris/ImGui doivent aussi être essayés sur un PC Windows avec OpenGL 3.3. La largeur des lignes peut être limitée par certains pilotes graphiques.

## Limites restantes

- Les outils de transformation ciblent l'objet principal, pas encore l'ensemble du groupe.
- La sélection spatiale reste basée sur les boîtes englobantes, pas sur les triangles.
- La sélection d'un parent met visuellement en évidence ses enfants, mais ne remplace pas leur sélection individuelle.
- Le rendu filaire affiche les arêtes des triangles ; il ne s'agit pas encore d'un contour silhouette post-process.
