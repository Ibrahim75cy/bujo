"""Tests des collections personnalisées (classe Collection)."""

import pytest

from bujo.exceptions import EntreeIntrouvableError, NomVideError
from bujo.organisation.collection import Collection


def test_creation() -> None:
    """Une collection neuve est vide et son nom est nettoyé des espaces."""
    collection = Collection("  Livres à lire ")
    assert collection.nom == "Livres à lire"
    assert len(collection) == 0
    assert collection.ids == []
    assert "Livres à lire" in repr(collection)


@pytest.mark.parametrize("nom", ["", "   ", None, 42])
def test_nom_invalide(nom: object) -> None:
    """Un nom vide ou qui n'est pas une chaîne lève NomVideError."""
    with pytest.raises(NomVideError):
        Collection(nom)  # type: ignore[arg-type]


def test_ajouter_sans_doublon_et_dans_l_ordre() -> None:
    """Les identifiants gardent l'ordre d'ajout et ne sont jamais dupliqués."""
    collection = Collection("Projet")
    for entree_id in ("b", "a", "b"):
        collection.ajouter(entree_id)
    assert collection.ids == ["b", "a"]
    assert list(collection) == ["b", "a"]
    assert "a" in collection
    assert "c" not in collection


def test_retirer() -> None:
    """Retirer un identifiant présent fonctionne ; un absent lève une erreur."""
    collection = Collection("Projet")
    collection.ajouter("a")
    collection.retirer("a")
    assert len(collection) == 0
    with pytest.raises(EntreeIntrouvableError):
        collection.retirer("a")


def test_ids_est_une_copie() -> None:
    """Modifier la liste retournée par ids ne modifie pas la collection."""
    collection = Collection("Projet")
    collection.ajouter("a")
    collection.ids.append("intrus")
    assert collection.ids == ["a"]
