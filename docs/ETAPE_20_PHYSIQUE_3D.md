# Étape 20 — Système de physique 3D

## Objectif

Cette étape ajoute un premier solveur physique utilisable dans l'éditeur : gravité, corps rigides, colliders boîte, détection/résolution des collisions, rebond, frottement simplifié, déclencheurs et raycasts.

Le système est autonome, indépendant d'OpenGL et exécuté à pas fixe pour que la simulation soit moins dépendante du nombre d'images par seconde.

## Fonctionnalités

- **RigidBodyComponent** : masse, gravité, mode cinématique, vitesse linéaire, restitution, frottement et amortissement.
- **BoxColliderComponent** : dimensions, décalage local et option déclencheur.
- **Gravité** : valeur par défaut (0, -9,81, 0), modifiable en direct depuis les Outils.
- **Pas fixe** : 1/60 s par défaut, accumulateur, maximum de huit sous-pas par image et limitation des grands delta temps.
- **Broadphase sweep-and-prune** : tri stable des bornes X, élimination rapide des paires disjointes, puis narrow phase AABB sur les candidates ; compteurs de candidates et de tests exposés pour le profilage.
- **AABB monde des boîtes tournées** : les demi-étendues sont calculées par la matrice absolue `|M| * h`, ce qui conserve une enveloppe correcte après rotation, échelle et transformations parentales (la forme reste une AABB, pas une OBB).
- **Triggers statiques** : les paires de déclencheurs sans corps dynamique restent évaluées afin de détecter les recouvrements.
- **Collisions AABB** : détection boîte contre boîte, correction de pénétration et impulsion normale.
- **Rebond et frottement** : restitution et frottement combinés de façon simple.
- **Déclencheurs** : les paires sont détectées et signalées sans correction de position.
- **Raycast** : intersection rayon/boîte, distance, point, normale et objet touché ; option pour inclure les déclencheurs.
- **Éditeur** : ajout/retrait des composants dans l'Inspecteur, réglage des paramètres et activation de la simulation dans le panneau Outils.
- **Démonstration** : le cube de la scène de démarrage tombe sur le sol et entre en collision avec celui-ci.

## Fichiers

- `engine/physics/components.py` — composants de corps rigide et de collider.
- `engine/physics/system.py` — pas fixe, gravité, collisions et raycasts.
- `engine/physics/__init__.py` — API publique.
- `engine/scene/serialization.py` — sauvegarde/chargement des composants physiques.
- `engine/editor/ui.py` — commandes et inspecteur physique.
- `main.py` — enregistrement du système physique dans le moteur.
- `tests/test_physics.py` — tests de simulation.
- `tests/test_scene_serialization.py` — tests de sauvegarde physique et de compatibilité.

## Utilisation dans le code

```python
from engine.math import Transform, Vector3
from engine.physics import BoxColliderComponent, RigidBodyComponent
from engine.scene import GameObject, Scene

scene = Scene("Salle de test")

sol = GameObject("Sol", Transform(position=Vector3(0, -1, 0)))
sol.add_component(BoxColliderComponent(Vector3(12, 0.2, 12)))
scene.add_object(sol)  # Collider seul : corps statique

caisse = GameObject("Caisse", Transform(position=Vector3(0, 3, 0)))
caisse.add_component(BoxColliderComponent(Vector3.ONE))
caisse.add_component(RigidBodyComponent(mass=2.0, restitution=0.25))
scene.add_object(caisse)
```

Le système est construit avec `PhysicsSystem(scene_system)` et enregistré auprès du moteur. Il expose notamment :

```python
physics.set_gravity(Vector3(0, -9.81, 0))
physics.set_enabled(True)
# Compteurs de profilage après chaque pas :
print(physics.last_broadphase_candidates, physics.last_narrowphase_tests)
hit = physics.raycast(origin, direction, max_distance=20.0)
if hit is not None:
    print(hit.game_object.name, hit.point, hit.normal, hit.distance)
```

Un objet portant uniquement un collider est statique. Un objet portant un collider et un corps rigide est dynamique. Un corps rigide cinématique est déplacé par le code ou l'éditeur, mais ne reçoit pas les impulsions du solveur. Un collider déclencheur détecte le contact sans repousser les objets.

## Format de scène

Le format JSON passe à la version **4** pour enregistrer les colliders et les corps rigides. Les formats v1, v2 et v3 restent acceptés. Les scènes antérieures ne reçoivent aucun composant physique automatiquement.

## Limites connues

Cette étape constitue un premier moteur physique 3D, pas encore un remplacement de PhysX, Bullet ou Jolt :

- Les collisions prises en charge sont boîte alignée sur les axes (AABB) contre boîte AABB. Les colliders sphère, capsule, maillage et convexes ne sont pas inclus.
- La rotation des objets n'oriente pas encore la boîte de collision ; la taille suit l'échelle monde.
- Pas de couple, inertie de rotation, friction angulaire, joints, contraintes, ragdolls ou véhicule.
- Le solveur utilise une correction de pénétration et une impulsion simplifiées. Il ne garantit pas la stabilité d'empilements complexes.
- Pas de détection continue (CCD) : un objet très rapide ou très petit peut traverser un obstacle entre deux pas.
- La broadphase sweep-and-prune réduit les tests pour les scènes spatialement dispersées, mais son pire cas reste O(n²) lorsque les intervalles X se recouvrent tous ; aucun arbre BVH, grille spatiale ou broadphase multi-axes n'est encore fourni.
- Les déclencheurs exposent la liste des contacts courants, mais aucun système d'événements Enter/Stay/Exit n'est encore fourni.
- Le raycast porte sur les colliders boîte uniquement. Il ne remplace pas le picking visuel des triangles.
- Les transformations hiérarchiques sont prises en compte pour la position et l'échelle, mais les colliders avec décalages complexes sous des parents tournés/non uniformément mis à l'échelle nécessitent encore des tests et améliorations.
- La physique est activée dans l'éditeur ; le futur runtime de jeu devra réutiliser et configurer le système avec le contrôleur du joueur.

## Vérification

Les tests couvrent les validations, la gravité, les objets statiques, les collisions, les déclencheurs, les raycasts, le pas fixe, l'arrêt de la simulation et la sérialisation.

Commandes locales :

```powershell
python -m compileall -q engine tests main.py
python -m unittest discover -s tests -v
```

Une compilation Python et des tests unitaires ne remplacent pas un essai graphique complet sur Windows avec OpenGL et des scènes de jeu réelles.
