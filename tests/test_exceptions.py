"""Tests des exceptions personnalisées."""

import pytest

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


@pytest.mark.parametrize(
    "classe",
    [
        EntreeIntrouvableError,
        NomVideError,
        DateInvalideError,
        TransitionInterditeError,
        MigrationInterditeError,
        MigrationFatigueError,
        PasUneTacheError,
    ],
)
def test_toutes_heritent_de_bujoerror(classe: type) -> None:
    """Chaque exception de la bibliothèque dérive de BujoError."""
    assert issubclass(classe, BujoError)


def test_entree_introuvable_garde_l_identifiant() -> None:
    """Le message et l'attribut contiennent l'identifiant recherché."""
    erreur = EntreeIntrouvableError("abc-123")
    assert erreur.entree_id == "abc-123"
    assert "abc-123" in str(erreur)


def test_nom_vide_message_par_defaut() -> None:
    """Le message par défaut de NomVideError est explicite."""
    assert "vide" in str(NomVideError())


def test_nom_vide_message_personnalise() -> None:
    """Un message personnalisé peut être passé à NomVideError."""
    assert str(NomVideError("oups")) == "oups"


def test_transition_interdite_avec_enums() -> None:
    """Le message utilise le nom des membres d'énumération."""

    class Faux:
        """Objet imitant un membre d'Enum (attribut name)."""

        def __init__(self, name: str) -> None:
            """Mémorise le nom.

            Args:
                name: Nom affiché.
            """
            self.name = name

    erreur = TransitionInterditeError(Faux("ABANDONNEE"), Faux("TERMINER"))
    assert "ABANDONNEE" in str(erreur)
    assert "TERMINER" in str(erreur)
    assert erreur.etat.name == "ABANDONNEE"


def test_transition_interdite_avec_chaines() -> None:
    """Le message fonctionne aussi avec de simples chaînes."""
    erreur = TransitionInterditeError("TERMINEE", "MIGRER")
    assert erreur.action == "MIGRER"
    assert "TERMINEE" in str(erreur)


def test_migration_fatigue_message() -> None:
    """Le message indique le nombre de migrations et les alternatives."""
    erreur = MigrationFatigueError("id-1", 3)
    assert erreur.nb_migrations == 3
    assert erreur.entree_id == "id-1"
    assert "migrée 3 fois : abandonnez-la ou planifiez-la" in str(erreur)


def test_on_peut_tout_attraper_avec_bujoerror() -> None:
    """Un seul except BujoError suffit côté application."""
    with pytest.raises(BujoError):
        raise MigrationInterditeError("une note ne se migre pas")
