# CLAUDE.md — mémoire du projet bujo

Projet d'école ING1 CY Tech : **bibliothèque** Python de Bullet Journal (pas une application).
Rendu : dépôt GitHub public `Ibrahim75cy/bujo`. Le sujet indique le 15/12/2026 minuit (p. 5) ET le
16/12 minuit (p. 1) → tout doit être TERMINÉ le **15/12 à midi**. Python 3.12 (local et CI).
Sujet officiel : `docs/sujet.pdf` (copie locale, ignorée par git). Planning : `PLAN.md`.

## Économie de crédits (IMPORTANT)
- Écrire chaque fichier en une fois, complet ; pas de retouches successives.
- Ne pas relire un fichier qu'on vient d'écrire ; ne pas parcourir tout le dépôt sans raison.
- Tests + flake8 + pydocstyle UNE fois à la fin de chaque bloc de travail.
- Pas de surveillance de CI en boucle : un seul `gh run list --limit 3` en fin de session.
- Récapitulatif final en 10 lignes max. Modèle conseillé : Sonnet.
- Une PR par personne et par session, mais 4 à 8 petits commits dedans.
- Niveau visé : niveaux 1 et 2 complets + niveau 3 (Future Log, index, collections, JSON, Markdown,
  recherche, couverture > 90 %). Code clair pour des 1re année : pas de sur-ingénierie.

## Équipe, propriété des modules et identités git
Chaque commit est attribué au propriétaire du module :
`git -c user.name="<NOM>" -c user.email="<EMAIL>" commit -m "..."`

| Personne | user.name | user.email | GitHub | Modules |
|---|---|---|---|---|
| Ibrahim | Ibrahim Fridjine | ibrahim.fridjine@gmail.com | Ibrahim75cy | structure, CI, `exceptions.py`, `journalisation.py`, `docs/`, README, CLAUDE.md, PLAN.md, `exemples/` |
| Yannis | Yannis Leroy | mistergameryl@gmail.com | Yannis1307 | `src/bujo/entrees/` (+ `tests/conftest.py`) et leurs tests |
| Nabil | Nabil Touat | Touatnabil2005@gmail.com | Nabl95 | `organisation/`, `persistance/`, `affichage/` et leurs tests |

## Règles git
- **Jamais** de ligne `Co-Authored-By: Claude` dans les commits (choix de l'équipe).
- Ne jamais modifier les dates de commit (pas de `--date` / `GIT_AUTHOR_DATE`).
- Messages en français : `type(portée): message` (feat, test, fix, refactor, docs, ci, build, chore).
- Commiter après chaque étape logique (code → tests → suite), chaque commit laisse les tests verts.
  Pas de « update » / « wip ».
- Une branche par personne et par session (`yannis/session-2`), push, `gh pr create`, puis
  `gh pr merge --merge --delete-branch` une fois la CI verte.
- Jamais de secret, jeton ou `.env` commité.

## Domaine
- Entrées : Tâche `•` (avec état), Événement `○` (date + heure optionnelle), Note `–`.
- États : À FAIRE `•`, TERMINÉE `×`, MIGRÉE `>`, PLANIFIÉE `<`, ABANDONNÉE (nom barré `~~nom~~`).
- Signifiants (sur toute entrée) : PRIORITÉ `*`, IDÉE `!`.
- Organisation : Daily Log, Monthly Log, Future Log (mois à venir), Index, Collections.
- Identifiant unique uuid4 (str) obligatoire ; la recherche par nom n'est qu'une facilité.
- Migrer/planifier une note ou un événement → `MigrationInterditeError`.

## Choix de conception originaux (à mettre en valeur)
1. **Machine à états pilotée par une table** (`entrees/etats.py`) : enums `EtatTache` (avec
   `symbole`) et `Action` ; `TRANSITIONS: dict[tuple[EtatTache, Action], EtatTache]` contient
   seulement les 4 transitions depuis A_FAIRE ; `transition(etat, action)` lève
   `TransitionInterditeError` sinon. AUCUN if/elif sur les états ailleurs.
   `diagramme_mermaid()` génère le `stateDiagram-v2` depuis la table (README + Sphinx).
   Test paramétré 5 états × 4 actions = 20 cas.
2. **Fatigue de migration** : migrer crée une NOUVELLE `Tache` (nouvel id, `origine_id` → ancienne),
   l'ancienne passe à MIGREE. `Journal.historique_migrations(id)` remonte la chaîne (plus ancienne →
   plus récente), s'arrête proprement si un maillon a été supprimé. `Journal(max_migrations=3)` :
   si la chaîne a déjà atteint le seuil, migrer lève `MigrationFatigueError`
   (« migrée 3 fois : abandonnez-la ou planifiez-la »). Planifier fonctionne pareil (ancienne →
   PLANIFIEE, nouvelle dans le MonthlyLog visé) mais seules les MIGREE comptent. Logique isolée dans
   `entrees/migration.py` (Yannis) : `compter_migrations(chaine)`, `verifier_fatigue(chaine, seuil)` ;
   `Journal.migrer` (Nabil) l'appelle. Justification : Ryder Carroll, réécrire une tâche force à se
   demander si elle vaut encore la peine.

## Architecture (src layout)
```
src/bujo/__init__.py          API publique
src/bujo/exceptions.py        BujoError + EntreeIntrouvableError, NomVideError, DateInvalideError,
                              TransitionInterditeError, MigrationInterditeError, MigrationFatigueError
src/bujo/journalisation.py    configurer_logs(dossier="logs") → debug.log (DEBUG+), erreurs.log (ERROR+)
                              fermer_logs() ; la lib n'émet que via logging.getLogger(__name__)
src/bujo/entrees/             entree.py (ABC), tache.py, evenement.py, note.py, etats.py,
                              signifiants.py, migration.py
src/bujo/organisation/        daily_log.py, monthly_log.py, collection.py, journal.py
src/bujo/persistance/         json_store.py (JSON seulement, validation, écriture atomique os.replace)
src/bujo/affichage/           rapid_logging.py, markdown.py
tests/                        un fichier par module, fixtures dans conftest.py
docs/                         Sphinx (autodoc, napoleon, sphinxcontrib-mermaid), page « Choix de conception »
exemples/demo.py              scénario complet → logs/debug.log et logs/erreurs.log (COMMITÉS)
```
API déjà en place :
- `Entree(nom, description="", date_log=None, signifiants=None, *, entree_id=None,
  date_creation=None)` : propriétés `id`, `nom` (setter validé), `description`, `date_creation`,
  `date_log`, `signifiants` (frozenset) ; `ajouter_signifiant`, `retirer_signifiant`,
  `a_signifiant` ; abstraites `symbole()` et `to_dict()` ; helper `_dict_base()`.
- `DailyLog(jour)` : `ajouter`, `retirer(id)`, `obtenir(id)`, `entrees`, `in`, `len`, itération.
- `MonthlyLog(annee, mois)` : `ajouter/retirer/obtenir` (entrées du mois), `jour(d)` (crée le
  DailyLog), `jours`, `toutes_les_entrees()`, `contient(d)`, `mois_suivant()`.

## Exigences techniques (notées)
- POO : ABC `Entree`, héritage, polymorphisme (`symbole()`, `to_dict()`), encapsulation (attributs
  `_protégés` + `@property`, l'état d'une tâche ne se modifie que via ses méthodes).
- Type hints partout. PEP 8 (flake8, 100 colonnes). Docstrings Google en français PARTOUT
  (modules, classes, fonctions, méthodes, `__init__`, tests compris : `.pydocstyle` inclut tests/).
- Exceptions personnalisées utilisées et testées. Logging : actions du Journal en INFO, erreurs en
  ERROR, un `logger = logging.getLogger(__name__)` par module.
- Tests pytest approfondis (cycle de vie, migration, cas d'erreur), couverture > 90 % imposée en CI.
- CI (`.github/workflows/ci.yml`) : flake8, pydocstyle, pytest --cov-fail-under=90.
- Commandes locales (Windows) : `.venv/Scripts/python -m flake8 src tests`,
  `.venv/Scripts/python -m pydocstyle src tests`, `.venv/Scripts/python -m pytest --cov=bujo`.

## Notes pratiques (session 1)
- `gh` est installé dans `C:\Program Files\GitHub CLI` (ajouter au PATH dans Git Bash :
  `export PATH="$PATH:/c/Program Files/GitHub CLI"`). Le jeton a le scope `workflow`.
- Les PR ne déclenchent la CI que parce que `ci.yml` est sur `main` (c'est fait depuis la PR #1).

## Déroulement des sessions (décidé le 11/12)
- Tout se fait sur le PC d'Ibrahim, dans Claude Code, avec les commits au nom du propriétaire du module.
- Une session = UNE personne. L'utilisateur dit par ex. « Session 2, partie de Yannis » : ne faire
  QUE la partie de cette personne (sa branche, ses commits, sa PR), puis s'arrêter.
- Les sessions des différentes personnes ont lieu à des moments différents de la journée
  (ex. Yannis le matin, Nabil l'après-midi, Ibrahim relit et merge le soir) : ne jamais enchaîner
  les trois dans la même session.
- Ibrahim pilote TOUTES les sessions, pour toute l'équipe (même s'il est seul devant le PC).
  Yannis et Nabil relisent leurs PR sur GitHub pour pouvoir expliquer leur code (exigé par le sujet).
- Suivre le « Planning horaire » de PLAN.md.
- Les dates de commit sont toujours les vraies : jamais d'antidatage, jamais de réécriture
  d'historique.
- PR : ouverte en fin de session, relue (commentaire) puis mergée par la session suivante une fois
  la CI verte ; les sessions du soir d'Ibrahim mergent leur propre PR après CI verte.
