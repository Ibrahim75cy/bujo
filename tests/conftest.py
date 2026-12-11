"""Fixtures partagées par les tests."""

from collections.abc import Callable
from datetime import date
from typing import Any

import pytest

from bujo.entrees.entree import Entree


class EntreeFactice(Entree):
    """Entrée concrète minimale, utilisée pour tester la classe abstraite Entree."""

    def symbole(self) -> str:
        """Retourne un symbole de test."""
        return "?"

    def to_dict(self) -> dict[str, Any]:
        """Retourne le dictionnaire de base."""
        return self._dict_base()


@pytest.fixture
def jour() -> date:
    """Jour de référence fixe pour rendre les tests reproductibles."""
    return date(2026, 12, 11)


@pytest.fixture
def fabrique_entree(jour: date) -> Callable[..., EntreeFactice]:
    """Fabrique d'entrées factices, datées par défaut du jour de référence."""

    def fabriquer(nom: str = "Entrée", **kwargs: Any) -> EntreeFactice:
        """Crée une entrée factice.

        Args:
            nom: Nom de l'entrée.
            **kwargs: Autres arguments du constructeur d'Entree.

        Returns:
            L'entrée créée.
        """
        kwargs.setdefault("date_log", jour)
        return EntreeFactice(nom, **kwargs)

    return fabriquer
