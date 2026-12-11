"""Tests du Monthly Log."""

from collections.abc import Callable
from datetime import date

import pytest

from bujo.exceptions import DateInvalideError, EntreeIntrouvableError
from bujo.organisation.daily_log import DailyLog
from bujo.organisation.monthly_log import MonthlyLog
from conftest import EntreeFactice

Fabrique = Callable[..., EntreeFactice]


@pytest.fixture
def decembre() -> MonthlyLog:
    """Monthly Log vide de décembre 2026."""
    return MonthlyLog(2026, 12)


def test_creation(decembre: MonthlyLog) -> None:
    """Un Monthly Log neuf est vide et connaît ses bornes."""
    assert (decembre.annee, decembre.mois) == (2026, 12)
    assert decembre.premier_jour == date(2026, 12, 1)
    assert decembre.nb_jours == 31
    assert len(decembre) == 0
    assert decembre.jours == []


def test_annee_bissextile() -> None:
    """Février compte 29 jours les années bissextiles."""
    assert MonthlyLog(2028, 2).nb_jours == 29
    assert MonthlyLog(2026, 2).nb_jours == 28


@pytest.mark.parametrize(
    "annee, mois", [(2026, 0), (2026, 13), (0, 5), (2026, "12"), (2026, True), (2026.0, 1)]
)
def test_mois_invalide(annee: object, mois: object) -> None:
    """Une année ou un mois invalide lève DateInvalideError."""
    with pytest.raises(DateInvalideError):
        MonthlyLog(annee, mois)  # type: ignore[arg-type]


@pytest.mark.parametrize(
    "annee, mois, attendu", [(2026, 5, (2026, 6)), (2026, 12, (2027, 1))]
)
def test_mois_suivant(annee: int, mois: int, attendu: tuple[int, int]) -> None:
    """Le mois suivant de décembre est janvier de l'année suivante."""
    assert MonthlyLog(annee, mois).mois_suivant() == attendu


def test_contient(decembre: MonthlyLog) -> None:
    """La méthode contient teste l'appartenance d'une date au mois."""
    assert decembre.contient(date(2026, 12, 31))
    assert not decembre.contient(date(2026, 11, 30))
    assert not decembre.contient(date(2025, 12, 1))


def test_jour_cree_a_la_demande(decembre: MonthlyLog) -> None:
    """jour() crée le Daily Log une seule fois puis le réutilise."""
    premier = decembre.jour(date(2026, 12, 11))
    assert isinstance(premier, DailyLog)
    assert decembre.jour(date(2026, 12, 11)) is premier


def test_jours_tries(decembre: MonthlyLog) -> None:
    """Les Daily Logs sont rendus triés par date."""
    decembre.jour(date(2026, 12, 20))
    decembre.jour(date(2026, 12, 3))
    assert [d.date.day for d in decembre.jours] == [3, 20]


def test_jour_hors_du_mois(decembre: MonthlyLog) -> None:
    """Demander un jour d'un autre mois lève DateInvalideError."""
    with pytest.raises(DateInvalideError):
        decembre.jour(date(2027, 1, 1))


def test_entrees_du_mois(decembre: MonthlyLog, fabrique_entree: Fabrique) -> None:
    """Ajout, lecture et retrait d'une entrée rattachée au mois."""
    entree = fabrique_entree("Plan du mois", date_log=date(2026, 12, 1))
    decembre.ajouter(entree)
    assert decembre.entrees == [entree]
    assert decembre.obtenir(entree.id) is entree
    assert decembre.retirer(entree.id) is entree
    assert decembre.entrees == []


def test_entree_hors_du_mois(decembre: MonthlyLog, fabrique_entree: Fabrique) -> None:
    """Une entrée datée d'un autre mois est refusée."""
    with pytest.raises(DateInvalideError):
        decembre.ajouter(fabrique_entree("X", date_log=date(2026, 11, 30)))


def test_entree_du_mois_en_double(decembre: MonthlyLog, fabrique_entree: Fabrique) -> None:
    """Ajouter deux fois la même entrée au mois lève ValueError."""
    entree = fabrique_entree("X")
    decembre.ajouter(entree)
    with pytest.raises(ValueError):
        decembre.ajouter(entree)


def test_entree_du_mois_introuvable(decembre: MonthlyLog) -> None:
    """Obtenir ou retirer un identifiant inconnu lève EntreeIntrouvableError."""
    with pytest.raises(EntreeIntrouvableError):
        decembre.obtenir("inconnu")
    with pytest.raises(EntreeIntrouvableError):
        decembre.retirer("inconnu")


def test_toutes_les_entrees(decembre: MonthlyLog, fabrique_entree: Fabrique) -> None:
    """Entrées du mois d'abord, puis celles des jours dans l'ordre chronologique."""
    du_mois = fabrique_entree("Mois", date_log=date(2026, 12, 1))
    le_20 = fabrique_entree("Le 20", date_log=date(2026, 12, 20))
    le_3 = fabrique_entree("Le 3", date_log=date(2026, 12, 3))
    decembre.ajouter(du_mois)
    decembre.jour(date(2026, 12, 20)).ajouter(le_20)
    decembre.jour(date(2026, 12, 3)).ajouter(le_3)
    assert decembre.toutes_les_entrees() == [du_mois, le_3, le_20]
    assert len(decembre) == 3


def test_repr(decembre: MonthlyLog) -> None:
    """La représentation contient le mois et l'année."""
    assert "12/2026" in repr(decembre)
