"""Tests du Daily Log."""

from collections.abc import Callable
from datetime import date, datetime, timedelta

import pytest

from bujo.entrees.entree import Entree
from bujo.entrees.etats import EtatTache
from bujo.entrees.evenement import Evenement
from bujo.entrees.note import Note
from bujo.entrees.tache import Tache
from bujo.exceptions import DateInvalideError, EntreeIntrouvableError
from bujo.organisation.daily_log import DailyLog, filtrer_a_faire, filtrer_par_type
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


@pytest.fixture
def journee_remplie(log_du_jour: DailyLog, jour: date) -> DailyLog:
    """Daily Log contenant deux tâches, un événement et une note, dans cet ordre mélangé."""
    log_du_jour.ajouter(Tache("Réviser Python", date_log=jour))
    log_du_jour.ajouter(Evenement("Partiel", jour))
    log_du_jour.ajouter(Note("Salle B204", date_log=jour))
    log_du_jour.ajouter(Tache("Rendre le TP", date_log=jour))
    return log_du_jour


def test_taches(journee_remplie: DailyLog) -> None:
    """Seules les tâches sont retournées, dans l'ordre d'ajout."""
    assert [t.nom for t in journee_remplie.taches()] == ["Réviser Python", "Rendre le TP"]
    assert all(isinstance(t, Tache) for t in journee_remplie.taches())


def test_evenements(journee_remplie: DailyLog) -> None:
    """Seuls les événements sont retournés."""
    assert [e.nom for e in journee_remplie.evenements()] == ["Partiel"]


def test_notes(journee_remplie: DailyLog) -> None:
    """Seules les notes sont retournées."""
    assert [n.nom for n in journee_remplie.notes()] == ["Salle B204"]


def test_entrees_de_type_entree_renvoie_tout(journee_remplie: DailyLog) -> None:
    """Filtrer sur la classe de base Entree renvoie toutes les entrées."""
    assert journee_remplie.entrees_de_type(Entree) == journee_remplie.entrees


def test_filtres_sur_log_vide(log_du_jour: DailyLog) -> None:
    """Un Daily Log vide renvoie des listes vides pour chaque filtre."""
    assert log_du_jour.taches() == []
    assert log_du_jour.evenements() == []
    assert log_du_jour.notes() == []
    assert log_du_jour.taches_a_faire() == []


@pytest.mark.parametrize("mauvaise_classe", [int, str, "Tache", None, Tache("Pas une classe")])
def test_entrees_de_type_invalide(log_du_jour: DailyLog, mauvaise_classe: object) -> None:
    """Un filtre sur autre chose qu'un type d'entrée lève TypeError."""
    with pytest.raises(TypeError):
        log_du_jour.entrees_de_type(mauvaise_classe)  # type: ignore[arg-type]


def test_taches_a_faire(journee_remplie: DailyLog) -> None:
    """Les tâches terminées, abandonnées, migrées ou planifiées sont exclues."""
    revision, tp = journee_remplie.taches()
    assert journee_remplie.taches_a_faire() == [revision, tp]
    revision.terminer()
    assert journee_remplie.taches_a_faire() == [tp]
    tp.abandonner()
    assert journee_remplie.taches_a_faire() == []


@pytest.mark.parametrize(
    "methode", [Tache.terminer, Tache.abandonner, Tache.marquer_migree, Tache.marquer_planifiee]
)
def test_filtrer_a_faire_exclut_les_autres_etats(methode: Callable[[Tache], None]) -> None:
    """Toute tâche sortie de l'état A_FAIRE disparaît du filtre."""
    a_garder, a_changer = Tache("Garder"), Tache("Changer")
    methode(a_changer)
    assert a_changer.etat is not EtatTache.A_FAIRE
    assert filtrer_a_faire([a_garder, a_changer]) == [a_garder]


def test_filtrer_par_type_fonction(jour: date) -> None:
    """La fonction partagée conserve l'ordre d'origine."""
    note, tache = Note("n", date_log=jour), Tache("t", date_log=jour)
    assert filtrer_par_type([note, tache, note], Note) == [note, note]


def test_filtre_suit_les_retraits(journee_remplie: DailyLog) -> None:
    """Une tâche retirée du log n'apparaît plus dans les filtres."""
    tache = journee_remplie.taches()[0]
    journee_remplie.retirer(tache.id)
    assert tache not in journee_remplie.taches()
    assert len(journee_remplie.taches_a_faire()) == 1
