"""Machine à états des tâches, pilotée par une table de transitions.

Plutôt que d'écrire des ``if``/``elif`` sur l'état courant dans chaque méthode
de :class:`~bujo.entrees.tache.Tache`, toutes les transitions autorisées sont
rassemblées dans un seul dictionnaire, :data:`TRANSITIONS`. La fonction
:func:`transition` se contente de le consulter : ajouter un état ou une action
revient à ajouter une ligne dans la table, et le diagramme de la documentation
(:func:`diagramme_mermaid`) est généré à partir de cette même table, il ne peut
donc jamais être en retard sur le code.
"""

import logging
from enum import Enum

from bujo.exceptions import TransitionInterditeError

logger = logging.getLogger(__name__)


class EtatTache(Enum):
    """États possibles d'une tâche.

    La valeur de chaque membre est un couple ``(symbole, modèle du nom)`` :
    le modèle sert à afficher le nom (barré pour une tâche abandonnée), ce qui
    évite tout test sur l'état au moment de l'affichage.

    Attributes:
        A_FAIRE: Tâche à faire, symbole ``•``.
        TERMINEE: Tâche terminée, symbole ``×``.
        MIGREE: Tâche reportée dans un autre log, symbole ``>``.
        PLANIFIEE: Tâche planifiée dans le Future Log, symbole ``<``.
        ABANDONNEE: Tâche abandonnée, son nom est barré (``~~nom~~``).
    """

    A_FAIRE = ("•", "{}")
    TERMINEE = ("×", "{}")
    MIGREE = (">", "{}")
    PLANIFIEE = ("<", "{}")
    ABANDONNEE = ("•", "~~{}~~")

    @property
    def symbole(self) -> str:
        """Symbole du rapid logging associé à l'état."""
        return self.value[0]

    def formater_nom(self, nom: str) -> str:
        """Met en forme le nom d'une tâche selon l'état (barré si abandonnée).

        Args:
            nom: Nom de la tâche.

        Returns:
            Le nom, éventuellement entouré de ``~~``.
        """
        return self.value[1].format(nom)


class Action(Enum):
    """Actions qu'on peut appliquer à une tâche."""

    TERMINER = "terminer"
    MIGRER = "migrer"
    PLANIFIER = "planifier"
    ABANDONNER = "abandonner"


#: Table des transitions autorisées : ``(état de départ, action) -> état d'arrivée``.
#: Seule une tâche à faire peut changer d'état ; les quatre autres états sont finaux.
TRANSITIONS: dict[tuple[EtatTache, Action], EtatTache] = {
    (EtatTache.A_FAIRE, Action.TERMINER): EtatTache.TERMINEE,
    (EtatTache.A_FAIRE, Action.MIGRER): EtatTache.MIGREE,
    (EtatTache.A_FAIRE, Action.PLANIFIER): EtatTache.PLANIFIEE,
    (EtatTache.A_FAIRE, Action.ABANDONNER): EtatTache.ABANDONNEE,
}


def transition(etat: EtatTache, action: Action) -> EtatTache:
    """Calcule le nouvel état d'une tâche après une action.

    Args:
        etat: État courant de la tâche.
        action: Action demandée.

    Returns:
        L'état d'arrivée lu dans :data:`TRANSITIONS`.

    Raises:
        TransitionInterditeError: Si le couple ``(etat, action)`` n'est pas dans la table.
    """
    try:
        return TRANSITIONS[(etat, action)]
    except KeyError:
        logger.error("Transition interdite : %s depuis %s", action, etat)
        raise TransitionInterditeError(etat, action) from None


def diagramme_mermaid() -> str:
    """Génère le diagramme d'états Mermaid (``stateDiagram-v2``) à partir de la table.

    Les états sans transition sortante sont reliés à l'état final ``[*]``.

    Returns:
        Le texte du diagramme, prêt à être inclus dans le README ou dans Sphinx.
    """
    lignes = ["stateDiagram-v2", f"    [*] --> {EtatTache.A_FAIRE.name}"]
    for (depart, action), arrivee in TRANSITIONS.items():
        lignes.append(f"    {depart.name} --> {arrivee.name} : {action.value}")
    departs = {depart for depart, _ in TRANSITIONS}
    for etat in EtatTache:
        if etat not in departs:
            lignes.append(f"    {etat.name} --> [*]")
    return "\n".join(lignes)
