"""Cas limites des entrées : noms identiques, signifiants multiples, événements sans heure."""

from datetime import date, time

from bujo.affichage.markdown import element_liste
from bujo.affichage.rapid_logging import ligne
from bujo.entrees.etats import EtatTache
from bujo.entrees.evenement import Evenement
from bujo.entrees.serialisation import entree_depuis_dict
from bujo.entrees.signifiants import Signifiant
from bujo.entrees.tache import Tache
from bujo.organisation.journal import Journal

JOUR = date(2026, 12, 14)


# ---------------------------------------------------------------- noms identiques
def test_deux_taches_de_meme_nom_sont_distinctes() -> None:
    """Deux tâches au même nom, au même jour, ont des identifiants différents."""
    journal = Journal()
    premiere = journal.ajouter_tache("Faire les courses", jour=JOUR)
    seconde = journal.ajouter_tache("Faire les courses", jour=JOUR)
    assert premiere.id != seconde.id
    assert premiere != seconde
    assert len(journal.daily_log(JOUR)) == 2


def test_terminer_une_tache_ne_touche_pas_son_homonyme() -> None:
    """L'identifiant, pas le nom, désigne la tâche à terminer."""
    journal = Journal()
    premiere = journal.ajouter_tache("Faire les courses", jour=JOUR)
    seconde = journal.ajouter_tache("Faire les courses", jour=JOUR)
    journal.terminer(seconde.id)
    assert premiere.etat is EtatTache.A_FAIRE
    assert seconde.etat is EtatTache.TERMINEE
    assert journal.taches_en_cours() == [premiere]


def test_la_recherche_par_nom_retourne_tous_les_homonymes() -> None:
    """Le mot-clé retrouve toutes les entrées qui portent ce nom, quel que soit le type."""
    journal = Journal()
    tache = journal.ajouter_tache("Sport", jour=JOUR)
    evenement = journal.ajouter_evenement("Sport", jour=JOUR, heure=time(18, 0))
    note = journal.ajouter_note("Sport", jour=JOUR)
    assert journal.rechercher(mot_cle="sport") == [tache, evenement, note]


def test_supprimer_un_homonyme_garde_l_autre() -> None:
    """Supprimer une entrée laisse en place celle qui porte le même nom."""
    journal = Journal()
    premiere = journal.ajouter_note("Idée", jour=JOUR)
    seconde = journal.ajouter_note("Idée", jour=JOUR)
    journal.supprimer(premiere.id)
    assert premiere.id not in journal
    assert journal.trouver(seconde.id) is seconde


def test_une_collection_accepte_deux_homonymes() -> None:
    """Une collection range ses entrées par identifiant, donc les homonymes coexistent."""
    journal = Journal()
    premiere = journal.ajouter_tache("Lire", jour=JOUR)
    seconde = journal.ajouter_tache("Lire", jour=JOUR)
    journal.creer_collection("Lectures")
    journal.ajouter_a_collection("Lectures", premiere.id)
    journal.ajouter_a_collection("Lectures", seconde.id)
    assert journal.entrees_collection("Lectures") == [premiere, seconde]


# ---------------------------------------------------------------- signifiants multiples
def test_une_entree_peut_porter_les_deux_signifiants() -> None:
    """Priorité et idée se cumulent et s'affichent avant le symbole."""
    tache = Tache("Projet", date_log=JOUR, signifiants=[Signifiant.PRIORITE, Signifiant.IDEE])
    assert tache.a_signifiant(Signifiant.PRIORITE)
    assert tache.a_signifiant(Signifiant.IDEE)
    assert str(tache) == "!*• Projet"


def test_l_ordre_des_signifiants_ne_change_pas_l_affichage() -> None:
    """L'affichage ne dépend pas de l'ordre d'ajout des signifiants."""
    une = Tache("Projet", date_log=JOUR, signifiants=[Signifiant.IDEE, Signifiant.PRIORITE])
    autre = Tache("Projet", date_log=JOUR)
    autre.ajouter_signifiant(Signifiant.PRIORITE)
    autre.ajouter_signifiant(Signifiant.IDEE)
    assert str(une) == str(autre)


def test_ajouter_deux_fois_le_meme_signifiant_ne_le_double_pas() -> None:
    """Un signifiant posé deux fois n'apparaît qu'une fois."""
    tache = Tache("Projet", date_log=JOUR, signifiants=[Signifiant.PRIORITE, Signifiant.PRIORITE])
    tache.ajouter_signifiant(Signifiant.PRIORITE)
    assert tache.signifiants == frozenset({Signifiant.PRIORITE})
    assert str(tache) == "*• Projet"


def test_retirer_un_signifiant_garde_l_autre() -> None:
    """Retirer la priorité laisse le signifiant idée en place."""
    tache = Tache("Projet", date_log=JOUR, signifiants=[Signifiant.PRIORITE, Signifiant.IDEE])
    tache.retirer_signifiant(Signifiant.PRIORITE)
    assert tache.signifiants == frozenset({Signifiant.IDEE})


def test_recherche_par_chacun_des_signifiants() -> None:
    """Une entrée aux deux signifiants est trouvée par l'un comme par l'autre."""
    journal = Journal()
    double = journal.ajouter_tache(
        "Projet", jour=JOUR, signifiants=[Signifiant.PRIORITE, Signifiant.IDEE]
    )
    simple = journal.ajouter_note("Piste", jour=JOUR, signifiants=[Signifiant.IDEE])
    assert journal.rechercher(signifiant=Signifiant.PRIORITE) == [double]
    assert journal.rechercher(signifiant=Signifiant.IDEE) == [double, simple]


def test_markdown_echappe_la_priorite_avec_deux_signifiants() -> None:
    """En Markdown, l'étoile de priorité est échappée même à côté du point d'exclamation."""
    tache = Tache("Projet", date_log=JOUR, signifiants=[Signifiant.PRIORITE, Signifiant.IDEE])
    assert element_liste(tache) == r"- !\*• Projet"


def test_signifiants_multiples_apres_aller_retour_dict() -> None:
    """Les deux signifiants survivent à la conversion en dictionnaire et retour."""
    tache = Tache("Projet", date_log=JOUR, signifiants=[Signifiant.PRIORITE, Signifiant.IDEE])
    copie = entree_depuis_dict(tache.to_dict())
    assert copie.signifiants == tache.signifiants


# ---------------------------------------------------------------- événements sans heure
def test_evenement_sans_heure() -> None:
    """Un événement sans heure dure toute la journée : pas d'heure affichée."""
    evenement = Evenement("Anniversaire", JOUR)
    assert evenement.heure is None
    assert evenement.date_log == JOUR
    assert ligne(evenement) == "○ Anniversaire"
    assert element_liste(evenement) == "- ○ Anniversaire"


def test_evenement_sans_heure_en_dictionnaire() -> None:
    """L'heure absente est enregistrée à ``None`` et relue comme telle."""
    evenement = Evenement("Anniversaire", JOUR)
    donnees = evenement.to_dict()
    assert donnees["heure"] is None
    copie = entree_depuis_dict(donnees)
    assert isinstance(copie, Evenement)
    assert copie.heure is None
    assert copie.date_evenement == JOUR


def test_evenement_a_minuit_n_est_pas_un_evenement_sans_heure() -> None:
    """Minuit est une vraie heure : elle s'affiche et se distingue de « sans heure »."""
    evenement = Evenement("Nouvel an", date(2027, 1, 1), time(0, 0))
    assert evenement.heure == time(0, 0)
    assert ligne(evenement) == "○ 00:00 Nouvel an"
    assert entree_depuis_dict(evenement.to_dict()).heure == time(0, 0)


def test_calendrier_place_les_evenements_sans_heure_en_premier() -> None:
    """Dans la vue calendrier, les événements de toute la journée passent avant minuit."""
    journal = Journal()
    soir = journal.ajouter_evenement("Concert", jour=JOUR, heure=time(20, 0))
    minuit = journal.ajouter_evenement("Feu d'artifice", jour=JOUR, heure=time(0, 0))
    journee = journal.ajouter_evenement("Anniversaire", jour=JOUR)
    calendrier = journal.monthly_log(2026, 12).evenements_par_jour()
    assert calendrier == {JOUR: [journee, minuit, soir]}


def test_plusieurs_evenements_sans_heure_gardent_l_ordre_d_ajout() -> None:
    """Sans heure pour les départager, les événements restent dans l'ordre d'ajout."""
    journal = Journal()
    premier = journal.ajouter_evenement("Férié", jour=JOUR)
    second = journal.ajouter_evenement("Anniversaire", jour=JOUR)
    assert journal.monthly_log(2026, 12).evenements_par_jour()[JOUR] == [premier, second]
