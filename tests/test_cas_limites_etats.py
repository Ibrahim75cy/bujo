"""Cas limites de la machine à états : aucune action n'est possible depuis un état final.

La table ``TRANSITIONS`` ne contient que des transitions depuis ``A_FAIRE`` ; ces
tests vérifient, au niveau de la :class:`Tache` puis du :class:`Journal`, que les
quatre états finaux refusent toutes les actions sans modifier la tâche.
"""

from collections.abc import Callable
from datetime import date

import pytest

from bujo.entrees.etats import TRANSITIONS, EtatTache
from bujo.entrees.tache import Tache
from bujo.exceptions import TransitionInterditeError
from bujo.organisation.journal import Journal

JOUR = date(2026, 12, 14)
LENDEMAIN = date(2026, 12, 15)

ETATS_FINAUX = [etat for etat in EtatTache if etat is not EtatTache.A_FAIRE]

METHODES: dict[str, Callable[[Tache], None]] = {
    "terminer": Tache.terminer,
    "abandonner": Tache.abandonner,
    "marquer_migree": Tache.marquer_migree,
    "marquer_planifiee": Tache.marquer_planifiee,
}


def test_les_etats_finaux_n_ont_aucune_transition_dans_la_table() -> None:
    """Aucun état final n'apparaît comme état de départ dans la table."""
    departs = {depart for depart, _ in TRANSITIONS}
    assert departs == {EtatTache.A_FAIRE}


@pytest.mark.parametrize("etat", ETATS_FINAUX, ids=lambda e: e.name)
@pytest.mark.parametrize("methode", METHODES.values(), ids=list(METHODES))
def test_tache_dans_un_etat_final_refuse_toute_action(
    etat: EtatTache, methode: Callable[[Tache], None]
) -> None:
    """Une tâche dans un état final lève l'erreur et garde son état.

    Args:
        etat: État final de départ.
        methode: Méthode de la tâche à appeler.
    """
    tache = Tache("Réviser", date_log=JOUR, etat=etat)
    with pytest.raises(TransitionInterditeError):
        methode(tache)
    assert tache.etat is etat


@pytest.mark.parametrize("etat", ETATS_FINAUX, ids=lambda e: e.name)
def test_le_message_d_erreur_cite_l_etat_de_depart(etat: EtatTache) -> None:
    """Le message de l'erreur aide à comprendre pourquoi l'action est refusée.

    Args:
        etat: État final de départ.
    """
    tache = Tache("Réviser", date_log=JOUR, etat=etat)
    with pytest.raises(TransitionInterditeError) as erreur:
        tache.terminer()
    assert etat.name in str(erreur.value) or etat.value[0] in str(erreur.value)


def test_terminer_deux_fois_est_refuse() -> None:
    """Terminer une tâche déjà terminée est une erreur, pas une action sans effet."""
    tache = Tache("Réviser", date_log=JOUR)
    tache.terminer()
    with pytest.raises(TransitionInterditeError):
        tache.terminer()
    assert tache.etat is EtatTache.TERMINEE


@pytest.fixture
def journal() -> Journal:
    """Journal vide pour les tests de cycle de vie.

    Returns:
        Un journal neuf.
    """
    return Journal()


def _tache_terminee(journal: Journal) -> Tache:
    """Ajoute une tâche puis la termine.

    Args:
        journal: Journal où ajouter la tâche.

    Returns:
        La tâche terminée.
    """
    tache = journal.ajouter_tache("Rendre le projet", jour=JOUR)
    journal.terminer(tache.id)
    return tache


def _tache_abandonnee(journal: Journal) -> Tache:
    """Ajoute une tâche puis l'abandonne.

    Args:
        journal: Journal où ajouter la tâche.

    Returns:
        La tâche abandonnée.
    """
    tache = journal.ajouter_tache("Rendre le projet", jour=JOUR)
    journal.abandonner(tache.id)
    return tache


def _tache_migree(journal: Journal) -> Tache:
    """Ajoute une tâche puis la migre au lendemain.

    Args:
        journal: Journal où ajouter la tâche.

    Returns:
        L'ancienne tâche, désormais migrée.
    """
    tache = journal.ajouter_tache("Rendre le projet", jour=JOUR)
    journal.migrer(tache.id, LENDEMAIN)
    return tache


def _tache_planifiee(journal: Journal) -> Tache:
    """Ajoute une tâche puis la planifie dans un mois lointain.

    Args:
        journal: Journal où ajouter la tâche.

    Returns:
        L'ancienne tâche, désormais planifiée.
    """
    tache = journal.ajouter_tache("Rendre le projet", jour=JOUR)
    journal.planifier(tache.id, 2031, 3)
    return tache


PREPARATIONS = [_tache_terminee, _tache_abandonnee, _tache_migree, _tache_planifiee]

OPERATIONS: dict[str, Callable[[Journal, str], object]] = {
    "terminer": lambda j, i: j.terminer(i),
    "abandonner": lambda j, i: j.abandonner(i),
    "migrer": lambda j, i: j.migrer(i, date(2026, 12, 20)),
    "planifier": lambda j, i: j.planifier(i, 2032, 1),
}


@pytest.mark.parametrize("preparer", PREPARATIONS, ids=lambda f: f.__name__[1:])
@pytest.mark.parametrize("operation", OPERATIONS.values(), ids=list(OPERATIONS))
def test_journal_refuse_toute_operation_sur_une_tache_finale(
    journal: Journal,
    preparer: Callable[[Journal], Tache],
    operation: Callable[[Journal, str], object],
) -> None:
    """Le Journal refuse les opérations sur une tâche finale sans rien créer.

    Args:
        journal: Journal de test.
        preparer: Fonction qui amène une tâche dans un état final.
        operation: Opération du Journal à tenter.
    """
    tache = preparer(journal)
    etat_avant = tache.etat
    nombre_avant = len(journal)
    with pytest.raises(TransitionInterditeError):
        operation(journal, tache.id)
    assert tache.etat is etat_avant
    assert len(journal) == nombre_avant
