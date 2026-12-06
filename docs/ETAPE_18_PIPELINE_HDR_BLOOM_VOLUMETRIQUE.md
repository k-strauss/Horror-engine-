# Étape 18 — Pipeline HDR, bloom et brouillard volumétrique

## Objectif

Faire évoluer les effets de l'étape 17 vers un véritable pipeline de rendu écran :

- capture de la scène dans un framebuffer couleur HDR et profondeur ;
- extraction et flou des hautes lumières pour le bloom ;
- composition finale avec tone mapping ;
- brouillard volumétrique approximé par ray marching à partir de la profondeur ;
- contrôles dans le panneau Outils ;
- redimensionnement et libération des ressources GPU.

## 1. Pipeline de rendu

Le nouveau module `engine/renderer/postprocess.py` contient `PostProcessPipeline`.

Ordre de rendu du viewport :

1. Génération des shadow maps directionnelle et ponctuelle.
2. Activation du framebuffer HDR de la scène.
3. Rendu du skybox, de la grille, des objets et des particules.
4. Extraction des hautes lumières pour le bloom.
5. Flou horizontal puis vertical à un quart de la résolution.
6. Composition HDR : scène + bloom + brouillard volumétrique + tone mapping.
7. Vignettage et grain cinématographique conservés.
8. Gizmo et interface de l'éditeur rendus au-dessus de l'image finale.

Le framebuffer principal utilise une texture couleur `RGBA16F` et une texture de profondeur `DEPTH_COMPONENT24`. Les cibles sont recréées lorsque la taille du viewport change.

## 2. Bloom

Le bloom comporte trois passes GPU :
- extraction des pixels dépassant un seuil de luminosité ;
- flou gaussien horizontal ;
- flou gaussien vertical.

Le traitement du bloom est réalisé à un quart de la résolution pour limiter son coût. L'intensité est réglable entre 0 et 5. Il donne un halo aux zones lumineuses, notamment aux matériaux émissifs et aux sources très intenses.

## 3. Brouillard volumétrique

Le compositeur lit la profondeur de la scène et reconstruit la position monde du pixel à l'aide de la matrice inverse vue-projection.

Un ray marching de 20 échantillons accumule :
- une densité qui varie avec la hauteur ;
- une variation spatiale pseudo-aléatoire douce ;
- une atténuation selon la distance ;
- une contribution directionnelle approximative pour simuler la diffusion de lumière.

La densité est réglable entre 0 et 2. L'effet est désactivable indépendamment du brouillard de distance de l'étape 16.

**Limites physiques :** ce brouillard est une approximation écran-space, pas une simulation volumétrique physique complète. Il ne gère pas encore les volumes locaux, les volumes de lumière, l'ombre volumétrique, la reprojection temporelle ni l'échantillonnage adaptatif.

## 4. Tone mapping et effets conservés

La composition utilise une courbe tone mapping de type ACES simplifiée puis une conversion gamma. Le vignettage et le grain de l'étape 17 restent disponibles comme overlay après la composition.

Le pipeline HDR ne signifie pas que tous les matériaux et textures de l'éditeur sont déjà authorés en HDR : il fournit une cible de rendu flottante pour la composition et le bloom.

## 5. Utilisation dans l'éditeur

Dans « Outils de transformation », section « PIPELINE HDR / ÉCLAIRAGE AVANCÉ » :

- activer/désactiver le bloom ;
- régler son intensité entre 0 et 5 ;
- activer/désactiver le brouillard volumétrique ;
- régler sa densité entre 0 et 2.

Réglages de départ conseillés pour une scène d'horreur :
- bloom : activé, intensité 0,6 à 1,2 ;
- brouillard volumétrique : activé, densité 0,02 à 0,08 ;
- garder le vignettage et le grain discrets.

## 6. Fichiers concernés

- `engine/renderer/postprocess.py` : framebuffers HDR, bloom, ray marching, tone mapping et nettoyage.
- `engine/renderer/mesh_renderer.py` : cycle de vie du pipeline et appels publics.
- `engine/editor/viewport.py` : ordre de capture et composition finale.
- `engine/editor/editor_state.py` : réglages et validations.
- `engine/editor/ui.py` : contrôles graphiques.
- `tests/test_postprocess.py` : validations du pipeline.
- `tests/test_editor_state.py` : réglages bloom et brouillard.
- `tests/test_material_lighting.py` : valeurs initiales du pipeline.
- `README.md` : fonctionnalités et limites actualisées.

## 7. Vérification

Depuis la racine du dépôt :

```powershell
python -m compileall -q engine tests main.py
python -m unittest discover -s tests -v
```

Sur un PC Windows avec OpenGL 3.3, vérifier également :
- création des framebuffers et absence d'erreur « framebuffer incomplete » ;
- affichage de la scène et de l'interface après composition ;
- redimensionnement de la fenêtre sans image étirée ni framebuffer périmé ;
- bloom visible sur les matériaux émissifs, sans voile blanc excessif ;
- brouillard volumétrique progressif avec la distance ;
- gizmos et panneaux toujours visibles ;
- libération des textures et framebuffers à la fermeture.

## 8. Limites et suites possibles

- Le ray marching utilise 20 pas fixes par pixel : le coût augmente avec la résolution.
- Le bloom est un filtre gaussien simplifié, sans lens dirt ni diffraction.
- La profondeur de champ, le motion blur, SSAO, la reprojection temporelle et le rendu volumétrique local ne sont pas inclus.
- Les tests automatisés valident les paramètres, la logique et la syntaxe ; ils ne compilent pas les shaders sur une vraie carte graphique.
- Une vérification visuelle sur Windows/OpenGL reste indispensable avant de considérer le pipeline validé sur matériel réel.
