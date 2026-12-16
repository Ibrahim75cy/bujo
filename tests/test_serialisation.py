"""Tests de entree_depuis_dict (aller-retour avec to_dict et validation)."""

import json
from datetime import date, time
from typing import Any

import pytest

from bujo.entrees import Entree, EtatTache, Evenement, Note, Signifiant, Tache, entree_depuis_dict
from bujo.exceptions import BujoError, NomVideError


def _exemples(jour: date) -> list[Entree]:
    """Construit une entrée de chaque sorte, avec des champs non triviaux.

    Args:
        jour: Jour de référence.

    Returns:
        Une liste de quatre entrées.
    """
    migree = Tache("Lire", "Chapitre 3", jour, [Signifiant.PRIORITE, Signifiant.IDEE])
    migree.marquer_migree()
    return [
        migree,
        Tache("Suite", date_log=jour, origine_id=migree.id),
        Evenement("Réunion", jour, time(14, 30), "Salle B", [Signifiant.PRIORITE]),
        Note("Idée", date_log=jour),
    ]


@pytest.mark.parametrize("indice", range(4))
def test_aller_retour(jour: date, indice: int) -> None:
    """to_dict puis JSON puis entree_depuis_dict redonne une entrée identique."""
    origine = _exemples(jour)[indice]
    relue = entree_depuis_dict(json.loads(json.dumps(origine.to_dict())))
    assert type(relue) is type(origine)
    assert relue == origine
    assert relue.to_dict() == origine.to_dict()
    assert str(relue) == str(origine)


def test_aller_retour_etat_et_evenement_sans_heure(jour: date) -> None:
    """L'état d'une tâche et l'absence d'heure sont bien restitués."""
    tache = entree_depuis_dict(_exemples(jour)[0].to_dict())
    assert isinstance(tache, Tache)
    assert tache.etat is EtatTache.MIGREE
    evenement = entree_depuis_dict(Evenement("Fête", jour).to_dict())
    assert isinstance(evenement, Evenement)
    assert evenement.heure is None


def _dict_note(jour: date) -> dict[str, Any]:
    """Retourne le dictionnaire d'une note valide.

    Args:
        jour: Jour de référence.

    Returns:
        Dictionnaire modifiable.
    """
    return Note("Idée", date_log=jour).to_dict()


@pytest.mark.parametrize(
    "modification",
    [
        {"type": "Inconnu"},
        {"type": None},
        {"champ_en_trop": 1},
        {"date_log": "pas une date"},
        {"signifiants": ["?"]},
    ],
)
def test_donnees_invalides(jour: date, modification: dict[str, Any]) -> None:
    """Type inconnu, champ en trop ou valeur mal formée lèvent BujoError."""
    donnees = _dict_note(jour) | modification
    with pytest.raises(BujoError):
        entree_depuis_dict(donnees)


@pytest.mark.parametrize(
    "modification",
    [{"id": ""}, {"id": 42}, {"origine_id": 123}, {"origine_id": ""}],
    ids=["id-vide", "id-entier", "origine-entier", "origine-vide"],
)
def test_identifiants_invalides(jour: date, modification: dict[str, Any]) -> None:
    """Un identifiant ou une origine mal formés au rechargement lèvent BujoError.

    Args:
        jour: Jour de référence.
        modification: Champ remplacé dans le dictionnaire d'une tâche.
    """
    donnees = Tache("Lire", date_log=jour).to_dict() | modification
    with pytest.raises(BujoError, match="non vide"):
        entree_depuis_dict(donnees)


def test_champ_manquant(jour: date) -> None:
    """Un champ obligatoire absent lève BujoError."""
    donnees = _dict_note(jour)
    del donnees["nom"]
    with pytest.raises(BujoError, match="nom"):
        entree_depuis_dict(donnees)


def test_etat_inconnu(jour: date) -> None:
    """Un état qui n'existe pas lève BujoError."""
    donnees = Tache("T", date_log=jour).to_dict() | {"etat": "EN_COURS"}
    with pytest.raises(BujoError):
        entree_depuis_dict(donnees)


def test_erreur_metier_conservee(jour: date) -> None:
    """Une erreur métier (ici un nom vide) garde son type précis."""
    donnees = _dict_note(jour) | {"nom": "   "}
    with pytest.raises(NomVideError):
        entree_depuis_dict(donnees)


def test_pas_un_dictionnaire() -> None:
    """Une valeur qui n'est pas un dictionnaire est refusée."""
    with pytest.raises(BujoError):
        entree_depuis_dict(["Note"])  # type: ignore[arg-type]
