# Étape 12 — Matériaux, textures et éclairage

## Objectif

Passer du shader diffus simple à un rendu 3D physiquement inspiré, avec matériaux configurables, textures albedo et lumières de scène.

## Fonctionnalités

- Matériau par MeshComponent : couleur de base RGB, métallique, rugosité, émission, chemin de texture et répétition UV.
- Shader de type PBR simplifié utilisant distribution GGX, Fresnel-Schlick et géométrie Smith.
- Texture albedo chargée depuis un fichier image local avec cache GPU OpenGL.
- Lumière directionnelle configurable et jusqu'à huit lumières ponctuelles actives par scène.
- Atténuation des lumières ponctuelles en fonction de la portée et de la distance.
- Contrôles dans l'inspecteur : couleur, métallique, rugosité, émission, chemin de texture, tiling UV, intensité, portée et direction.
- Création d'une lumière ponctuelle et d'une lumière directionnelle depuis la hiérarchie.
- Sauvegarde des matériaux, chemins de textures et lumières dans les scènes JSON version 2.
- Compatibilité de lecture avec les scènes version 1 : les matériaux absents reprennent leurs valeurs par défaut.
- Libération des textures GPU à l'arrêt du renderer.

## Utilisation

1. Créer un cube, une sphère ou un autre objet maillé.
2. Sélectionner l'objet puis modifier les valeurs dans **Matériau PBR**.
3. Pour une texture, saisir le chemin d'une image PNG/JPG accessible depuis le dossier de lancement du moteur.
4. Ajuster le tiling UV pour répéter la texture.
5. Créer une **Lumière ponctuelle** et la déplacer dans la scène ; régler sa couleur, intensité et portée.
6. Créer une **Lumière directionnelle** pour remplacer la direction/lumière globale par défaut.
7. Sauvegarder la scène : les paramètres des matériaux et lumières sont conservés.

## Exemple d'API Python

```python
from engine.material import Material
from engine.geometry import MeshComponent, create_cube
from engine.math import Vector3
from engine.scene import DirectionalLightComponent, GameObject, PointLightComponent

metal = Material(
    base_color=(0.35, 0.38, 0.42),
    metallic=0.9,
    roughness=0.24,
    texture_path="assets/textures/metal.png",
    uv_tiling=(2.0, 2.0),
)
crate = GameObject("Caisse métallique")
crate.add_component(MeshComponent(create_cube(), metal))

lamp = GameObject("Lampe rouge")
lamp.transform.position = Vector3(1.0, 2.0, 0.0)
lamp.add_component(PointLightComponent((1.0, 0.08, 0.04), 28.0, 10.0))

moon = GameObject("Lumière lunaire")
moon.add_component(DirectionalLightComponent(Vector3(0.2, -1.0, -0.1), (0.45, 0.55, 0.85), 0.8))
```

## Limites techniques connues

- Le shader est un PBR direct simplifié : pas encore d'IBL, de cartes HDRI, de maps normal/roughness/metallic séparées, de light baking ni de gestion complète des couleurs sRGB.
- Les lumières ponctuelles sont limitées aux huit premières lumières actives rencontrées dans la hiérarchie.
- Une seule lumière directionnelle est utilisée (la première active).
- Les ombres directionnelles dynamiques sont ajoutées à l'étape 13 ; les lumières ponctuelles ne projettent pas encore d'ombres.
- Les chemins de textures sont stockés tels quels ; les fichiers ne sont pas copiés dans un dossier d'assets. Un chemin relatif est résolu depuis le dossier courant au lancement.
- Les textures nécessitent un contexte OpenGL actif et une image prise en charge par Pygame.
- Le shader doit être compilé et observé sur un vrai GPU OpenGL 3.3 ; les tests CI ne valident pas la qualité du rendu matériel.

## Fichiers principaux

- `engine/material.py` : données et validation des matériaux.
- `engine/scene/lights.py` : composants de lumières.
- `engine/geometry/mesh_component.py` : association maillage/matériau.
- `engine/renderer/mesh_renderer.py` : shader PBR, buffers UV, textures, éclairage et intégration des ombres (étape 13).
- `engine/editor/viewport.py` : collecte des lumières de la scène.
- `engine/editor/ui.py` : contrôles des matériaux et lumières.
- `engine/scene/serialization.py` : sauvegarde JSON version 2 et compatibilité v1.
- `tests/test_material_lighting.py` : tests unitaires des matériaux et lumières.

## Vérification

```powershell
python -m compileall -q engine tests main.py
python -m unittest discover -s tests -v
python main.py
```
