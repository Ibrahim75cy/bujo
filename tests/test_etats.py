"""Tests de la machine à états des tâches (table de transitions)."""

import pytest

from bujo.entrees.etats import TRANSITIONS, Action, EtatTache, diagramme_mermaid, transition
from bujo.exceptions import BujoError, TransitionInterditeError

#: Résultat attendu pour chacune des 20 combinaisons (None = transition interdite).
ATTENDU: dict[tuple[EtatTache, Action], EtatTache | None] = {
    (etat, action): None for etat in EtatTache for action in Action
}
ATTENDU.update({
    (EtatTache.A_FAIRE, Action.TERMINER): EtatTache.TERMINEE,
    (EtatTache.A_FAIRE, Action.MIGRER): EtatTache.MIGREE,
    (EtatTache.A_FAIRE, Action.PLANIFIER): EtatTache.PLANIFIEE,
    (EtatTache.A_FAIRE, Action.ABANDONNER): EtatTache.ABANDONNEE,
})


@pytest.mark.parametrize("etat", list(EtatTache), ids=lambda e: e.name)
@pytest.mark.parametrize("action", list(Action), ids=lambda a: a.name)
def test_toutes_les_combinaisons(etat: EtatTache, action: Action) -> None:
    """Les 5 états × 4 actions : seules les 4 transitions depuis A_FAIRE réussissent."""
    attendu = ATTENDU[(etat, action)]
    if attendu is None:
        with pytest.raises(TransitionInterditeError) as erreur:
            transition(etat, action)
        assert erreur.value.etat is etat
        assert erreur.value.action is action
    else:
        assert transition(etat, action) is attendu


def test_vingt_cas_et_quatre_transitions() -> None:
    """La grille couvre bien 20 cas, dont exactement 4 autorisés."""
    assert len(ATTENDU) == 20
    assert len(TRANSITIONS) == 4


def test_erreur_est_une_bujo_error() -> None:
    """Une transition interdite peut être attrapée comme BujoError."""
    with pytest.raises(BujoError, match="TERMINER"):
        transition(EtatTache.TERMINEE, Action.TERMINER)


@pytest.mark.parametrize(
    ("etat", "symbole"),
    [
        (EtatTache.A_FAIRE, "•"),
        (EtatTache.TERMINEE, "×"),
        (EtatTache.MIGREE, ">"),
        (EtatTache.PLANIFIEE, "<"),
        (EtatTache.ABANDONNEE, "•"),
    ],
)
def test_symboles(etat: EtatTache, symbole: str) -> None:
    """Chaque état a le symbole du rapid logging."""
    assert etat.symbole == symbole


def test_nom_barre_si_abandonnee() -> None:
    """Seule une tâche abandonnée a son nom barré."""
    assert EtatTache.ABANDONNEE.formater_nom("Sport") == "~~Sport~~"
    assert EtatTache.A_FAIRE.formater_nom("Sport") == "Sport"


def test_diagramme_mermaid_genere_depuis_la_table() -> None:
    """Le diagramme contient l'en-tête, chaque transition et les états finaux."""
    texte = diagramme_mermaid()
    lignes = texte.splitlines()
    assert lignes[0] == "stateDiagram-v2"
    assert "    [*] --> A_FAIRE" in lignes
    for (depart, action), arrivee in TRANSITIONS.items():
        assert f"    {depart.name} --> {arrivee.name} : {action.value}" in lignes
    for etat in (EtatTache.TERMINEE, EtatTache.MIGREE, EtatTache.PLANIFIEE, EtatTache.ABANDONNEE):
        assert f"    {etat.name} --> [*]" in lignes
    assert "    A_FAIRE --> [*]" not in lignes
