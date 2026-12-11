"""Tests du Daily Log."""

from collections.abc import Callable
from datetime import date, datetime, timedelta

import pytest

from bujo.exceptions import DateInvalideError, EntreeIntrouvableError
from bujo.organisation.daily_log import DailyLog
from conftest import EntreeFactice

Fabrique = Callable[..., EntreeFactice]


@pytest.fixture
def log_du_jour(jour: date) -> DailyLog:
    """Daily Log vide du jour de référence."""
    return DailyLog(jour)


def test_creation(log_du_jour: DailyLog, jour: date) -> None:
    """Un Daily Log neuf est vide et porte sa date."""
    assert log_du_jour.date == jour
    assert len(log_du_jour) == 0
    assert log_du_jour.entrees == []


@pytest.mark.parametrize("mauvaise_date", ["2026-12-11", datetime(2026, 12, 11, 9, 0), None])
def test_date_invalide(mauvaise_date: object) -> None:
    """Une date invalide lève DateInvalideError."""
    with pytest.raises(DateInvalideError):
        DailyLog(mauvaise_date)  # type: ignore[arg-type]


def test_ajout_conserve_l_ordre(log_du_jour: DailyLog, fabrique_entree: Fabrique) -> None:
    """Les entrées sont rendues dans l'ordre d'ajout."""
    entrees = [fabrique_entree(f"E{i}") for i in range(3)]
    for entree in entrees:
        log_du_jour.ajouter(entree)
    assert log_du_jour.entrees == entrees
    assert list(log_du_jour) == entrees
    assert len(log_du_jour) == 3


def test_ajout_d_une_entree_d_un_autre_jour(
    log_du_jour: DailyLog, fabrique_entree: Fabrique, jour: date
) -> None:
    """Une entrée datée d'un autre jour est refusée."""
    with pytest.raises(DateInvalideError):
        log_du_jour.ajouter(fabrique_entree("X", date_log=jour + timedelta(days=1)))


def test_ajout_en_double(log_du_jour: DailyLog, fabrique_entree: Fabrique) -> None:
    """Ajouter deux fois la même entrée lève ValueError."""
    entree = fabrique_entree("X")
    log_du_jour.ajouter(entree)
    with pytest.raises(ValueError):
        log_du_jour.ajouter(entree)


def test_meme_nom_identifiants_differents(
    log_du_jour: DailyLog, fabrique_entree: Fabrique
) -> None:
    """Deux entrées de même nom coexistent grâce à leur identifiant."""
    log_du_jour.ajouter(fabrique_entree("Courses"))
    log_du_jour.ajouter(fabrique_entree("Courses"))
    assert len(log_du_jour) == 2


def test_obtenir_et_contains(log_du_jour: DailyLog, fabrique_entree: Fabrique) -> None:
    """Une entrée ajoutée est retrouvée par son identifiant."""
    entree = fabrique_entree("X")
    log_du_jour.ajouter(entree)
    assert entree.id in log_du_jour
    assert log_du_jour.obtenir(entree.id) is entree


def test_obtenir_introuvable(log_du_jour: DailyLog) -> None:
    """Un identifiant inconnu lève EntreeIntrouvableError."""
    with pytest.raises(EntreeIntrouvableError):
        log_du_jour.obtenir("inconnu")


def test_retirer(log_du_jour: DailyLog, fabrique_entree: Fabrique) -> None:
    """Retirer renvoie l'entrée et la supprime du log."""
    entree = fabrique_entree("X")
    log_du_jour.ajouter(entree)
    assert log_du_jour.retirer(entree.id) is entree
    assert entree.id not in log_du_jour
    with pytest.raises(EntreeIntrouvableError):
        log_du_jour.retirer(entree.id)


def test_entrees_est_une_copie(log_du_jour: DailyLog, fabrique_entree: Fabrique) -> None:
    """Modifier la liste renvoyée ne modifie pas le log."""
    log_du_jour.ajouter(fabrique_entree("X"))
    log_du_jour.entrees.clear()
    assert len(log_du_jour) == 1


def test_repr(log_du_jour: DailyLog) -> None:
    """La représentation contient la date ISO."""
    assert "2026-12-11" in repr(log_du_jour)
