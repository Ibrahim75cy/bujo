"""Reconstruction d'une entrée à partir du dictionnaire produit par ``to_dict``.

C'est l'opération inverse de :meth:`Entree.to_dict` : elle sert à la
persistance JSON. Les données venant d'un fichier ne sont pas sûres, elles
sont donc validées : type inconnu, champ manquant, champ en trop ou valeur
mal formée lèvent une :class:`~bujo.exceptions.BujoError`.
"""

import logging
from collections.abc import Callable
from datetime import date, datetime, time
from typing import Any

from bujo.entrees.entree import Entree
from bujo.entrees.etats import EtatTache
from bujo.entrees.evenement import Evenement
from bujo.entrees.note import Note
from bujo.entrees.signifiants import Signifiant
from bujo.entrees.tache import Tache
from bujo.exceptions import BujoError

logger = logging.getLogger(__name__)

#: Champs présents dans le dictionnaire de toute entrée (voir ``Entree._dict_base``).
CHAMPS_COMMUNS: frozenset[str] = frozenset(
    {"type", "id", "nom", "description", "date_creation", "date_log", "signifiants"}
)


def _commun(donnees: dict[str, Any]) -> dict[str, Any]:
    """Convertit les champs communs en arguments nommés du constructeur.

    Args:
        donnees: Dictionnaire déjà vérifié (bons noms de champs).

    Returns:
        Arguments nommés communs à Tache, Evenement et Note.
    """
    return {
        "nom": donnees["nom"],
        "description": donnees["description"],
        "date_log": date.fromisoformat(donnees["date_log"]),
        "signifiants": [Signifiant.depuis_symbole(s) for s in donnees["signifiants"]],
        "entree_id": donnees["id"],
        "date_creation": datetime.fromisoformat(donnees["date_creation"]),
    }


def _tache(donnees: dict[str, Any]) -> Tache:
    """Reconstruit une tâche.

    Args:
        donnees: Dictionnaire d'une tâche.

    Returns:
        La tâche reconstruite.
    """
    return Tache(
        **_commun(donnees),
        etat=EtatTache[donnees["etat"]],
        origine_id=donnees["origine_id"],
    )


def _evenement(donnees: dict[str, Any]) -> Evenement:
    """Reconstruit un événement.

    Args:
        donnees: Dictionnaire d'un événement.

    Returns:
        L'événement reconstruit.
    """
    heure = donnees["heure"]
    return Evenement(
        date_evenement=date.fromisoformat(donnees["date_evenement"]),
        heure=time.fromisoformat(heure) if heure is not None else None,
        **_commun(donnees),
    )


def _note(donnees: dict[str, Any]) -> Note:
    """Reconstruit une note.

    Args:
        donnees: Dictionnaire d'une note.

    Returns:
        La note reconstruite.
    """
    return Note(**_commun(donnees))


#: Pour chaque type : champs propres attendus et fonction de reconstruction.
FABRIQUES: dict[str, tuple[frozenset[str], Callable[[dict[str, Any]], Entree]]] = {
    "Tache": (frozenset({"etat", "origine_id"}), _tache),
    "Evenement": (frozenset({"date_evenement", "heure"}), _evenement),
    "Note": (frozenset(), _note),
}


def entree_depuis_dict(donnees: dict[str, Any]) -> Entree:
    """Reconstruit une Tache, un Evenement ou une Note depuis son dictionnaire.

    Args:
        donnees: Dictionnaire produit par ``to_dict`` (par exemple relu en JSON).

    Returns:
        L'entrée reconstruite, avec le même identifiant et les mêmes dates.

    Raises:
        BujoError: Si ce n'est pas un dictionnaire, si le type est inconnu, s'il
            manque un champ ou s'il y a un champ inconnu, ou si une valeur est
            mal formée (date, état, signifiant...).
    """
    if not isinstance(donnees, dict):
        raise BujoError(f"Une entrée doit être un dictionnaire, pas {type(donnees).__name__}.")
    type_entree = donnees.get("type")
    if type_entree not in FABRIQUES:
        logger.error("Type d'entrée inconnu : %r", type_entree)
        raise BujoError(f"Type d'entrée inconnu : {type_entree!r}.")
    champs_propres, fabrique = FABRIQUES[type_entree]
    attendus = CHAMPS_COMMUNS | champs_propres
    manquants = attendus - donnees.keys()
    inconnus = donnees.keys() - attendus
    if manquants or inconnus:
        logger.error("Champs invalides pour %s : manquants=%s inconnus=%s",
                     type_entree, sorted(manquants), sorted(inconnus))
        raise BujoError(
            f"Champs invalides pour {type_entree} : manquants {sorted(manquants)}, "
            f"inconnus {sorted(inconnus)}."
        )
    try:
        return fabrique(donnees)
    except BujoError:
        raise
    except (KeyError, ValueError, TypeError) as erreur:
        logger.error("Valeur invalide dans une entrée %s : %s", type_entree, erreur)
        raise BujoError(f"Valeur invalide dans une entrée {type_entree} : {erreur}") from erreur
