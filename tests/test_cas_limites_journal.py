"""Cas limites du Journal : recherche sans résultat, journal vide, sauvegarde et rechargement."""

import json
from datetime import date, time
from pathlib import Path

import pytest

from bujo.affichage.rapid_logging import rendu_mois
from bujo.entrees.etats import EtatTache
from bujo.entrees.evenement import Evenement
from bujo.entrees.note import Note
from bujo.entrees.signifiants import Signifiant
from bujo.entrees.tache import Tache
from bujo.organisation.journal import Journal
from bujo.persistance.json_store import charger, journal_vers_dict, sauvegarder

JOUR = date(2026, 12, 14)


# ---------------------------------------------------------------- recherche sans résultat
def test_recherche_dans_un_journal_vide() -> None:
    """Un journal vide ne retourne rien, avec ou sans critère."""
    journal = Journal()
    assert journal.rechercher() == []
    assert journal.rechercher(mot_cle="quoi que ce soit") == []
    assert journal.rechercher(type_entree=Tache, etat=EtatTache.A_FAIRE) == []


@pytest.mark.parametrize(
    "criteres",
    [
        {"mot_cle": "introuvable"},
        {"type_entree": Evenement},
        {"etat": EtatTache.TERMINEE},
        {"signifiant": Signifiant.IDEE},
        {"debut": date(2027, 1, 1)},
        {"fin": date(2026, 12, 1)},
        {"debut": date(2026, 12, 15), "fin": date(2026, 12, 20)},
        {"type_entree": Note, "etat": EtatTache.A_FAIRE},
    ],
    ids=["mot-cle", "type", "etat", "signifiant", "debut", "fin", "periode", "note-avec-etat"],
)
def test_recherche_sans_resultat(criteres: dict[str, object]) -> None:
    """Des critères qui ne correspondent à aucune entrée donnent une liste vide.

    Args:
        criteres: Critères passés à la recherche.
    """
    journal = Journal()
    journal.ajouter_tache("Réviser", jour=JOUR, signifiants=[Signifiant.PRIORITE])
    journal.ajouter_note("Penser au train", jour=JOUR)
    assert journal.rechercher(**criteres) == []


def test_recherche_sur_un_seul_jour() -> None:
    """Avec un début égal à la fin, seules les entrées de ce jour sont trouvées."""
    journal = Journal()
    veille = journal.ajouter_note("Veille", jour=date(2026, 12, 13))
    du_jour = journal.ajouter_note("Aujourd'hui", jour=JOUR)
    assert journal.rechercher(debut=JOUR, fin=JOUR) == [du_jour]
    assert veille not in journal.rechercher(debut=JOUR, fin=JOUR)


def test_recherche_d_un_mot_cle_present_seulement_dans_la_description() -> None:
    """Le mot-clé est aussi cherché dans la description, sans tenir compte de la casse."""
    journal = Journal()
    tache = journal.ajouter_tache("Courses", "Acheter du PAIN", jour=JOUR)
    assert journal.rechercher(mot_cle="pain") == [tache]


# ---------------------------------------------------------------- journal vide
def test_journal_vide() -> None:
    """Un journal neuf n'a ni entrée, ni tâche en cours, ni page dans l'index."""
    journal = Journal()
    assert len(journal) == 0
    assert journal.entrees == []
    assert journal.taches_en_cours() == []
    assert journal.index() == {"mois": [], "jours": [], "collections": []}


def test_l_index_ignore_les_pages_creees_mais_vides() -> None:
    """Consulter un jour crée sa page, mais une page vide n'entre pas dans l'index."""
    journal = Journal()
    journal.daily_log(JOUR)
    journal.monthly_log(2027, 1)
    assert journal.index()["mois"] == []
    assert journal.index()["jours"] == []


def test_migrer_un_jour_ou_un_mois_vide() -> None:
    """Migrer un jour ou un mois sans tâche ne crée rien."""
    journal = Journal()
    assert journal.migrer_jour(JOUR, date(2026, 12, 15)) == []
    assert journal.migrer_mois(2026, 12) == []
    assert len(journal) == 0


def test_rendu_d_un_mois_vide() -> None:
    """Le rendu d'un mois sans entrée signale que la page est vide."""
    journal = Journal()
    texte = rendu_mois(journal.monthly_log(2026, 12))
    assert len(texte.splitlines()) == 3


# ---------------------------------------------------------------- sauvegarde et chargement
def test_sauvegarder_et_charger_un_journal_vide(tmp_path: Path) -> None:
    """Un journal vide fait l'aller-retour JSON en gardant son seuil de fatigue.

    Args:
        tmp_path: Dossier temporaire fourni par pytest.
    """
    chemin = sauvegarder(Journal(max_migrations=5), tmp_path / "vide.json")
    donnees = json.loads(chemin.read_text(encoding="utf-8"))
    assert donnees["entrees"] == []
    assert donnees["collections"] == []
    recharge = charger(chemin)
    assert len(recharge) == 0
    assert recharge.max_migrations == 5
    assert recharge.index() == {"mois": [], "jours": [], "collections": []}


def test_sauvegarder_deux_fois_le_meme_fichier(tmp_path: Path) -> None:
    """Sauvegarder par-dessus un fichier existant le remplace entièrement.

    Args:
        tmp_path: Dossier temporaire fourni par pytest.
    """
    chemin = tmp_path / "journal.json"
    plein = Journal()
    plein.ajouter_note("Ancienne note", jour=JOUR)
    sauvegarder(plein, chemin)
    sauvegarder(Journal(), chemin)
    assert len(charger(chemin)) == 0


def test_journal_avec_une_collection_vide(tmp_path: Path) -> None:
    """Une collection sans entrée est conservée au rechargement.

    Args:
        tmp_path: Dossier temporaire fourni par pytest.
    """
    journal = Journal()
    journal.creer_collection("Livres à lire")
    recharge = charger(sauvegarder(journal, tmp_path / "collections.json"))
    assert [c.nom for c in recharge.collections] == ["Livres à lire"]
    assert recharge.entrees_collection("Livres à lire") == []


def test_aller_retour_des_cas_limites(tmp_path: Path) -> None:
    """Homonymes, 29 février, événement sans heure et chaîne de migrations survivent au JSON.

    Args:
        tmp_path: Dossier temporaire fourni par pytest.
    """
    journal = Journal()
    homonyme_1 = journal.ajouter_tache("Lire", jour=date(2028, 2, 29))
    homonyme_2 = journal.ajouter_tache("Lire", jour=date(2028, 2, 29))
    sans_heure = journal.ajouter_evenement("Anniversaire", jour=date(2028, 2, 29))
    migree = journal.migrer(homonyme_1.id, date(2028, 3, 1))
    recharge = charger(sauvegarder(journal, tmp_path / "limites.json"))
    assert journal_vers_dict(recharge) == journal_vers_dict(journal)
    assert recharge.trouver(homonyme_2.id).etat is EtatTache.A_FAIRE
    assert recharge.trouver(sans_heure.id).heure is None
    assert [t.id for t in recharge.historique_migrations(migree.id)] == [homonyme_1.id, migree.id]


def test_aller_retour_d_un_evenement_a_minuit(tmp_path: Path) -> None:
    """L'heure 00:00 n'est pas confondue avec « sans heure » après rechargement.

    Args:
        tmp_path: Dossier temporaire fourni par pytest.
    """
    journal = Journal()
    evenement = journal.ajouter_evenement("Nouvel an", jour=date(2027, 1, 1), heure=time(0, 0))
    recharge = charger(sauvegarder(journal, tmp_path / "minuit.json"))
    assert recharge.trouver(evenement.id).heure == time(0, 0)
