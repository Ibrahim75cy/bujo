"""Tests de l'export Markdown des jours et des mois."""

from datetime import date, time
from pathlib import Path

import pytest

from bujo.affichage.markdown import (
    element_liste,
    markdown_future_log,
    markdown_jour,
    markdown_mois,
)
from bujo.entrees.signifiants import Signifiant
from bujo.entrees.tache import Tache
from bujo.exceptions import BujoError
from bujo.organisation.future_log import FutureLog
from bujo.organisation.journal import Journal

LUNDI = date(2026, 12, 14)


@pytest.fixture
def journal() -> Journal:
    """Journal avec une tâche prioritaire, une tâche abandonnée et un événement le lundi."""
    journal = Journal()
    journal.ajouter_tache("Réviser", jour=LUNDI, signifiants=[Signifiant.PRIORITE])
    journal.abandonner(journal.ajouter_tache("Ranger", jour=LUNDI).id)
    journal.ajouter_evenement("Partiel", LUNDI, time(9, 30))
    return journal


def test_element_liste_echappe_la_priorite() -> None:
    """Le signifiant * est échappé pour ne pas déclencher l'italique."""
    tache = Tache("Réviser", date_log=LUNDI, signifiants=[Signifiant.PRIORITE])
    assert element_liste(tache) == "- \\*• Réviser"


def test_markdown_jour(journal: Journal) -> None:
    """Un jour donne un titre de niveau 2 et une liste, tâche abandonnée barrée."""
    assert markdown_jour(journal.daily_log(LUNDI)) == (
        "## Lundi 14 décembre 2026\n\n"
        "- \\*• Réviser\n"
        "- • ~~Ranger~~\n"
        "- ○ 09:30 Partiel\n"
    )


def test_markdown_jour_vide() -> None:
    """Un jour vide affiche une mention en italique."""
    assert markdown_jour(Journal().daily_log(LUNDI)).endswith("_(aucune entrée)_\n")


def test_markdown_mois(journal: Journal) -> None:
    """Un mois donne un titre de niveau 1, ses tâches propres puis ses jours."""
    journal.inserer(Tache("Du mois", date_log=date(2026, 12, 1)), "mois")
    texte = markdown_mois(journal.monthly_log(2026, 12))
    assert texte.startswith("# Décembre 2026\n\n## Tâches du mois\n\n- • Du mois\n")
    assert "## Lundi 14 décembre 2026\n\n- \\*• Réviser" in texte


def test_markdown_mois_vide() -> None:
    """Un mois vide affiche une mention en italique."""
    assert markdown_mois(Journal().monthly_log(2027, 1)) == "# Janvier 2027\n\n_(aucune entrée)_\n"


def test_ecriture_dans_un_fichier(journal: Journal, tmp_path: Path) -> None:
    """Avec un chemin, le Markdown est aussi écrit dans le fichier, en UTF-8."""
    jour = tmp_path / "jour.md"
    mois = tmp_path / "mois.md"
    texte_jour = markdown_jour(journal.daily_log(LUNDI), jour)
    texte_mois = markdown_mois(journal.monthly_log(2026, 12), str(mois))
    assert jour.read_text(encoding="utf-8") == texte_jour
    assert mois.read_text(encoding="utf-8") == texte_mois


def test_ecriture_impossible(journal: Journal, tmp_path: Path) -> None:
    """Un dossier inexistant lève BujoError."""
    with pytest.raises(BujoError):
        markdown_jour(journal.daily_log(LUNDI), tmp_path / "absent" / "jour.md")


def test_markdown_future_log(tmp_path: Path) -> None:
    """Le Future Log s'exporte avec une section par mois, même vide, et s'écrit en fichier."""
    journal = Journal()
    tache = journal.ajouter_tache("Réserver les vacances", jour=date(2026, 12, 14),
                                  signifiants=[Signifiant.PRIORITE])
    journal.planifier(tache.id, 2027, 1)
    chemin = tmp_path / "future_log.md"
    texte = markdown_future_log(FutureLog(journal, 2026, 12, nb_mois=2), chemin)
    assert texte == (
        "# Future Log\n\n## Décembre 2026\n\n_(aucune entrée)_\n"
        "\n## Janvier 2027\n\n- \\*• Réserver les vacances\n"
    )
    assert chemin.read_text(encoding="utf-8") == texte
