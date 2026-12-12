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
from typing import TypeVar

from bujo.entrees.entree import Entree
from bujo.entrees.etats import EtatTache
from bujo.entrees.evenement import Evenement
from bujo.entrees.note import Note
from bujo.entrees.tache import Tache
from bujo.exceptions import DateInvalideError, EntreeIntrouvableError

logger = logging.getLogger(__name__)

#: Type d'entrée demandé à un filtre (Tache, Evenement, Note...).
E = TypeVar("E", bound=Entree)


def filtrer_par_type(entrees: list[Entree], classe: type[E]) -> list[E]:
    """Garde les entrées d'un type donné, dans leur ordre d'origine.

    Fonction partagée par le Daily Log et le Monthly Log.

    Args:
        entrees: Entrées à filtrer.
        classe: Classe voulue (une sous-classe d'``Entree``).

    Returns:
        Les entrées qui sont des instances de ``classe``.

    Raises:
        TypeError: Si ``classe`` n'est pas une sous-classe d'``Entree``.
    """
    if not isinstance(classe, type) or not issubclass(classe, Entree):
        logger.error("Filtre demandé sur un type qui n'est pas une entrée : %r", classe)
        raise TypeError(f"{classe!r} n'est pas un type d'entrée.")
    return [entree for entree in entrees if isinstance(entree, classe)]


def filtrer_a_faire(taches: list[Tache]) -> list[Tache]:
    """Garde les tâches encore à faire.

    On compare directement avec ``EtatTache.A_FAIRE`` : aucun ``if/elif`` sur
    les états, conformément à la machine à états pilotée par une table.

    Args:
        taches: Tâches à filtrer.

    Returns:
        Les tâches dont l'état est ``EtatTache.A_FAIRE``.
    """
    return [tache for tache in taches if tache.etat is EtatTache.A_FAIRE]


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

    # ------------------------------------------------------------------ filtres
    def entrees_de_type(self, classe: type[E]) -> list[E]:
        """Retourne les entrées du jour d'un type donné, dans l'ordre d'ajout.

        Args:
            classe: Classe voulue, par exemple ``Tache``.

        Returns:
            Les entrées du jour qui sont des instances de ``classe``.

        Raises:
            TypeError: Si ``classe`` n'est pas une sous-classe d'``Entree``.
        """
        return filtrer_par_type(self.entrees, classe)

    def taches(self) -> list[Tache]:
        """Retourne les tâches du jour, quel que soit leur état."""
        return self.entrees_de_type(Tache)

    def evenements(self) -> list[Evenement]:
        """Retourne les événements du jour."""
        return self.entrees_de_type(Evenement)

    def notes(self) -> list[Note]:
        """Retourne les notes du jour."""
        return self.entrees_de_type(Note)

    def taches_a_faire(self) -> list[Tache]:
        """Retourne les tâches du jour encore à faire (état ``A_FAIRE``)."""
        return filtrer_a_faire(self.taches())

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
