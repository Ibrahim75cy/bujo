"""Tests du rendu texte (rapid logging) des Daily Logs et Monthly Logs."""

from datetime import date, time

import pytest

from bujo.affichage.rapid_logging import (
    PAGE_VIDE,
    ligne,
    rendu_future_log,
    rendu_jour,
    rendu_mois,
    titre_jour,
    titre_mois,
)
from bujo.entrees.evenement import Evenement
from bujo.entrees.note import Note
from bujo.entrees.signifiants import Signifiant
from bujo.entrees.tache import Tache
from bujo.organisation.future_log import FutureLog
from bujo.organisation.journal import Journal

LUNDI = date(2026, 12, 14)


def test_titres() -> None:
    """Les titres sont en français, avec majuscule initiale."""
    assert titre_jour(LUNDI) == "Lundi 14 décembre 2026"
    assert titre_jour(date(2027, 8, 1)) == "Dimanche 1 août 2027"
    assert titre_mois(2027, 2) == "Février 2027"


@pytest.mark.parametrize("action, attendu", [
    (None, "• Tâche"),
    (Tache.terminer, "× Tâche"),
    (Tache.marquer_migree, "> Tâche"),
    (Tache.marquer_planifiee, "< Tâche"),
    (Tache.abandonner, "• ~~Tâche~~"),
])
def test_ligne_tache_selon_etat(action: object, attendu: str) -> None:
    """Chaque état de tâche a son symbole ; une tâche abandonnée est barrée."""
    tache = Tache("Tâche", date_log=LUNDI)
    if action is not None:
        action(tache)  # type: ignore[operator]
    assert ligne(tache) == attendu


def test_ligne_evenement_note_et_signifiants() -> None:
    """Événements (avec ou sans heure), notes et signifiants placés devant."""
    assert ligne(Evenement("Partiel", LUNDI, time(9, 5))) == "○ 09:05 Partiel"
    assert ligne(Evenement("Fête", LUNDI)) == "○ Fête"
    assert ligne(Note("Penser au cadeau", date_log=LUNDI)) == "– Penser au cadeau"
    tache = Tache("Urgent", date_log=LUNDI, signifiants=[Signifiant.PRIORITE, Signifiant.IDEE])
    assert ligne(tache) == "!*• Urgent"
    assert ligne(Evenement("Oral", LUNDI, time(14, 0), signifiants=[Signifiant.PRIORITE])) \
        == "*○ 14:00 Oral"


def test_rendu_jour() -> None:
    """Le rendu d'un jour contient le titre puis une ligne par entrée, dans l'ordre."""
    journal = Journal()
    journal.ajouter_tache("Réviser", jour=LUNDI, signifiants=[Signifiant.PRIORITE])
    journal.ajouter_evenement("Partiel", LUNDI, time(9, 30))
    journal.ajouter_note("Idée", jour=LUNDI)
    assert rendu_jour(journal.daily_log(LUNDI)) == (
        "Lundi 14 décembre 2026\n*• Réviser\n○ 09:30 Partiel\n– Idée"
    )


def test_rendu_jour_vide() -> None:
    """Un jour sans entrée l'indique clairement."""
    assert rendu_jour(Journal().daily_log(LUNDI)).endswith(PAGE_VIDE)


def test_rendu_mois() -> None:
    """Le mois affiche ses tâches propres puis les jours non vides, indentés."""
    journal = Journal()
    journal.ajouter_tache("Avant", jour=date(2026, 12, 1))
    journal.ajouter_note("Après", jour=LUNDI)
    journal.daily_log(date(2026, 12, 5))  # jour vide : non affiché
    journal.inserer(Tache("Du mois", date_log=date(2026, 12, 1)), "mois")
    texte = rendu_mois(journal.monthly_log(2026, 12))
    assert texte.splitlines() == [
        "Décembre 2026", "=" * 13,
        "", "Tâches du mois", "  • Du mois",
        "", "Mardi 1 décembre 2026", "  • Avant",
        "", "Lundi 14 décembre 2026", "  – Après",
    ]


def test_rendu_mois_vide() -> None:
    """Un mois sans entrée l'indique clairement."""
    assert rendu_mois(Journal().monthly_log(2027, 1)) == f"Janvier 2027\n{'=' * 12}\n{PAGE_VIDE}"


def test_rendu_future_log() -> None:
    """Le Future Log affiche chaque mois à venir, vide ou avec ses tâches planifiées."""
    journal = Journal()
    tache = journal.ajouter_tache("Réserver les vacances", jour=LUNDI,
                                  signifiants=[Signifiant.PRIORITE])
    journal.planifier(tache.id, 2027, 2)
    texte = rendu_future_log(FutureLog(journal, 2027, 1, nb_mois=2))
    assert texte == "\n".join([
        "Future Log", "==========",
        "", "Janvier 2027", f"  {PAGE_VIDE}",
        "", "Février 2027", "  *• Réserver les vacances",
    ])
