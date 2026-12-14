"""Tests des collections personnalisées (classe Collection et Journal) et de l'index."""

from datetime import date

import pytest

from bujo.exceptions import BujoError, EntreeIntrouvableError, NomVideError
from bujo.organisation.collection import Collection
from bujo.organisation.journal import Journal

LUNDI = date(2026, 12, 14)
MARDI = date(2026, 12, 15)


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


# ---------------------------------------------------------------------- collections du Journal
@pytest.fixture
def journal() -> Journal:
    """Journal avec une collection « Projet » vide."""
    journal = Journal()
    journal.creer_collection("Projet")
    return journal


def test_journal_creer_et_remplir(journal: Journal) -> None:
    """On crée des collections et on y range des entrées existantes."""
    tache = journal.ajouter_tache("Coder", jour=LUNDI)
    note = journal.ajouter_note("Idée", jour=MARDI)
    journal.ajouter_a_collection("Projet", note.id)
    journal.ajouter_a_collection(" Projet ", tache.id)
    assert journal.entrees_collection("Projet") == [note, tache]
    assert [c.nom for c in journal.collections] == ["Projet"]
    assert journal.collection("Projet").ids == [note.id, tache.id]


def test_journal_collection_erreurs(journal: Journal) -> None:
    """Doublon de nom, collection inconnue, entrée inconnue et nom vide sont refusés."""
    with pytest.raises(BujoError):
        journal.creer_collection("Projet")
    with pytest.raises(BujoError):
        journal.collection("Inconnue")
    with pytest.raises(BujoError):
        journal.ajouter_a_collection("Inconnue", "x")
    with pytest.raises(EntreeIntrouvableError):
        journal.ajouter_a_collection("Projet", "absent")
    with pytest.raises(NomVideError):
        journal.creer_collection(" ")


def test_supprimer_retire_des_collections(journal: Journal) -> None:
    """Supprimer une entrée du journal la retire aussi de ses collections."""
    tache = journal.ajouter_tache("Coder", jour=LUNDI)
    journal.ajouter_a_collection("Projet", tache.id)
    journal.creer_collection("Autre")
    journal.supprimer(tache.id)
    assert journal.entrees_collection("Projet") == []


def test_index(journal: Journal) -> None:
    """L'index liste les mois et jours non vides, et les collections avec leur taille."""
    journal.ajouter_tache("Coder", jour=MARDI)
    journal.ajouter_note("Idée", jour=LUNDI)
    journal.ajouter_a_collection("Projet", journal.ajouter_note("N", jour=date(2027, 1, 3)).id)
    journal.daily_log(date(2027, 2, 1))  # page vide : absente de l'index
    assert journal.index() == {
        "mois": ["12/2026", "01/2027"],
        "jours": ["2026-12-14", "2026-12-15", "2027-01-03"],
        "collections": ["Projet (1)"],
    }


def test_index_journal_vide() -> None:
    """Un journal vide a un index vide."""
    assert Journal().index() == {"mois": [], "jours": [], "collections": []}
