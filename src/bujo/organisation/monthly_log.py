"""Monthly Log : la vue d'un mois du Bullet Journal.

Un Monthly Log regroupe :

* les entrées rattachées au mois lui-même (par exemple les tâches planifiées
  pour ce mois depuis le Future Log), rangées dans un ``dict`` par identifiant ;
* les Daily Logs des jours du mois, rangés dans un ``dict`` indexé par date et
  créés à la demande (un mois n'a pas forcément une page pour chaque jour).
"""

import calendar
import logging
from datetime import date, time

from bujo.entrees.entree import Entree
from bujo.entrees.evenement import Evenement
from bujo.entrees.note import Note
from bujo.entrees.tache import Tache
from bujo.exceptions import DateInvalideError, EntreeIntrouvableError
from bujo.organisation.daily_log import E, DailyLog, filtrer_a_faire, filtrer_par_type

logger = logging.getLogger(__name__)


def _valider_annee_mois(annee: int, mois: int) -> None:
    """Vérifie qu'un couple (année, mois) est valide.

    Args:
        annee: Année (entre 1 et 9999, limites du module ``datetime``).
        mois: Mois (entre 1 et 12).

    Raises:
        DateInvalideError: Si l'année ou le mois sont hors bornes ou pas des entiers.
    """
    # bool hérite de int en Python : on l'exclut pour refuser Monthly Log(True, 1).
    for valeur in (annee, mois):
        if not isinstance(valeur, int) or isinstance(valeur, bool):
            raise DateInvalideError(f"Année et mois doivent être des entiers : {valeur!r}.")
    if not 1 <= annee <= 9999 or not 1 <= mois <= 12:
        logger.error("Monthly Log invalide : %s/%s", mois, annee)
        raise DateInvalideError(f"Mois invalide : {mois}/{annee}.")


class MonthlyLog:
    """Log d'un mois : entrées du mois et Daily Logs de ses jours.

    Attributes:
        annee: Année du mois.
        mois: Numéro du mois (1 à 12).
        entrees: Entrées rattachées au mois lui-même, dans l'ordre d'ajout.
        jours: Daily Logs existants du mois, triés par date.
    """

    def __init__(self, annee: int, mois: int) -> None:
        """Crée un Monthly Log vide.

        Args:
            annee: Année du mois.
            mois: Numéro du mois (1 à 12).

        Raises:
            DateInvalideError: Si l'année ou le mois sont invalides.
        """
        _valider_annee_mois(annee, mois)
        self._annee: int = annee
        self._mois: int = mois
        self._entrees: dict[str, Entree] = {}
        self._jours: dict[date, DailyLog] = {}

    # ------------------------------------------------------------------ propriétés
    @property
    def annee(self) -> int:
        """Année du mois (lecture seule)."""
        return self._annee

    @property
    def mois(self) -> int:
        """Numéro du mois entre 1 et 12, en lecture seule."""
        return self._mois

    @property
    def premier_jour(self) -> date:
        """Premier jour du mois."""
        return date(self._annee, self._mois, 1)

    @property
    def nb_jours(self) -> int:
        """Nombre de jours du mois (tient compte des années bissextiles)."""
        return calendar.monthrange(self._annee, self._mois)[1]

    @property
    def entrees(self) -> list[Entree]:
        """Entrées rattachées au mois, dans l'ordre d'ajout (copie)."""
        return list(self._entrees.values())

    @property
    def jours(self) -> list[DailyLog]:
        """Daily Logs existants du mois, triés par date."""
        return [self._jours[d] for d in sorted(self._jours)]

    # ------------------------------------------------------------------ dates
    def contient(self, jour: date) -> bool:
        """Indique si une date appartient à ce mois.

        Args:
            jour: Date testée.

        Returns:
            ``True`` si la date est dans le mois.
        """
        return (jour.year, jour.month) == (self._annee, self._mois)

    def mois_suivant(self) -> tuple[int, int]:
        """Retourne le couple (année, mois) du mois suivant (décembre → janvier).

        Returns:
            Année et mois suivants.
        """
        if self._mois == 12:
            return self._annee + 1, 1
        return self._annee, self._mois + 1

    # ------------------------------------------------------------------ Daily Logs
    def jour(self, jour: date) -> DailyLog:
        """Retourne le Daily Log d'un jour du mois, en le créant s'il n'existe pas.

        Args:
            jour: Jour voulu.

        Returns:
            Le Daily Log de ce jour.

        Raises:
            DateInvalideError: Si le jour n'appartient pas à ce mois.
        """
        if not self.contient(jour):
            logger.error("Le %s n'appartient pas au mois %s/%s", jour, self._mois, self._annee)
            raise DateInvalideError(
                f"Le {jour} n'appartient pas au mois {self._mois:02d}/{self._annee}."
            )
        if jour not in self._jours:
            self._jours[jour] = DailyLog(jour)
        return self._jours[jour]

    # ------------------------------------------------------------------ entrées du mois
    def ajouter(self, entree: Entree) -> None:
        """Rattache une entrée au mois lui-même (et non à un jour précis).

        Args:
            entree: Entrée à ajouter ; sa date de log doit être dans le mois.

        Raises:
            DateInvalideError: Si la date de log de l'entrée est hors du mois.
            ValueError: Si une entrée de même identifiant est déjà rattachée au mois.
        """
        if not self.contient(entree.date_log):
            logger.error("Entrée du %s ajoutée au mois %s/%s",
                         entree.date_log, self._mois, self._annee)
            raise DateInvalideError(
                f"L'entrée est datée du {entree.date_log}, "
                f"hors du mois {self._mois:02d}/{self._annee}."
            )
        if entree.id in self._entrees:
            raise ValueError(f"L'entrée {entree.id} est déjà dans ce mois.")
        self._entrees[entree.id] = entree
        logger.debug("Entrée %s ajoutée au Monthly Log %s/%s", entree.id, self._mois, self._annee)

    def obtenir(self, entree_id: str) -> Entree:
        """Retourne une entrée rattachée au mois.

        Args:
            entree_id: Identifiant recherché.

        Returns:
            L'entrée correspondante.

        Raises:
            EntreeIntrouvableError: Si aucune entrée du mois n'a cet identifiant.
        """
        try:
            return self._entrees[entree_id]
        except KeyError:
            raise EntreeIntrouvableError(entree_id) from None

    def retirer(self, entree_id: str) -> Entree:
        """Retire une entrée rattachée au mois et la retourne.

        Args:
            entree_id: Identifiant de l'entrée à retirer.

        Returns:
            L'entrée retirée.

        Raises:
            EntreeIntrouvableError: Si aucune entrée du mois n'a cet identifiant.
        """
        entree = self.obtenir(entree_id)
        del self._entrees[entree_id]
        logger.debug("Entrée %s retirée du Monthly Log %s/%s", entree_id, self._mois, self._annee)
        return entree

    def toutes_les_entrees(self) -> list[Entree]:
        """Retourne les entrées du mois puis celles de chaque jour, dans l'ordre des jours.

        Returns:
            Liste de toutes les entrées du mois.
        """
        resultat = self.entrees
        for daily_log in self.jours:
            resultat.extend(daily_log.entrees)
        return resultat

    # ------------------------------------------------------------------ filtres
    def entrees_de_type(self, classe: type[E]) -> list[E]:
        """Retourne les entrées du mois (mois puis jours) d'un type donné.

        Args:
            classe: Classe voulue, par exemple ``Evenement``.

        Returns:
            Les entrées de ``toutes_les_entrees()`` qui sont des instances de ``classe``.

        Raises:
            TypeError: Si ``classe`` n'est pas une sous-classe d'``Entree``.
        """
        return filtrer_par_type(self.toutes_les_entrees(), classe)

    def taches(self) -> list[Tache]:
        """Retourne toutes les tâches du mois, quel que soit leur état."""
        return self.entrees_de_type(Tache)

    def evenements(self) -> list[Evenement]:
        """Retourne tous les événements du mois."""
        return self.entrees_de_type(Evenement)

    def notes(self) -> list[Note]:
        """Retourne toutes les notes du mois."""
        return self.entrees_de_type(Note)

    def taches_a_faire(self) -> list[Tache]:
        """Retourne les tâches du mois encore à faire (état ``A_FAIRE``)."""
        return filtrer_a_faire(self.taches())

    # ------------------------------------------------------------------ calendrier
    def evenements_par_jour(self) -> dict[date, list[Evenement]]:
        """Construit la vue calendrier du mois : les événements regroupés par jour.

        Les jours sont dans l'ordre chronologique et, dans un même jour, les
        événements sans heure (toute la journée) viennent en premier, puis les
        autres par heure croissante. Seuls les jours ayant au moins un événement
        apparaissent.

        Returns:
            Dictionnaire ``{jour: [événements de ce jour]}``.
        """

        def cle(evenement: Evenement) -> tuple[date, bool, time]:
            """Clé de tri : jour, puis « a une heure », puis heure."""
            heure = evenement.heure
            return evenement.date_evenement, heure is not None, heure or time.min

        calendrier: dict[date, list[Evenement]] = {}
        for evenement in sorted(self.evenements(), key=cle):
            calendrier.setdefault(evenement.date_evenement, []).append(evenement)
        return calendrier

    def __len__(self) -> int:
        """Retourne le nombre total d'entrées (mois + jours)."""
        return len(self._entrees) + sum(len(d) for d in self._jours.values())

    def __repr__(self) -> str:
        """Retourne une représentation utile au débogage."""
        return f"MonthlyLog({self._mois:02d}/{self._annee}, {len(self)} entrée(s))"
