"""Future Log : la vue des mois à venir du Bullet Journal.

Dans un Bullet Journal papier, le Future Log occupe les premières pages : on y
note, mois par mois, ce qu'on ne fera pas tout de suite. Ici, ces entrées sont
les tâches planifiées avec :meth:`bujo.organisation.journal.Journal.planifier`,
qui les range dans le Monthly Log du mois visé.

Le Future Log ne stocke rien lui-même : c'est une *vue* calculée à partir du
journal. Il ne crée pas non plus de Monthly Log vide pour les mois sans entrée,
il se contente de les lire.
"""

import logging
from datetime import date

from bujo.entrees.entree import Entree
from bujo.exceptions import DateInvalideError
from bujo.organisation.journal import Journal
from bujo.organisation.monthly_log import MonthlyLog

logger = logging.getLogger(__name__)

#: Nombre de mois affichés par défaut, comme les six cases d'un Future Log papier.
NB_MOIS_DEFAUT: int = 6


def mois_apres(annee: int, mois: int, decalage: int) -> tuple[int, int]:
    """Retourne le mois situé ``decalage`` mois après ``(annee, mois)``.

    Args:
        annee: Année de départ.
        mois: Mois de départ (1 à 12).
        decalage: Nombre de mois à ajouter (0 rend le mois de départ).

    Returns:
        Le couple (année, mois), avec le passage d'année (décembre → janvier).
    """
    total = annee * 12 + (mois - 1) + decalage
    return total // 12, total % 12 + 1


class FutureLog:
    """Vue des mois à venir d'un journal et des tâches qui y sont planifiées.

    Attributes:
        annee: Année du premier mois affiché.
        mois: Premier mois affiché (1 à 12).
        nb_mois: Nombre de mois affichés.
    """

    def __init__(
        self,
        journal: Journal,
        annee: int | None = None,
        mois: int | None = None,
        nb_mois: int = NB_MOIS_DEFAUT,
    ) -> None:
        """Crée la vue Future Log d'un journal.

        Sans mois de départ, le Future Log commence au mois qui suit aujourd'hui.

        Args:
            journal: Journal à consulter.
            annee: Année du premier mois (avec ``mois``), optionnelle.
            mois: Premier mois (avec ``annee``), optionnel.
            nb_mois: Nombre de mois à afficher (au moins 1).

        Raises:
            DateInvalideError: Si un seul des deux paramètres ``annee``/``mois`` est
                donné, si le mois est invalide ou si ``nb_mois`` est inférieur à 1.
        """
        if (annee is None) != (mois is None):
            raise DateInvalideError("Donnez à la fois l'année et le mois de départ.")
        if annee is None or mois is None:
            aujourd_hui = date.today()
            annee, mois = mois_apres(aujourd_hui.year, aujourd_hui.month, 1)
        # On réutilise la validation de MonthlyLog plutôt que de la recopier.
        MonthlyLog(annee, mois)
        if isinstance(nb_mois, bool) or not isinstance(nb_mois, int) or nb_mois < 1:
            logger.error("Future Log invalide : %r mois", nb_mois)
            raise DateInvalideError(f"Le Future Log doit couvrir au moins 1 mois : {nb_mois!r}.")
        self._journal: Journal = journal
        self._annee: int = annee
        self._mois: int = mois
        self._nb_mois: int = nb_mois

    @property
    def annee(self) -> int:
        """Année du premier mois affiché (lecture seule)."""
        return self._annee

    @property
    def mois(self) -> int:
        """Premier mois affiché, entre 1 et 12 (lecture seule)."""
        return self._mois

    @property
    def nb_mois(self) -> int:
        """Nombre de mois affichés (lecture seule)."""
        return self._nb_mois

    def mois_couverts(self) -> list[tuple[int, int]]:
        """Retourne les mois couverts, dans l'ordre chronologique.

        Returns:
            La liste des couples (année, mois).
        """
        return [mois_apres(self._annee, self._mois, i) for i in range(self._nb_mois)]

    def entrees_du_mois(self, annee: int, mois: int) -> list[Entree]:
        """Retourne les entrées planifiées pour un mois, sans créer de Monthly Log.

        Args:
            annee: Année du mois.
            mois: Mois (1 à 12).

        Returns:
            Les entrées rattachées au mois, ou une liste vide.
        """
        for monthly_log in self._journal.monthly_logs:
            if (monthly_log.annee, monthly_log.mois) == (annee, mois):
                return monthly_log.entrees
        return []

    def pages(self) -> list[tuple[int, int, list[Entree]]]:
        """Retourne chaque mois couvert avec ses entrées planifiées.

        Returns:
            Une liste de triplets (année, mois, entrées), mois vides compris.
        """
        return [(a, m, self.entrees_du_mois(a, m)) for a, m in self.mois_couverts()]

    def __len__(self) -> int:
        """Retourne le nombre total d'entrées planifiées sur la période."""
        return sum(len(entrees) for _, _, entrees in self.pages())

    def __repr__(self) -> str:
        """Retourne une représentation lisible du Future Log."""
        return (f"FutureLog({self._mois:02d}/{self._annee}, {self._nb_mois} mois, "
                f"{len(self)} entrée(s))")
