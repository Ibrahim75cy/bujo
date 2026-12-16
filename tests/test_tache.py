"""Tests de la classe Tache (cycle de vie et sérialisation)."""

from collections.abc import Callable
from datetime import date

import pytest

from bujo.entrees.entree import Entree
from bujo.entrees.etats import EtatTache
from bujo.entrees.signifiants import Signifiant
from bujo.entrees.tache import Tache
from bujo.exceptions import NomVideError, TransitionInterditeError


def test_tache_par_defaut(jour: date) -> None:
    """Une nouvelle tâche est à faire, sans origine, et c'est une Entree."""
    tache = Tache("Réviser Python", date_log=jour)
    assert isinstance(tache, Entree)
    assert tache.etat is EtatTache.A_FAIRE
    assert tache.origine_id is None
    assert tache.symbole() == "•"
    assert str(tache) == "• Réviser Python"


@pytest.mark.parametrize(
    ("methode", "etat", "symbole"),
    [
        (Tache.terminer, EtatTache.TERMINEE, "×"),
        (Tache.marquer_migree, EtatTache.MIGREE, ">"),
        (Tache.marquer_planifiee, EtatTache.PLANIFIEE, "<"),
        (Tache.abandonner, EtatTache.ABANDONNEE, "•"),
    ],
)
def test_cycle_de_vie(
    jour: date, methode: Callable[[Tache], None], etat: EtatTache, symbole: str
) -> None:
    """Chaque méthode fait passer la tâche dans le bon état, une seule fois."""
    tache = Tache("Courses", date_log=jour)
    methode(tache)
    assert tache.etat is etat
    assert tache.symbole() == symbole
    with pytest.raises(TransitionInterditeError):
        methode(tache)


def test_abandonnee_nom_barre(jour: date) -> None:
    """Une tâche abandonnée s'affiche avec son nom barré, signifiants conservés."""
    tache = Tache("Sport", date_log=jour, signifiants=[Signifiant.PRIORITE])
    tache.abandonner()
    assert str(tache) == "*• ~~Sport~~"


def test_terminer_apres_abandon_interdit(jour: date) -> None:
    """On ne peut pas terminer une tâche abandonnée."""
    tache = Tache("Sport", date_log=jour)
    tache.abandonner()
    with pytest.raises(TransitionInterditeError):
        tache.terminer()
    assert tache.etat is EtatTache.ABANDONNEE


def test_etat_en_lecture_seule(jour: date) -> None:
    """L'état et l'origine ne se modifient pas directement."""
    tache = Tache("Lire", date_log=jour)
    with pytest.raises(AttributeError):
        tache.etat = EtatTache.TERMINEE  # type: ignore[misc]
    with pytest.raises(AttributeError):
        tache.origine_id = "x"  # type: ignore[misc]


def test_etat_initial_et_origine(jour: date) -> None:
    """L'état et l'origine peuvent être fournis (rechargement, migration)."""
    tache = Tache("Lire", date_log=jour, etat=EtatTache.MIGREE, origine_id="abc")
    assert tache.etat is EtatTache.MIGREE
    assert tache.origine_id == "abc"


def test_etat_invalide(jour: date) -> None:
    """Un état qui n'est pas un EtatTache est refusé."""
    with pytest.raises(TypeError):
        Tache("Lire", date_log=jour, etat="A_FAIRE")  # type: ignore[arg-type]


@pytest.mark.parametrize("origine_id", [123, "", "   "])
def test_origine_invalide(jour: date, origine_id: object) -> None:
    """L'origine d'une tâche doit être None ou une chaîne non vide.

    Args:
        jour: Jour de référence.
        origine_id: Origine invalide.
    """
    with pytest.raises(ValueError, match="origine_id"):
        Tache("Lire", date_log=jour, origine_id=origine_id)  # type: ignore[arg-type]


def test_nom_vide() -> None:
    """Une tâche sans nom est refusée."""
    with pytest.raises(NomVideError):
        Tache("   ")


def test_to_dict(jour: date) -> None:
    """to_dict ajoute l'état (par son nom) et l'origine aux champs communs."""
    tache = Tache("Lire", "Un chapitre", jour, [Signifiant.IDEE], origine_id="abc")
    tache.terminer()
    donnees = tache.to_dict()
    assert donnees["type"] == "Tache"
    assert donnees["etat"] == "TERMINEE"
    assert donnees["origine_id"] == "abc"
    assert donnees["signifiants"] == ["!"]
    assert donnees["date_log"] == "2026-12-11"
