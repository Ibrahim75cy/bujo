# bujo : une bibliothèque Python de Bullet Journal

Projet de Python de première année d'ING (CY Tech), réalisé par Ibrahim Fridjine, Yannis Leroy
et Nabil Touat.

`bujo` est une bibliothèque qui permet de tenir un Bullet Journal selon la méthode de Ryder
Carroll. On y trouve des tâches, des événements et des notes, des Daily Logs et des Monthly Logs,
un Future Log, un index et des collections. Les tâches non faites peuvent être migrées, et le
journal se sauvegarde en JSON et s'exporte en texte ou en Markdown.

Nous avons traité les trois niveaux du sujet. La bibliothèque n'utilise que la bibliothèque
standard de Python 3.12.

## Installation

Avec Anaconda :

```bash
conda env create -f environment.yml
conda activate bujo
```

Ou avec un environnement virtuel :

```bash
python -m venv .venv
.venv/bin/pip install -r requirements.txt   # sous Windows : .venv\Scripts\pip
.venv/bin/pip install -e .
```

## Utilisation

```python
from datetime import date, time

from bujo import FutureLog, Journal, Signifiant, rendu_future_log, rendu_jour, sauvegarder

journal = Journal()
jour = date(2026, 12, 14)

rapport = journal.ajouter_tache("Rendre le rapport", "Projet Python", jour=jour,
                                signifiants=[Signifiant.PRIORITE])
sport = journal.ajouter_tache("Aller courir", jour=jour)
journal.ajouter_evenement("Soutenance", jour, time(14, 30))
journal.ajouter_note("Lire The Bullet Journal Method", jour=jour)

journal.terminer(rapport.id)
copie = journal.migrer(sport.id, date(2026, 12, 15))   # reportée au lendemain
journal.planifier(copie.id, 2027, 2)                    # puis repoussée en février

print(rendu_jour(journal.daily_log(jour)))
print(rendu_future_log(FutureLog(journal, 2027, 1)))
sauvegarder(journal, "journal.json")
```

Ce qui affiche la page du jour avec les symboles du Bullet Journal :

```
Lundi 14 décembre 2026
*× Rendre le rapport
> Aller courir
○ 14:30 Soutenance
– Lire The Bullet Journal Method
```

Le script [`exemples/demo.py`](exemples/demo.py) montre tout le reste : recherche, collections,
index, export Markdown, rechargement JSON et gestion des erreurs. Il se lance avec
`python exemples/demo.py` et produit les deux fichiers de logs du dépôt : `logs/debug.log` et
`logs/erreurs.log`.

Sous Windows, si la console affiche une erreur d'encodage sur les symboles (`•`, `○`…),
lancez Python avec `python -X utf8`.

## Tests et vérifications

```bash
pytest --cov=bujo          # tests unitaires, la couverture doit dépasser 90 %
flake8 src tests           # PEP 8
pydocstyle src tests       # présence des docstrings
sphinx-build -W -b html docs docs/_build/html   # documentation
```

La CI GitHub Actions lance ces vérifications à chaque push. Aujourd'hui la couverture est de
100 %.

## Organisation du code

- `src/bujo/entrees/` : les entrées. `Entree` est une classe abstraite, et `Tache`,
  `Evenement` et `Note` en héritent.
- `src/bujo/organisation/` : `DailyLog`, `MonthlyLog`, `FutureLog`, les collections et la
  classe `Journal`, qui est le point d'entrée principal.
- `src/bujo/persistance/` : sauvegarde et chargement en JSON.
- `src/bujo/affichage/` : rendu texte et export Markdown.
- `exceptions.py` et `journalisation.py` : nos exceptions et la configuration des logs.

La documentation complète de l'API se génère avec Sphinx (dossier `docs/`).

## Nos choix

**Les états d'une tâche sont dans une table.** Plutôt que d'écrire des `if` partout, nous
avons mis les transitions autorisées dans un dictionnaire. Toute transition absente de la
table lève `TransitionInterditeError`, par exemple quand on veut terminer une tâche
abandonnée. Le diagramme ci-dessous est généré à partir de cette table, et un test vérifie
qu'il reste identique :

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

**Une limite au nombre de migrations.** Comme sur papier, migrer une tâche la recopie : une
nouvelle tâche est créée et l'ancienne passe à l'état « migrée ». Au bout de 3 migrations,
la bibliothèque refuse d'en faire une de plus. Ryder Carroll conseille en effet d'abandonner
ou de planifier une tâche qu'on repousse sans arrêt.

**Un identifiant unique par entrée.** Deux tâches peuvent avoir le même nom, donc chaque
entrée a un identifiant `uuid4`, qui reste le même après une sauvegarde et un rechargement.

**JSON plutôt que pickle.** Charger un fichier pickle peut exécuter du code, ce qui est
dangereux pour un journal personnel. Le JSON est vérifié à la lecture. Il est écrit d'abord
dans un fichier temporaire, pour ne jamais laisser un fichier à moitié écrit, et seul son
propriétaire peut le lire.

## Répartition du travail

| Membre | Partie |
|---|---|
| Ibrahim Fridjine | structure du projet, CI, exceptions, logs, documentation, démo, relecture des PR |
| Yannis Leroy | les entrées (tâches, événements, notes, états, migrations) et leurs tests |
| Nabil Touat | le journal (logs, collections, index, recherche), la sauvegarde JSON, l'affichage et leurs tests |

Chacun a travaillé sur sa branche, et tout le code est arrivé sur `main` par pull request
après passage de la CI.
