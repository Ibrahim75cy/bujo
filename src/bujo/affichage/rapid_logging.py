"""Rendu texte d'un Daily Log ou d'un Monthly Log, à la manière du rapid logging.

Chaque entrée tient sur une ligne : signifiants (``*`` priorité, ``!`` idée),
symbole puis nom. Exemple de rendu d'un jour::

    Lundi 14 décembre 2026
    *• Réviser le partiel
    × Faire les courses
    • ~~Ranger la chambre~~
    ○ 09:30 Partiel de Python
    – Penser au cadeau

Le symbole et la mise en forme du nom viennent des entrées elles-mêmes
(polymorphisme de ``symbole()`` et de ``__str__``) : ce module n'a donc aucun
test sur l'état d'une tâche.
"""

from datetime import date

from bujo.entrees.entree import Entree
from bujo.entrees.evenement import Evenement
from bujo.organisation.daily_log import DailyLog
from bujo.organisation.future_log import FutureLog
from bujo.organisation.monthly_log import MonthlyLog

#: Noms des jours de la semaine, du lundi (0) au dimanche (6).
JOURS_SEMAINE: tuple[str, ...] = (
    "lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche",
)

#: Noms des mois, de janvier (indice 1) à décembre (indice 12).
NOMS_MOIS: tuple[str, ...] = (
    "", "janvier", "février", "mars", "avril", "mai", "juin", "juillet",
    "août", "septembre", "octobre", "novembre", "décembre",
)

#: Texte affiché pour une page sans entrée.
PAGE_VIDE: str = "(aucune entrée)"


def titre_jour(jour: date) -> str:
    """Retourne le titre d'une page de jour, par exemple « Lundi 14 décembre 2026 ».

    Args:
        jour: Jour de la page.

    Returns:
        Le titre en français.
    """
    nom_jour = JOURS_SEMAINE[jour.weekday()].capitalize()
    return f"{nom_jour} {jour.day} {NOMS_MOIS[jour.month]} {jour.year}"


def titre_mois(annee: int, mois: int) -> str:
    """Retourne le titre d'une page de mois, par exemple « Décembre 2026 ».

    Args:
        annee: Année.
        mois: Numéro du mois (1 à 12).

    Returns:
        Le titre en français.
    """
    return f"{NOMS_MOIS[mois].capitalize()} {annee}"


def ligne(entree: Entree) -> str:
    """Retourne la ligne de rapid logging d'une entrée.

    Les événements datés à une heure précise affichent l'heure après leur symbole.

    Args:
        entree: Entrée à afficher.

    Returns:
        La ligne, par exemple ``"*• Réviser"`` ou ``"○ 09:30 Partiel"``.
    """
    texte = str(entree)
    if isinstance(entree, Evenement) and entree.heure is not None:
        symboles, _, nom = texte.partition(" ")
        return f"{symboles} {entree.heure:%H:%M} {nom}"
    return texte


def lignes(entrees: list[Entree], retrait: str = "") -> list[str]:
    """Retourne les lignes d'une liste d'entrées, ou une ligne « aucune entrée ».

    Args:
        entrees: Entrées à afficher, dans l'ordre.
        retrait: Texte placé au début de chaque ligne (indentation).

    Returns:
        Les lignes de texte.
    """
    if not entrees:
        return [retrait + PAGE_VIDE]
    return [retrait + ligne(entree) for entree in entrees]


def rendu_jour(daily_log: DailyLog) -> str:
    """Retourne le rendu texte d'un Daily Log : titre puis une ligne par entrée.

    Args:
        daily_log: Page du jour à afficher.

    Returns:
        Le texte de la page.
    """
    return "\n".join([titre_jour(daily_log.date), *lignes(daily_log.entrees)])


def rendu_mois(monthly_log: MonthlyLog) -> str:
    """Retourne le rendu texte d'un Monthly Log.

    On affiche d'abord les entrées rattachées au mois (par exemple les tâches
    planifiées depuis le Future Log), puis chaque jour qui contient des entrées.

    Args:
        monthly_log: Mois à afficher.

    Returns:
        Le texte du mois.
    """
    titre = titre_mois(monthly_log.annee, monthly_log.mois)
    texte = [titre, "=" * len(titre)]
    if monthly_log.entrees:
        texte += ["", "Tâches du mois", *lignes(monthly_log.entrees, "  ")]
    jours = [daily_log for daily_log in monthly_log.jours if len(daily_log) > 0]
    for daily_log in jours:
        texte += ["", titre_jour(daily_log.date), *lignes(daily_log.entrees, "  ")]
    if not monthly_log.entrees and not jours:
        texte.append(PAGE_VIDE)
    return "\n".join(texte)


def rendu_future_log(future_log: FutureLog) -> str:
    """Retourne le rendu texte d'un Future Log : un bloc par mois à venir.

    Chaque mois affiche les tâches qui y sont planifiées, ou « (aucune entrée) ».
    Exemple::

        Future Log
        ==========

        Janvier 2027
          (aucune entrée)

        Février 2027
          • Réserver les vacances

    Args:
        future_log: Vue des mois à venir.

    Returns:
        Le texte du Future Log.
    """
    texte = ["Future Log", "=========="]
    for annee, mois, entrees in future_log.pages():
        texte += ["", titre_mois(annee, mois), *lignes(entrees, "  ")]
    return "\n".join(texte)
