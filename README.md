# bujo — bibliothèque Python de Bullet Journal

Projet ING1 (CY Tech) : une **bibliothèque** Python (et non une application) pour tenir un
Bullet Journal selon la méthode de Ryder Carroll : tâches, événements et notes, signifiants,
Daily Log, Monthly Log, Future Log, index, collections personnalisées, migration des tâches,
sauvegarde JSON et rendus texte ou Markdown.

La bibliothèque n'utilise que la bibliothèque standard de Python 3.12. Les outils de
développement (pytest, flake8, pydocstyle, Sphinx) sont listés dans `requirements.txt`.

## Installation

Avec Anaconda / Miniconda :

```bash
conda env create -f environment.yml
conda activate bujo
```

Sans Anaconda, avec un environnement virtuel et pip :

```bash
python -m venv .venv
.venv/bin/pip install -r requirements.txt   # Windows : .venv\Scripts\pip
.venv/bin/pip install -e .
```

## Exemple d'utilisation

Toute l'API publique s'importe directement depuis `bujo` :

```python
from datetime import date, time

from bujo import (
    FutureLog, Journal, MigrationFatigueError, Signifiant, charger, configurer_logs,
    markdown_mois, rendu_future_log, rendu_jour, sauvegarder,
)

configurer_logs("logs")                      # logs/debug.log et logs/erreurs.log
journal = Journal(max_migrations=3)
jour = date(2026, 12, 14)

rapport = journal.ajouter_tache("Rendre le rapport", jour=jour,
                                signifiants=[Signifiant.PRIORITE])
sport = journal.ajouter_tache("Aller courir", jour=jour)
journal.ajouter_evenement("Soutenance", jour, time(14, 30))
journal.ajouter_note("Lire The Bullet Journal Method", jour=jour,
                     signifiants=[Signifiant.IDEE])

journal.terminer(rapport.id)                 # *× Rendre le rapport
copie = journal.migrer(sport.id, date(2026, 12, 15))   # nouvelle tâche, l'ancienne devient >
journal.planifier(copie.id, 2027, 2)         # Future Log : la tâche part en février 2027

print(rendu_jour(journal.daily_log(jour)))   # rendu « rapid logging »
print(rendu_future_log(FutureLog(journal, 2027, 1)))   # les 6 mois à venir
for entree in journal.rechercher(signifiant=Signifiant.PRIORITE):
    print(entree)

journal.creer_collection("Livres à lire")
journal.ajouter_a_collection("Livres à lire", journal.rechercher(mot_cle="Bullet")[0].id)
print(journal.index())                       # mois, jours et collections non vides

markdown_mois(journal.monthly_log(2026, 12), "decembre.md")
sauvegarder(journal, "journal.json")
relu = charger("journal.json")
```

Un scénario complet et commenté (migrations jusqu'à la fatigue, erreurs volontaires attrapées,
collection, exports, rechargement JSON) se trouve dans [`exemples/demo.py`](exemples/demo.py).
Il se lance depuis la racine du dépôt :

```bash
python exemples/demo.py
```

Il écrit ses logs dans `logs/debug.log` (tous les niveaux) et `logs/erreurs.log` (erreurs
seulement) — les deux fichiers fournis avec le rendu — et ses fichiers produits dans
`exemples/sortie/` (ignoré par git).

### Symboles (rapid logging)

| Entrée / état | Symbole | Signifiant | Symbole |
|---|---|---|---|
| Tâche à faire | `•` | Priorité | `*` |
| Tâche terminée | `×` | Idée / inspiration | `!` |
| Tâche migrée | `>` | | |
| Tâche planifiée (Future Log) | `<` | | |
| Tâche abandonnée | nom barré `~~nom~~` | | |
| Événement | `○` | | |
| Note | `–` | | |

## Tests, qualité et documentation

```bash
pytest --cov=bujo --cov-report=term-missing   # couverture minimale imposée : 90 %
flake8 src tests                              # PEP 8, lignes de 100 colonnes
pydocstyle src tests                          # docstrings Google, en français
sphinx-build -W -b html docs docs/_build/html # documentation, ouvrir docs/_build/html/index.html
```

La CI GitHub Actions (`.github/workflows/ci.yml`) exécute ces quatre vérifications à chaque
push et à chaque pull request.

## Structure du projet

```
src/bujo/
├── __init__.py            API publique (__all__)
├── exceptions.py          BujoError et ses sous-classes
├── journalisation.py      configurer_logs() / fermer_logs()
├── entrees/               modèle des entrées
│   ├── entree.py          classe abstraite Entree (id uuid4, nom, signifiants…)
│   ├── tache.py, evenement.py, note.py
│   ├── etats.py           EtatTache, Action, table TRANSITIONS, diagramme_mermaid()
│   ├── signifiants.py     Signifiant (PRIORITE, IDEE)
│   ├── migration.py       compter_migrations(), verifier_fatigue()
│   └── serialisation.py   entree_depuis_dict()
├── organisation/
│   ├── daily_log.py, monthly_log.py
│   ├── collection.py      collections personnalisées
│   └── journal.py         Journal : façade (ajout, cycle de vie, migration, recherche, index)
├── persistance/
│   └── json_store.py      sauvegarder() / charger() en JSON
└── affichage/
    ├── rapid_logging.py   rendu texte
    └── markdown.py        export Markdown
tests/                     un fichier de tests par module (pytest), fixtures dans conftest.py
docs/                      documentation Sphinx (autodoc, napoleon, mermaid)
exemples/demo.py           scénario de démonstration
logs/                      debug.log et erreurs.log produits par la démonstration
```

## Machine à états d'une tâche

Diagramme produit par `bujo.diagramme_mermaid()` à partir de la table des transitions :

```mermaid
stateDiagram-v2
    [*] --> A_FAIRE
    A_FAIRE --> TERMINEE : terminer
    A_FAIRE --> MIGREE : migrer
    A_FAIRE --> PLANIFIEE : planifier
    A_FAIRE --> ABANDONNEE : abandonner
    TERMINEE --> [*]
    MIGREE --> [*]
    PLANIFIEE --> [*]
    ABANDONNEE --> [*]
```

## Choix de conception

- **Machine à états pilotée par une table.** Les transitions autorisées sont des données :
  `TRANSITIONS: dict[tuple[EtatTache, Action], EtatTache]` dans `entrees/etats.py`. La fonction
  `transition()` consulte la table et lève `TransitionInterditeError` pour tout couple absent ;
  il n'y a aucun `if/elif` sur les états ailleurs dans le code. Ajouter un état revient à ajouter
  une ligne, le diagramme ci-dessus est généré depuis la même table (il ne peut donc pas être
  faux), et un test paramétré vérifie les 5 états × 4 actions = 20 cas.
- **Fatigue de migration.** Migrer ne déplace pas la tâche : cela crée une *nouvelle* tâche
  (nouvel identifiant, `origine_id` vers l'ancienne) et l'ancienne passe à l'état MIGRÉE, comme
  quand on recopie une tâche à la main. `Journal.historique_migrations()` remonte la chaîne.
  Avec `Journal(max_migrations=3)`, une tâche déjà migrée 3 fois lève `MigrationFatigueError` :
  comme le conseille Ryder Carroll, une tâche qu'on repousse sans cesse doit être abandonnée ou
  planifiée plus tard. Les planifications (Future Log) ne comptent pas comme des migrations.
- **Identifiants uuid4.** Chaque entrée a un identifiant unique (`str`) qui ne dépend ni du nom
  ni de la date : deux tâches peuvent porter le même nom, et l'identifiant reste stable après
  une sauvegarde puis un rechargement. La recherche par nom n'est qu'une facilité.
- **Dictionnaires pour ranger les entrées.** Logs et Journal stockent les entrées dans des
  `dict` indexés par identifiant : accès, suppression et test d'appartenance en temps constant,
  sans doublon possible, et l'ordre d'insertion est conservé pour l'affichage.
- **JSON plutôt que pickle.** Le fichier est lisible et modifiable par un humain, indépendant de
  la version de Python, et surtout charger un pickle peut exécuter du code arbitraire : un
  fichier de journal ne doit jamais pouvoir faire ça. Au chargement, chaque champ est validé et
  un fichier incomplet ou corrompu lève une `BujoError` claire.
- **Écriture atomique.** La sauvegarde écrit d'abord un fichier temporaire dans le même dossier
  puis le met à la place de l'ancien avec `os.replace` : en cas de coupure, on garde soit
  l'ancien fichier, soit le nouveau, jamais un fichier à moitié écrit.
- **Droits `0o600`.** Un journal est personnel : le fichier sauvegardé n'est lisible et
  modifiable que par son propriétaire (sous Windows, seul le caractère lecture seule est géré).
- **Exceptions et logs.** Toutes les erreurs de la bibliothèque héritent de `BujoError`. Chaque
  module a son `logger = logging.getLogger(__name__)` ; la bibliothèque n'écrit jamais elle-même
  de fichier de log, c'est l'application qui appelle `configurer_logs()`.

La page « Choix de conception » de la documentation Sphinx détaille ces points.

## Répartition du travail

| Membre | Rôle et modules |
|---|---|
| Ibrahim Fridjine | structure du dépôt, CI, `exceptions.py`, `journalisation.py`, API publique (`__init__.py`), documentation Sphinx, `exemples/demo.py`, README, relecture et merge des PR |
| Yannis Leroy | modèle des entrées (`src/bujo/entrees/` : `Entree`, `Tache`, `Evenement`, `Note`, signifiants, machine à états, fatigue de migration, sérialisation) et leurs tests |
| Nabil Touat | organisation (`DailyLog`, `MonthlyLog`, `Journal`, collections, index, recherche), persistance JSON, affichage texte et Markdown, et leurs tests |

Chaque membre a travaillé sur sa propre branche ; tout le code est entré dans `main` par
pull request, après passage de la CI.
