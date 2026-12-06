# Étape 15 — Éclairage environnemental et IBL

## Objectif

Ajouter un éclairage indirect d'environnement pour compléter les lumières directes et les ombres des étapes 12 à 14. Les matériaux reçoivent maintenant une contribution diffuse issue de l'environnement et une réflexion spéculaire dépendant de leur rugosité.

## Fonctionnalités

- Cubemap d'environnement OpenGL avec six faces.
- Environnement procédural sombre généré automatiquement au démarrage : aucun fichier externe requis.
- Chargement d'un panorama équirectangulaire PNG/JPG depuis l'éditeur.
- Conversion CPU du panorama en six faces de cubemap 64 × 64.
- Génération des mipmaps GPU pour adapter le niveau de détail des réflexions à la rugosité.
- Contribution diffuse environnementale échantillonnée selon la normale de la surface.
- Réflexion spéculaire échantillonnée dans la direction réfléchie, avec un niveau de mipmap lié à la rugosité.
- Mélange dépendant du métal et de Fresnel dans le shader PBR.
- Réglage de l'intensité environnementale de 0 à 5 et activation/désactivation dans l'éditeur.
- Remplacement de la cubemap uniquement après chargement et conversion réussis ; l'ancien environnement reste disponible en cas d'erreur.
- Libération de la texture cubemap à l'arrêt du renderer.

## Charger un environnement

1. Préparer un panorama équirectangulaire PNG ou JPG.
2. Le placer dans le dossier du projet, par exemple `assets/environments/laboratoire.png`.
3. Le panorama doit être au format 2:1 ou plus large (largeur au moins égale à deux fois la hauteur).
4. Lancer `python main.py`.
5. Dans la barre **Outils de transformation**, saisir le chemin du fichier dans **Panorama équirectangulaire**.
6. Cliquer sur **Charger IBL**.
7. Régler **Intensité IBL** et comparer en activant/désactivant **Éclairage environnemental IBL**.

Si aucun panorama n'est chargé, l'environnement procédural reste actif. Un chemin invalide affiche une erreur dans la barre d'outils sans supprimer l'environnement précédent.

## Fonctionnement technique

Le convertisseur `engine/renderer/environment.py` calcule, pour chaque pixel de chacune des six faces, une direction 3D normalisée puis les coordonnées UV du panorama. Les pixels RGB sont assemblés puis envoyés à OpenGL dans une texture cubemap.

Le renderer crée les mipmaps et utilise le sampler cubemap dans le shader PBR :
- la composante diffuse lit l'environnement dans la direction de la normale ;
- la composante spéculaire lit l'environnement dans la direction de réflexion ;
- la rugosité choisit un niveau de mipmap plus flou ;
- le facteur métallique et l'approximation de Fresnel pondèrent les deux contributions.

## Limites assumées

Cette étape fournit un premier IBL fonctionnel, mais ce n'est pas encore un pipeline HDR/PBR de production :

- Les panoramas PNG/JPG sont des images LDR 8 bits. Les formats HDR/EXR et les valeurs radiométriques supérieures à 1 ne sont pas encore pris en charge.
- La cubemap est limitée à 64 × 64 par face pour maîtriser le coût de conversion CPU et mémoire.
- L'éclairage diffus échantillonne directement la cubemap ; il n'y a pas encore de convolution d'irradiance sur un cube dédié.
- Les mipmaps sont générés par OpenGL, sans préfiltrage GGX spécifique à chaque rugosité.
- Le fond du viewport n'est pas encore remplacé par un skybox : l'environnement agit sur l'éclairage des matériaux et les réflexions.
- Pas de BRDF integration LUT, d'exposition automatique, de tone mapping HDR avancé ou de rotation d'environnement dans l'interface.
- L'IBL ne remplace pas les lumières directes : les lumières directionnelles et ponctuelles continuent d'éclairer la scène séparément.
- Les tests automatisés valident les conversions, dimensions, paramètres et la compilation Python ; ils ne créent pas de contexte OpenGL et ne valident pas visuellement les shaders sur un pilote Windows.

## Fichiers principaux

- `engine/renderer/environment.py` : projection des directions, conversion du panorama et environnement procédural.
- `engine/renderer/mesh_renderer.py` : texture cubemap, mipmaps, shader PBR IBL, chargement et nettoyage GPU.
- `engine/editor/editor_state.py` : activation, intensité, chemin et demande de rechargement.
- `engine/editor/ui.py` : contrôles de l'environnement dans la barre Outils.
- `engine/editor/viewport.py` : application des paramètres et chargement du panorama avec gestion des erreurs.
- `tests/test_environment.py` : tests de conversion et validation des six faces.
- `tests/test_material_lighting.py` : valeurs par défaut du renderer.
- `tests/test_editor_state.py` : validation des réglages et demande de rechargement.

## Vérification

Depuis la racine du dépôt :

```powershell
python -m compileall -q engine tests main.py
python -m unittest discover -s tests -v
python main.py
```

Le dernier lancement doit être effectué sur un PC Windows avec OpenGL 3.3 pour vérifier les shaders, le chargement du panorama et le rendu des réflexions.
