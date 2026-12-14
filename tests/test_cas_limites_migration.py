"""Cas limites de la migration : chaînes longues, changement d'année, années bissextiles."""

from datetime import date, timedelta

import pytest

from bujo.entrees.etats import EtatTache
from bujo.entrees.signifiants import Signifiant
from bujo.exceptions import DateInvalideError, MigrationFatigueError
from bujo.organisation.journal import Journal
from bujo.organisation.monthly_log import MonthlyLog

DEBUT = date(2026, 12, 1)


def _migrer_n_fois(journal: Journal, tache_id: str, n: int, depart: date) -> str:
    """Migre une tâche ``n`` fois de suite, d'un jour à l'autre.

    Args:
        journal: Journal qui contient la tâche.
        tache_id: Identifiant de la tâche de départ.
        n: Nombre de migrations.
        depart: Jour de la tâche de départ.

    Returns:
        L'identifiant de la dernière tâche de la chaîne.
    """
    for i in range(1, n + 1):
        tache_id = journal.migrer(tache_id, depart + timedelta(days=i)).id
    return tache_id


def test_longue_chaine_de_migrations_avec_seuil_eleve() -> None:
    """Avec un seuil de 10, on peut migrer 10 fois, la 11e est refusée."""
    journal = Journal(max_migrations=10)
    tache = journal.ajouter_tache("Ranger le bureau", jour=DEBUT)
    dernier_id = _migrer_n_fois(journal, tache.id, 10, DEBUT)
    chaine = journal.historique_migrations(dernier_id)
    assert len(chaine) == 11
    assert chaine[0] is tache
    assert [t.etat for t in chaine[:-1]] == [EtatTache.MIGREE] * 10
    assert chaine[-1].etat is EtatTache.A_FAIRE
    with pytest.raises(MigrationFatigueError):
        journal.migrer(dernier_id, DEBUT + timedelta(days=20))
    assert len(journal) == 11


def test_historique_depuis_un_maillon_du_milieu() -> None:
    """L'historique demandé au milieu de la chaîne s'arrête à ce maillon."""
    journal = Journal(max_migrations=5)
    tache = journal.ajouter_tache("Lire un article", jour=DEBUT)
    premiere = journal.migrer(tache.id, DEBUT + timedelta(days=1))
    _migrer_n_fois(journal, premiere.id, 3, DEBUT + timedelta(days=1))
    assert journal.historique_migrations(premiere.id) == [tache, premiere]


def test_les_dates_de_la_chaine_sont_croissantes() -> None:
    """Chaque maillon de la chaîne est rangé dans un jour plus tardif."""
    journal = Journal(max_migrations=6)
    tache = journal.ajouter_tache("Réviser", jour=DEBUT)
    dernier_id = _migrer_n_fois(journal, tache.id, 6, DEBUT)
    dates = [t.date_log for t in journal.historique_migrations(dernier_id)]
    assert dates == sorted(dates)
    assert len(set(dates)) == len(dates)


def test_planifier_reste_possible_apres_la_fatigue() -> None:
    """Une tâche fatiguée ne peut plus migrer mais peut être planifiée."""
    journal = Journal(max_migrations=3)
    tache = journal.ajouter_tache("Appeler la banque", jour=DEBUT)
    dernier_id = _migrer_n_fois(journal, tache.id, 3, DEBUT)
    planifiee = journal.planifier(dernier_id, 2031, 6)
    assert journal.trouver(dernier_id).etat is EtatTache.PLANIFIEE
    assert planifiee.date_log == date(2031, 6, 1)
    assert len(journal.historique_migrations(planifiee.id)) == 5


def test_la_chaine_planifiee_garde_le_compte_des_migrations() -> None:
    """Après planification, les migrations passées comptent toujours."""
    journal = Journal(max_migrations=3)
    tache = journal.ajouter_tache("Appeler la banque", jour=DEBUT)
    dernier_id = _migrer_n_fois(journal, tache.id, 3, DEBUT)
    planifiee = journal.planifier(dernier_id, 2031, 6)
    with pytest.raises(MigrationFatigueError):
        journal.migrer(planifiee.id, date(2031, 6, 2))


def test_migrer_du_31_decembre_au_1er_janvier() -> None:
    """La migration traverse le changement d'année et crée le mois de janvier."""
    journal = Journal()
    tache = journal.ajouter_tache("Bilan de l'année", jour=date(2026, 12, 31))
    nouvelle = journal.migrer(tache.id, date(2027, 1, 1))
    assert nouvelle.date_log == date(2027, 1, 1)
    assert nouvelle.id in journal.daily_log(date(2027, 1, 1))
    assert (2027, 1) in [(m.annee, m.mois) for m in journal.monthly_logs]


def test_migrer_mois_de_decembre_vers_janvier() -> None:
    """Clore décembre envoie les tâches à faire au 1er janvier de l'année suivante."""
    journal = Journal()
    a_faire = journal.ajouter_tache("Envoyer les vœux", jour=date(2026, 12, 20))
    terminee = journal.ajouter_tache("Acheter les cadeaux", jour=date(2026, 12, 21))
    journal.terminer(terminee.id)
    nouvelles = journal.migrer_mois(2026, 12)
    assert [t.date_log for t in nouvelles] == [date(2027, 1, 1)]
    assert nouvelles[0].origine_id == a_faire.id
    assert terminee.etat is EtatTache.TERMINEE


def test_mois_suivant_de_decembre() -> None:
    """Le mois suivant de décembre est janvier de l'année suivante."""
    assert MonthlyLog(2026, 12).mois_suivant() == (2027, 1)


def test_planifier_de_decembre_vers_janvier() -> None:
    """Une tâche de décembre peut être planifiée en janvier de l'année suivante."""
    journal = Journal()
    tache = journal.ajouter_tache("Inscription", jour=date(2030, 12, 5))
    nouvelle = journal.planifier(tache.id, 2031, 1)
    assert nouvelle.date_log == date(2031, 1, 1)
    assert nouvelle in journal.monthly_log(2031, 1).entrees


def test_planifier_dans_le_mois_de_la_tache_est_refuse() -> None:
    """Planifier dans le mois même de la tâche n'est pas planifier dans le futur."""
    journal = Journal()
    tache = journal.ajouter_tache("Inscription", jour=date(2030, 12, 5))
    with pytest.raises(DateInvalideError):
        journal.planifier(tache.id, 2030, 12)
    assert tache.etat is EtatTache.A_FAIRE


def test_planifier_vers_un_mois_13_est_refuse() -> None:
    """Un numéro de mois impossible lève une erreur et ne touche pas à la tâche."""
    journal = Journal()
    tache = journal.ajouter_tache("Inscription", jour=date(2030, 12, 5))
    with pytest.raises(DateInvalideError):
        journal.planifier(tache.id, 2031, 13)
    assert tache.etat is EtatTache.A_FAIRE


@pytest.mark.parametrize(
    ("annee", "nb_jours"),
    [(2028, 29), (2027, 28), (2000, 29), (2100, 28)],
)
def test_fevrier_selon_l_annee(annee: int, nb_jours: int) -> None:
    """Février a 29 jours les années bissextiles (règles des siècles comprises).

    Args:
        annee: Année testée.
        nb_jours: Nombre de jours attendu en février.
    """
    assert MonthlyLog(annee, 2).nb_jours == nb_jours


def test_migrer_vers_le_29_fevrier() -> None:
    """Le 29 février d'une année bissextile est un jour cible valide."""
    journal = Journal()
    tache = journal.ajouter_tache("Payer le loyer", jour=date(2028, 2, 28))
    nouvelle = journal.migrer(tache.id, date(2028, 2, 29))
    assert nouvelle.id in journal.daily_log(date(2028, 2, 29))


def test_migrer_mois_de_fevrier_bissextile() -> None:
    """Clore février 2028 envoie les tâches du 29 au 1er mars."""
    journal = Journal()
    journal.ajouter_tache("Payer le loyer", jour=date(2028, 2, 29))
    nouvelles = journal.migrer_mois(2028, 2)
    assert [t.date_log for t in nouvelles] == [date(2028, 3, 1)]


def test_la_migration_garde_tous_les_signifiants() -> None:
    """Une tâche prioritaire et marquée idée le reste après migration."""
    journal = Journal()
    signifiants = {Signifiant.PRIORITE, Signifiant.IDEE}
    tache = journal.ajouter_tache("Projet perso", jour=DEBUT, signifiants=signifiants)
    nouvelle = journal.migrer(tache.id, DEBUT + timedelta(days=1))
    assert nouvelle.signifiants == frozenset(signifiants)
    assert nouvelle.nom == tache.nom
