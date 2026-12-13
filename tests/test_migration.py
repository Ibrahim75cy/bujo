"""Tests de la fatigue de migration (module bujo.entrees.migration)."""

import logging

import pytest

from bujo.entrees.etats import EtatTache
from bujo.entrees.migration import compter_migrations, verifier_fatigue
from bujo.entrees.tache import Tache
from bujo.exceptions import BujoError, MigrationFatigueError


def fabriquer_chaine(nb_migrees: int, nb_planifiees: int = 0) -> list[Tache]:
    """Construit une chaîne de migrations réaliste.

    Les tâches migrées puis planifiées sont suivies d'une dernière tâche à faire,
    chacune pointant vers la précédente via ``origine_id``.

    Args:
        nb_migrees: Nombre de tâches à l'état MIGREE.
        nb_planifiees: Nombre de tâches à l'état PLANIFIEE.

    Returns:
        La chaîne, de la plus ancienne à la plus récente.
    """
    etats = [EtatTache.MIGREE] * nb_migrees + [EtatTache.PLANIFIEE] * nb_planifiees
    etats.append(EtatTache.A_FAIRE)
    chaine: list[Tache] = []
    for etat in etats:
        origine = chaine[-1].id if chaine else None
        chaine.append(Tache("Ranger le bureau", etat=etat, origine_id=origine))
    return chaine


def test_compter_chaine_vide() -> None:
    """Une chaîne vide ne contient aucune migration."""
    assert compter_migrations([]) == 0


@pytest.mark.parametrize("nb", [0, 1, 2, 3, 4])
def test_compter_migrations(nb: int) -> None:
    """Chaque tâche migrée de la chaîne est comptée une fois."""
    assert compter_migrations(fabriquer_chaine(nb)) == nb


def test_planifications_ignorees() -> None:
    """Les tâches planifiées ne comptent pas comme des migrations."""
    chaine = fabriquer_chaine(nb_migrees=2, nb_planifiees=3)
    assert len(chaine) == 6
    assert compter_migrations(chaine) == 2


def test_autres_etats_ignores() -> None:
    """Les tâches à faire, terminées ou abandonnées ne sont pas comptées."""
    chaine = [
        Tache("A", etat=EtatTache.A_FAIRE),
        Tache("B", etat=EtatTache.TERMINEE),
        Tache("C", etat=EtatTache.ABANDONNEE),
    ]
    assert compter_migrations(chaine) == 0


def test_chaine_vide_jamais_fatiguee() -> None:
    """Une chaîne vide passe la vérification, même avec le seuil minimal."""
    verifier_fatigue([], 1)


@pytest.mark.parametrize(
    ("nb_migrees", "seuil"),
    [(0, 1), (1, 2), (2, 3), (3, 4), (0, 3), (2, 10)],
)
def test_sous_le_seuil(nb_migrees: int, seuil: int) -> None:
    """Sous le seuil, aucune exception n'est levée."""
    verifier_fatigue(fabriquer_chaine(nb_migrees), seuil)


@pytest.mark.parametrize(
    ("nb_migrees", "seuil"),
    [(1, 1), (2, 2), (3, 3), (4, 3), (4, 1)],
)
def test_seuil_atteint(nb_migrees: int, seuil: int) -> None:
    """À partir du seuil, MigrationFatigueError est levée sur la dernière tâche."""
    chaine = fabriquer_chaine(nb_migrees)
    with pytest.raises(MigrationFatigueError) as erreur:
        verifier_fatigue(chaine, seuil)
    assert erreur.value.entree_id == chaine[-1].id
    assert erreur.value.nb_migrations == nb_migrees


def test_planifications_ne_declenchent_pas_la_fatigue() -> None:
    """Beaucoup de planifications mais peu de migrations : pas de fatigue."""
    verifier_fatigue(fabriquer_chaine(nb_migrees=2, nb_planifiees=5), 3)


def test_message_fatigue() -> None:
    """Le message propose d'abandonner ou de planifier la tâche."""
    chaine = fabriquer_chaine(3)
    attendu = "migrée 3 fois : abandonnez-la ou planifiez-la"
    with pytest.raises(MigrationFatigueError, match=attendu):
        verifier_fatigue(chaine, 3)


def test_fatigue_est_une_bujo_error() -> None:
    """L'erreur de fatigue peut être attrapée avec BujoError."""
    with pytest.raises(BujoError):
        verifier_fatigue(fabriquer_chaine(3), 3)


def test_fatigue_journalisee(caplog: pytest.LogCaptureFixture) -> None:
    """La fatigue de migration est journalisée au niveau ERROR."""
    with caplog.at_level(logging.ERROR, logger="bujo.entrees.migration"):
        with pytest.raises(MigrationFatigueError):
            verifier_fatigue(fabriquer_chaine(3), 3)
    assert "Fatigue de migration" in caplog.text


@pytest.mark.parametrize("seuil", [0, -1, -10])
def test_seuil_invalide(seuil: int) -> None:
    """Un seuil inférieur à 1 lève ValueError, même pour une chaîne vide."""
    with pytest.raises(ValueError, match="au moins 1"):
        verifier_fatigue([], seuil)


def test_export_depuis_entrees() -> None:
    """Les fonctions de fatigue sont exposées par le package bujo.entrees."""
    import bujo.entrees as entrees

    assert entrees.compter_migrations is compter_migrations
    assert entrees.verifier_fatigue is verifier_fatigue
    assert {"compter_migrations", "verifier_fatigue"} <= set(entrees.__all__)
