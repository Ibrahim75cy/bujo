"""Classe de base abstraite de toutes les entrées du journal.

Une entrée est une ligne du Bullet Journal : une tâche, un événement ou une note.
Les trois partagent les mêmes informations de base (identifiant, nom,
description, dates, signifiants) mais s'affichent et se sérialisent
différemment : c'est le rôle des méthodes abstraites :meth:`Entree.symbole`
et :meth:`Entree.to_dict`, redéfinies dans chaque classe fille (polymorphisme).
"""

import logging
import uuid
from abc import ABC, abstractmethod
from collections.abc import Iterable
from datetime import date, datetime
from typing import Any

from bujo.entrees.signifiants import Signifiant
from bujo.exceptions import DateInvalideError, NomVideError

logger = logging.getLogger(__name__)


class Entree(ABC):
    """Entrée générique du journal (classe abstraite).

    Les attributs sont « protégés » (préfixe ``_``) et exposés par des
    propriétés : on peut lire l'identifiant ou les dates, mais pas les modifier.

    Attributes:
        id: Identifiant unique (uuid4 sous forme de chaîne). Deux entrées peuvent
            avoir le même nom, jamais le même identifiant.
        nom: Nom court de l'entrée (non vide).
        description: Texte libre, éventuellement vide.
        date_creation: Date et heure de création de l'entrée.
        date_log: Jour du log auquel l'entrée appartient.
        signifiants: Signifiants posés sur l'entrée.
    """

    def __init__(
        self,
        nom: str,
        description: str = "",
        date_log: date | None = None,
        signifiants: Iterable[Signifiant] | None = None,
        *,
        entree_id: str | None = None,
        date_creation: datetime | None = None,
    ) -> None:
        """Crée une entrée en validant ses données.

        Les paramètres nommés ``entree_id`` et ``date_creation`` ne servent
        qu'à recharger une entrée existante (par exemple depuis un fichier
        JSON) : en usage normal, ils sont générés automatiquement.

        Args:
            nom: Nom de l'entrée, ne doit pas être vide.
            description: Description libre.
            date_log: Jour du log de rattachement (aujourd'hui par défaut).
            signifiants: Signifiants initiaux (aucun par défaut).
            entree_id: Identifiant à réutiliser (nouvel uuid4 par défaut).
            date_creation: Date de création à réutiliser (maintenant par défaut).

        Raises:
            NomVideError: Si le nom est vide ou ne contient que des espaces.
            DateInvalideError: Si ``date_log`` n'est pas une date.
            ValueError: Si ``entree_id`` est fourni mais n'est pas une chaîne non vide.
            TypeError: Si le nom ou la description ne sont pas des chaînes, ou
                si un signifiant n'est pas un :class:`Signifiant`.
        """
        self._id: str = (
            self._valider_identifiant(entree_id, "entree_id")
            if entree_id is not None else str(uuid.uuid4())
        )
        self._nom: str = self._valider_nom(nom)
        self._description: str = self._valider_description(description)
        self._date_creation: datetime = (
            date_creation if date_creation is not None else datetime.now()
        )
        self._date_log: date = self._valider_date(
            date_log if date_log is not None else date.today()
        )
        # Un ensemble (set) : un même signifiant ne peut pas être posé deux fois.
        self._signifiants: set[Signifiant] = {
            self._valider_signifiant(s) for s in (signifiants or ())
        }
        logger.debug("Création de %s %r (id=%s)", type(self).__name__, self._nom, self._id)

    # ------------------------------------------------------------------ validation
    @staticmethod
    def _valider_identifiant(valeur: str, champ: str) -> str:
        """Vérifie qu'un identifiant est une chaîne non vide.

        Sert au rechargement d'une entrée (identifiant ou origine relus depuis
        un fichier) : un identifiant vide ou d'un autre type ne retrouverait
        jamais son entrée dans l'index du Journal.

        Args:
            valeur: Identifiant proposé.
            champ: Nom du champ vérifié, pour le message d'erreur.

        Returns:
            L'identifiant validé.

        Raises:
            ValueError: Si la valeur n'est pas une chaîne ou ne contient que des espaces.
        """
        if not isinstance(valeur, str) or not valeur.strip():
            logger.error("Identifiant invalide pour %s : %r", champ, valeur)
            raise ValueError(f"{champ} doit être une chaîne non vide (reçu : {valeur!r}).")
        return valeur

    @staticmethod
    def _valider_nom(nom: str) -> str:
        """Vérifie qu'un nom est une chaîne non vide et retire les espaces superflus.

        Args:
            nom: Nom proposé.

        Returns:
            Le nom sans espaces au début et à la fin.

        Raises:
            TypeError: Si ``nom`` n'est pas une chaîne.
            NomVideError: Si le nom est vide après suppression des espaces.
        """
        if not isinstance(nom, str):
            raise TypeError(f"Le nom doit être une chaîne, pas {type(nom).__name__}.")
        nom_propre = nom.strip()
        if not nom_propre:
            logger.error("Tentative de créer ou renommer une entrée avec un nom vide")
            raise NomVideError()
        return nom_propre

    @staticmethod
    def _valider_description(description: str) -> str:
        """Vérifie que la description est une chaîne.

        Args:
            description: Description proposée.

        Returns:
            La description sans espaces au début et à la fin.

        Raises:
            TypeError: Si ``description`` n'est pas une chaîne.
        """
        if not isinstance(description, str):
            raise TypeError("La description doit être une chaîne.")
        return description.strip()

    @staticmethod
    def _valider_signifiant(signifiant: Signifiant) -> Signifiant:
        """Vérifie qu'une valeur est un membre de l'énumération :class:`Signifiant`.

        Args:
            signifiant: Signifiant proposé.

        Returns:
            Le signifiant validé.

        Raises:
            TypeError: Si la valeur n'est pas un :class:`Signifiant`.
        """
        if not isinstance(signifiant, Signifiant):
            raise TypeError("Un signifiant doit être un membre de l'énumération Signifiant.")
        return signifiant

    @staticmethod
    def _valider_date(valeur: date) -> date:
        """Vérifie qu'une valeur est une date (sans heure).

        ``datetime`` hérite de ``date`` en Python : on le refuse explicitement,
        sinon deux entrées du même jour pourraient avoir des dates « différentes ».

        Args:
            valeur: Date proposée.

        Returns:
            La date validée.

        Raises:
            DateInvalideError: Si la valeur n'est pas une ``date`` ou est un ``datetime``.
        """
        if not isinstance(valeur, date) or isinstance(valeur, datetime):
            logger.error("Date de log invalide : %r", valeur)
            raise DateInvalideError(f"Date de log invalide : {valeur!r} (attendu : datetime.date).")
        return valeur

    # ------------------------------------------------------------------ propriétés
    @property
    def id(self) -> str:
        """Identifiant unique de l'entrée (lecture seule)."""
        return self._id

    @property
    def nom(self) -> str:
        """Nom de l'entrée ; peut être modifié, mais jamais vidé."""
        return self._nom

    @nom.setter
    def nom(self, valeur: str) -> None:
        """Renomme l'entrée après validation.

        Args:
            valeur: Nouveau nom.
        """
        self._nom = self._valider_nom(valeur)

    @property
    def description(self) -> str:
        """Description libre de l'entrée."""
        return self._description

    @description.setter
    def description(self, valeur: str) -> None:
        """Modifie la description après validation.

        Args:
            valeur: Nouvelle description.
        """
        self._description = self._valider_description(valeur)

    @property
    def date_creation(self) -> datetime:
        """Date et heure de création (lecture seule)."""
        return self._date_creation

    @property
    def date_log(self) -> date:
        """Jour du log auquel appartient l'entrée (lecture seule).

        Une tâche migrée n'est pas déplacée : une nouvelle tâche est créée dans
        le log cible. La date de log ne change donc jamais.
        """
        return self._date_log

    @property
    def signifiants(self) -> frozenset[Signifiant]:
        """Signifiants de l'entrée, sous forme d'ensemble non modifiable (copie)."""
        return frozenset(self._signifiants)

    # ------------------------------------------------------------------ signifiants
    def ajouter_signifiant(self, signifiant: Signifiant) -> None:
        """Pose un signifiant sur l'entrée (sans effet s'il y est déjà).

        Args:
            signifiant: Signifiant à ajouter.

        Raises:
            TypeError: Si l'argument n'est pas un :class:`Signifiant`.
        """
        self._signifiants.add(self._valider_signifiant(signifiant))

    def retirer_signifiant(self, signifiant: Signifiant) -> None:
        """Retire un signifiant (sans effet s'il n'était pas posé).

        Args:
            signifiant: Signifiant à retirer.
        """
        self._signifiants.discard(signifiant)

    def a_signifiant(self, signifiant: Signifiant) -> bool:
        """Indique si l'entrée porte un signifiant donné.

        Args:
            signifiant: Signifiant recherché.

        Returns:
            ``True`` si le signifiant est posé sur l'entrée.
        """
        return signifiant in self._signifiants

    # ------------------------------------------------------------------ polymorphisme
    @abstractmethod
    def symbole(self) -> str:
        """Retourne le symbole du rapid logging de l'entrée (``•``, ``×``, ``○``, ``–``...)."""

    @abstractmethod
    def to_dict(self) -> dict[str, Any]:
        """Retourne un dictionnaire sérialisable en JSON décrivant l'entrée."""

    def _dict_base(self) -> dict[str, Any]:
        """Construit la partie du dictionnaire commune à toutes les entrées.

        Les classes filles l'appellent dans leur ``to_dict`` puis ajoutent leurs
        propres champs. Les dates sont converties au format ISO 8601 (texte),
        les signifiants en symboles triés (ordre stable dans le fichier).

        Returns:
            Dictionnaire des attributs communs.
        """
        return {
            "type": type(self).__name__,
            "id": self._id,
            "nom": self._nom,
            "description": self._description,
            "date_creation": self._date_creation.isoformat(),
            "date_log": self._date_log.isoformat(),
            "signifiants": sorted(s.symbole for s in self._signifiants),
        }

    # ------------------------------------------------------------------ méthodes spéciales
    def __str__(self) -> str:
        """Retourne la ligne du rapid logging : signifiants, symbole puis nom."""
        prefixe = "".join(sorted(s.symbole for s in self._signifiants))
        return f"{prefixe}{self.symbole()} {self._nom}"

    def __repr__(self) -> str:
        """Retourne une représentation utile au débogage."""
        return f"{type(self).__name__}(nom={self._nom!r}, id={self._id!r})"

    def __eq__(self, autre: object) -> bool:
        """Deux entrées sont égales si elles ont le même identifiant.

        Args:
            autre: Objet comparé.

        Returns:
            ``True`` si ``autre`` est une entrée de même identifiant.
        """
        if not isinstance(autre, Entree):
            return NotImplemented
        return self._id == autre._id

    def __hash__(self) -> int:
        """Retourne un hash basé sur l'identifiant (cohérent avec ``__eq__``)."""
        return hash(self._id)
