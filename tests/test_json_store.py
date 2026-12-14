"""Tests de la persistance JSON : aller-retour, écriture atomique et fichiers corrompus."""

import json
import os
from datetime import date, time
from pathlib import Path
from typing import Any

import pytest

from bujo.entrees.signifiants import Signifiant
from bujo.exceptions import BujoError
from bujo.organisation.journal import Journal
from bujo.persistance.json_store import (
    VERSION_FORMAT,
    charger,
    journal_depuis_dict,
    journal_vers_dict,
    sauvegarder,
)

LUNDI = date(2026, 12, 14)
MARDI = date(2026, 12, 15)


@pytest.fixture
def journal() -> Journal:
    """Journal varié : tâches dans tous les états, événements, notes et signifiants."""
    journal = Journal(max_migrations=5)
    migree = journal.ajouter_tache("Réviser", "chapitre 3", LUNDI, [Signifiant.PRIORITE])
    journal.migrer(migree.id, MARDI)
    journal.terminer(journal.ajouter_tache("Courses", jour=LUNDI).id)
    journal.abandonner(journal.ajouter_tache("Ranger", jour=LUNDI).id)
    journal.planifier(journal.ajouter_tache("Vacances", jour=LUNDI).id, LUNDI.year + 1, 6)
    journal.ajouter_evenement("Partiel", LUNDI, time(9, 30), "amphi A")
    journal.ajouter_evenement("Anniversaire", MARDI)
    note = journal.ajouter_note("Idée de projet", jour=MARDI, signifiants=[Signifiant.IDEE])
    journal.creer_collection("Projet")
    journal.ajouter_a_collection("Projet", note.id)
    journal.creer_collection("Vide")
    return journal


def ecrire_json(chemin: Path, donnees: Any) -> Path:
    """Écrit des données en JSON dans un fichier de test.

    Args:
        chemin: Fichier à écrire.
        donnees: Données à encoder.

    Returns:
        Le chemin du fichier.
    """
    chemin.write_text(json.dumps(donnees), encoding="utf-8")
    return chemin


# ---------------------------------------------------------------------- aller-retour
def test_aller_retour_identique(journal: Journal, tmp_path: Path) -> None:
    """Sauvegarder puis charger redonne exactement les mêmes entrées et le même seuil."""
    chemin = sauvegarder(journal, tmp_path / "journal.json")
    relu = charger(chemin)
    assert relu.max_migrations == 5
    assert [e.to_dict() for e in relu.entrees] == [e.to_dict() for e in journal.entrees]
    assert [relu.rangement(e.id) for e in relu.entrees] == \
        [journal.rangement(e.id) for e in journal.entrees]
    assert journal_vers_dict(relu) == journal_vers_dict(journal)


def test_aller_retour_garde_les_chaines_de_migration(journal: Journal, tmp_path: Path) -> None:
    """Après rechargement, l'historique de migration se reconstruit via origine_id."""
    derniere = journal.daily_log(MARDI).taches()[0]
    relu = charger(sauvegarder(journal, tmp_path / "j.json"))
    chaine = relu.historique_migrations(derniere.id)
    assert [t.id for t in chaine] == [t.id for t in journal.historique_migrations(derniere.id)]
    assert len(chaine) == 2


def test_journal_vide(tmp_path: Path) -> None:
    """Un journal vide se sauvegarde et se recharge."""
    relu = charger(sauvegarder(Journal(), tmp_path / "vide.json"))
    assert len(relu) == 0
    assert relu.max_migrations == 3


def test_fichier_lisible_avec_version(journal: Journal, tmp_path: Path) -> None:
    """Le fichier est du JSON UTF-8 lisible qui contient la version du format."""
    chemin = sauvegarder(journal, tmp_path / "j.json")
    texte = chemin.read_text(encoding="utf-8")
    assert "Réviser" in texte
    assert json.loads(texte)["version"] == VERSION_FORMAT


# ---------------------------------------------------------------------- écriture atomique
def test_remplace_sans_laisser_de_fichier_temporaire(journal: Journal, tmp_path: Path) -> None:
    """Une nouvelle sauvegarde remplace l'ancienne et aucun fichier .tmp ne reste."""
    chemin = tmp_path / "j.json"
    sauvegarder(Journal(), chemin)
    sauvegarder(journal, chemin)
    assert len(charger(chemin)) == len(journal)
    assert [p.name for p in tmp_path.iterdir()] == ["j.json"]


@pytest.mark.skipif(os.name != "posix", reason="droits Unix seulement")
def test_droits_du_fichier(journal: Journal, tmp_path: Path) -> None:
    """Le fichier n'est lisible et modifiable que par son propriétaire."""
    chemin = sauvegarder(journal, tmp_path / "j.json")
    assert chemin.stat().st_mode & 0o777 == 0o600


def test_dossier_absent(journal: Journal, tmp_path: Path) -> None:
    """Sauvegarder dans un dossier inexistant lève BujoError."""
    with pytest.raises(BujoError, match="Impossible d'écrire"):
        sauvegarder(journal, tmp_path / "absent" / "j.json")


def test_echec_du_remplacement_nettoie(journal: Journal, tmp_path: Path,
                                       monkeypatch: pytest.MonkeyPatch) -> None:
    """Si os.replace échoue, le fichier temporaire est supprimé et l'ancien reste intact."""
    chemin = sauvegarder(Journal(), tmp_path / "j.json")
    avant = chemin.read_text(encoding="utf-8")

    def echouer(source: str, cible: str) -> None:
        """Simule une panne pendant le remplacement.

        Args:
            source: Fichier temporaire.
            cible: Fichier visé.

        Raises:
            OSError: Toujours.
        """
        raise OSError("disque plein")

    monkeypatch.setattr(os, "replace", echouer)
    with pytest.raises(BujoError, match="disque plein"):
        sauvegarder(journal, chemin)
    assert chemin.read_text(encoding="utf-8") == avant
    assert [p.name for p in tmp_path.iterdir()] == ["j.json"]


# ---------------------------------------------------------------------- fichiers invalides
def test_fichier_introuvable(tmp_path: Path) -> None:
    """Charger un fichier absent lève BujoError."""
    with pytest.raises(BujoError, match="Impossible de lire"):
        charger(tmp_path / "absent.json")


@pytest.mark.parametrize("contenu", ["{pas du json", "", "[1, 2"])
def test_json_invalide(tmp_path: Path, contenu: str) -> None:
    """Un fichier qui n'est pas du JSON valide lève BujoError."""
    chemin = tmp_path / "corrompu.json"
    chemin.write_text(contenu, encoding="utf-8")
    with pytest.raises(BujoError, match="JSON valide"):
        charger(chemin)


def test_encodage_invalide(tmp_path: Path) -> None:
    """Un fichier qui n'est pas en UTF-8 lève BujoError."""
    chemin = tmp_path / "latin1.json"
    chemin.write_bytes(b"\xff\xfe\x00")
    with pytest.raises(BujoError):
        charger(chemin)


def valide() -> dict[str, Any]:
    """Retourne le dictionnaire d'un petit journal valide, à abîmer dans les tests.

    Returns:
        Dictionnaire au format de fichier.
    """
    journal = Journal()
    journal.ajouter_a_collection(journal.creer_collection("C").nom,
                                 journal.ajouter_tache("T", jour=LUNDI).id)
    return journal_vers_dict(journal)


@pytest.mark.parametrize("abimer", [
    lambda d: [d],
    lambda d: d.pop("version"),
    lambda d: d.update(inconnu=1),
    lambda d: d.update(version=99),
    lambda d: d.update(max_migrations="3"),
    lambda d: d.update(max_migrations=True),
    lambda d: d.update(max_migrations=0),
    lambda d: d.update(entrees={}),
    lambda d: d["entrees"].append("texte"),
    lambda d: d["entrees"][0].pop("rangement"),
    lambda d: d["entrees"][0].update(rangement="semaine"),
    lambda d: d["entrees"][0]["entree"].update(type="Inconnu"),
    lambda d: d["entrees"][0]["entree"].pop("nom"),
    lambda d: d["entrees"][0]["entree"].update(date_log="hier"),
    lambda d: d["entrees"].append(d["entrees"][0]),
    lambda d: d.update(collections={}),
    lambda d: d["collections"].append(["C"]),
    lambda d: d["collections"][0].pop("nom"),
    lambda d: d["collections"][0].update(nom=3),
    lambda d: d["collections"][0].update(entrees="id"),
    lambda d: d["collections"][0].update(nom=" "),
    lambda d: d["collections"].append(d["collections"][0]),
    lambda d: d["collections"][0]["entrees"].append("absent"),
    lambda d: d["collections"][0]["entrees"].append(7),
])
def test_contenu_invalide(tmp_path: Path, abimer: Any) -> None:
    """Chaque type de corruption (racine, types, champs, doublons) lève BujoError."""
    donnees = valide()
    resultat = abimer(donnees)
    if isinstance(resultat, list):
        donnees = resultat
    with pytest.raises(BujoError):
        charger(ecrire_json(tmp_path / "j.json", donnees))


def test_erreur_journalisee(tmp_path: Path, caplog: pytest.LogCaptureFixture) -> None:
    """Un fichier invalide est signalé au niveau ERROR."""
    with pytest.raises(BujoError):
        charger(ecrire_json(tmp_path / "j.json", {"version": 1}))
    assert any(r.levelname == "ERROR" for r in caplog.records)


def test_journal_depuis_dict_valide() -> None:
    """journal_depuis_dict reconstruit un journal depuis un dictionnaire en mémoire."""
    assert len(journal_depuis_dict(valide())) == 1


def test_aller_retour_collections(journal: Journal, tmp_path: Path) -> None:
    """Les collections, leurs entrées et leur ordre sont conservés."""
    relu = charger(sauvegarder(journal, tmp_path / "j.json"))
    assert [c.nom for c in relu.collections] == ["Projet", "Vide"]
    assert relu.collection("Projet").ids == journal.collection("Projet").ids
    assert relu.index() == journal.index()
