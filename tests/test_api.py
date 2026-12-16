"""Tests de l'API publique exposée par le package ``bujo``."""

from datetime import date

import pytest

import bujo


def test_all_ne_contient_que_des_noms_existants() -> None:
    """Chaque nom de ``__all__`` doit exister dans le package."""
    for nom in bujo.__all__:
        assert hasattr(bujo, nom), nom


def test_all_sans_doublon() -> None:
    """``__all__`` ne doit pas lister deux fois le même nom."""
    assert len(bujo.__all__) == len(set(bujo.__all__))


@pytest.mark.parametrize(
    "nom",
    ["Entree", "Tache", "Evenement", "Note", "EtatTache", "Action", "Signifiant",
     "DailyLog", "MonthlyLog", "Journal", "entree_depuis_dict", "BujoError",
     "configurer_logs", "fermer_logs", "Collection", "sauvegarder", "charger",
     "rendu_jour", "rendu_mois", "markdown_jour", "markdown_mois",
     "FutureLog", "rendu_future_log", "markdown_future_log", "PasUneTacheError"],
)
def test_noms_attendus_exposes(nom: str) -> None:
    """Les éléments principaux de l'API sont importables depuis ``bujo``.

    Args:
        nom: Nom de l'élément attendu dans ``__all__``.
    """
    assert nom in bujo.__all__


def test_scenario_depuis_api_publique() -> None:
    """Un petit scénario n'utilise que des imports depuis ``bujo``."""
    log = bujo.DailyLog(date(2026, 12, 12))
    tache = bujo.Tache("Réviser Python", date_log=date(2026, 12, 12))
    log.ajouter(tache)
    assert tache.id in log
    assert tache.etat is bujo.EtatTache.A_FAIRE
    assert issubclass(bujo.TransitionInterditeError, bujo.BujoError)
