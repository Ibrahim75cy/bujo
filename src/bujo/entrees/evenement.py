"""Événement du Bullet Journal : quelque chose qui a lieu à une date (et une heure)."""

import logging
from collections.abc import Iterable
from datetime import date, datetime, time
from typing import Any

from bujo.entrees.entree import Entree
from bujo.entrees.signifiants import Signifiant
from bujo.exceptions import DateInvalideError

logger = logging.getLogger(__name__)


class Evenement(Entree):
    """Événement du journal, symbole ``○``.

    Un événement n'a pas d'état : il ne peut être ni terminé ni migré.

    Attributes:
        date_evenement: Jour où l'événement a lieu.
        heure: Heure de l'événement, ou ``None`` s'il dure toute la journée.
    """

    def __init__(
        self,
        nom: str,
        date_evenement: date,
        heure: time | None = None,
        description: str = "",
        signifiants: Iterable[Signifiant] | None = None,
        *,
        date_log: date | None = None,
        entree_id: str | None = None,
        date_creation: datetime | None = None,
    ) -> None:
        """Crée un événement.

        Args:
            nom: Nom de l'événement, ne doit pas être vide.
            date_evenement: Jour de l'événement.
            heure: Heure de l'événement (optionnelle).
            description: Description libre.
            signifiants: Signifiants initiaux.
            date_log: Jour du log de rattachement (``date_evenement`` par défaut).
            entree_id: Identifiant à réutiliser (nouvel uuid4 par défaut).
            date_creation: Date de création à réutiliser (maintenant par défaut).

        Raises:
            DateInvalideError: Si ``date_evenement`` n'est pas une date ou ``heure``
                n'est pas une heure.
        """
        self._date_evenement: date = self._valider_date(date_evenement)
        if heure is not None and not isinstance(heure, time):
            logger.error("Heure d'événement invalide : %r", heure)
            raise DateInvalideError(f"Heure invalide : {heure!r} (attendu : datetime.time).")
        self._heure: time | None = heure
        super().__init__(
            nom,
            description,
            date_log if date_log is not None else date_evenement,
            signifiants,
            entree_id=entree_id,
            date_creation=date_creation,
        )

    @property
    def date_evenement(self) -> date:
        """Jour de l'événement (lecture seule)."""
        return self._date_evenement

    @property
    def heure(self) -> time | None:
        """Heure de l'événement, ``None`` s'il n'en a pas (lecture seule)."""
        return self._heure

    def symbole(self) -> str:
        """Retourne le symbole d'un événement : ``○``."""
        return "○"

    def to_dict(self) -> dict[str, Any]:
        """Retourne le dictionnaire de l'événement, avec sa date et son heure.

        Returns:
            Dictionnaire sérialisable en JSON (dates au format ISO 8601).
        """
        donnees = self._dict_base()
        donnees["date_evenement"] = self._date_evenement.isoformat()
        donnees["heure"] = self._heure.isoformat() if self._heure is not None else None
        return donnees
