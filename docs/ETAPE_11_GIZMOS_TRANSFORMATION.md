# Étape 11 — Gizmos de transformation améliorés

## Objectif

Rendre les outils de déplacement, rotation et échelle plus cohérents à la souris, sans casser les raccourcis et l'inspecteur des étapes précédentes.

## Fonctionnalités ajoutées

- Calculs géométriques du gizmo isolés dans `engine/editor/gizmo_math.py` et testés sans fenêtre graphique.
- Sélection du meilleur axe selon la distance réelle au segment projeté, avec filtre X/Y/Z.
- Déplacement signé le long de l'axe projeté, sans dépendre de la vitesse de rafraîchissement.
- Rotation par angle signé autour du centre écran, avec gestion du passage de -pi à +pi.
- Échelle multiplicative (agrandissement/réduction plus naturelle), avec protection contre zéro et valeurs extrêmes.
- Accrochage optionnel à une grille de déplacement, un pas angulaire et un pas d'échelle.
- Choix du repère Local ou Monde pour les axes de déplacement et de rotation.
- Affichage du gizmo adapté au mode : axes/flèches pour déplacer, anneaux pour tourner, poignées terminales pour l'échelle.
- Les transformations restent non destructives : elles modifient le Transform du GameObject et sont conservées dans les sauvegardes de scène.

## Utilisation

- **W** : Déplacer ; **E** : Tourner ; **R** : Échelle.
- **X / Y / Z** : limiter l'outil à un axe ; **T** : tous les axes.
- Dans la barre Outils : choisir **Local** ou **Monde**, puis activer/désactiver **Accrochage**.
- Glisser un axe dans le viewport pour modifier l'objet principal.
- Les champs de l'inspecteur restent disponibles pour saisir des valeurs précises.
- Les raccourcis fléchés et Page précédente/suivante de l'étape 7 restent compatibles.

## Précision et limites connues

- Le calcul de glissement utilise la projection écran de l'axe. Lorsque l'axe est presque dirigé vers la caméra, sa projection devient très courte et la sélection est volontairement ignorée plutôt que de produire un déplacement instable.
- La rotation souris utilise un angle écran autour du centre du gizmo ; elle est intuitive mais ne constitue pas encore une manipulation de cercle 3D par intersection rayon-plan.
- L'échelle est appliquée dans les axes locaux du Transform. L'échelle non uniforme en repère monde, avec parent tourné ou cisaillé, nécessite une représentation de transformation plus avancée.
- La sélection multiple de l'étape 10 conserve son comportement : seul l'objet principal est transformé.
- Le picking reste basé sur les boîtes englobantes ; le contour reste filaire.
- Le rendu OpenGL et l'interaction réelle doivent être validés sur un PC Windows avec OpenGL 3.3. Les tests automatisés ne remplacent pas cette vérification visuelle.

## Fichiers

- `engine/editor/gizmo_math.py` : calculs de sélection, déplacement, rotation, snapping et échelle.
- `engine/editor/editor_state.py` : repère, accrochage et pas configurables.
- `engine/editor/viewport.py` : interaction souris et conversion des axes local/monde.
- `engine/renderer/mesh_renderer.py` : rendu distinct selon le mode de gizmo.
- `engine/editor/ui.py` : contrôles Local/Monde et Accrochage.
- `tests/test_gizmo_math.py` : tests des calculs géométriques.

## Vérification

```powershell
python -m compileall -q engine tests main.py
python -m unittest discover -s tests -v
python main.py
```
