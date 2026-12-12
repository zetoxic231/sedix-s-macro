# Sedix Macro en application Windows (.exe, sans Python)

Un `.exe` doit être construit sur Windows. Deux méthodes, au choix :

## Méthode A - sur ton PC (2 minutes)
1. Installe Python 3.9+ depuis python.org (coche **Add python.exe to PATH**). C'est nécessaire une seule fois, pour construire l'exe.
2. Garde ensemble : `sedix_macro.py`, `sedix_license.py`, `build_windows.bat`, les dossiers `assets/` et `macros/`.
3. Double-clique **`build_windows.bat`**.
4. Récupère **`dist\SedixMacro.exe`**. Il marche ensuite sur n'importe quel PC Windows, sans Python.

## Méthode B - sans rien installer (GitHub)
1. Crée un dépôt GitHub et envoie-y tout le dossier (avec `.github/workflows/`).
2. Onglet **Actions** > **Build Sedix Macro** > **Run workflow**.
3. Télécharge `SedixMacro-windows` (contient `SedixMacro.exe`) dans les « Artifacts » de l'exécution.

## Utilisation de l'exe
- Mets `SedixMacro.exe` dans un dossier à toi (pas dans Program Files). Au 1er lancement il crée à côté de lui `macros/` (tes combos et builds) et `assets/` (le fond : remplace `background.jpg` par ton image).
- Tes macros et réglages sont enregistrés dans `%APPDATA%\SedixMacro\sedix_config.json` (tape ça dans la barre d'adresse de l'Explorateur). Cet emplacement ne change pas, même si tu déplaces l'exe. La page **Tools** affiche le chemin exact et un bouton pour ouvrir le dossier.
- Un `sedix_config.json` placé à côté de l'exe par une ancienne version est repris automatiquement une fois.
- Pour mettre à jour : remplace seulement l'exe, tes dossiers et ta configuration sont conservés.

## À savoir
- **Antivirus / SmartScreen** : les exe PyInstaller qui écoutent le clavier et la souris sont souvent signalés à tort. Si Windows bloque : « Informations complémentaires » > « Exécuter quand même », ou ajoute une exception. Construis l'exe toi-même (méthodes A/B) plutôt que de télécharger un exe de quelqu'un d'autre.
- Le démarrage de l'exe « un seul fichier » prend 2 à 5 s (il se décompresse). Pour un démarrage plus rapide, remplace `--onefile` par `--onedir` dans le .bat : tu obtiens un dossier à copier en entier.
- Lance Sedix Macro comme Roblox (pas « en administrateur » si Roblox ne l'est pas), sinon les raccourcis globaux peuvent ne pas fonctionner.
- Comme avant : les macros ne simulent que des touches et des clics ; elles peuvent mener à un ban si le jeu l'interdit.

## Clés de licence (optionnel)
Voir `LISEZMOI-licences.md` : sans clé publique dans `assets/`, l'application reste libre d'accès. N'envoie JAMAIS ta clé privée (`~/SedixKeys/`) sur GitHub.
