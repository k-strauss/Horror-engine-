# Étape 21 — Contrôleur joueur 3D et interactions

## Objectif

Cette étape transforme l'éditeur en environnement de test jouable à la première personne. Elle ajoute un contrôleur de joueur, une caméra FPS, les déplacements, le sprint, le saut, les interactions au centre de l'écran et un premier comportement de porte.

Le bouton **JOUER — Mode première personne** lance la scène dans le viewport. Le curseur est capturé et masqué. La touche Échap arrête le mode jeu et restaure la caméra orbitale de l'éditeur.

## Commandes

| Entrée | Action |
|---|---|
| W / Z | Avancer |
| S | Reculer |
| A / Q | Aller à gauche |
| D | Aller à droite |
| Maj gauche/droite | Courir |
| Espace | Sauter |
| Souris | Regarder autour |
| E | Interagir avec l'objet visé |
| Échap | Quitter le mode jeu |

Les touches sont les codes Pygame standards : AZERTY utilise notamment Z pour avancer et Q pour aller à gauche. Le mode de base indiqué à l'écran correspond au clavier QWERTY (WASD).

## Fonctionnalités

### Contrôleur joueur
- Composant `PlayerControllerComponent` : vitesse de marche, multiplicateur de sprint, vitesse de saut, hauteur de caméra, sensibilité souris, champ de vision et portée d'interaction.
- Caméra perspective à la première personne avec lacet et inclinaison, inclinaison limitée pour éviter le retournement.
- Déplacement horizontal relatif à l'orientation de la caméra.
- Normalisation diagonale pour éviter de se déplacer plus vite en diagonale.
- Saut déclenché sur l'appui de la touche Espace, avec contrôle du contact au sol par raycast.
- Gravité et collisions réutilisant le système physique de l'étape 20.
- Capture et libération du curseur lors de l'entrée/sortie du mode jeu.

### Interactions
- Composant `InteractableComponent` avec texte d'aide et portée maximale.
- Raycast depuis le centre de la caméra : seul l'objet visé le plus proche peut être activé.
- Touche E pour déclencher l'action.
- Action `toggle_door` : ouverture/fermeture par rotation autour de l'axe vertical.
- Action `toggle_active` : active/désactive l'objet.
- Réticule et texte d'interaction affichés dans le mode jeu.

### Éditeur
- Ajout et réglage du contrôleur joueur depuis l'Inspecteur.
- Ajout d'une interaction sur n'importe quel objet possédant un collider.
- Choix entre action porte et activation/désactivation.
- Réglage du texte et de la portée de l'interaction.
- Bouton de lancement/arrêt du mode jeu dans le panneau Outils.
- Les panneaux de création et d'inspection sont masqués pendant le jeu ; seul le HUD minimal reste visible.

### Scène de démonstration
La scène de démarrage contient maintenant un joueur FPS avec corps rigide et collider, ainsi qu'une porte interactive. Avance vers la porte et appuie sur E lorsque son indication apparaît.

## Fichiers

- `engine/gameplay/components.py` — `PlayerControllerComponent` et `InteractableComponent`.
- `engine/gameplay/camera.py` — caméra perspective FPS.
- `engine/gameplay/system.py` — mode jeu, contrôles, saut, raycasts et interactions.
- `engine/gameplay/__init__.py` — composants publics.
- `engine/physics/system.py` — option d'exclusion du joueur dans les raycasts.
- `engine/editor/viewport.py` — transfert du viewport en mode jeu.
- `engine/editor/ui.py` — contrôles de l'éditeur et HUD de jeu.
- `engine/scene/serialization.py` — sauvegarde des composants de gameplay.
- `main.py` — enregistrement du système et scène de démonstration.
- `tests/test_gameplay.py` — tests caméra, composants et interactions.
- `tests/test_scene_serialization.py` — sauvegarde et compatibilité des scènes.

## Utilisation dans le code

```python
from engine.gameplay.components import PlayerControllerComponent, InteractableComponent
from engine.physics import BoxColliderComponent, RigidBodyComponent
from engine.math import Vector3
from engine.scene import GameObject

player = GameObject("Joueur")
player.add_component(BoxColliderComponent(Vector3(0.6, 1.8, 0.6)))
player.add_component(RigidBodyComponent(mass=70.0, linear_damping=0.0))
player.add_component(PlayerControllerComponent(walk_speed=5.0))

door = GameObject("Porte")
door.add_component(BoxColliderComponent(Vector3(1.0, 2.0, 0.2)))
door.add_component(InteractableComponent("Ouvrir la porte", action="toggle_door"))
```

Le système est construit avec `PlayerControllerSystem(scene_system, physics_system, viewport)`, puis enregistré auprès du moteur. Il doit être enregistré après le système physique et avant le viewport. L'interface reçoit la même instance pour piloter le bouton JOUER.

## Format de scène

Le format JSON passe à la version **5**. Il enregistre les réglages du contrôleur joueur et les paramètres/états des objets interactifs. Les formats v1, v2, v3 et v4 restent lisibles. L'état ouvert d'une porte et sa rotation sont conservés.

## Limites connues

- Le contrôleur utilise un collider boîte et le solveur AABB de l'étape 20, pas une capsule dédiée. Les escaliers, pentes, rebords et sols irréguliers ne sont donc pas encore gérés comme dans un contrôleur de personnage professionnel.
- Le contact au sol est estimé par un raycast vertical court ; pas encore de coyote time, saut variable, double saut, accroupissement ou escalade.
- Pas de caméra troisième personne, animation de corps, bras visibles, bob de marche ou système de cinématiques.
- La porte pivote instantanément ; pas encore d'animation, de charnière physique, de verrou, de clé ni de sons d'ouverture automatiques.
- Les actions interactives intégrées sont volontairement limitées à l'ouverture de porte et à l'activation/désactivation. Un système d'événements/scripts personnalisés viendra ensuite.
- Un seul joueur contrôlé est pris en charge.
- Le mode jeu est un mode de test intégré à l'éditeur ; il ne constitue pas encore un runtime autonome exportable.
- La capture de souris et l'affichage OpenGL doivent être vérifiés sur une session Windows réelle.

## Vérification

Commandes locales :

```powershell
python -m compileall -q engine tests main.py
python -m unittest discover -s tests -v
```

Les tests unitaires valident les paramètres, la caméra, les interactions, le chargement/sauvegarde et la compatibilité des scènes. Ils ne remplacent pas un test manuel du déplacement, de la souris et du rendu sur Windows.
