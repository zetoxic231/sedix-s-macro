# Système de clés de Sedix Macro

## Comment ça marche
- **Toi (le fournisseur)** tu as une clé **privée** : elle sert à signer les clés de licence. Tu la gardes secrète.
- **L'application** contient seulement la clé **publique** : elle peut vérifier qu'une clé est authentique, mais personne ne peut en fabriquer sans ta clé privée.
- Sans clé valide, l'appli est **verrouillée** : macros, combos, boucle, spam M1 et lecture du Recorder ne font rien. Seule la page **License** reste accessible.
- Tant que `assets/license_public.key` n'existe pas, le système est **désactivé** et l'appli est libre (c'est l'état actuel du kit).

## Mise en route (une seule fois)
1. Dans le dossier du projet : `python sedix_keygen.py init`
   - clé **privée** créée dans `~/SedixKeys/sedix_private.key` (dossier utilisateur, HORS du projet) : **sauvegarde-la** (clé USB). Si tu la perds, tu ne peux plus créer de clés ; si elle fuite, n'importe qui peut en créer.
   - clé **publique** créée dans `assets/license_public.key`.
2. **Reconstruis l'exe** (`build_windows.bat` ou GitHub, voir `LISEZMOI-exe.md`). Le système de clés est alors actif.

## Créer des clés (menu : `python sedix_keygen.py`, ou en ligne de commande)
```
python sedix_keygen.py new --name "Jean" --tier pro --days 30
python sedix_keygen.py new --name "Marie" --tier vip --lifetime --count 5
python sedix_keygen.py new --name "Paul" --tier pro --until 2027-06-30
python sedix_keygen.py new --name "Léa" --tier pro --days 90 --hwid A1B2-C3D4-E5F6
python sedix_keygen.py list                 # toutes les clés émises (aussi dans ~/SedixKeys/issued_keys.csv)
python sedix_keygen.py verify SDX1-...      # contrôle une clé
python sedix_keygen.py revoke <id ou clé>   # la refuse dans les prochaines versions
```
- Niveaux : `trial`, `pro`, `vip` (affichés dans l'appli ; tu décides ce que chacun donne).
- Une clé fait ~127 caractères (`SDX1-...`) : envoie-la par message ou en fichier texte (`.key`, `.txt`).
- **Clé liée à un PC** : l'acheteur ouvre la page **License**, clique **COPY** (Machine ID) et te l'envoie ; tu crées la clé avec `--hwid`. Elle ne marchera que sur ce PC. Sans `--hwid`, la clé marche sur n'importe quel PC (et peut donc être partagée).

## Côté acheteur
Lancer l'exe → page **License** → **PASTE KEY** (ou coller dans la case puis **ACTIVATE**, ou **LOAD KEY FILE**). La clé est conservée dans `%APPDATA%\SedixMacro\license.key`. L'expiration est revérifiée chaque minute.

## Limites (à connaître)
- Les signatures empêchent de **fabriquer** des clés. Elles n'empêchent pas quelqu'un de très motivé de **modifier le programme** pour retirer le contrôle (c'est vrai de tout programme Python/exe). Pour une vraie protection : activation en ligne avec un serveur (non inclus).
- La date vient de l'horloge du PC : reculer l'horloge peut prolonger une clé.
- Une révocation ne touche que les versions de l'appli reconstruites **après** `revoke` (la liste est embarquée dans l'exe).
- Ne mets jamais `~/SedixKeys/` sur GitHub ; le `.gitignore` fourni bloque les fichiers `.key` sauf la clé publique.
