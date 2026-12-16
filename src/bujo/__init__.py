"""bujo : bibliothèque Python de Bullet Journal.

Ce package expose l'API publique de la bibliothèque : les entrées (tâches,
événements, notes), leurs états et signifiants, l'organisation en Daily Log et
Monthly Log, le Future Log, le Journal et ses collections, la sauvegarde JSON, les rendus texte
(rapid logging) et Markdown, les exceptions et la configuration des logs. Tout ce qui est
listé dans ``__all__`` s'importe directement depuis ``bujo``::

    from bujo import Journal, sauvegarder, rendu_jour

La bibliothèque ne configure pas elle-même la journalisation : elle émet des
messages via le module ``logging`` et l'application cliente choisit où les
écrire (voir :func:`bujo.journalisation.configurer_logs`).
"""

import logging

from bujo.affichage.markdown import markdown_future_log, markdown_jour, markdown_mois
from bujo.affichage.rapid_logging import rendu_future_log, rendu_jour, rendu_mois
from bujo.entrees import (
    Action,
    Entree,
    EtatTache,
    Evenement,
    Note,
    Signifiant,
    Tache,
    diagramme_mermaid,
    entree_depuis_dict,
)
from bujo.exceptions import (
    BujoError,
    DateInvalideError,
    EntreeIntrouvableError,
    MigrationFatigueError,
    MigrationInterditeError,
    NomVideError,
    PasUneTacheError,
    TransitionInterditeError,
)
from bujo.journalisation import configurer_logs, fermer_logs
from bujo.organisation.collection import Collection
from bujo.organisation.daily_log import DailyLog
from bujo.organisation.future_log import FutureLog
from bujo.organisation.journal import Journal
from bujo.organisation.monthly_log import MonthlyLog
from bujo.persistance.json_store import charger, sauvegarder

# Bonne pratique pour une bibliothèque : un NullHandler évite l'avertissement
# « No handlers could be found » si l'application ne configure aucun log.
logging.getLogger(__name__).addHandler(logging.NullHandler())

__version__ = "1.0.0"

__all__ = [
    # Entrées
    "Action",
    "Entree",
    "EtatTache",
    "Evenement",
    "Note",
    "Signifiant",
    "Tache",
    "diagramme_mermaid",
    "entree_depuis_dict",
    # Organisation
    "Collection",
    "DailyLog",
    "FutureLog",
    "Journal",
    "MonthlyLog",
    # Persistance
    "charger",
    "sauvegarder",
    # Affichage
    "markdown_future_log",
    "markdown_jour",
    "markdown_mois",
    "rendu_future_log",
    "rendu_jour",
    "rendu_mois",
    # Exceptions
    "BujoError",
    "DateInvalideError",
    "EntreeIntrouvableError",
    "MigrationFatigueError",
    "MigrationInterditeError",
    "NomVideError",
    "PasUneTacheError",
    "TransitionInterditeError",
    # Journalisation
    "configurer_logs",
    "fermer_logs",
]
