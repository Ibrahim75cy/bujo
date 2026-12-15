"""Tests de la vue Future Log (mois à venir et tâches planifiées)."""

from datetime import date

import pytest

from bujo.exceptions import DateInvalideError
from bujo.organisation.future_log import NB_MOIS_DEFAUT, FutureLog, mois_apres
from bujo.organisation.journal import Journal

JOUR = date(2026, 12, 14)


@pytest.fixture
def journal() -> Journal:
    """Journal avec une tâche planifiée en février 2027 et une en avril 2027.

    Returns:
        Le journal prêt à l'emploi.
    """
    journal = Journal()
    vacances = journal.ajouter_tache("Réserver les vacances", jour=JOUR)
    stage = journal.ajouter_tache("Chercher un stage", jour=JOUR)
    journal.planifier(vacances.id, 2027, 2)
    journal.planifier(stage.id, 2027, 4)
    return journal


@pytest.mark.parametrize("annee, mois, decalage, attendu", [
    (2026, 12, 0, (2026, 12)),
    (2026, 12, 1, (2027, 1)),
    (2026, 11, 3, (2027, 2)),
    (2027, 1, 24, (2029, 1)),
])
def test_mois_apres(annee: int, mois: int, decalage: int, attendu: tuple[int, int]) -> None:
    """Le calcul des mois suivants gère le passage d'année.

    Args:
        annee: Année de départ.
        mois: Mois de départ.
        decalage: Nombre de mois ajoutés.
        attendu: Couple (année, mois) attendu.
    """
    assert mois_apres(annee, mois, decalage) == attendu


def test_mois_couverts_passe_l_annee(journal: Journal) -> None:
    """Un Future Log commencé en novembre continue en janvier de l'année suivante."""
    future_log = FutureLog(journal, 2026, 11, nb_mois=4)
    assert future_log.mois_couverts() == [(2026, 11), (2026, 12), (2027, 1), (2027, 2)]
    assert (future_log.annee, future_log.mois, future_log.nb_mois) == (2026, 11, 4)


def test_pages_avec_mois_vides(journal: Journal) -> None:
    """Chaque mois a sa page, même vide ; les tâches planifiées sont dans le bon mois."""
    future_log = FutureLog(journal, 2027, 1)
    pages = future_log.pages()
    assert len(pages) == NB_MOIS_DEFAUT
    noms = {(a, m): [e.nom for e in entrees] for a, m, entrees in pages}
    assert noms[(2027, 1)] == []
    assert noms[(2027, 2)] == ["Réserver les vacances"]
    assert noms[(2027, 4)] == ["Chercher un stage"]
    assert len(future_log) == 2


def test_ne_cree_pas_de_monthly_log(journal: Journal) -> None:
    """Consulter le Future Log ne crée aucune page de mois dans le journal."""
    avant = len(journal.monthly_logs)
    FutureLog(journal, 2027, 1, nb_mois=12).pages()
    assert len(journal.monthly_logs) == avant


def test_periode_sans_planification(journal: Journal) -> None:
    """Une période sans tâche planifiée donne des pages vides."""
    future_log = FutureLog(journal, 2030, 1, nb_mois=2)
    assert len(future_log) == 0
    assert repr(future_log) == "FutureLog(01/2030, 2 mois, 0 entrée(s))"


def test_depart_par_defaut_mois_suivant() -> None:
    """Sans mois de départ, le Future Log commence le mois qui suit aujourd'hui."""
    aujourd_hui = date.today()
    future_log = FutureLog(Journal())
    assert (future_log.annee, future_log.mois) == mois_apres(
        aujourd_hui.year, aujourd_hui.month, 1)


@pytest.mark.parametrize("annee, mois, nb_mois", [
    (2027, None, 6),
    (None, 3, 6),
    (2027, 13, 6),
    (2027, 1, 0),
    (2027, 1, True),
])
def test_parametres_invalides(annee: int | None, mois: int | None, nb_mois: int) -> None:
    """Un départ incomplet, un mois hors bornes ou une durée nulle sont refusés.

    Args:
        annee: Année de départ testée.
        mois: Mois de départ testé.
        nb_mois: Nombre de mois testé.
    """
    with pytest.raises(DateInvalideError):
        FutureLog(Journal(), annee, mois, nb_mois)
