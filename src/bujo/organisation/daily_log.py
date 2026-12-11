"""Daily Log : la page d'un jour du Bullet Journal.

Le Daily Log se remplit au fil de la journée par des entrées courtes (tâches,
événements, notes). Les entrées sont rangées dans un dictionnaire indexé par
identifiant :

* accès, test de présence et suppression en O(1) grâce à l'identifiant ;
* depuis Python 3.7, un ``dict`` conserve l'ordre d'insertion, donc les
  entrées s'affichent dans l'ordre où elles ont été notées, comme sur papier.
"""

import logging
from collections.abc import Iterator
from datetime import date, datetime

from bujo.entrees.entree import Entree
from bujo.exceptions import DateInvalideError, EntreeIntrouvableError

logger = logging.getLogger(__name__)


class DailyLog:
    """Log d'une journée : un jour et les entrées qui y ont été notées.

    Attributes:
        date: Jour du log.
        entrees: Entrées du jour, dans l'ordre d'ajout.
    """

    def __init__(self, jour: date) -> None:
        """Crée un Daily Log vide.

        Args:
            jour: Jour du log.

        Raises:
            DateInvalideError: Si ``jour`` n'est pas une date (sans heure).
        """
        if not isinstance(jour, date) or isinstance(jour, datetime):
            logger.error("Daily Log créé avec une date invalide : %r", jour)
            raise DateInvalideError(f"Date de Daily Log invalide : {jour!r}.")
        self._date: date = jour
        self._entrees: dict[str, Entree] = {}

    @property
    def date(self) -> date:
        """Jour du log (lecture seule)."""
        return self._date

    @property
    def entrees(self) -> list[Entree]:
        """Entrées du jour dans l'ordre d'ajout (copie de la liste)."""
        return list(self._entrees.values())

    def ajouter(self, entree: Entree) -> None:
        """Ajoute une entrée au log.

        Args:
            entree: Entrée à ajouter ; sa date de log doit être le jour du log.

        Raises:
            DateInvalideError: Si l'entrée appartient à un autre jour.
            ValueError: Si une entrée de même identifiant est déjà présente.
        """
        if entree.date_log != self._date:
            logger.error(
                "Entrée du %s ajoutée au Daily Log du %s", entree.date_log, self._date
            )
            raise DateInvalideError(
                f"L'entrée est datée du {entree.date_log}, pas du {self._date}."
            )
        if entree.id in self._entrees:
            raise ValueError(f"L'entrée {entree.id} est déjà dans ce log.")
        self._entrees[entree.id] = entree
        logger.debug("Entrée %s ajoutée au Daily Log du %s", entree.id, self._date)

    def obtenir(self, entree_id: str) -> Entree:
        """Retourne l'entrée d'identifiant donné.

        Args:
            entree_id: Identifiant recherché.

        Returns:
            L'entrée correspondante.

        Raises:
            EntreeIntrouvableError: Si aucune entrée n'a cet identifiant.
        """
        try:
            return self._entrees[entree_id]
        except KeyError:
            raise EntreeIntrouvableError(entree_id) from None

    def retirer(self, entree_id: str) -> Entree:
        """Retire une entrée du log et la retourne.

        Args:
            entree_id: Identifiant de l'entrée à retirer.

        Returns:
            L'entrée retirée.

        Raises:
            EntreeIntrouvableError: Si aucune entrée n'a cet identifiant.
        """
        entree = self.obtenir(entree_id)
        del self._entrees[entree_id]
        logger.debug("Entrée %s retirée du Daily Log du %s", entree_id, self._date)
        return entree

    def __contains__(self, entree_id: object) -> bool:
        """Permet d'écrire ``identifiant in daily_log``.

        Args:
            entree_id: Identifiant testé.

        Returns:
            ``True`` si une entrée a cet identifiant.
        """
        return entree_id in self._entrees

    def __len__(self) -> int:
        """Retourne le nombre d'entrées du jour."""
        return len(self._entrees)

    def __iter__(self) -> Iterator[Entree]:
        """Parcourt les entrées dans l'ordre d'ajout."""
        return iter(list(self._entrees.values()))

    def __repr__(self) -> str:
        """Retourne une représentation utile au débogage."""
        return f"DailyLog({self._date.isoformat()}, {len(self)} entrée(s))"
