# Phase 3 — Stabilisation et sortie

## Livré dans cette tranche

### Packaging de projet reproductible
- Commande `python tools/package_project.py <projet> --profile release`.
- Validation du manifeste et chargement réel de la scène par défaut avant packaging.
- Inclusion des dossiers Assets et Scenes, du manifeste projet et de l'index GUID `.horror_assets.json` pour préserver les références d'assets.
- Manifeste de build avec liste des fichiers, tailles et empreintes SHA-256.
- ZIP déterministe : ordre stable, horodatage fixe et compression reproductible à contenu identique.
- Écriture atomique de l'archive pour éviter de laisser un build partiel.
- Refus des liens symboliques, des chemins hors projet et des collisions de chemins insensibles à la casse.
- Tests de contenu, d'intégrité des empreintes, de reproductibilité, de scène absente et de liens symboliques.
- CI étendue à la compilation syntaxique du dossier tools.

### Correctif IA livré pendant la finalisation de la phase 2
- Un événement sonore encore actif ne réinitialise plus le timer de suspicion du monstre à chaque frame.
- L'IA peut passer de suspicion à recherche pendant la persistance du même bruit.

## Ce que ce build signifie (et ne signifie pas)

L'archive est un **bundle portable des données du projet** : scènes, assets et manifeste. Elle ne contient pas encore un runtime autonome, les bibliothèques natives embarquées, un installateur Windows ou un exécutable de jeu. Le profil `release` désigne le profil de packaging du bundle et ne doit pas être interprété comme une compilation optimisée du moteur.

## Reste à faire avant une sortie publique

1. Séparer le runtime de l'éditeur et garantir un démarrage sans Dear ImGui/outils.
2. Ajouter un lanceur de jeu autonome, la configuration runtime, les logs et la gestion des crashs.
3. Construire et tester des distributions Windows x64 sur machine propre, avec dépendances et ressources.
4. Ajouter vérification du bundle à l'extraction, signatures, SBOM et contrôle des licences.
5. Tests de migration/fuzzing des scènes, sanitizers C++, couverture et analyse statique.
6. Instrumentation draw calls, mémoire GPU et temps GPU ; benchmarks sur GPU intégrés et dédiés.
7. Tests visuels de référence, contrôleurs, audio, résolutions et matériel Windows réel.
8. Démo jouable complète, tutoriels, documentation utilisateur, notes de version et politique de support.
9. Définir la licence avant toute distribution publique.

## État honnête

Cette tranche fournit une première chaîne de packaging de données testée par CI. Elle ne termine pas à elle seule la Phase 3 et ne certifie pas le moteur sans bugs. Les validations manuelles GPU/Windows et la séparation runtime/éditeur sont des critères bloquants de sortie.
