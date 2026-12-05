# Audit technique — Étape 1

Audit statique effectué lors du développement de l'étape 2. Les tests nécessitant un vrai contexte OpenGL doivent encore être exécutés sur un PC Windows équipé d'un pilote compatible.

## Points vérifiés dans le code

- Le point d'entrée importe le noyau et lance `Engine.run()`.
- La configuration est validée avant l'initialisation de Pygame.
- Le contexte demande OpenGL 3.3, double buffering et un tampon de profondeur de 24 bits.
- Le rendu de base efface les buffers couleur et profondeur puis échange les buffers.
- Les événements de fermeture et Échap arrêtent la boucle.
- La fermeture passe par une méthode de nettoyage.
- Les dépendances de base sont Pygame et PyOpenGL.

## Corrections appliquées pendant l'étape 2

1. Validation plus stricte du titre, des dimensions, du FPS et de la couleur RGBA.
2. Viewport protégé contre une largeur ou hauteur nulle pendant un redimensionnement.
3. Dimensions du viewport mises à jour depuis les données de redimensionnement lorsque disponibles.
4. FPS lu après le tick de l'horloge, pour éviter une mesure systématiquement décalée d'une image.
5. Nettoyage centralisé des systèmes avant la fermeture de Pygame.

## Résultat

Aucun défaut bloquant évident n'a été identifié dans le chemin de démarrage à la lecture du code. Cependant, l'audit est statique : il ne prouve pas que le contexte OpenGL 3.3 sera créé sur toutes les cartes graphiques ni que le redimensionnement fonctionne sur chaque pilote.

## Tests à exécuter sur Windows

- [ ] Installation des dépendances sur Python 3.11/3.12.
- [ ] Ouverture de la fenêtre OpenGL.
- [ ] Vérification de la version OpenGL et du renderer dans les logs.
- [ ] Redimensionnement de la fenêtre plusieurs fois.
- [ ] Fermeture avec Échap et avec le bouton Windows.
- [ ] Vérification de l'absence de processus Python restant après fermeture.

Ne pas considérer ces tests graphiques comme validés tant qu'ils n'ont pas été réalisés sur une machine réelle.
