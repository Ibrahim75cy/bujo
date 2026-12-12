"""Tests de la classe Note."""

from datetime import date

import pytest

from bujo.entrees.note import Note
from bujo.entrees.signifiants import Signifiant
from bujo.exceptions import NomVideError


def test_note(jour: date) -> None:
    """Une note a le symbole – et se sérialise avec les champs communs."""
    note = Note("Idée de cadeau", "Un livre", jour, [Signifiant.IDEE])
    assert note.symbole() == "–"
    assert str(note) == "!– Idée de cadeau"
    donnees = note.to_dict()
    assert donnees["type"] == "Note"
    assert donnees["description"] == "Un livre"
    assert set(donnees) == {
        "type", "id", "nom", "description", "date_creation", "date_log", "signifiants"
    }


def test_note_nom_vide() -> None:
    """Une note sans nom est refusée."""
    with pytest.raises(NomVideError):
        Note(" ")
