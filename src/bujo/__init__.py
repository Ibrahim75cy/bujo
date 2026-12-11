"""bujo : bibliothèque Python de Bullet Journal.

Ce package expose l'API publique de la bibliothèque. La bibliothèque ne configure
pas elle-même la journalisation : elle émet des messages via le module ``logging``
et l'application cliente choisit où les écrire (voir
:func:`bujo.journalisation.configurer_logs`).
"""

import logging

from bujo.exceptions import (
    BujoError,
    DateInvalideError,
    EntreeIntrouvableError,
    MigrationFatigueError,
    MigrationInterditeError,
    NomVideError,
    TransitionInterditeError,
)
from bujo.journalisation import configurer_logs, fermer_logs

# Bonne pratique pour une bibliothèque : un NullHandler évite l'avertissement
# « No handlers could be found » si l'application ne configure aucun log.
logging.getLogger(__name__).addHandler(logging.NullHandler())

__version__ = "0.1.0"

__all__ = [
    "BujoError",
    "DateInvalideError",
    "EntreeIntrouvableError",
    "MigrationFatigueError",
    "MigrationInterditeError",
    "NomVideError",
    "TransitionInterditeError",
    "configurer_logs",
    "fermer_logs",
]
