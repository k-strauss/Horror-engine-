# Étape 23 — Inventaire, objets ramassables, clés et portes verrouillées

## Fonctionnalités
- Inventaire par identifiant d'objet, nombre d'emplacements et taille maximale des piles.
- Ajout, retrait, comptage et vérification de possession.
- Objets ramassables visés au centre de l'écran avec E.
- Quantité partielle conservée si une pile est saturée ; l'objet monde reste présent jusqu'à collecte complète.
- Portes verrouillées nécessitant un identifiant de clé.
- Consommation facultative de la clé au déverrouillage.
- Messages distincts pour clé manquante, serrure déverrouillée et porte ouverte/fermée.
- Sauvegarde des trois composants dans les scènes JSON v7.

## Utilisation
1. Sur le joueur, ajouter un composant Inventaire.
2. Sur un objet de la scène, ajouter Objet ramassable et définir son ID, par exemple `cle_laboratoire`.
3. Sur une porte, ajouter InteractableComponent avec l'action Porte, puis ajouter Verrou de porte.
4. Saisir le même ID dans « Clé requise ».
5. Activer « Consommer la clé » si elle doit disparaître de l'inventaire.
6. Lancer le mode FPS, viser l'objet et appuyer sur E ; viser la porte et appuyer sur E.

## API Python
```python
from engine.gameplay.inventory import InventoryComponent, ItemPickupComponent, LockedDoorComponent
inventory = InventoryComponent(max_slots=12, stack_limit=99)
inventory.add_item("cle_laboratoire", 1)
inventory.has_item("cle_laboratoire")
inventory.remove_item("cle_laboratoire", 1)
pickup = ItemPickupComponent("cle_laboratoire", "Clé du laboratoire")
lock = LockedDoorComponent("cle_laboratoire", consume_key=True)
```
`add_item` renvoie la quantité réellement ajoutée ; `remove_item` renvoie un booléen et ne retire rien si la quantité est insuffisante.

## Limites
- Inventaire logique, sans grille graphique d'icônes, poids, équipement, raccourcis ou glisser-déposer.
- Pas de coffres, conteneurs, cartes d'accès hiérarchisées, serrures à code ou puzzles.
- Colliders AABB uniquement.
- Pas de sauvegarde de progression distincte de la sauvegarde de scène.
