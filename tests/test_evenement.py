"""Tests de la classe Evenement."""

from datetime import date, datetime, time

import pytest

from bujo.entrees.evenement import Evenement
from bujo.entrees.signifiants import Signifiant
from bujo.exceptions import DateInvalideError, NomVideError


def test_evenement_par_defaut(jour: date) -> None:
    """Sans date de log, l'événement est rangé au jour où il a lieu."""
    evenement = Evenement("Partiel", jour)
    assert evenement.date_evenement == jour
    assert evenement.date_log == jour
    assert evenement.heure is None
    assert evenement.symbole() == "○"
    assert str(evenement) == "○ Partiel"


def test_evenement_avec_heure_et_date_log(jour: date) -> None:
    """Un événement peut avoir une heure et être noté dans un autre log."""
    evenement = Evenement("Réunion", jour, time(14, 30), date_log=date(2026, 12, 1))
    assert evenement.heure == time(14, 30)
    assert evenement.date_log == date(2026, 12, 1)


def test_evenement_heure_invalide(jour: date) -> None:
    """Une heure qui n'est pas un datetime.time est refusée."""
    with pytest.raises(DateInvalideError):
        Evenement("Réunion", jour, "14h30")  # type: ignore[arg-type]


@pytest.mark.parametrize("mauvaise_date", ["2026-12-11", datetime(2026, 12, 11, 10, 0)])
def test_evenement_date_invalide(mauvaise_date: object) -> None:
    """La date de l'événement doit être une date sans heure."""
    with pytest.raises(DateInvalideError):
        Evenement("Réunion", mauvaise_date)  # type: ignore[arg-type]


def test_evenement_nom_vide(jour: date) -> None:
    """Un événement sans nom est refusé."""
    with pytest.raises(NomVideError):
        Evenement("", jour)


def test_evenement_to_dict(jour: date) -> None:
    """to_dict ajoute la date et l'heure au format ISO (heure None si absente)."""
    avec = Evenement("Réunion", jour, time(9, 5), signifiants=[Signifiant.PRIORITE]).to_dict()
    sans = Evenement("Anniversaire", jour).to_dict()
    assert avec["type"] == "Evenement"
    assert avec["date_evenement"] == "2026-12-11"
    assert avec["heure"] == "09:05:00"
    assert avec["signifiants"] == ["*"]
    assert sans["heure"] is None
