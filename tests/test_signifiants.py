"""Tests de l'énumération Signifiant."""

import pytest

from bujo.entrees.signifiants import Signifiant


def test_symboles() -> None:
    """Chaque signifiant a le symbole du rapid logging."""
    assert Signifiant.PRIORITE.symbole == "*"
    assert Signifiant.IDEE.symbole == "!"


@pytest.mark.parametrize("signifiant", list(Signifiant))
def test_aller_retour_symbole(signifiant: Signifiant) -> None:
    """depuis_symbole retrouve le signifiant à partir de son symbole."""
    assert Signifiant.depuis_symbole(signifiant.symbole) is signifiant


def test_symbole_inconnu() -> None:
    """Un symbole inconnu lève ValueError."""
    with pytest.raises(ValueError):
        Signifiant.depuis_symbole("?")
