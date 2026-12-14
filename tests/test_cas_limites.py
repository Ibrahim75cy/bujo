"""Tests des cas limites des entrées : aller-retour dict, transitions refusées, signifiants."""

from datetime import date, time

import pytest

from bujo import (
    Action,
    EtatTache,
    Evenement,
    MigrationFatigueError,
    NomVideError,
    Note,
    Signifiant,
    Tache,
    TransitionInterditeError,
    entree_depuis_dict,
)
from bujo.entrees.migration import compter_migrations, verifier_fatigue

ETATS_FINAUX = [e for e in EtatTache if e is not EtatTache.A_FAIRE]

METHODES = {
    Action.TERMINER: "terminer",
    Action.ABANDONNER: "abandonner",
    Action.MIGRER: "marquer_migree",
    Action.PLANIFIER: "marquer_planifiee",
}


@pytest.mark.parametrize("etat", list(EtatTache))
def test_aller_retour_dict_conserve_l_etat(etat: EtatTache) -> None:
    """Une tâche relue depuis son dictionnaire garde état, id, origine et signifiants."""
    tache = Tache(
        "Réviser",
        "chapitre 3",
        date(2026, 12, 14),
        [Signifiant.PRIORITE, Signifiant.IDEE],
        etat=etat,
        origine_id="ancienne",
    )
    copie = entree_depuis_dict(tache.to_dict())
    assert isinstance(copie, Tache)
    assert copie == tache
    assert copie.etat is etat
    assert copie.origine_id == "ancienne"
    assert copie.signifiants == tache.signifiants
    assert copie.date_creation == tache.date_creation


@pytest.mark.parametrize("heure", [None, time(0, 0), time(23, 59)])
def test_aller_retour_evenement_avec_ou_sans_heure(heure: time | None) -> None:
    """Un événement relu garde sa date et son heure, y compris minuit et 23 h 59."""
    evenement = Evenement("Concert", date(2026, 12, 31), heure)
    copie = entree_depuis_dict(evenement.to_dict())
    assert isinstance(copie, Evenement)
    assert copie.date_evenement == date(2026, 12, 31)
    assert copie.heure == heure


def test_aller_retour_note() -> None:
    """Une note relue reste une note avec la même description."""
    note = Note("Idée", "écrire au prof", signifiants=[Signifiant.IDEE])
    copie = entree_depuis_dict(note.to_dict())
    assert isinstance(copie, Note)
    assert copie.description == "écrire au prof"
    assert copie.a_signifiant(Signifiant.IDEE)


@pytest.mark.parametrize("etat", ETATS_FINAUX)
@pytest.mark.parametrize("action", list(Action))
def test_transition_refusee_laisse_l_etat_inchange(etat: EtatTache, action: Action) -> None:
    """Après une transition refusée, la tâche garde exactement son état précédent."""
    tache = Tache("Finie", etat=etat)
    with pytest.raises(TransitionInterditeError):
        getattr(tache, METHODES[action])()
    assert tache.etat is etat


@pytest.mark.parametrize("nom", ["", " ", "\t\n", "   \t  "])
def test_noms_vides_ou_blancs_refuses(nom: str) -> None:
    """Un nom vide ou composé uniquement d'espaces est refusé."""
    with pytest.raises(NomVideError):
        Tache(nom)


def test_nom_nettoye_des_espaces() -> None:
    """Les espaces autour du nom sont retirés."""
    assert Tache("  Courses  ").nom == "Courses"


def test_signifiant_ajoute_deux_fois_compte_une_fois() -> None:
    """Ajouter deux fois le même signifiant ne le duplique pas."""
    tache = Tache("x")
    tache.ajouter_signifiant(Signifiant.PRIORITE)
    tache.ajouter_signifiant(Signifiant.PRIORITE)
    assert tache.signifiants == frozenset({Signifiant.PRIORITE})


def test_retirer_signifiant_absent_sans_erreur() -> None:
    """Retirer un signifiant absent ne lève aucune erreur."""
    tache = Tache("x")
    tache.retirer_signifiant(Signifiant.IDEE)
    assert not tache.signifiants


def test_copie_relue_utilisable_dans_un_ensemble() -> None:
    """Une copie relue a le même hash : un ensemble ne la compte qu'une fois."""
    tache = Tache("x")
    assert len({tache, entree_depuis_dict(tache.to_dict())}) == 1


def test_fatigue_seuil_un_apres_une_migration() -> None:
    """Avec un seuil de 1, une seule migration suffit à bloquer la suivante."""
    premiere = Tache("x", etat=EtatTache.MIGREE)
    seconde = Tache("x", origine_id=premiere.id)
    assert compter_migrations([premiere, seconde]) == 1
    with pytest.raises(MigrationFatigueError):
        verifier_fatigue([premiere, seconde], 1)


def test_planifiees_ne_comptent_pas_dans_la_fatigue() -> None:
    """Une chaîne de planifications ne déclenche jamais la fatigue de migration."""
    chaine = [Tache("x", etat=EtatTache.PLANIFIEE) for _ in range(5)] + [Tache("x")]
    assert compter_migrations(chaine) == 0
    verifier_fatigue(chaine, 1)
