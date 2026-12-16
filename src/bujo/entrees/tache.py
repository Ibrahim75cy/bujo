"""Tâche du Bullet Journal : une entrée qui a un état (à faire, terminée, migrée...)."""

import logging
from collections.abc import Iterable
from datetime import date, datetime
from typing import Any

from bujo.entrees.entree import Entree
from bujo.entrees.etats import Action, EtatTache, transition
from bujo.entrees.signifiants import Signifiant

logger = logging.getLogger(__name__)


class Tache(Entree):
    """Tâche du journal, symbole ``•`` tant qu'elle est à faire.

    L'état ne se modifie que par les méthodes :meth:`terminer`,
    :meth:`abandonner`, :meth:`marquer_migree` et :meth:`marquer_planifiee`,
    qui passent toutes par :func:`bujo.entrees.etats.transition` : c'est la
    table de transitions qui décide si le changement est permis.

    Attributes:
        etat: État courant de la tâche (lecture seule).
        origine_id: Identifiant de la tâche dont celle-ci est la migration, ou ``None``.
    """

    def __init__(
        self,
        nom: str,
        description: str = "",
        date_log: date | None = None,
        signifiants: Iterable[Signifiant] | None = None,
        *,
        etat: EtatTache = EtatTache.A_FAIRE,
        origine_id: str | None = None,
        entree_id: str | None = None,
        date_creation: datetime | None = None,
    ) -> None:
        """Crée une tâche, à faire par défaut.

        Args:
            nom: Nom de la tâche, ne doit pas être vide.
            description: Description libre.
            date_log: Jour du log de rattachement (aujourd'hui par défaut).
            signifiants: Signifiants initiaux.
            etat: État initial (sert surtout au rechargement depuis un fichier).
            origine_id: Identifiant de la tâche d'origine si celle-ci est une migration.
            entree_id: Identifiant à réutiliser (nouvel uuid4 par défaut).
            date_creation: Date de création à réutiliser (maintenant par défaut).

        Raises:
            TypeError: Si ``etat`` n'est pas un :class:`EtatTache`.
            ValueError: Si ``entree_id`` ou ``origine_id`` sont fournis mais ne
                sont pas des chaînes non vides.
        """
        if not isinstance(etat, EtatTache):
            raise TypeError("L'état d'une tâche doit être un membre de EtatTache.")
        super().__init__(
            nom,
            description,
            date_log,
            signifiants,
            entree_id=entree_id,
            date_creation=date_creation,
        )
        self._etat: EtatTache = etat
        self._origine_id: str | None = (
            self._valider_identifiant(origine_id, "origine_id")
            if origine_id is not None else None
        )

    @property
    def etat(self) -> EtatTache:
        """État courant de la tâche (lecture seule)."""
        return self._etat

    @property
    def origine_id(self) -> str | None:
        """Identifiant de la tâche d'origine (``None`` si ce n'est pas une migration)."""
        return self._origine_id

    def _appliquer(self, action: Action) -> None:
        """Applique une action en consultant la table de transitions.

        Args:
            action: Action à appliquer.

        Raises:
            TransitionInterditeError: Si l'action est impossible depuis l'état courant.
        """
        ancien = self._etat
        self._etat = transition(ancien, action)
        logger.debug("Tâche %s : %s -> %s", self.id, ancien.name, self._etat.name)

    def terminer(self) -> None:
        """Marque la tâche comme terminée (``×``).

        Raises:
            TransitionInterditeError: Si la tâche n'est pas à faire.
        """
        self._appliquer(Action.TERMINER)

    def abandonner(self) -> None:
        """Abandonne la tâche (nom barré).

        Raises:
            TransitionInterditeError: Si la tâche n'est pas à faire.
        """
        self._appliquer(Action.ABANDONNER)

    def marquer_migree(self) -> None:
        """Marque la tâche comme migrée (``>``) ; la copie est créée par le Journal.

        Raises:
            TransitionInterditeError: Si la tâche n'est pas à faire.
        """
        self._appliquer(Action.MIGRER)

    def marquer_planifiee(self) -> None:
        """Marque la tâche comme planifiée (``<``) ; la copie est créée par le Journal.

        Raises:
            TransitionInterditeError: Si la tâche n'est pas à faire.
        """
        self._appliquer(Action.PLANIFIER)

    def symbole(self) -> str:
        """Retourne le symbole de l'état courant (``•``, ``×``, ``>`` ou ``<``)."""
        return self._etat.symbole

    def to_dict(self) -> dict[str, Any]:
        """Retourne le dictionnaire de la tâche, avec son état et son origine.

        Returns:
            Dictionnaire sérialisable en JSON.
        """
        donnees = self._dict_base()
        donnees["etat"] = self._etat.name
        donnees["origine_id"] = self._origine_id
        return donnees

    def __str__(self) -> str:
        """Retourne la ligne du rapid logging, nom barré si la tâche est abandonnée."""
        prefixe = "".join(sorted(s.symbole for s in self.signifiants))
        return f"{prefixe}{self.symbole()} {self._etat.formater_nom(self.nom)}"
