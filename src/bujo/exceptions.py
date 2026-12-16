"""Exceptions personnalisées de la bibliothèque bujo.

Toutes les exceptions héritent de :class:`BujoError`. Une application cliente peut
donc attraper toutes les erreurs « métier » de la bibliothèque avec un seul
``except BujoError``, sans masquer les vraies erreurs de programmation
(``TypeError``, ``AttributeError``...).
"""


class BujoError(Exception):
    """Classe de base de toutes les erreurs de la bibliothèque."""


class EntreeIntrouvableError(BujoError):
    """Levée quand aucune entrée ne correspond à l'identifiant demandé.

    Attributes:
        entree_id: Identifiant qui a été recherché.
    """

    def __init__(self, entree_id: str) -> None:
        """Construit l'erreur à partir de l'identifiant introuvable.

        Args:
            entree_id: Identifiant de l'entrée recherchée.
        """
        super().__init__(f"Aucune entrée avec l'identifiant {entree_id!r}.")
        self.entree_id: str = entree_id


class NomVideError(BujoError):
    """Levée quand le nom d'une entrée est vide ou ne contient que des espaces."""

    def __init__(self, message: str = "Le nom d'une entrée ne peut pas être vide.") -> None:
        """Construit l'erreur avec un message par défaut explicite.

        Args:
            message: Message d'erreur affiché.
        """
        super().__init__(message)


class DateInvalideError(BujoError):
    """Levée quand une date est incohérente (mauvais type, mois hors bornes, hors du log...)."""


class TransitionInterditeError(BujoError):
    """Levée quand une action est impossible depuis l'état courant d'une tâche.

    Exemple : terminer une tâche déjà abandonnée.

    Attributes:
        etat: État courant de la tâche.
        action: Action qui a été refusée.
    """

    def __init__(self, etat: object, action: object) -> None:
        """Construit l'erreur à partir de l'état et de l'action refusée.

        Les paramètres sont typés ``object`` pour ne pas importer les énumérations
        d'états ici (cela créerait une dépendance circulaire entre modules).

        Args:
            etat: État courant de la tâche (en pratique un ``EtatTache``).
            action: Action demandée (en pratique une ``Action``).
        """
        nom_etat = getattr(etat, "name", str(etat))
        nom_action = getattr(action, "name", str(action))
        super().__init__(
            f"Transition interdite : action {nom_action} impossible depuis l'état {nom_etat}."
        )
        self.etat: object = etat
        self.action: object = action


class MigrationInterditeError(BujoError):
    """Levée quand on tente de migrer ou planifier une entrée qui n'est pas une tâche."""


class PasUneTacheError(BujoError, TypeError):
    """Levée quand une opération réservée aux tâches vise une note ou un événement.

    Exemple : terminer ou abandonner une note. L'exception hérite aussi de
    ``TypeError`` : le code qui attrapait ``TypeError`` avant son ajout
    continue de fonctionner.
    """


class MigrationFatigueError(BujoError):
    """Levée quand une tâche a déjà été migrée trop de fois (« fatigue de migration »).

    Selon Ryder Carroll, réécrire une tâche doit forcer à se demander si elle vaut
    encore la peine. Passé un seuil, la bibliothèque refuse donc une nouvelle
    migration : il faut abandonner la tâche ou la planifier.

    Attributes:
        entree_id: Identifiant de la tâche concernée.
        nb_migrations: Nombre de migrations déjà effectuées.
    """

    def __init__(self, entree_id: str, nb_migrations: int) -> None:
        """Construit l'erreur avec un message qui propose les alternatives.

        Args:
            entree_id: Identifiant de la tâche concernée.
            nb_migrations: Nombre de migrations déjà effectuées.
        """
        super().__init__(
            f"Tâche {entree_id} migrée {nb_migrations} fois : abandonnez-la ou planifiez-la."
        )
        self.entree_id: str = entree_id
        self.nb_migrations: int = nb_migrations
