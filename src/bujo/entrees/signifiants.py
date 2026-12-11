"""Signifiants du Bullet Journal.

Un signifiant est un petit symbole placé devant une entrée pour lui donner un
contexte supplémentaire. Il est optionnel et peut être posé sur n'importe quel
type d'entrée (tâche, événement ou note).
"""

from enum import Enum


class Signifiant(Enum):
    """Signifiants disponibles, la valeur de chaque membre est son symbole.

    Attributes:
        PRIORITE: Entrée importante, symbole ``*``.
        IDEE: Idée ou inspiration, symbole ``!``.
    """

    PRIORITE = "*"
    IDEE = "!"

    @property
    def symbole(self) -> str:
        """Symbole affiché devant l'entrée (``*`` ou ``!``)."""
        return self.value

    @classmethod
    def depuis_symbole(cls, symbole: str) -> "Signifiant":
        """Retrouve un signifiant à partir de son symbole.

        Args:
            symbole: Le symbole (``"*"`` ou ``"!"``).

        Returns:
            Le signifiant correspondant.

        Raises:
            ValueError: Si le symbole ne correspond à aucun signifiant.
        """
        return cls(symbole)
