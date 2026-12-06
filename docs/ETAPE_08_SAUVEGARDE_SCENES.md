# Étape 8 — Sauvegarde et chargement des scènes

## Objectif
Permettre de sauvegarder le travail de création dans un fichier réutilisable après fermeture de HORROR ENGINE.

## Format de fichier
Les scènes sont enregistrées au format JSON UTF-8 avec le marqueur `horror_engine_scene` et une version de schéma explicite (`2` ; les fichiers de version `1` restent lisibles). Le format conserve :
- l'identifiant et le nom de la scène ;
- les identifiants, noms et états actif/inactif de chaque GameObject ;
- les transformations locales (position, quaternion, échelle) ;
- la hiérarchie parent/enfant ;
- les composants MeshComponent, y compris les sommets, indices, normales, UV, l'état enabled et les matériaux (couleur de base, métallique, rugosité, émission, chemin de texture, répétition UV) ;
- les composants DirectionalLightComponent et PointLightComponent, avec direction/couleur/intensité ou couleur/intensité/portée.

Les composants qui ne disposent pas encore d'un sérialiseur sont refusés avec une erreur explicite. Ils ne sont jamais ignorés silencieusement.

## Utilisation dans l'éditeur
Dans le panneau Hiérarchie :
1. Entrer le chemin du fichier, par exemple `projects/ma_scene.json`.
2. Cliquer sur **Sauvegarder** pour écrire la scène active.
3. Cliquer sur **Charger** pour remplacer la scène active par le contenu du fichier.
4. Le statut sous les boutons indique la réussite ou décrit l'erreur.

Les dossiers parents sont créés automatiquement lors de la sauvegarde. Le chargement construit et valide une nouvelle scène avant de remplacer la scène active ; en cas d'erreur, la scène courante reste intacte.

## API Python
```python
from engine.scene import SceneSerializer

SceneSerializer.save(scene, "projects/laboratoire.json")
loaded_scene = SceneSerializer.load("projects/laboratoire.json")
```

## Fiabilité et limites
- Écriture atomique par fichier temporaire puis remplacement, afin de réduire le risque de fichier tronqué.
- Validation du format, de la version, des identifiants, des nombres finis, des indices et des types de composants.
- Limites défensives : fichier de 50 Mio maximum, 10 000 objets, profondeur 256, 2 millions de sommets par maillage.
- Les composants personnalisés (audio, physique, scripts et caméra de jeu) nécessiteront leur propre sérialiseur lorsqu'ils seront ajoutés. Les deux composants de lumière de l'étape 12 sont déjà pris en charge.
- Les chemins de textures sont conservés dans le matériau, mais les fichiers image ne sont pas copiés dans le projet : il faut garder les fichiers au même emplacement ou mettre à jour le chemin. Les sons et autres ressources externes ne sont pas encore gérés.

## Vérifications
Les tests couvrent les aller-retours JSON et fichier, la hiérarchie, les transformations, les maillages, les matériaux, les textures référencées, les deux types de lumières, la compatibilité v1, les composants désactivés, les versions inconnues, les données corrompues, les indices invalides, les valeurs non finies et les composants non pris en charge.
