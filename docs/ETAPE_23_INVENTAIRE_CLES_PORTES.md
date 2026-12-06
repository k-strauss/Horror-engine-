# Étape 23 — Inventaire, objets ramassables, clés et portes verrouillées

## Fonctionnalités validées par code et tests
- Inventaire à emplacements et piles, avec ajout partiel, retrait atomique, comptage et possession.
- Identifiants d'objets validés (1–64 caractères alphanumériques, point, tiret, souligné).
- Quantités entières bornées ; limites de piles et emplacements.
- API de modification des limites et propriétés protégées : même une affectation directe ne peut pas rendre l'inventaire existant incohérent.
- Objets ramassables ciblés par raycast au centre de la caméra et action E.
- Quantité partielle restante dans le monde lorsque l'inventaire ne peut pas tout contenir.
- Portes verrouillées par identifiant de clé ; consommation facultative, une seule fois.
- Inspecteur pour ajouter/configurer les composants et HUD textuel de l'inventaire.
- Persistance des données d'inventaire dans le format de scène JSON v8 (composants inventaire introduits en v7), y compris contenu de l'inventaire, quantité restante, état du verrou et options.
- Rétrocompatibilité des scènes v1 à v7.

## Utilisation
1. Ajouter un composant Inventaire au joueur.
2. Ajouter Objet ramassable à un objet doté d'un collider.
3. Définir un identifiant, par exemple `cle_laboratoire`.
4. Ajouter une interaction de porte et un Verrou de porte avec le même identifiant.
5. En mode FPS, viser l'objet et appuyer sur E ; viser la porte et appuyer sur E pour déverrouiller, puis une seconde fois pour ouvrir.

## API Python
```python
from engine.gameplay.inventory import InventoryComponent, ItemPickupComponent, LockedDoorComponent
inventory = InventoryComponent(max_slots=12, stack_limit=99)
inventory.add_item("cle_laboratoire", 1)
inventory.has_item("cle_laboratoire")
inventory.remove_item("cle_laboratoire", 1)
inventory.set_limits(max_slots=16, stack_limit=50)
```

`add_item` renvoie la quantité réellement ajoutée ; `remove_item` renvoie un booléen et ne retire rien si la quantité est insuffisante. `set_limits` refuse les nouvelles limites qui rendraient le contenu actuel invalide. Les propriétés `max_slots` et `stack_limit` appliquent les mêmes contrôles en affectation directe ; `count` valide aussi l'état public avant lecture.

## Limites restantes
- HUD textuel, pas encore de grille d'icônes, glisser-déposer, équipement ou raccourcis.
- Pas de coffres/conteneurs, poids, cartes hiérarchisées, serrures à code ni puzzles.
- Pas de sauvegarde de progression indépendante des scènes.
- Colliders AABB et portes ouvertes instantanément ; pas d'animation de charnière.
