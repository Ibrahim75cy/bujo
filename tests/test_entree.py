"""Tests de la classe abstraite Entree."""

import uuid
from collections.abc import Callable
from datetime import date, datetime

import pytest

from bujo.entrees.entree import Entree
from bujo.entrees.signifiants import Signifiant
from bujo.exceptions import DateInvalideError, NomVideError
from conftest import EntreeFactice

Fabrique = Callable[..., EntreeFactice]


def test_classe_abstraite_non_instanciable() -> None:
    """On ne peut pas instancier Entree directement."""
    with pytest.raises(TypeError):
        Entree("test")  # type: ignore[abstract]


def test_valeurs_par_defaut() -> None:
    """Sans précision : log du jour, description vide, aucun signifiant."""
    entree = EntreeFactice("Courses")
    assert entree.date_log == date.today()
    assert entree.description == ""
    assert entree.signifiants == frozenset()
    assert isinstance(entree.date_creation, datetime)


def test_identifiant_uuid4_unique(fabrique_entree: Fabrique) -> None:
    """Deux entrées de même nom ont des identifiants différents au format uuid4."""
    a, b = fabrique_entree("Même nom"), fabrique_entree("Même nom")
    assert a.id != b.id
    assert uuid.UUID(a.id).version == 4


def test_rechargement_avec_id_et_date(fabrique_entree: Fabrique) -> None:
    """entree_id et date_creation permettent de recharger une entrée existante."""
    creation = datetime(2026, 1, 1, 8, 30)
    entree = fabrique_entree("X", entree_id="id-fixe", date_creation=creation)
    assert entree.id == "id-fixe"
    assert entree.date_creation == creation


def test_nom_et_description_nettoyes(fabrique_entree: Fabrique) -> None:
    """Les espaces superflus sont retirés du nom et de la description."""
    entree = fabrique_entree("  Lire  ", description="  un livre ")
    assert entree.nom == "Lire"
    assert entree.description == "un livre"


@pytest.mark.parametrize("nom", ["", "   ", "\n\t"])
def test_nom_vide_refuse(fabrique_entree: Fabrique, nom: str) -> None:
    """Un nom vide ou blanc lève NomVideError."""
    with pytest.raises(NomVideError):
        fabrique_entree(nom)


def test_nom_non_chaine_refuse(fabrique_entree: Fabrique) -> None:
    """Un nom qui n'est pas une chaîne lève TypeError."""
    with pytest.raises(TypeError):
        fabrique_entree(42)


def test_description_non_chaine_refusee(fabrique_entree: Fabrique) -> None:
    """Une description qui n'est pas une chaîne lève TypeError."""
    with pytest.raises(TypeError):
        fabrique_entree("X", description=None)


def test_renommer(fabrique_entree: Fabrique) -> None:
    """Le setter de nom valide la nouvelle valeur."""
    entree = fabrique_entree("Ancien")
    entree.nom = "Nouveau"
    assert entree.nom == "Nouveau"
    with pytest.raises(NomVideError):
        entree.nom = " "
    assert entree.nom == "Nouveau"


def test_modifier_description(fabrique_entree: Fabrique) -> None:
    """Le setter de description fonctionne."""
    entree = fabrique_entree("X")
    entree.description = "détails"
    assert entree.description == "détails"


@pytest.mark.parametrize("mauvaise_date", ["2026-12-11", datetime(2026, 12, 11, 10, 0), 20261211])
def test_date_log_invalide(fabrique_entree: Fabrique, mauvaise_date: object) -> None:
    """Une date de log qui n'est pas une date pure lève DateInvalideError."""
    with pytest.raises(DateInvalideError):
        fabrique_entree("X", date_log=mauvaise_date)


def test_proprietes_en_lecture_seule(fabrique_entree: Fabrique) -> None:
    """L'identifiant et la date de log ne sont pas modifiables."""
    entree = fabrique_entree("X")
    with pytest.raises(AttributeError):
        entree.id = "autre"  # type: ignore[misc]
    with pytest.raises(AttributeError):
        entree.date_log = date(2000, 1, 1)  # type: ignore[misc]


def test_gestion_des_signifiants(fabrique_entree: Fabrique) -> None:
    """Ajout (idempotent), test de présence et retrait des signifiants."""
    entree = fabrique_entree("X", signifiants=[Signifiant.IDEE])
    entree.ajouter_signifiant(Signifiant.PRIORITE)
    entree.ajouter_signifiant(Signifiant.PRIORITE)
    assert entree.signifiants == {Signifiant.IDEE, Signifiant.PRIORITE}
    assert entree.a_signifiant(Signifiant.PRIORITE)
    entree.retirer_signifiant(Signifiant.PRIORITE)
    entree.retirer_signifiant(Signifiant.PRIORITE)
    assert not entree.a_signifiant(Signifiant.PRIORITE)


def test_signifiant_invalide(fabrique_entree: Fabrique) -> None:
    """Ajouter autre chose qu'un Signifiant lève TypeError."""
    with pytest.raises(TypeError):
        fabrique_entree("X").ajouter_signifiant("*")


@pytest.mark.parametrize("entree_id", ["", "   ", 123])
def test_identifiant_invalide_au_rechargement(entree_id: object) -> None:
    """Un identifiant fourni doit être une chaîne non vide.

    Args:
        entree_id: Identifiant invalide.
    """
    with pytest.raises(ValueError, match="entree_id"):
        EntreeFactice("X", entree_id=entree_id)  # type: ignore[arg-type]


@pytest.mark.parametrize("signifiants", [["*"], [Signifiant.PRIORITE, "!"], [None]])
def test_signifiant_invalide_au_constructeur(signifiants: list[object]) -> None:
    """Le constructeur refuse lui aussi tout signifiant qui n'est pas un Signifiant.

    Args:
        signifiants: Signifiants initiaux, dont au moins un invalide.
    """
    with pytest.raises(TypeError, match="Signifiant"):
        EntreeFactice("X", signifiants=signifiants)


def test_signifiants_retournes_en_copie(fabrique_entree: Fabrique) -> None:
    """La propriété signifiants ne permet pas de modifier l'entrée."""
    entree = fabrique_entree("X")
    assert isinstance(entree.signifiants, frozenset)


def test_dict_base(fabrique_entree: Fabrique, jour: date) -> None:
    """Le dictionnaire de base est sérialisable (dates ISO, symboles triés)."""
    entree = fabrique_entree("X", signifiants=[Signifiant.PRIORITE, Signifiant.IDEE])
    donnees = entree.to_dict()
    assert donnees["type"] == "EntreeFactice"
    assert donnees["id"] == entree.id
    assert donnees["date_log"] == jour.isoformat()
    assert donnees["signifiants"] == ["!", "*"]
    assert datetime.fromisoformat(donnees["date_creation"]) == entree.date_creation


def test_str_et_repr(fabrique_entree: Fabrique) -> None:
    """__str__ donne la ligne rapid logging, __repr__ le nom et l'id."""
    entree = fabrique_entree("Appeler", signifiants=[Signifiant.PRIORITE])
    assert str(entree) == "*? Appeler"
    assert "Appeler" in repr(entree) and entree.id in repr(entree)


def test_egalite_par_identifiant(fabrique_entree: Fabrique) -> None:
    """L'égalité et le hash reposent sur l'identifiant, pas sur le nom."""
    a = fabrique_entree("A", entree_id="meme-id")
    b = fabrique_entree("B", entree_id="meme-id")
    c = fabrique_entree("A")
    assert a == b and hash(a) == hash(b)
    assert a != c
    assert a != "pas une entrée"
    assert len({a, b, c}) == 2
