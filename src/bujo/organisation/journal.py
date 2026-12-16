"""Journal : le point d'entrée de la bibliothèque bujo.

Le Journal regroupe tous les Monthly Logs (créés à la demande) et tient un
index ``{identifiant: entrée}`` qui permet de retrouver n'importe quelle entrée
en temps constant, sans parcourir tous les jours. C'est aussi lui qui orchestre
les opérations qui touchent plusieurs logs : migrer une tâche d'un jour à un
autre, la planifier dans un mois futur (Future Log), etc.

Exemple::

    from datetime import date
    from bujo.organisation.journal import Journal

    journal = Journal()
    tache = journal.ajouter_tache("Réviser le partiel", jour=date(2026, 12, 13))
    journal.migrer(tache.id, date(2026, 12, 14))
"""

import logging
from collections.abc import Callable, Iterable
from datetime import date, datetime, time

from bujo.entrees.entree import Entree
from bujo.entrees.etats import EtatTache
from bujo.entrees.evenement import Evenement
from bujo.entrees.note import Note
from bujo.entrees.signifiants import Signifiant
from bujo.entrees.tache import Tache
from bujo.entrees.migration import verifier_fatigue
from bujo.exceptions import (
    BujoError,
    DateInvalideError,
    EntreeIntrouvableError,
    MigrationFatigueError,
    MigrationInterditeError,
    PasUneTacheError,
    TransitionInterditeError,
)
from bujo.organisation.collection import Collection
from bujo.organisation.daily_log import DailyLog, filtrer_a_faire
from bujo.organisation.monthly_log import MonthlyLog

logger = logging.getLogger(__name__)

# Un emplacement est l'endroit où une entrée est rangée : un jour ou un mois.
Emplacement = DailyLog | MonthlyLog

#: Rangements possibles d'une entrée : dans la page d'un jour ou dans un mois (Future Log).
RANGEMENTS: tuple[str, str] = ("jour", "mois")


class Journal:
    """Bullet Journal complet : Monthly Logs, Daily Logs et index des entrées.

    Attributes:
        max_migrations: Nombre maximal de migrations d'une même tâche avant que
            le Journal ne refuse de la migrer encore (fatigue de migration).
        monthly_logs: Monthly Logs existants, triés par date.
    """

    def __init__(self, max_migrations: int = 3) -> None:
        """Crée un Journal vide.

        Args:
            max_migrations: Seuil de la fatigue de migration (au moins 1).

        Raises:
            ValueError: Si ``max_migrations`` est inférieur à 1.
        """
        if max_migrations < 1:
            logger.error("Seuil de migrations invalide : %s", max_migrations)
            raise ValueError(
                f"max_migrations doit être au moins 1 (reçu : {max_migrations})."
            )
        self._max_migrations: int = max_migrations
        self._mois: dict[tuple[int, int], MonthlyLog] = {}
        self._index: dict[str, Entree] = {}
        self._emplacements: dict[str, Emplacement] = {}
        self._collections: dict[str, Collection] = {}

    # ------------------------------------------------------------------ propriétés
    @property
    def max_migrations(self) -> int:
        """Seuil de la fatigue de migration (lecture seule)."""
        return self._max_migrations

    @property
    def monthly_logs(self) -> list[MonthlyLog]:
        """Monthly Logs existants, triés par date."""
        return [self._mois[cle] for cle in sorted(self._mois)]

    # ------------------------------------------------------------------ logs à la demande
    def monthly_log(self, annee: int, mois: int) -> MonthlyLog:
        """Retourne le Monthly Log d'un mois, en le créant s'il n'existe pas.

        Args:
            annee: Année du mois.
            mois: Numéro du mois (1 à 12).

        Returns:
            Le Monthly Log de ce mois.

        Raises:
            DateInvalideError: Si l'année ou le mois sont invalides.
        """
        cle = (annee, mois)
        if cle not in self._mois:
            self._mois[cle] = MonthlyLog(annee, mois)
            logger.debug("Monthly Log %02d/%s créé", mois, annee)
        return self._mois[cle]

    def daily_log(self, jour: date) -> DailyLog:
        """Retourne le Daily Log d'un jour, en créant son mois et sa page si besoin.

        Args:
            jour: Jour voulu.

        Returns:
            Le Daily Log de ce jour.
        """
        return self.monthly_log(jour.year, jour.month).jour(jour)

    # ------------------------------------------------------------------ ajout et recherche
    def _ranger(self, entree: Entree, emplacement: Emplacement) -> None:
        """Range une entrée dans un jour ou un mois et l'enregistre dans l'index.

        Args:
            entree: Entrée à ranger.
            emplacement: Daily Log ou Monthly Log qui accueille l'entrée.
        """
        emplacement.ajouter(entree)
        self._index[entree.id] = entree
        self._emplacements[entree.id] = emplacement

    def ajouter_tache(
        self,
        nom: str,
        description: str = "",
        jour: date | None = None,
        signifiants: Iterable[Signifiant] | None = None,
    ) -> Tache:
        """Crée une tâche à faire et l'ajoute au Daily Log du jour voulu.

        Args:
            nom: Nom de la tâche.
            description: Description libre.
            jour: Jour du log (aujourd'hui par défaut).
            signifiants: Signifiants initiaux (priorité, idée).

        Returns:
            La tâche créée.

        Raises:
            NomVideError: Si le nom est vide.
            DateInvalideError: Si ``jour`` n'est pas une date.
        """
        tache = Tache(nom, description, jour, signifiants)
        self._ranger(tache, self.daily_log(tache.date_log))
        logger.info("Tâche ajoutée le %s : %s (%s)", tache.date_log, tache.nom, tache.id)
        return tache

    def ajouter_evenement(
        self,
        nom: str,
        jour: date | None = None,
        heure: time | None = None,
        description: str = "",
        signifiants: Iterable[Signifiant] | None = None,
    ) -> Evenement:
        """Crée un événement et l'ajoute au Daily Log du jour où il a lieu.

        Args:
            nom: Nom de l'événement.
            jour: Jour de l'événement (aujourd'hui par défaut).
            heure: Heure de l'événement (optionnelle).
            description: Description libre.
            signifiants: Signifiants initiaux.

        Returns:
            L'événement créé.

        Raises:
            NomVideError: Si le nom est vide.
            DateInvalideError: Si ``jour`` ou ``heure`` sont invalides.
        """
        evenement = Evenement(
            nom, jour if jour is not None else date.today(), heure, description, signifiants
        )
        self._ranger(evenement, self.daily_log(evenement.date_log))
        logger.info("Événement ajouté le %s : %s (%s)",
                    evenement.date_log, evenement.nom, evenement.id)
        return evenement

    def ajouter_note(
        self,
        nom: str,
        description: str = "",
        jour: date | None = None,
        signifiants: Iterable[Signifiant] | None = None,
    ) -> Note:
        """Crée une note et l'ajoute au Daily Log du jour voulu.

        Args:
            nom: Texte de la note.
            description: Description libre.
            jour: Jour du log (aujourd'hui par défaut).
            signifiants: Signifiants initiaux.

        Returns:
            La note créée.

        Raises:
            NomVideError: Si le nom est vide.
            DateInvalideError: Si ``jour`` n'est pas une date.
        """
        note = Note(nom, description, jour, signifiants)
        self._ranger(note, self.daily_log(note.date_log))
        logger.info("Note ajoutée le %s : %s (%s)", note.date_log, note.nom, note.id)
        return note

    def trouver(self, entree_id: str) -> Entree:
        """Retrouve une entrée par son identifiant, en temps constant.

        Args:
            entree_id: Identifiant de l'entrée.

        Returns:
            L'entrée correspondante.

        Raises:
            EntreeIntrouvableError: Si aucune entrée du journal n'a cet identifiant.
        """
        try:
            return self._index[entree_id]
        except KeyError:
            logger.error("Entrée introuvable : %s", entree_id)
            raise EntreeIntrouvableError(entree_id) from None

    def rangement(self, entree_id: str) -> str:
        """Indique où une entrée est rangée : dans un jour ou directement dans un mois.

        Une tâche planifiée (Future Log) est rangée dans un mois ; toutes les
        autres entrées sont rangées dans la page d'un jour.

        Args:
            entree_id: Identifiant de l'entrée.

        Returns:
            ``"jour"`` ou ``"mois"``.

        Raises:
            EntreeIntrouvableError: Si l'identifiant est inconnu.
        """
        self.trouver(entree_id)
        return "mois" if isinstance(self._emplacements[entree_id], MonthlyLog) else "jour"

    def inserer(self, entree: Entree, rangement: str = "jour") -> None:
        """Insère une entrée déjà construite, par exemple relue depuis un fichier.

        Contrairement à ``ajouter_tache`` et aux autres, l'entrée garde son
        identifiant, son état et ses dates : c'est ce qu'utilise le chargement JSON.

        Args:
            entree: Entrée à insérer.
            rangement: ``"jour"`` (Daily Log de sa date) ou ``"mois"`` (Monthly Log).

        Raises:
            ValueError: Si le rangement n'est ni ``"jour"`` ni ``"mois"``.
            BujoError: Si une entrée de même identifiant est déjà dans le journal.
        """
        if rangement not in RANGEMENTS:
            raise ValueError(f"Rangement inconnu : {rangement!r} (attendu : jour ou mois).")
        if entree.id in self._index:
            logger.error("Identifiant déjà utilisé : %s", entree.id)
            raise BujoError(f"L'identifiant {entree.id} est déjà utilisé dans le journal.")
        jour = entree.date_log
        emplacement = (self.daily_log(jour) if rangement == "jour"
                       else self.monthly_log(jour.year, jour.month))
        self._ranger(entree, emplacement)
        logger.debug("Entrée %s insérée (%s du %s)", entree.id, rangement, jour)

    @property
    def entrees(self) -> list[Entree]:
        """Toutes les entrées du journal, dans l'ordre d'ajout (copie)."""
        return list(self._index.values())

    def __contains__(self, entree_id: object) -> bool:
        """Indique si une entrée de cet identifiant est dans le journal.

        Args:
            entree_id: Identifiant testé.

        Returns:
            ``True`` si l'identifiant est connu.
        """
        return entree_id in self._index

    def __len__(self) -> int:
        """Retourne le nombre total d'entrées du journal."""
        return len(self._index)

    def __repr__(self) -> str:
        """Retourne une représentation utile au débogage."""
        return f"Journal({len(self)} entrée(s), {len(self._mois)} mois)"

    def rechercher(
        self,
        type_entree: type[Entree] | None = None,
        etat: EtatTache | None = None,
        signifiant: Signifiant | None = None,
        debut: date | None = None,
        fin: date | None = None,
        mot_cle: str | None = None,
    ) -> list[Entree]:
        """Recherche des entrées selon des critères combinables (tous doivent être vrais).

        Chaque critère laissé à ``None`` est ignoré : sans aucun critère, toutes
        les entrées sont retournées.

        Args:
            type_entree: Classe voulue (``Tache``, ``Evenement`` ou ``Note``).
            etat: État voulu ; seules des tâches peuvent alors correspondre.
            signifiant: Signifiant que l'entrée doit porter.
            debut: Première date de log incluse.
            fin: Dernière date de log incluse.
            mot_cle: Texte cherché dans le nom ou la description, sans tenir
                compte des majuscules.

        Returns:
            Les entrées trouvées, triées par date de log (puis ordre d'ajout).

        Raises:
            DateInvalideError: Si ``debut`` est après ``fin``.
            TypeError: Si ``mot_cle`` n'est pas une chaîne.
        """
        if mot_cle is not None and not isinstance(mot_cle, str):
            logger.error("Recherche avec un mot-clé invalide : %r", mot_cle)
            raise TypeError(
                f"Le mot-clé doit être une chaîne, pas {type(mot_cle).__name__}."
            )
        if debut is not None and fin is not None and debut > fin:
            logger.error("Recherche du %s au %s : période invalide", debut, fin)
            raise DateInvalideError(f"Le début ({debut}) est après la fin ({fin}).")
        criteres: list[Callable[[Entree], bool]] = []
        if type_entree is not None:
            criteres.append(lambda e: isinstance(e, type_entree))
        if etat is not None:
            criteres.append(lambda e: isinstance(e, Tache) and e.etat is etat)
        if signifiant is not None:
            criteres.append(lambda e: e.a_signifiant(signifiant))
        if debut is not None:
            criteres.append(lambda e: e.date_log >= debut)
        if fin is not None:
            criteres.append(lambda e: e.date_log <= fin)
        if mot_cle is not None:
            mot = mot_cle.casefold()
            criteres.append(lambda e: mot in e.nom.casefold() or mot in e.description.casefold())
        trouvees = [e for e in self._index.values() if all(c(e) for c in criteres)]
        logger.info("Recherche : %d entrée(s) trouvée(s)", len(trouvees))
        return sorted(trouvees, key=lambda e: e.date_log)

    # ------------------------------------------------------------------ cycle de vie
    def _tache(self, entree_id: str) -> Tache:
        """Retrouve une entrée et vérifie que c'est une tâche.

        Args:
            entree_id: Identifiant de l'entrée.

        Returns:
            La tâche correspondante.

        Raises:
            EntreeIntrouvableError: Si l'identifiant est inconnu.
            PasUneTacheError: Si l'entrée n'est pas une tâche.
        """
        entree = self.trouver(entree_id)
        if not isinstance(entree, Tache):
            logger.error("L'entrée %s n'est pas une tâche", entree_id)
            raise PasUneTacheError(f"L'entrée {entree_id} n'est pas une tâche.")
        return entree

    def terminer(self, entree_id: str) -> Tache:
        """Marque une tâche comme terminée.

        Args:
            entree_id: Identifiant de la tâche.

        Returns:
            La tâche terminée.

        Raises:
            EntreeIntrouvableError: Si l'identifiant est inconnu.
            PasUneTacheError: Si l'entrée n'est pas une tâche.
            TransitionInterditeError: Si la tâche n'est pas à faire.
        """
        tache = self._tache(entree_id)
        try:
            tache.terminer()
        except TransitionInterditeError as erreur:
            logger.error("Impossible de terminer %s : %s", entree_id, erreur)
            raise
        logger.info("Tâche terminée : %s (%s)", tache.nom, tache.id)
        return tache

    def abandonner(self, entree_id: str) -> Tache:
        """Abandonne une tâche ; c'est toujours possible tant qu'elle est à faire.

        Args:
            entree_id: Identifiant de la tâche.

        Returns:
            La tâche abandonnée.

        Raises:
            EntreeIntrouvableError: Si l'identifiant est inconnu.
            PasUneTacheError: Si l'entrée n'est pas une tâche.
            TransitionInterditeError: Si la tâche n'est pas à faire.
        """
        tache = self._tache(entree_id)
        try:
            tache.abandonner()
        except TransitionInterditeError as erreur:
            logger.error("Impossible d'abandonner %s : %s", entree_id, erreur)
            raise
        logger.info("Tâche abandonnée : %s (%s)", tache.nom, tache.id)
        return tache

    def supprimer(self, entree_id: str) -> Entree:
        """Supprime une entrée de son log et de l'index.

        L'entrée est aussi retirée des collections qui la contenaient.
        Supprimer une tâche migrée coupe sa chaîne de migrations :
        :meth:`historique_migrations` s'arrête alors à ce maillon manquant.

        Args:
            entree_id: Identifiant de l'entrée.

        Returns:
            L'entrée supprimée.

        Raises:
            EntreeIntrouvableError: Si l'identifiant est inconnu.
        """
        entree = self.trouver(entree_id)
        self._emplacements.pop(entree_id).retirer(entree_id)
        del self._index[entree_id]
        for collection in self._collections.values():
            if entree_id in collection:
                collection.retirer(entree_id)
        logger.info("Entrée supprimée : %s (%s)", entree.nom, entree_id)
        return entree

    def taches_en_cours(self) -> list[Tache]:
        """Retourne les tâches encore à faire, de la plus ancienne à la plus récente.

        Seules les tâches rangées dans la page d'un jour sont prises en compte :
        les tâches du Future Log (rangées dans un mois, voir :meth:`rangement`)
        ne sont pas « en cours » tant qu'elles n'ont pas été migrées vers un jour.

        Returns:
            Les tâches à l'état ``A_FAIRE`` rangées dans un jour, triées par date de log.
        """
        taches = [
            e for e in self._index.values()
            if isinstance(e, Tache) and not isinstance(self._emplacements[e.id], MonthlyLog)
        ]
        return sorted(filtrer_a_faire(taches), key=lambda tache: tache.date_log)

    # ------------------------------------------------------------------ migration
    def _tache_migrable(self, entree_id: str, operation: str) -> Tache:
        """Retrouve une entrée et vérifie qu'elle peut être migrée ou planifiée.

        Args:
            entree_id: Identifiant de l'entrée.
            operation: Nom de l'opération (« migrer » ou « planifier »), pour le message.

        Returns:
            La tâche correspondante.

        Raises:
            EntreeIntrouvableError: Si l'identifiant est inconnu.
            MigrationInterditeError: Si l'entrée est une note ou un événement.
        """
        entree = self.trouver(entree_id)
        if not isinstance(entree, Tache):
            logger.error("Impossible de %s %s : ce n'est pas une tâche", operation, entree_id)
            raise MigrationInterditeError(
                f"Impossible de {operation} « {entree.nom} » : seules les tâches le peuvent."
            )
        return entree

    def historique_migrations(self, entree_id: str) -> list[Tache]:
        """Reconstruit la chaîne de migrations d'une tâche en suivant ``origine_id``.

        Si un maillon a été supprimé du journal, la chaîne s'arrête proprement
        à la dernière tâche encore présente.

        Args:
            entree_id: Identifiant de la tâche (n'importe quel maillon de la chaîne).

        Returns:
            Les tâches de la chaîne, de la plus ancienne à la tâche demandée.

        Raises:
            EntreeIntrouvableError: Si l'identifiant est inconnu.
            PasUneTacheError: Si l'entrée n'est pas une tâche.
        """
        chaine = [self._tache(entree_id)]
        while chaine[0].origine_id is not None:
            precedente = self._index.get(chaine[0].origine_id)
            if not isinstance(precedente, Tache):
                logger.debug("Chaîne de %s coupée : maillon %s absent",
                             entree_id, chaine[0].origine_id)
                break
            chaine.insert(0, precedente)
        return chaine

    def migrer(self, entree_id: str, vers_date: date) -> Tache:
        """Migre une tâche vers un jour ultérieur.

        L'ancienne tâche passe à l'état ``MIGREE`` et une nouvelle tâche (nouvel
        identifiant, ``origine_id`` vers l'ancienne) est créée dans le Daily Log
        de ``vers_date``. La fatigue de migration est vérifiée avant tout
        changement : si la chaîne a déjà atteint ``max_migrations``, rien n'est
        modifié.

        Args:
            entree_id: Identifiant de la tâche à migrer.
            vers_date: Jour cible, strictement postérieur au jour de la tâche ;
                pour une tâche rangée dans un mois (Future Log), tout jour à
                partir du premier jour de ce mois est accepté.

        Returns:
            La nouvelle tâche.

        Raises:
            EntreeIntrouvableError: Si l'identifiant est inconnu.
            MigrationInterditeError: Si l'entrée est une note ou un événement.
            DateInvalideError: Si ``vers_date`` n'est pas une date ou est trop tôt.
            MigrationFatigueError: Si la tâche a déjà été migrée trop de fois.
            TransitionInterditeError: Si la tâche n'est pas à faire.
        """
        ancienne = self._tache_migrable(entree_id, "migrer")
        # Une tâche du Future Log est datée du 1er de son mois : elle peut être
        # migrée vers n'importe quel jour du mois, y compris ce 1er.
        depuis_un_mois = self.rangement(entree_id) == "mois"
        if not isinstance(vers_date, date) or vers_date < ancienne.date_log or (
            vers_date == ancienne.date_log and not depuis_un_mois
        ):
            logger.error("Migration de %s vers %r refusée : date trop tôt (tâche du %s)",
                         entree_id, vers_date, ancienne.date_log)
            limite = "à partir du" if depuis_un_mois else "après le"
            raise DateInvalideError(
                f"La migration doit aller vers un jour {limite} {ancienne.date_log} "
                f"(reçu : {vers_date!r})."
            )
        try:
            verifier_fatigue(self.historique_migrations(entree_id), self._max_migrations)
            ancienne.marquer_migree()
        except (MigrationFatigueError, TransitionInterditeError) as erreur:
            logger.error("Migration de %s refusée : %s", entree_id, erreur)
            raise
        nouvelle = Tache(
            ancienne.nom,
            ancienne.description,
            vers_date,
            ancienne.signifiants,
            origine_id=ancienne.id,
        )
        self._ranger(nouvelle, self.daily_log(vers_date))
        logger.info("Tâche migrée du %s au %s : %s (%s -> %s)",
                    ancienne.date_log, vers_date, ancienne.nom, ancienne.id, nouvelle.id)
        return nouvelle

    def _migrer_plusieurs(self, taches: list[Tache], vers_date: date) -> list[Tache]:
        """Migre une liste de tâches ; celles atteintes de fatigue restent en place.

        Args:
            taches: Tâches à migrer.
            vers_date: Jour cible.

        Returns:
            Les nouvelles tâches créées.
        """
        nouvelles = []
        for tache in taches:
            try:
                nouvelles.append(self.migrer(tache.id, vers_date))
            except MigrationFatigueError:
                logger.warning("Tâche %s laissée en place (fatigue de migration)", tache.id)
        return nouvelles

    def migrer_jour(self, de: date, vers: date) -> list[Tache]:
        """Migre toutes les tâches à faire d'un jour vers un jour ultérieur.

        Les tâches qui ont atteint le seuil de fatigue ne sont pas migrées :
        elles restent à faire dans leur jour d'origine (un avertissement est
        journalisé) et l'utilisateur doit les abandonner ou les planifier.

        Args:
            de: Jour de départ.
            vers: Jour cible, strictement postérieur à ``de``.

        Returns:
            Les nouvelles tâches créées.

        Raises:
            DateInvalideError: Si ``de`` ou ``vers`` ne sont pas des dates, ou si
                ``vers`` n'est pas postérieur à ``de``.
        """
        for nom, valeur in (("de", de), ("vers", vers)):
            if not isinstance(valeur, date) or isinstance(valeur, datetime):
                logger.error("Migration de jour refusée : %s invalide (%r)", nom, valeur)
                raise DateInvalideError(
                    f"{nom} doit être une date (datetime.date), pas {valeur!r}."
                )
        if vers <= de:
            logger.error("Migration du %s vers %r refusée", de, vers)
            raise DateInvalideError(f"Le jour cible doit être après le {de} (reçu : {vers!r}).")
        nouvelles = self._migrer_plusieurs(self.daily_log(de).taches_a_faire(), vers)
        logger.info("%d tâche(s) migrée(s) du %s au %s", len(nouvelles), de, vers)
        return nouvelles

    def migrer_mois(self, annee: int, mois: int) -> list[Tache]:
        """Migre les tâches à faire d'un mois vers le premier jour du mois suivant.

        Comme pour :meth:`migrer_jour`, les tâches atteintes de fatigue restent
        en place.

        Args:
            annee: Année du mois à clore.
            mois: Numéro du mois à clore.

        Returns:
            Les nouvelles tâches créées.

        Raises:
            DateInvalideError: Si l'année ou le mois sont invalides.
        """
        monthly_log = self.monthly_log(annee, mois)
        annee_suivante, mois_suivant = monthly_log.mois_suivant()
        vers = date(annee_suivante, mois_suivant, 1)
        nouvelles = self._migrer_plusieurs(monthly_log.taches_a_faire(), vers)
        logger.info("%d tâche(s) migrée(s) de %02d/%s vers le %s",
                    len(nouvelles), mois, annee, vers)
        return nouvelles

    # ------------------------------------------------------------------ Future Log
    def planifier(self, entree_id: str, annee: int, mois: int) -> Tache:
        """Planifie une tâche dans un mois futur (Future Log).

        L'ancienne tâche passe à l'état ``PLANIFIEE`` et une nouvelle tâche
        (``origine_id`` vers l'ancienne) est rangée dans le Monthly Log visé.
        Planifier ne compte pas pour la fatigue de migration : c'est une décision
        réfléchie, toujours possible même après ``max_migrations`` migrations.

        Args:
            entree_id: Identifiant de la tâche.
            annee: Année du mois visé.
            mois: Mois visé, strictement après le mois courant et celui de la tâche.

        Returns:
            La nouvelle tâche.

        Raises:
            EntreeIntrouvableError: Si l'identifiant est inconnu.
            MigrationInterditeError: Si l'entrée est une note ou un événement.
            DateInvalideError: Si le mois est invalide ou n'est pas dans le futur.
            TransitionInterditeError: Si la tâche n'est pas à faire.
        """
        ancienne = self._tache_migrable(entree_id, "planifier")
        aujourd_hui = date.today()
        limite = max((aujourd_hui.year, aujourd_hui.month),
                     (ancienne.date_log.year, ancienne.date_log.month))
        if (annee, mois) <= limite:
            logger.error("Planification de %s en %s/%s refusée : mois non futur",
                         entree_id, mois, annee)
            raise DateInvalideError(f"Le mois {mois}/{annee} n'est pas dans le futur.")
        monthly_log = self.monthly_log(annee, mois)
        try:
            ancienne.marquer_planifiee()
        except TransitionInterditeError as erreur:
            logger.error("Planification de %s refusée : %s", entree_id, erreur)
            raise
        nouvelle = Tache(
            ancienne.nom,
            ancienne.description,
            monthly_log.premier_jour,
            ancienne.signifiants,
            origine_id=ancienne.id,
        )
        self._ranger(nouvelle, monthly_log)
        logger.info("Tâche planifiée en %02d/%s : %s (%s -> %s)",
                    mois, annee, ancienne.nom, ancienne.id, nouvelle.id)
        return nouvelle

    # ------------------------------------------------------------------ collections
    @property
    def collections(self) -> list[Collection]:
        """Collections du journal, dans l'ordre de création."""
        return list(self._collections.values())

    def creer_collection(self, nom: str) -> Collection:
        """Crée une collection personnalisée vide.

        Args:
            nom: Nom de la collection, unique dans le journal.

        Returns:
            La collection créée.

        Raises:
            NomVideError: Si le nom est vide.
            BujoError: Si une collection porte déjà ce nom.
        """
        collection = Collection(nom)
        if collection.nom in self._collections:
            logger.error("Collection déjà existante : %s", collection.nom)
            raise BujoError(f"La collection « {collection.nom} » existe déjà.")
        self._collections[collection.nom] = collection
        logger.info("Collection créée : %s", collection.nom)
        return collection

    def collection(self, nom: str) -> Collection:
        """Retourne une collection d'après son nom.

        Args:
            nom: Nom de la collection.

        Returns:
            La collection.

        Raises:
            BujoError: Si aucune collection ne porte ce nom.
        """
        cle = nom.strip() if isinstance(nom, str) else nom
        try:
            return self._collections[cle]
        except KeyError:
            logger.error("Collection introuvable : %r", nom)
            raise BujoError(f"Aucune collection nommée {nom!r}.") from None

    def ajouter_a_collection(self, nom: str, entree_id: str) -> None:
        """Ajoute une entrée du journal à une collection.

        Args:
            nom: Nom de la collection.
            entree_id: Identifiant de l'entrée.

        Raises:
            BujoError: Si la collection n'existe pas.
            EntreeIntrouvableError: Si l'entrée n'est pas dans le journal.
        """
        collection = self.collection(nom)
        entree = self.trouver(entree_id)
        collection.ajouter(entree_id)
        logger.info("« %s » ajoutée à la collection %s", entree.nom, collection.nom)

    def entrees_collection(self, nom: str) -> list[Entree]:
        """Retourne les entrées d'une collection, dans l'ordre d'ajout.

        Args:
            nom: Nom de la collection.

        Returns:
            Les entrées de la collection.

        Raises:
            BujoError: Si la collection n'existe pas.
        """
        return [self._index[entree_id] for entree_id in self.collection(nom)]

    # ------------------------------------------------------------------ index
    def index(self) -> dict[str, list[str]]:
        """Retourne la table des matières du journal (l'« Index » du Bullet Journal).

        Seules les pages qui contiennent au moins une entrée y figurent.

        Returns:
            Un dictionnaire à trois clés : ``"mois"`` (``"MM/AAAA"``), ``"jours"``
            (dates ISO ``"AAAA-MM-JJ"``) et ``"collections"`` (noms avec leur
            nombre d'entrées), chacune triée dans l'ordre chronologique ou de création.
        """
        mois = [log for log in self.monthly_logs if log.toutes_les_entrees()]
        return {
            "mois": [f"{log.mois:02d}/{log.annee}" for log in mois],
            "jours": [jour.date.isoformat() for log in mois for jour in log.jours if len(jour)],
            "collections": [f"{c.nom} ({len(c)})" for c in self._collections.values()],
        }
