"""Tests du Journal : ajout, cycle de vie, migration, fatigue et planification."""

import logging
from datetime import date, time

import pytest

from bujo.entrees.etats import EtatTache
from bujo.entrees.evenement import Evenement
from bujo.entrees.note import Note
from bujo.entrees.signifiants import Signifiant
from bujo.entrees.tache import Tache
from bujo.exceptions import (
    DateInvalideError,
    EntreeIntrouvableError,
    NomVideError,
    TransitionInterditeError,
)
from bujo.organisation.journal import Journal

LUNDI = date(2026, 12, 14)
MARDI = date(2026, 12, 15)
MERCREDI = date(2026, 12, 16)


@pytest.fixture
def journal() -> Journal:
    """Journal vide avec le seuil de fatigue par défaut (3)."""
    return Journal()


# ---------------------------------------------------------------------- création
def test_journal_vide(journal: Journal) -> None:
    """Un journal neuf n'a ni entrée ni mois, et le seuil par défaut vaut 3."""
    assert len(journal) == 0
    assert journal.entrees == []
    assert journal.monthly_logs == []
    assert journal.max_migrations == 3
    assert "Journal(0 entrée(s), 0 mois)" == repr(journal)


@pytest.mark.parametrize("seuil", [0, -1])
def test_seuil_invalide(seuil: int) -> None:
    """Un seuil de migrations inférieur à 1 est refusé.

    Args:
        seuil: Seuil invalide testé.
    """
    with pytest.raises(ValueError):
        Journal(max_migrations=seuil)


def test_seuil_personnalise() -> None:
    """Le seuil choisi à la création est conservé."""
    assert Journal(max_migrations=5).max_migrations == 5


# ---------------------------------------------------------------------- logs à la demande
def test_monthly_log_cree_a_la_demande(journal: Journal) -> None:
    """Le Monthly Log d'un mois est créé une seule fois puis réutilisé."""
    decembre = journal.monthly_log(2026, 12)
    assert journal.monthly_log(2026, 12) is decembre
    assert journal.monthly_logs == [decembre]


def test_monthly_logs_tries(journal: Journal) -> None:
    """Les Monthly Logs sont listés dans l'ordre chronologique."""
    janvier = journal.monthly_log(2027, 1)
    decembre = journal.monthly_log(2026, 12)
    assert journal.monthly_logs == [decembre, janvier]


def test_monthly_log_invalide(journal: Journal) -> None:
    """Un mois hors bornes lève DateInvalideError et n'est pas créé."""
    with pytest.raises(DateInvalideError):
        journal.monthly_log(2026, 13)
    assert journal.monthly_logs == []


def test_daily_log_cree_son_mois(journal: Journal) -> None:
    """Demander un jour crée son Monthly Log et sa page."""
    lundi = journal.daily_log(LUNDI)
    assert lundi.date == LUNDI
    assert journal.monthly_log(2026, 12).jours == [lundi]


# ---------------------------------------------------------------------- ajout et recherche
def test_ajouter_tache(journal: Journal) -> None:
    """Une tâche ajoutée est à faire, rangée dans son jour et retrouvable."""
    tache = journal.ajouter_tache("Réviser", "chapitre 3", LUNDI, [Signifiant.PRIORITE])
    assert isinstance(tache, Tache)
    assert tache.etat is EtatTache.A_FAIRE
    assert tache.description == "chapitre 3"
    assert tache.a_signifiant(Signifiant.PRIORITE)
    assert tache.id in journal.daily_log(LUNDI)
    assert journal.trouver(tache.id) is tache


def test_ajouter_par_defaut_aujourd_hui(journal: Journal) -> None:
    """Sans jour précisé, les entrées vont dans le Daily Log d'aujourd'hui."""
    aujourd_hui = date.today()
    tache = journal.ajouter_tache("Tâche")
    note = journal.ajouter_note("Note")
    evenement = journal.ajouter_evenement("Événement")
    for entree in (tache, note, evenement):
        assert entree.date_log == aujourd_hui
        assert entree.id in journal.daily_log(aujourd_hui)


def test_ajouter_evenement(journal: Journal) -> None:
    """Un événement est rangé au jour où il a lieu, avec son heure."""
    evenement = journal.ajouter_evenement("Partiel", MARDI, time(9, 0), "amphi A")
    assert isinstance(evenement, Evenement)
    assert evenement.date_evenement == MARDI
    assert evenement.heure == time(9, 0)
    assert evenement.id in journal.daily_log(MARDI)


def test_ajouter_note(journal: Journal) -> None:
    """Une note est rangée dans le jour voulu."""
    note = journal.ajouter_note("Idée de projet", jour=LUNDI, signifiants=[Signifiant.IDEE])
    assert isinstance(note, Note)
    assert note.a_signifiant(Signifiant.IDEE)
    assert journal.trouver(note.id) is note


def test_entrees_et_contains(journal: Journal) -> None:
    """Le journal liste ses entrées dans l'ordre d'ajout et sait si un id est connu."""
    tache = journal.ajouter_tache("A", jour=LUNDI)
    note = journal.ajouter_note("B", jour=MARDI)
    assert journal.entrees == [tache, note]
    assert tache.id in journal
    assert "inconnu" not in journal
    assert len(journal) == 2


def test_ajouter_nom_vide(journal: Journal) -> None:
    """Un nom vide est refusé et rien n'est ajouté."""
    with pytest.raises(NomVideError):
        journal.ajouter_tache("   ", jour=LUNDI)
    assert len(journal) == 0


def test_ajouter_date_invalide(journal: Journal) -> None:
    """Un jour qui n'est pas une date est refusé."""
    with pytest.raises(DateInvalideError):
        journal.ajouter_note("Note", jour="2026-12-14")  # type: ignore[arg-type]


def test_trouver_inconnu(journal: Journal, caplog: pytest.LogCaptureFixture) -> None:
    """Chercher un identifiant inconnu lève EntreeIntrouvableError, journalisée en ERROR.

    Args:
        journal: Journal vide.
        caplog: Capture des logs de pytest.
    """
    with caplog.at_level(logging.ERROR, logger="bujo.organisation.journal"):
        with pytest.raises(EntreeIntrouvableError):
            journal.trouver("inconnu")
    assert "inconnu" in caplog.text


def test_ajout_journalise_en_info(journal: Journal, caplog: pytest.LogCaptureFixture) -> None:
    """Chaque ajout est journalisé au niveau INFO.

    Args:
        journal: Journal vide.
        caplog: Capture des logs de pytest.
    """
    with caplog.at_level(logging.INFO, logger="bujo.organisation.journal"):
        journal.ajouter_tache("Courses", jour=LUNDI)
    assert "Courses" in caplog.text
    assert caplog.records[-1].levelno == logging.INFO


# ---------------------------------------------------------------------- cycle de vie
def test_terminer(journal: Journal) -> None:
    """Terminer une tâche à faire la passe à TERMINEE."""
    tache = journal.ajouter_tache("Rendre le TP", jour=LUNDI)
    assert journal.terminer(tache.id) is tache
    assert tache.etat is EtatTache.TERMINEE


def test_terminer_deux_fois(journal: Journal, caplog: pytest.LogCaptureFixture) -> None:
    """Terminer une tâche déjà terminée est refusé et journalisé en ERROR.

    Args:
        journal: Journal vide.
        caplog: Capture des logs de pytest.
    """
    tache = journal.ajouter_tache("Rendre le TP", jour=LUNDI)
    journal.terminer(tache.id)
    with caplog.at_level(logging.ERROR, logger="bujo.organisation.journal"):
        with pytest.raises(TransitionInterditeError):
            journal.terminer(tache.id)
    assert "Impossible de terminer" in caplog.text


def test_abandonner(journal: Journal) -> None:
    """Abandonner une tâche la passe à ABANDONNEE."""
    tache = journal.ajouter_tache("Ranger la cave", jour=LUNDI)
    journal.abandonner(tache.id)
    assert tache.etat is EtatTache.ABANDONNEE


def test_abandonner_tache_terminee(journal: Journal) -> None:
    """On ne peut pas abandonner une tâche déjà terminée."""
    tache = journal.ajouter_tache("Ranger la cave", jour=LUNDI)
    journal.terminer(tache.id)
    with pytest.raises(TransitionInterditeError):
        journal.abandonner(tache.id)


@pytest.mark.parametrize("methode", ["terminer", "abandonner"])
def test_cycle_de_vie_sur_une_note(journal: Journal, methode: str) -> None:
    """Terminer ou abandonner une note lève TypeError.

    Args:
        journal: Journal vide.
        methode: Nom de la méthode du Journal appelée.
    """
    note = journal.ajouter_note("Note", jour=LUNDI)
    with pytest.raises(TypeError):
        getattr(journal, methode)(note.id)


def test_terminer_inconnu(journal: Journal) -> None:
    """Terminer un identifiant inconnu lève EntreeIntrouvableError."""
    with pytest.raises(EntreeIntrouvableError):
        journal.terminer("inconnu")


def test_supprimer(journal: Journal) -> None:
    """Une entrée supprimée disparaît de l'index et de son Daily Log."""
    note = journal.ajouter_note("Note", jour=LUNDI)
    assert journal.supprimer(note.id) is note
    assert note.id not in journal
    assert note.id not in journal.daily_log(LUNDI)
    with pytest.raises(EntreeIntrouvableError):
        journal.trouver(note.id)


def test_supprimer_inconnu(journal: Journal) -> None:
    """Supprimer un identifiant inconnu lève EntreeIntrouvableError."""
    with pytest.raises(EntreeIntrouvableError):
        journal.supprimer("inconnu")


def test_taches_en_cours(journal: Journal) -> None:
    """Seules les tâches à faire sont listées, de la plus ancienne à la plus récente."""
    recente = journal.ajouter_tache("Récente", jour=MERCREDI)
    ancienne = journal.ajouter_tache("Ancienne", jour=LUNDI)
    terminee = journal.ajouter_tache("Terminée", jour=MARDI)
    journal.ajouter_note("Pas une tâche", jour=MARDI)
    journal.terminer(terminee.id)
    assert journal.taches_en_cours() == [ancienne, recente]
