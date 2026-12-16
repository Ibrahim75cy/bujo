"""Tests du Journal : ajout, cycle de vie, migration, fatigue et planification."""

import logging
from datetime import date, datetime, time, timedelta

import pytest

from bujo.entrees.etats import EtatTache
from bujo.entrees.evenement import Evenement
from bujo.entrees.note import Note
from bujo.entrees.signifiants import Signifiant
from bujo.entrees.tache import Tache
from bujo.exceptions import (
    BujoError,
    DateInvalideError,
    EntreeIntrouvableError,
    MigrationFatigueError,
    MigrationInterditeError,
    NomVideError,
    PasUneTacheError,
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
    """Terminer ou abandonner une note lève PasUneTacheError (donc aussi TypeError).

    Args:
        journal: Journal vide.
        methode: Nom de la méthode du Journal appelée.
    """
    note = journal.ajouter_note("Note", jour=LUNDI)
    with pytest.raises(PasUneTacheError) as erreur:
        getattr(journal, methode)(note.id)
    assert isinstance(erreur.value, TypeError)
    assert isinstance(erreur.value, BujoError)


def test_terminer_un_evenement(journal: Journal) -> None:
    """Un événement ne se termine pas non plus : PasUneTacheError."""
    evenement = journal.ajouter_evenement("Partiel", jour=LUNDI)
    with pytest.raises(PasUneTacheError, match="n'est pas une tâche"):
        journal.terminer(evenement.id)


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


def test_taches_en_cours_sans_le_future_log(journal: Journal) -> None:
    """Les tâches rangées dans un mois (Future Log) ne sont pas en cours."""
    du_jour = journal.ajouter_tache("Du jour", jour=LUNDI)
    future = Tache("Plus tard", date_log=date(2027, 3, 1))
    journal.inserer(future, "mois")
    assert journal.taches_en_cours() == [du_jour]
    migree = journal.migrer(future.id, date(2027, 3, 1))
    assert journal.taches_en_cours() == [du_jour, migree]


# ---------------------------------------------------------------------- migration
def migrer_n_fois(journal: Journal, tache: Tache, fois: int) -> Tache:
    """Migre une tâche plusieurs fois de suite, d'un jour à l'autre.

    Args:
        journal: Journal qui contient la tâche.
        tache: Tâche de départ.
        fois: Nombre de migrations à effectuer.

    Returns:
        La dernière tâche de la chaîne.
    """
    for _ in range(fois):
        tache = journal.migrer(tache.id, tache.date_log + timedelta(days=1))
    return tache


def test_migrer(journal: Journal) -> None:
    """Migrer crée une nouvelle tâche liée à l'ancienne, qui passe à MIGREE."""
    ancienne = journal.ajouter_tache("Réviser", "chap. 3", LUNDI, [Signifiant.PRIORITE])
    nouvelle = journal.migrer(ancienne.id, MARDI)
    assert ancienne.etat is EtatTache.MIGREE
    assert ancienne.symbole() == ">"
    assert nouvelle.etat is EtatTache.A_FAIRE
    assert nouvelle.id != ancienne.id
    assert nouvelle.origine_id == ancienne.id
    assert (nouvelle.nom, nouvelle.description) == ("Réviser", "chap. 3")
    assert nouvelle.signifiants == ancienne.signifiants
    assert nouvelle.date_log == MARDI
    assert nouvelle.id in journal.daily_log(MARDI)
    assert ancienne.id in journal.daily_log(LUNDI)
    assert journal.taches_en_cours() == [nouvelle]


def test_migrer_vers_le_mois_suivant(journal: Journal) -> None:
    """Une migration peut changer de mois : le Monthly Log cible est créé."""
    tache = journal.ajouter_tache("Bilan", jour=date(2026, 12, 31))
    nouvelle = journal.migrer(tache.id, date(2027, 1, 2))
    assert nouvelle.id in journal.daily_log(date(2027, 1, 2))
    assert len(journal.monthly_logs) == 2


def test_migrer_journalise_en_info(journal: Journal, caplog: pytest.LogCaptureFixture) -> None:
    """Une migration réussie est journalisée au niveau INFO.

    Args:
        journal: Journal vide.
        caplog: Capture des logs de pytest.
    """
    tache = journal.ajouter_tache("Courses", jour=LUNDI)
    with caplog.at_level(logging.INFO, logger="bujo.organisation.journal"):
        journal.migrer(tache.id, MARDI)
    assert "Tâche migrée" in caplog.text


@pytest.mark.parametrize("vers", [LUNDI, LUNDI - timedelta(days=1), "2026-12-15", None])
def test_migrer_date_invalide(journal: Journal, vers: object) -> None:
    """Une date cible égale, antérieure ou qui n'est pas une date est refusée.

    Args:
        journal: Journal vide.
        vers: Valeur de date cible invalide.
    """
    tache = journal.ajouter_tache("Tâche", jour=LUNDI)
    with pytest.raises(DateInvalideError, match="après le"):
        journal.migrer(tache.id, vers)  # type: ignore[arg-type]
    assert tache.etat is EtatTache.A_FAIRE
    assert len(journal) == 1


@pytest.mark.parametrize("vers", [date(2027, 2, 1), date(2027, 2, 10)])
def test_migrer_depuis_le_future_log(journal: Journal, vers: date) -> None:
    """Une tâche rangée dans un mois peut être migrée vers le 1er de ce mois ou après.

    Args:
        journal: Journal vide.
        vers: Jour cible, à partir du premier jour du mois.
    """
    tache = Tache("Renouveler le passeport", date_log=date(2027, 2, 1))
    journal.inserer(tache, "mois")
    nouvelle = journal.migrer(tache.id, vers)
    assert nouvelle.date_log == vers
    assert journal.rangement(nouvelle.id) == "jour"
    assert tache.etat is EtatTache.MIGREE


def test_migrer_depuis_le_future_log_avant_le_mois(journal: Journal) -> None:
    """Une tâche du Future Log ne peut pas être migrée avant le 1er de son mois."""
    tache = Tache("Renouveler le passeport", date_log=date(2027, 2, 1))
    journal.inserer(tache, "mois")
    with pytest.raises(DateInvalideError, match="à partir du"):
        journal.migrer(tache.id, date(2027, 1, 31))
    assert tache.etat is EtatTache.A_FAIRE


def test_migrer_note_ou_evenement(journal: Journal) -> None:
    """Migrer une note ou un événement lève MigrationInterditeError."""
    note = journal.ajouter_note("Note", jour=LUNDI)
    evenement = journal.ajouter_evenement("Concert", LUNDI)
    for entree in (note, evenement):
        with pytest.raises(MigrationInterditeError):
            journal.migrer(entree.id, MARDI)
    assert len(journal) == 2


def test_migrer_tache_terminee(journal: Journal) -> None:
    """Une tâche terminée ne peut pas être migrée et aucune copie n'est créée."""
    tache = journal.ajouter_tache("Faite", jour=LUNDI)
    journal.terminer(tache.id)
    with pytest.raises(TransitionInterditeError):
        journal.migrer(tache.id, MARDI)
    assert len(journal) == 1


def test_migrer_inconnu(journal: Journal) -> None:
    """Migrer un identifiant inconnu lève EntreeIntrouvableError."""
    with pytest.raises(EntreeIntrouvableError):
        journal.migrer("inconnu", MARDI)


# ---------------------------------------------------------------------- historique
def test_historique_tache_jamais_migree(journal: Journal) -> None:
    """L'historique d'une tâche jamais migrée ne contient qu'elle-même."""
    tache = journal.ajouter_tache("Seule", jour=LUNDI)
    assert journal.historique_migrations(tache.id) == [tache]


def test_historique_de_la_plus_ancienne_a_la_plus_recente(journal: Journal) -> None:
    """L'historique remonte toute la chaîne, dans l'ordre chronologique."""
    t1 = journal.ajouter_tache("Chaîne", jour=LUNDI)
    t2 = journal.migrer(t1.id, MARDI)
    t3 = journal.migrer(t2.id, MERCREDI)
    assert journal.historique_migrations(t3.id) == [t1, t2, t3]
    assert journal.historique_migrations(t2.id) == [t1, t2]


def test_historique_maillon_supprime(journal: Journal) -> None:
    """Si un maillon a été supprimé, l'historique s'arrête proprement après lui."""
    t1 = journal.ajouter_tache("Chaîne", jour=LUNDI)
    t2 = journal.migrer(t1.id, MARDI)
    t3 = journal.migrer(t2.id, MERCREDI)
    journal.supprimer(t2.id)
    assert journal.historique_migrations(t3.id) == [t3]


def test_historique_d_une_note(journal: Journal) -> None:
    """L'historique n'a de sens que pour une tâche."""
    note = journal.ajouter_note("Note", jour=LUNDI)
    with pytest.raises(PasUneTacheError):
        journal.historique_migrations(note.id)


# ---------------------------------------------------------------------- fatigue
def test_fatigue_seuil_par_defaut(journal: Journal) -> None:
    """Trois migrations passent, la quatrième est refusée sans rien modifier."""
    tache = journal.ajouter_tache("Appeler la banque", jour=LUNDI)
    derniere = migrer_n_fois(journal, tache, 3)
    with pytest.raises(MigrationFatigueError) as info:
        journal.migrer(derniere.id, derniere.date_log + timedelta(days=1))
    assert info.value.nb_migrations == 3
    assert derniere.etat is EtatTache.A_FAIRE
    assert len(journal) == 4


def test_fatigue_journalisee_en_error(journal: Journal, caplog: pytest.LogCaptureFixture) -> None:
    """Le refus pour fatigue est journalisé au niveau ERROR.

    Args:
        journal: Journal vide.
        caplog: Capture des logs de pytest.
    """
    derniere = migrer_n_fois(journal, journal.ajouter_tache("T", jour=LUNDI), 3)
    with caplog.at_level(logging.ERROR, logger="bujo.organisation.journal"):
        with pytest.raises(MigrationFatigueError):
            journal.migrer(derniere.id, derniere.date_log + timedelta(days=1))
    assert "refusée" in caplog.text


def test_abandon_possible_apres_fatigue(journal: Journal) -> None:
    """Une tâche « fatiguée » peut toujours être abandonnée."""
    derniere = migrer_n_fois(journal, journal.ajouter_tache("T", jour=LUNDI), 3)
    journal.abandonner(derniere.id)
    assert derniere.etat is EtatTache.ABANDONNEE


@pytest.mark.parametrize("seuil", [1, 5])
def test_fatigue_seuil_personnalise(seuil: int) -> None:
    """Le seuil choisi à la création du Journal est respecté.

    Args:
        seuil: Nombre maximal de migrations.
    """
    journal = Journal(max_migrations=seuil)
    derniere = migrer_n_fois(journal, journal.ajouter_tache("T", jour=LUNDI), seuil)
    with pytest.raises(MigrationFatigueError):
        journal.migrer(derniere.id, derniere.date_log + timedelta(days=1))


def test_maillon_supprime_remet_la_fatigue_a_zero(journal: Journal) -> None:
    """Supprimer un maillon coupe la chaîne : les migrations d'avant ne comptent plus."""
    t1 = journal.ajouter_tache("T", jour=LUNDI)
    t3 = migrer_n_fois(journal, t1, 2)
    journal.supprimer(t3.origine_id)  # type: ignore[arg-type]
    t4 = journal.migrer(t3.id, t3.date_log + timedelta(days=1))
    assert journal.historique_migrations(t4.id) == [t3, t4]


# ---------------------------------------------------------------------- migrer_jour / mois
def test_migrer_jour(journal: Journal) -> None:
    """Seules les tâches à faire du jour sont migrées vers le jour cible."""
    a_faire = journal.ajouter_tache("À faire", jour=LUNDI)
    faite = journal.ajouter_tache("Faite", jour=LUNDI)
    journal.ajouter_note("Note", jour=LUNDI)
    journal.terminer(faite.id)
    nouvelles = journal.migrer_jour(LUNDI, MERCREDI)
    assert [t.origine_id for t in nouvelles] == [a_faire.id]
    assert a_faire.etat is EtatTache.MIGREE
    assert faite.etat is EtatTache.TERMINEE
    assert journal.daily_log(MERCREDI).taches_a_faire() == nouvelles


def test_migrer_jour_vide(journal: Journal) -> None:
    """Migrer un jour sans tâche ne crée rien."""
    assert journal.migrer_jour(LUNDI, MARDI) == []


@pytest.mark.parametrize("vers", [LUNDI, LUNDI - timedelta(days=3), "demain"])
def test_migrer_jour_date_invalide(journal: Journal, vers: object) -> None:
    """Le jour cible doit être une date postérieure au jour de départ.

    Args:
        journal: Journal vide.
        vers: Jour cible invalide.
    """
    journal.ajouter_tache("T", jour=LUNDI)
    with pytest.raises(DateInvalideError):
        journal.migrer_jour(LUNDI, vers)  # type: ignore[arg-type]


@pytest.mark.parametrize(
    ("de", "vers"),
    [
        ("2026-12-14", MARDI),
        (None, MARDI),
        (datetime(2026, 12, 14, 8, 0), MARDI),
        (LUNDI, datetime(2026, 12, 15, 8, 0)),
        (LUNDI, None),
    ],
    ids=["de-texte", "de-none", "de-datetime", "vers-datetime", "vers-none"],
)
def test_migrer_jour_types_invalides(journal: Journal, de: object, vers: object) -> None:
    """Un ``de`` ou un ``vers`` qui n'est pas une date lève DateInvalideError.

    Args:
        journal: Journal vide.
        de: Jour de départ, éventuellement invalide.
        vers: Jour cible, éventuellement invalide.
    """
    tache = journal.ajouter_tache("T", jour=LUNDI)
    with pytest.raises(DateInvalideError, match="doit être une date"):
        journal.migrer_jour(de, vers)  # type: ignore[arg-type]
    assert tache.etat is EtatTache.A_FAIRE


def test_migrer_jour_laisse_les_taches_fatiguees() -> None:
    """Une tâche fatiguée reste en place, les autres sont migrées."""
    journal = Journal(max_migrations=1)
    fatiguee = journal.migrer(journal.ajouter_tache("Vieille", jour=LUNDI).id, MARDI)
    fraiche = journal.ajouter_tache("Fraîche", jour=MARDI)
    nouvelles = journal.migrer_jour(MARDI, MERCREDI)
    assert [t.origine_id for t in nouvelles] == [fraiche.id]
    assert fatiguee.etat is EtatTache.A_FAIRE


def test_migrer_mois(journal: Journal) -> None:
    """Les tâches à faire du mois vont au premier jour du mois suivant."""
    t1 = journal.ajouter_tache("Début", jour=date(2026, 12, 1))
    t2 = journal.ajouter_tache("Fin", jour=date(2026, 12, 31))
    journal.ajouter_tache("Hors du mois", jour=date(2027, 1, 5))
    nouvelles = journal.migrer_mois(2026, 12)
    assert [t.origine_id for t in nouvelles] == [t1.id, t2.id]
    assert all(t.date_log == date(2027, 1, 1) for t in nouvelles)
    assert (t1.etat, t2.etat) == (EtatTache.MIGREE, EtatTache.MIGREE)


def test_migrer_mois_invalide(journal: Journal) -> None:
    """Un mois invalide lève DateInvalideError."""
    with pytest.raises(DateInvalideError):
        journal.migrer_mois(2026, 0)


# ---------------------------------------------------------------------- planification
def mois_futur() -> tuple[int, int]:
    """Retourne un mois postérieur à la fois à aujourd'hui et à décembre 2026.

    Returns:
        Le couple (année, mois) du mois suivant le plus tardif des deux.
    """
    aujourd_hui = date.today()
    annee, mois = max((aujourd_hui.year, aujourd_hui.month), (2026, 12))
    return (annee + 1, 1) if mois == 12 else (annee, mois + 1)


def test_planifier(journal: Journal) -> None:
    """Planifier range une copie dans le Monthly Log visé, l'ancienne passe à PLANIFIEE."""
    annee, mois = mois_futur()
    ancienne = journal.ajouter_tache("Vacances", "réserver", LUNDI, [Signifiant.IDEE])
    nouvelle = journal.planifier(ancienne.id, annee, mois)
    assert ancienne.etat is EtatTache.PLANIFIEE
    assert ancienne.symbole() == "<"
    assert nouvelle.origine_id == ancienne.id
    assert nouvelle.signifiants == ancienne.signifiants
    assert nouvelle.date_log == date(annee, mois, 1)
    assert journal.monthly_log(annee, mois).entrees == [nouvelle]
    assert journal.trouver(nouvelle.id) is nouvelle


def test_planifier_possible_apres_fatigue(journal: Journal) -> None:
    """Une tâche fatiguée peut toujours être planifiée."""
    derniere = migrer_n_fois(journal, journal.ajouter_tache("T", jour=LUNDI), 3)
    annee, mois = mois_futur()
    nouvelle = journal.planifier(derniere.id, annee, mois)
    assert derniere.etat is EtatTache.PLANIFIEE
    assert nouvelle.etat is EtatTache.A_FAIRE


def test_planifier_ne_compte_pas_pour_la_fatigue() -> None:
    """Après une planification, la tâche reste migrable même avec un seuil de 1."""
    journal = Journal(max_migrations=1)
    annee, mois = mois_futur()
    planifiee = journal.planifier(journal.ajouter_tache("T", jour=LUNDI).id, annee, mois)
    migree = journal.migrer(planifiee.id, planifiee.date_log + timedelta(days=1))
    assert len(journal.historique_migrations(migree.id)) == 3


def test_planifier_mois_passe_ou_courant(journal: Journal) -> None:
    """Le mois de la tâche, un mois passé ou le mois courant sont refusés."""
    tache = journal.ajouter_tache("T", jour=LUNDI)
    aujourd_hui = date.today()
    for annee, mois in [(2026, 12), (2026, 1), (aujourd_hui.year, aujourd_hui.month)]:
        with pytest.raises(DateInvalideError):
            journal.planifier(tache.id, annee, mois)
    assert tache.etat is EtatTache.A_FAIRE


def test_planifier_mois_invalide(journal: Journal) -> None:
    """Un mois hors bornes est refusé et la tâche n'est pas modifiée."""
    tache = journal.ajouter_tache("T", jour=LUNDI)
    with pytest.raises(DateInvalideError):
        journal.planifier(tache.id, 9999, 13)
    assert tache.etat is EtatTache.A_FAIRE


def test_planifier_note_ou_evenement(journal: Journal) -> None:
    """Planifier une note ou un événement lève MigrationInterditeError."""
    annee, mois = mois_futur()
    for entree in (journal.ajouter_note("N", jour=LUNDI),
                   journal.ajouter_evenement("E", LUNDI)):
        with pytest.raises(MigrationInterditeError):
            journal.planifier(entree.id, annee, mois)


def test_planifier_tache_terminee(journal: Journal) -> None:
    """Une tâche terminée ne peut pas être planifiée."""
    tache = journal.ajouter_tache("T", jour=LUNDI)
    journal.terminer(tache.id)
    annee, mois = mois_futur()
    with pytest.raises(TransitionInterditeError):
        journal.planifier(tache.id, annee, mois)
    assert len(journal) == 1


def test_migrer_mois_inclut_les_taches_planifiees(journal: Journal) -> None:
    """Les tâches planifiées dans un mois sont migrées avec lui si elles restent à faire."""
    annee, mois = mois_futur()
    planifiee = journal.planifier(journal.ajouter_tache("T", jour=LUNDI).id, annee, mois)
    nouvelles = journal.migrer_mois(annee, mois)
    assert [t.origine_id for t in nouvelles] == [planifiee.id]


# ---------------------------------------------------------------------- insertion et rangement
def test_inserer_garde_identifiant_et_etat(journal: Journal) -> None:
    """Une entrée insérée garde son identifiant et son état."""
    tache = Tache("Relue", date_log=LUNDI)
    tache.terminer()
    journal.inserer(tache)
    assert journal.trouver(tache.id) is tache
    assert tache in journal.daily_log(LUNDI).entrees
    assert journal.rangement(tache.id) == "jour"


def test_inserer_dans_un_mois(journal: Journal) -> None:
    """Une entrée insérée avec le rangement « mois » va dans le Monthly Log."""
    tache = Tache("Future", date_log=date(2027, 3, 1))
    journal.inserer(tache, "mois")
    assert tache in journal.monthly_log(2027, 3).entrees
    assert journal.rangement(tache.id) == "mois"


def test_inserer_erreurs(journal: Journal) -> None:
    """Rangement inconnu → ValueError ; identifiant déjà présent → BujoError."""
    tache = journal.ajouter_tache("T", jour=LUNDI)
    with pytest.raises(ValueError):
        journal.inserer(Note("N", date_log=LUNDI), "semaine")
    with pytest.raises(BujoError):
        journal.inserer(tache)
    assert len(journal) == 1


def test_rangement_entree_inconnue(journal: Journal) -> None:
    """Le rangement d'un identifiant inconnu lève EntreeIntrouvableError."""
    with pytest.raises(EntreeIntrouvableError):
        journal.rangement("absent")


# ---------------------------------------------------------------------- recherche
@pytest.fixture
def journal_rempli(journal: Journal) -> Journal:
    """Journal avec des entrées variées sur trois jours, pour la recherche."""
    journal.ajouter_tache("Réviser Python", "chapitre POO", MARDI, [Signifiant.PRIORITE])
    journal.terminer(journal.ajouter_tache("Courses", jour=LUNDI).id)
    journal.ajouter_evenement("Partiel de python", MERCREDI, time(9, 0))
    journal.ajouter_note("Idée", "réviser avec Nabil", LUNDI, [Signifiant.IDEE])
    return journal


def noms(entrees: list) -> list[str]:
    """Retourne les noms d'une liste d'entrées.

    Args:
        entrees: Entrées trouvées.

    Returns:
        Leurs noms, dans le même ordre.
    """
    return [e.nom for e in entrees]


def test_rechercher_sans_critere_trie_par_date(journal_rempli: Journal) -> None:
    """Sans critère, toutes les entrées sont retournées, triées par date de log."""
    attendu = ["Courses", "Idée", "Réviser Python", "Partiel de python"]
    assert noms(journal_rempli.rechercher()) == attendu


def test_rechercher_par_type_etat_signifiant(journal_rempli: Journal) -> None:
    """Les critères de type, d'état et de signifiant filtrent correctement."""
    assert noms(journal_rempli.rechercher(type_entree=Evenement)) == ["Partiel de python"]
    assert noms(journal_rempli.rechercher(etat=EtatTache.TERMINEE)) == ["Courses"]
    assert noms(journal_rempli.rechercher(signifiant=Signifiant.IDEE)) == ["Idée"]


def test_rechercher_par_periode(journal_rempli: Journal) -> None:
    """Les bornes de dates sont incluses et peuvent être utilisées seules."""
    assert noms(journal_rempli.rechercher(debut=MARDI, fin=MARDI)) == ["Réviser Python"]
    assert len(journal_rempli.rechercher(debut=MARDI)) == 2
    assert len(journal_rempli.rechercher(fin=LUNDI)) == 2


def test_rechercher_mot_cle_insensible_a_la_casse(journal_rempli: Journal) -> None:
    """Le mot-clé est cherché dans le nom et la description, sans tenir compte de la casse."""
    attendu = ["Réviser Python", "Partiel de python"]
    assert noms(journal_rempli.rechercher(mot_cle="PYTHON")) == attendu
    assert noms(journal_rempli.rechercher(mot_cle="réviser")) == ["Idée", "Réviser Python"]


def test_rechercher_criteres_combines(journal_rempli: Journal) -> None:
    """Plusieurs critères se combinent (ET logique)."""
    trouvees = journal_rempli.rechercher(type_entree=Tache, mot_cle="python")
    assert noms(trouvees) == ["Réviser Python"]
    assert journal_rempli.rechercher(type_entree=Note, etat=EtatTache.A_FAIRE) == []


def test_rechercher_periode_invalide(journal: Journal) -> None:
    """Un début postérieur à la fin lève DateInvalideError."""
    with pytest.raises(DateInvalideError):
        journal.rechercher(debut=MARDI, fin=LUNDI)


@pytest.mark.parametrize("mot_cle", [5, ["python"], b"python"])
def test_rechercher_mot_cle_invalide(journal_rempli: Journal, mot_cle: object) -> None:
    """Un mot-clé qui n'est pas une chaîne lève TypeError avec un message clair.

    Args:
        journal_rempli: Journal contenant quelques entrées.
        mot_cle: Mot-clé invalide.
    """
    with pytest.raises(TypeError, match="mot-clé doit être une chaîne"):
        journal_rempli.rechercher(mot_cle=mot_cle)  # type: ignore[arg-type]


def test_rechercher_parametre_type_entree(journal_rempli: Journal) -> None:
    """Le filtre par classe s'appelle ``type_entree`` (``type`` masquait le builtin)."""
    assert noms(journal_rempli.rechercher(type_entree=Note)) == ["Idée"]
    with pytest.raises(TypeError):
        journal_rempli.rechercher(type=Note)  # type: ignore[call-arg]
