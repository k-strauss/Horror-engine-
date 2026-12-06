# Étape 19 — Système audio et spatialisation 3D

## Objectif

Ajouter un système audio au moteur et à l'éditeur, sans rendre le démarrage dépendant de la présence d'un périphérique audio.

Fonctionnalités :
- sources audio attachées aux GameObjects ;
- lecture de sons et d'ambiances en boucle ;
- atténuation selon la distance et panoramique stéréo par rapport à la caméra ;
- bus SFX et AMBIANCE, volume général et canal MUSIC ;
- lecture ponctuelle par API ;
- effet d'écho simple pour certains WAV PCM ;
- inspecteur audio ;
- sauvegarde/chargement des sources audio dans le format de scène v3.

## 1. Architecture

### Composant de scène

`engine/scene/audio.py` fournit `AudioSourceComponent`.

Paramètres :
- `sound_path` : chemin vers le fichier audio ;
- `volume` : 0 à 1 ;
- `loop` : lecture répétée ;
- `spatial` : active la spatialisation 3D ;
- `min_distance` et `max_distance` : portée de l'atténuation ;
- `bus` : `SFX` ou `AMBIANCE` ;
- `echo_amount` et `echo_delay_ms` : écho optionnel.

Le son suit la position monde du GameObject, y compris si celui-ci est enfant d'un autre objet.

### AudioSystem

`engine/audio/system.py` pilote les sources et expose :

```python
from engine.audio import AudioSystem

audio.play_one_shot("assets/audio/porte.wav", volume=0.9)
audio.play_one_shot("assets/audio/cri.wav", volume=1.0, position=monster.world_position)
audio.play_music("assets/audio/ambiance.ogg", volume=0.45, loops=-1)
audio.stop_music()
```

Le système utilise Pygame mixer/SDL_mixer. Il configure le mixeur en 44,1 kHz, PCM 16 bits, stéréo, avec 32 canaux minimum. Le premier canal est réservé à la musique de fond.

Si l'initialisation du périphérique audio échoue, un avertissement est écrit dans le journal et l'éditeur continue à fonctionner sans son.

### Spatialisation

Le calcul utilise :
- la distance entre l'auditeur (caméra de l'éditeur) et la source ;
- une atténuation quadratique entre les distances minimale et maximale ;
- le vecteur droite de la caméra pour répartir le volume entre gauche et droite.

Ce calcul est une spatialisation stéréo simple. Il ne s'agit pas encore d'un moteur binaural/HRTF.

## 2. Ajouter un son dans l'éditeur

1. Créer ou sélectionner un GameObject.
2. Dans l'Inspecteur, cliquer sur **Ajouter une source audio**.
3. Saisir le chemin du fichier, par exemple `assets/audio/ambiance_couloir.ogg`.
4. Régler le volume.
5. Cocher **Lecture en boucle** pour une ambiance continue.
6. Cocher **Spatialisation 3D** pour faire suivre le son par l'objet.
7. Choisir le bus SFX ou Ambiance.
8. Régler les distances minimale et maximale.
9. Régler l'écho si le fichier est compatible.

Les chemins relatifs sont résolus depuis le dossier de travail courant. Il est recommandé de ranger les sons dans `assets/audio/` et de conserver ce dossier avec le projet.

## 3. Musique et mixage

Dans le panneau Outils, section **MIXAGE AUDIO** :
- volume général ;
- volume des effets SFX ;
- volume des ambiances ;
- volume de la musique ;
- chemin du fichier musical ;
- boutons Lire musique et Arrêter musique.

La musique utilise le canal dédié `pygame.mixer.music`, indépendant des sources audio 3D.

Les formats lisibles dépendent des codecs disponibles dans la version SDL_mixer fournie avec Pygame. WAV et OGG sont les formats conseillés ; MP3 dépend de la compilation SDL_mixer.

## 4. Écho

`engine/audio/dsp.py` fournit `apply_echo_pcm16`, un traitement hors-ligne qui ajoute des répétitions atténuées à un buffer PCM.

Le traitement automatique de l'éditeur est activé seulement pour les WAV :
- PCM 16 bits ;
- stéréo ;
- 44 100 Hz.

Les autres formats restent lisibles mais sont joués sans écho.

**Limite :** il s'agit d'un effet d'écho simple, pas d'une réverbération réaliste de pièce par convolution. Pas encore de zones acoustiques, d'occlusion par les murs, de HRTF binaural ni de propagation physique.

## 5. Sauvegarde des scènes

Le format JSON passe en version 3 pour enregistrer :
- chemin du son ;
- volume, boucle et activation ;
- spatialisation et distances ;
- bus audio ;
- paramètres d'écho.

Les scènes des versions 1 et 2 restent prises en charge. Les composants inconnus restent refusés explicitement pour éviter les pertes silencieuses.

## 6. Fichiers concernés

- `engine/scene/audio.py` : composant AudioSource.
- `engine/audio/system.py` : mixeur, canaux, bus, spatialisation, musique et sons ponctuels.
- `engine/audio/dsp.py` : traitement d'écho PCM.
- `engine/audio/__init__.py` : API audio publique.
- `engine/scene/serialization.py` : format JSON v3 et compatibilité v1/v2.
- `engine/editor/ui.py` : inspecteur audio et panneau de mixage.
- `main.py` : enregistrement du système audio et liaison à la caméra.
- `tests/test_audio_component.py`, `tests/test_audio_dsp.py`, `tests/test_audio_system.py` : tests audio.
- `tests/test_scene_serialization.py` : tests de sauvegarde audio et compatibilité.
- `README.md` : guide d'utilisation.

## 7. Vérification

Depuis la racine du dépôt :

```powershell
python -m compileall -q engine tests main.py
python -m unittest discover -s tests -v
```

Sur Windows, avec un périphérique audio :
- lancer l'éditeur et vérifier l'absence de crash audio ;
- ajouter une source WAV/OGG et vérifier la lecture ;
- déplacer l'objet et écouter l'atténuation/panoramique ;
- tester une boucle d'ambiance ;
- tester le canal musique et les volumes ;
- sauvegarder/recharger la scène et vérifier les paramètres audio ;
- fermer l'éditeur et vérifier que les canaux sont arrêtés.

Les tests automatisés couvrent les validations, les calculs, le DSP et la sérialisation. Ils ne remplacent pas un test d'écoute réel sur Windows.

## 8. Améliorations futures

- vraie réverbération par convolution ou zones acoustiques ;
- occlusion et obstruction par géométrie ;
- HRTF/binaural et spatialisation casque ;
- transitions/fondues entre musiques et ambiances ;
- éditeur de courbes d'atténuation ;
- gestion de banques audio et import de fichiers par navigateur.
