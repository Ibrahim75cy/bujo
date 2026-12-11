"""Configuration de la journalisation (logs) de la bibliothèque.

Chaque module de la bibliothèque émet ses messages avec son propre logger
(``logging.getLogger(__name__)``), tous rattachés au logger parent ``bujo``.
La bibliothèque n'écrit rien d'elle-même : c'est l'application qui appelle
:func:`configurer_logs` pour obtenir les deux fichiers exigés :

* ``debug.log`` : tous les messages à partir du niveau DEBUG ;
* ``erreurs.log`` : uniquement les messages ERROR et CRITICAL.

Exemple:
    >>> from bujo import configurer_logs
    >>> logger = configurer_logs("logs")  # doctest: +SKIP
"""

import logging
from pathlib import Path

#: Format commun aux deux fichiers : date, niveau, module émetteur, message.
FORMAT_LOG: str = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"

#: Nom du logger parent de toute la bibliothèque.
NOM_LOGGER: str = "bujo"

# Attribut posé sur nos handlers pour les reconnaître (et ne retirer que les nôtres).
_MARQUEUR: str = "_handler_bujo"


def configurer_logs(
    dossier: str | Path = "logs", niveau_console: int | None = None
) -> logging.Logger:
    """Configure l'écriture des logs de la bibliothèque dans deux fichiers.

    La fonction peut être appelée plusieurs fois : les handlers posés par un
    appel précédent sont d'abord retirés, ce qui évite d'écrire chaque message
    en double.

    Args:
        dossier: Dossier où créer ``debug.log`` et ``erreurs.log`` (créé si besoin).
        niveau_console: Si fourni (ex. ``logging.INFO``), affiche aussi les messages
            de ce niveau et au-dessus dans la console.

    Returns:
        Le logger parent ``bujo``, déjà configuré.
    """
    chemin = Path(dossier)
    chemin.mkdir(parents=True, exist_ok=True)

    logger = logging.getLogger(NOM_LOGGER)
    logger.setLevel(logging.DEBUG)
    fermer_logs()

    formateur = logging.Formatter(FORMAT_LOG)

    fichier_debug = logging.FileHandler(chemin / "debug.log", encoding="utf-8")
    fichier_debug.setLevel(logging.DEBUG)

    fichier_erreurs = logging.FileHandler(chemin / "erreurs.log", encoding="utf-8")
    fichier_erreurs.setLevel(logging.ERROR)  # ERROR et CRITICAL uniquement

    handlers: list[logging.Handler] = [fichier_debug, fichier_erreurs]
    if niveau_console is not None:
        console = logging.StreamHandler()
        console.setLevel(niveau_console)
        handlers.append(console)

    for handler in handlers:
        handler.setFormatter(formateur)
        setattr(handler, _MARQUEUR, True)
        logger.addHandler(handler)

    logger.debug("Journalisation configurée dans %s", chemin.resolve())
    return logger


def fermer_logs() -> None:
    """Retire et ferme les handlers posés par :func:`configurer_logs`.

    Utile en fin de programme ou dans les tests : sous Windows, un fichier de log
    encore ouvert ne peut pas être supprimé.
    """
    logger = logging.getLogger(NOM_LOGGER)
    for handler in list(logger.handlers):
        if getattr(handler, _MARQUEUR, False):
            logger.removeHandler(handler)
            handler.close()
