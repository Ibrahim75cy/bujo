"""Note du Bullet Journal : une information à retenir, sans état."""

from typing import Any

from bujo.entrees.entree import Entree


class Note(Entree):
    """Note du journal, symbole ``–``.

    Une note n'ajoute aucun attribut à :class:`Entree` : elle redéfinit
    seulement son symbole et sa sérialisation. Comme l'événement, elle ne
    peut pas être migrée.
    """

    def symbole(self) -> str:
        """Retourne le symbole d'une note : ``–``."""
        return "–"

    def to_dict(self) -> dict[str, Any]:
        """Retourne le dictionnaire de la note.

        Returns:
            Dictionnaire sérialisable en JSON.
        """
        return self._dict_base()
