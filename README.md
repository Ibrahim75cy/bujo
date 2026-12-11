# bujo — bibliothèque Python de Bullet Journal

Projet ING1 (CY Tech) : une **bibliothèque** Python pour gérer un Bullet Journal
(tâches, événements, notes, Daily/Monthly/Future Log, migration, signifiants).

> Projet en cours de développement : ce README sera complété au fil des sessions.

## Installation rapide

```bash
conda env create -f environment.yml
conda activate bujo
```

ou, sans Anaconda :

```bash
python -m venv .venv
.venv/bin/pip install -r requirements.txt   # Windows : .venv\Scripts\pip
.venv/bin/pip install -e .
```

## Lancer les vérifications

```bash
flake8 src tests
pydocstyle src tests
pytest --cov=bujo
```

## Équipe

- Ibrahim Fridjine : structure, CI, exceptions, journalisation, documentation
- Yannis Leroy : modèle des entrées (`src/bujo/entrees/`)
- Nabil Touat : organisation, persistance, affichage
