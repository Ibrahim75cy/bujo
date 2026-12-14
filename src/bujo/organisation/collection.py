"""Collections personnalisées du Bullet Journal.

Une collection regroupe des entrées autour d'un thème (« Livres à lire »,
« Projet Python »...), quel que soit le jour où elles ont été notées. Elle ne
stocke que les **identifiants** des entrées : l'entrée elle-même reste rangée
dans son Daily Log ou son Monthly Log, et le Journal fait le lien. Une même
entrée peut donc appartenir à plusieurs collections sans être dupliquée.
"""

import logging
from collections.abc import Iterator

from bujo.exceptions import EntreeIntrouvableError, NomVideError

logger = logging.getLogger(__name__)


class Collection:
    """Ensemble nommé et ordonné d'identifiants d'entrées.

    Attributes:
        nom: Nom de la collection (non vide).
        ids: Identifiants des entrées, dans l'ordre d'ajout.
    """

    def __init__(self, nom: str) -> None:
        """Crée une collection vide.

        Args:
            nom: Nom de la collection ; les espaces autour sont retirés.

        Raises:
            NomVideError: Si le nom n'est pas une chaîne ou est vide.
        """
        if not isinstance(nom, str) or not nom.strip():
            logger.error("Nom de collection invalide : %r", nom)
            raise NomVideError("Le nom d'une collection ne peut pas être vide.")
        self._nom: str = nom.strip()
        # Un dict sert d'« ensemble ordonné » : pas de doublon, ordre d'ajout conservé.
        self._ids: dict[str, None] = {}

    @property
    def nom(self) -> str:
        """Nom de la collection (lecture seule)."""
        return self._nom

    @property
    def ids(self) -> list[str]:
        """Identifiants des entrées, dans l'ordre d'ajout (copie)."""
        return list(self._ids)

    def ajouter(self, entree_id: str) -> None:
        """Ajoute un identifiant ; l'ajouter une seconde fois ne change rien.

        Args:
            entree_id: Identifiant de l'entrée.
        """
        self._ids[entree_id] = None
        logger.debug("Entrée %s ajoutée à la collection %s", entree_id, self._nom)

    def retirer(self, entree_id: str) -> None:
        """Retire un identifiant de la collection.

        Args:
            entree_id: Identifiant de l'entrée.

        Raises:
            EntreeIntrouvableError: Si l'identifiant n'est pas dans la collection.
        """
        if entree_id not in self._ids:
            raise EntreeIntrouvableError(entree_id)
        del self._ids[entree_id]
        logger.debug("Entrée %s retirée de la collection %s", entree_id, self._nom)

    def __contains__(self, entree_id: object) -> bool:
        """Indique si un identifiant est dans la collection.

        Args:
            entree_id: Identifiant testé.

        Returns:
            ``True`` s'il est présent.
        """
        return entree_id in self._ids

    def __len__(self) -> int:
        """Retourne le nombre d'entrées de la collection."""
        return len(self._ids)

    def __iter__(self) -> Iterator[str]:
        """Parcourt les identifiants dans l'ordre d'ajout."""
        return iter(list(self._ids))

    def __repr__(self) -> str:
        """Retourne une représentation utile au débogage."""
        return f"Collection(nom={self._nom!r}, {len(self)} entrée(s))"
