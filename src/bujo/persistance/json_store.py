"""Sauvegarde et chargement d'un Journal au format JSON.

Choix de conception :

* **JSON plutôt que pickle** : un fichier JSON est lisible, portable et surtout
  sûr. Charger un pickle peut exécuter du code arbitraire ; relire du JSON ne
  fait que créer des dictionnaires, des listes et des chaînes.
* **Validation stricte à la lecture** : le fichier peut avoir été modifié à la
  main ou être abîmé. Toute incohérence (JSON invalide, mauvais type, champ
  manquant ou inconnu, identifiant en double...) lève une
  :class:`~bujo.exceptions.BujoError` au message explicite.
* **Écriture atomique** : on écrit d'abord un fichier temporaire dans le même
  dossier, puis ``os.replace`` le met à la place de l'ancien en une seule
  opération. En cas de panne pendant l'écriture, l'ancien fichier reste intact.
* **Fichier personnel** : les droits sont réduits à ``0o600`` (lecture et
  écriture pour le seul propriétaire, sur les systèmes qui le gèrent).

Format (``version`` 1)::

    {
      "version": 1,
      "max_migrations": 3,
      "entrees": [{"rangement": "jour", "entree": {...to_dict()...}}, ...],
      "collections": [{"nom": "Projet", "entrees": ["<id>", ...]}, ...]
    }
"""

import json
import logging
import os
import tempfile
from pathlib import Path
from typing import Any

from bujo.entrees.serialisation import entree_depuis_dict
from bujo.exceptions import BujoError
from bujo.organisation.journal import RANGEMENTS, Journal

logger = logging.getLogger(__name__)

#: Version du format de fichier, à augmenter si le format change.
VERSION_FORMAT: int = 1

#: Champs attendus à la racine du fichier.
CHAMPS_RACINE: frozenset[str] = frozenset(
    {"version", "max_migrations", "entrees", "collections"}
)

#: Champs attendus pour chaque élément de la liste ``entrees``.
CHAMPS_ELEMENT: frozenset[str] = frozenset({"rangement", "entree"})

#: Champs attendus pour chaque collection.
CHAMPS_COLLECTION: frozenset[str] = frozenset({"nom", "entrees"})


def journal_vers_dict(journal: Journal) -> dict[str, Any]:
    """Convertit un journal en dictionnaire sérialisable en JSON.

    Args:
        journal: Journal à convertir.

    Returns:
        Dictionnaire au format décrit dans ce module.
    """
    return {
        "version": VERSION_FORMAT,
        "max_migrations": journal.max_migrations,
        "entrees": [
            {"rangement": journal.rangement(entree.id), "entree": entree.to_dict()}
            for entree in journal.entrees
        ],
        "collections": [
            {"nom": collection.nom, "entrees": collection.ids}
            for collection in journal.collections
        ],
    }


def sauvegarder(journal: Journal, chemin: str | Path) -> Path:
    """Sauvegarde un journal dans un fichier JSON, de façon atomique.

    Args:
        journal: Journal à sauvegarder.
        chemin: Chemin du fichier (créé ou remplacé). Le dossier doit exister.

    Returns:
        Le chemin du fichier écrit.

    Raises:
        BujoError: Si le fichier ne peut pas être écrit (dossier absent, droits...).
    """
    chemin = Path(chemin)
    contenu = json.dumps(journal_vers_dict(journal), ensure_ascii=False, indent=2)
    temporaire: str | None = None
    try:
        with tempfile.NamedTemporaryFile(
            "w", encoding="utf-8", dir=chemin.parent, suffix=".tmp", delete=False
        ) as fichier:
            temporaire = fichier.name
            fichier.write(contenu)
            fichier.flush()
            os.fsync(fichier.fileno())
        os.replace(temporaire, chemin)
        temporaire = None
        os.chmod(chemin, 0o600)
    except OSError as erreur:
        logger.error("Sauvegarde impossible dans %s : %s", chemin, erreur)
        raise BujoError(f"Impossible d'écrire le journal dans {chemin} : {erreur}") from erreur
    finally:
        if temporaire is not None and os.path.exists(temporaire):
            os.remove(temporaire)
    logger.info("Journal sauvegardé dans %s (%d entrée(s))", chemin, len(journal))
    return chemin


def _verifier_champs(donnees: Any, attendus: frozenset[str], contexte: str) -> None:
    """Vérifie qu'une valeur est un dictionnaire avec exactement les champs attendus.

    Args:
        donnees: Valeur relue dans le fichier.
        attendus: Noms des champs attendus.
        contexte: Description de la valeur, pour le message d'erreur.

    Raises:
        BujoError: Si ce n'est pas un dictionnaire ou si les champs diffèrent.
    """
    if not isinstance(donnees, dict):
        raise BujoError(f"{contexte} doit être un objet JSON, pas {type(donnees).__name__}.")
    manquants = sorted(attendus - donnees.keys())
    inconnus = sorted(donnees.keys() - attendus)
    if manquants or inconnus:
        raise BujoError(f"{contexte} : champs manquants {manquants}, inconnus {inconnus}.")


def journal_depuis_dict(donnees: Any) -> Journal:
    """Reconstruit un journal à partir du dictionnaire relu dans un fichier.

    Args:
        donnees: Contenu JSON décodé (non fiable).

    Returns:
        Le journal reconstruit, avec les mêmes identifiants, états et origines.

    Raises:
        BujoError: Si le contenu ne respecte pas le format.
    """
    _verifier_champs(donnees, CHAMPS_RACINE, "La racine du fichier")
    if donnees["version"] != VERSION_FORMAT:
        raise BujoError(f"Version de format non gérée : {donnees['version']!r}.")
    seuil = donnees["max_migrations"]
    if not isinstance(seuil, int) or isinstance(seuil, bool) or seuil < 1:
        raise BujoError(f"max_migrations doit être un entier >= 1 (reçu : {seuil!r}).")
    if not isinstance(donnees["entrees"], list):
        raise BujoError("Le champ « entrees » doit être une liste.")
    journal = Journal(max_migrations=seuil)
    for numero, element in enumerate(donnees["entrees"], start=1):
        contexte = f"L'entrée n° {numero}"
        _verifier_champs(element, CHAMPS_ELEMENT, contexte)
        if element["rangement"] not in RANGEMENTS:
            raise BujoError(f"{contexte} : rangement inconnu {element['rangement']!r}.")
        journal.inserer(entree_depuis_dict(element["entree"]), element["rangement"])
    _charger_collections(journal, donnees["collections"])
    return journal


def _charger_collections(journal: Journal, collections: Any) -> None:
    """Recrée les collections relues dans le fichier.

    Args:
        journal: Journal déjà rempli de ses entrées.
        collections: Valeur du champ ``collections`` (non fiable).

    Raises:
        BujoError: Si le format est invalide ou si une collection cite une
            entrée absente du journal.
    """
    if not isinstance(collections, list):
        raise BujoError("Le champ « collections » doit être une liste.")
    for numero, element in enumerate(collections, start=1):
        contexte = f"La collection n° {numero}"
        _verifier_champs(element, CHAMPS_COLLECTION, contexte)
        if not isinstance(element["nom"], str) or not isinstance(element["entrees"], list):
            raise BujoError(f"{contexte} : nom (texte) et entrees (liste) attendus.")
        journal.creer_collection(element["nom"])
        for entree_id in element["entrees"]:
            if not isinstance(entree_id, str) or entree_id not in journal:
                raise BujoError(f"{contexte} cite une entrée inconnue : {entree_id!r}.")
            journal.ajouter_a_collection(element["nom"], entree_id)


def charger(chemin: str | Path) -> Journal:
    """Charge un journal depuis un fichier JSON écrit par :func:`sauvegarder`.

    Args:
        chemin: Chemin du fichier.

    Returns:
        Le journal relu.

    Raises:
        BujoError: Si le fichier est introuvable, illisible, n'est pas du JSON
            valide ou ne respecte pas le format attendu.
    """
    chemin = Path(chemin)
    try:
        texte = chemin.read_text(encoding="utf-8")
        donnees = json.loads(texte)
    except OSError as erreur:
        logger.error("Lecture impossible de %s : %s", chemin, erreur)
        raise BujoError(f"Impossible de lire {chemin} : {erreur}") from erreur
    except (json.JSONDecodeError, UnicodeDecodeError) as erreur:
        logger.error("JSON invalide dans %s : %s", chemin, erreur)
        raise BujoError(f"Le fichier {chemin} n'est pas un JSON valide : {erreur}") from erreur
    try:
        journal = journal_depuis_dict(donnees)
    except BujoError as erreur:
        logger.error("Fichier %s invalide : %s", chemin, erreur)
        raise
    logger.info("Journal chargé depuis %s (%d entrée(s))", chemin, len(journal))
    return journal
