r"""Export Markdown d'un jour ou d'un mois du journal.

Le Markdown produit se lit tel quel et s'affiche joliment sur GitHub ou dans
un éditeur : un titre par page, une liste à puces par entrée, et le nom des
tâches abandonnées barré (``~~nom~~``). Exemple pour un jour::

    ## Lundi 14 décembre 2026

    - \*• Réviser le partiel
    - • ~~Ranger la chambre~~
    - ○ 09:30 Partiel de Python

Le signifiant de priorité ``*`` est échappé (``\*``) pour ne pas être pris
pour de l'italique. Le texte peut aussi être écrit directement dans un fichier.
"""

import logging
from pathlib import Path

from bujo.affichage.rapid_logging import PAGE_VIDE, ligne, titre_jour, titre_mois
from bujo.entrees.entree import Entree
from bujo.exceptions import BujoError
from bujo.organisation.daily_log import DailyLog
from bujo.organisation.future_log import FutureLog
from bujo.organisation.monthly_log import MonthlyLog

logger = logging.getLogger(__name__)

#: Signifiant de priorité échappé, pour qu'il ne soit pas pris pour de l'italique.
ECHAPPEMENT_PRIORITE: str = r"\*"


def element_liste(entree: Entree) -> str:
    r"""Retourne l'élément de liste Markdown d'une entrée.

    Args:
        entree: Entrée à exporter.

    Returns:
        La ligne Markdown, par exemple ``"- \*• Réviser"``.
    """
    symboles, _, reste = ligne(entree).partition(" ")
    symboles = symboles.replace("*", ECHAPPEMENT_PRIORITE)
    return f"- {symboles} {reste}"


def _liste(entrees: list[Entree]) -> list[str]:
    """Retourne la liste Markdown d'entrées, ou une mention « aucune entrée ».

    Args:
        entrees: Entrées à exporter.

    Returns:
        Les lignes Markdown.
    """
    if not entrees:
        return [f"_{PAGE_VIDE}_"]
    return [element_liste(entree) for entree in entrees]


def _ecrire(texte: str, chemin: str | Path | None) -> None:
    """Écrit le texte dans un fichier si un chemin est donné.

    Args:
        texte: Contenu Markdown.
        chemin: Fichier à écrire, ou ``None`` pour ne rien écrire.

    Raises:
        BujoError: Si le fichier ne peut pas être écrit.
    """
    if chemin is None:
        return
    try:
        Path(chemin).write_text(texte, encoding="utf-8")
    except OSError as erreur:
        logger.error("Export Markdown impossible dans %s : %s", chemin, erreur)
        raise BujoError(f"Impossible d'écrire {chemin} : {erreur}") from erreur
    logger.info("Export Markdown écrit dans %s", chemin)


def markdown_jour(daily_log: DailyLog, chemin: str | Path | None = None) -> str:
    """Exporte un Daily Log en Markdown.

    Args:
        daily_log: Jour à exporter.
        chemin: Fichier où écrire le résultat (optionnel).

    Returns:
        Le texte Markdown.

    Raises:
        BujoError: Si ``chemin`` est donné et ne peut pas être écrit.
    """
    texte = "\n".join([f"## {titre_jour(daily_log.date)}", "", *_liste(daily_log.entrees)])
    texte += "\n"
    _ecrire(texte, chemin)
    return texte


def markdown_mois(monthly_log: MonthlyLog, chemin: str | Path | None = None) -> str:
    """Exporte un Monthly Log en Markdown : entrées du mois puis jours non vides.

    Args:
        monthly_log: Mois à exporter.
        chemin: Fichier où écrire le résultat (optionnel).

    Returns:
        Le texte Markdown.

    Raises:
        BujoError: Si ``chemin`` est donné et ne peut pas être écrit.
    """
    lignes = [f"# {titre_mois(monthly_log.annee, monthly_log.mois)}"]
    if monthly_log.entrees:
        lignes += ["", "## Tâches du mois", "", *_liste(monthly_log.entrees)]
    jours = [daily_log for daily_log in monthly_log.jours if len(daily_log) > 0]
    for daily_log in jours:
        lignes += ["", f"## {titre_jour(daily_log.date)}", "", *_liste(daily_log.entrees)]
    if not monthly_log.entrees and not jours:
        lignes += ["", f"_{PAGE_VIDE}_"]
    texte = "\n".join(lignes) + "\n"
    _ecrire(texte, chemin)
    return texte


def markdown_future_log(future_log: FutureLog, chemin: str | Path | None = None) -> str:
    """Exporte un Future Log en Markdown : une section par mois à venir.

    Args:
        future_log: Vue des mois à venir.
        chemin: Fichier où écrire le résultat (optionnel).

    Returns:
        Le texte Markdown.

    Raises:
        BujoError: Si ``chemin`` est donné et ne peut pas être écrit.
    """
    lignes = ["# Future Log"]
    for annee, mois, entrees in future_log.pages():
        lignes += ["", f"## {titre_mois(annee, mois)}", "", *_liste(entrees)]
    texte = "\n".join(lignes) + "\n"
    _ecrire(texte, chemin)
    return texte
