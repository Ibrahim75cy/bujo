"""Fatigue de migration : limiter le nombre de fois qu'une tâche est reportée.

Dans la méthode Bullet Journal, Ryder Carroll insiste sur un point : migrer une
tâche, c'est la **réécrire à la main** dans le log suivant. Cet effort est voulu,
il force à se demander si la tâche vaut encore la peine. Une tâche reportée
encore et encore est souvent une tâche qu'on n'a pas vraiment l'intention de
faire.

La bibliothèque reproduit cette idée : chaque migration crée une nouvelle tâche
qui garde un lien (``origine_id``) vers l'ancienne, ce qui forme une *chaîne de
migrations*. Ce module compte les migrations de cette chaîne et refuse d'en
ajouter une de plus quand un seuil est atteint : l'utilisateur doit alors
abandonner la tâche ou la planifier. Les planifications (vers le Future Log) ne
comptent pas, car elles correspondent à une décision réfléchie et non à un
simple report.

Ces fonctions ne connaissent que des listes de tâches : c'est le ``Journal`` qui
reconstruit la chaîne et les appelle avant de migrer.
"""

import logging

from bujo.entrees.etats import EtatTache
from bujo.entrees.tache import Tache
from bujo.exceptions import MigrationFatigueError

logger = logging.getLogger(__name__)


def compter_migrations(chaine: list[Tache]) -> int:
    """Compte les tâches migrées dans une chaîne de migrations.

    Seules les tâches à l'état ``MIGREE`` comptent ; les tâches planifiées,
    terminées, abandonnées ou à faire sont ignorées.

    Args:
        chaine: Tâches de la chaîne, de la plus ancienne à la plus récente.

    Returns:
        Le nombre de tâches à l'état ``MIGREE``.
    """
    return sum(1 for tache in chaine if tache.etat is EtatTache.MIGREE)


def verifier_fatigue(chaine: list[Tache], seuil: int) -> None:
    """Vérifie qu'une nouvelle migration est encore autorisée.

    Args:
        chaine: Tâches de la chaîne, de la plus ancienne à la plus récente ;
            la dernière est celle qu'on veut migrer.
        seuil: Nombre maximal de migrations autorisées (au moins 1).

    Raises:
        ValueError: Si ``seuil`` est inférieur à 1.
        MigrationFatigueError: Si la chaîne compte déjà ``seuil`` migrations
            ou plus.
    """
    if seuil < 1:
        raise ValueError(f"Le seuil de migrations doit être au moins 1 (reçu : {seuil}).")
    nb_migrations = compter_migrations(chaine)
    if nb_migrations >= seuil:
        derniere = chaine[-1]
        logger.error("Fatigue de migration : tâche %s migrée %d fois.", derniere.id, nb_migrations)
        raise MigrationFatigueError(derniere.id, nb_migrations)
