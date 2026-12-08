# Application Windows (.exe)

HORROR ENGINE peut être empaqueté en programme Windows avec Electron.

## Obtenir le .exe via GitHub

1. Ouvrir l'onglet **Actions** du dépôt.
2. Choisir **Build Windows EXE**, puis **Run workflow** (le workflow se lance aussi à chaque push sur `main`).
3. Une fois terminé, télécharger l'artefact **horror-engine-windows**.

Il contient :

- `HorrorEngine-Setup-<version>.exe` : installateur.
- `HorrorEngine-Portable-<version>.exe` : version portable sans installation.

## Compiler en local

Prérequis : Node.js 22 ou plus, sous Windows.

```powershell
npm install
npm run lint
npm run dist:win
```

Les fichiers sont créés dans le dossier `release/`.

## Tester la fenêtre sans installateur

```powershell
npm run electron:start
```

## Notes

- `vite.config.ts` utilise `base: "./"` pour que l'application se charge depuis un fichier local.
- Le fichier `index.html` charge des polices depuis Google Fonts : hors ligne, le navigateur utilise des polices de secours.
- Le build peut échouer sur des erreurs TypeScript ou de dépendances. Dans ce cas, consulter les logs de l'onglet Actions.
- Aucune icône personnalisée n'est définie : l'icône Electron par défaut est utilisée.
