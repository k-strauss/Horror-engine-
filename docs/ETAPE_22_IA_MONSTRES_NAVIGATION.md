# Étape 22 — Intelligence artificielle des monstres et navigation

## Objectif
Donner aux ennemis des comportements de base adaptés à un jeu d'horreur : perception, écoute, patrouille, recherche, poursuite et attaque.

## Fichiers
- `engine/gameplay/ai_components.py` : `MonsterAIComponent` et `HealthComponent`.
- `engine/gameplay/navigation.py` : grille XZ et recherche A*.
- `engine/gameplay/ai_system.py` : orchestration des comportements.
- `engine/gameplay/__init__.py` : exports publics.
- `tests/test_monster_ai.py` : tests de santé, perception, attaque, bruit et navigation.
- `main.py` : scène de démonstration avec un monstre.
- `engine/editor/ui.py` : réglages IA et points de vie dans l'Inspecteur.
- `engine/scene/serialization.py` : format de scène JSON v6.

## Utilisation
1. Sélectionner un objet monstre.
2. Dans l'Inspecteur, cliquer sur « Ajouter une IA de monstre ».
3. Vérifier qu'il possède un collider et un rigidbody. Le bouton les ajoute s'ils sont absents.
4. Ajuster les vitesses, la vision, l'ouïe et la portée d'attaque.
5. Ajouter des points de patrouille via Python avec `component.set_patrol_points([Vector3(...), ...])`.
6. Ajouter un composant Points de vie au joueur pour recevoir les dégâts.
7. Lancer le mode jeu.

## États
- **patrol** : suit les points de patrouille, si configurés.
- **suspicion** : réagit à un bruit entendu.
- **search** : rejoint la dernière position connue.
- **chase** : poursuit le joueur vu.
- **attack** : inflige des dégâts lorsque le joueur est visible et assez proche.

La vue combine une portée, un angle de champ et un raycast. Les bruits sont signalés par `MonsterAISystem.report_noise(position, loudness)`. Le contrôleur FPS transmet automatiquement des bruits de déplacement.

## Navigation A*
`NavigationGrid` est une grille XZ à cellules carrées. La grille doit être créée et ses cellules bloquées configurées par le projet. Puis la passer à `MonsterAISystem(scene_system, physics_system, navigation_grid=grid)`. L'algorithme A* évite les cellules bloquées et renvoie des points de passage.

## Limites connues
- A* est une navigation en grille 2D XZ à quatre directions ; les cellules bloquées sont configurées manuellement.
- Pas de génération de navigation automatique depuis les murs/maillages, ni de navigation sur plusieurs étages.
- Le déplacement dépend du solveur physique existant et de ses colliders AABB.
- Pas encore d'animations, de sons de monstre, d'attaque visuelle, d'états de mort, de comportements de groupe ou d'arbres de comportement.
- Les bruits de gameplay sont transmis via une API dédiée ; tous les sons joués par le système audio ne sont pas automatiquement transformés en événements d'ouïe.

## Vérification
Les tests unitaires couvrent la validation des paramètres, la santé, A*, la détection visuelle, la réaction au bruit, l'attaque et le délai entre deux attaques. Ils ne remplacent pas un test graphique réel sur Windows.
