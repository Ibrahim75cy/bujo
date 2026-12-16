"""Démonstration complète de la bibliothèque bujo.

Ce script joue un scénario réaliste de Bullet Journal : création d'entrées avec
signifiants, cycle de vie des tâches, migrations jusqu'à la fatigue de migration,
planification dans le Future Log, recherche, collection personnalisée, rendus texte et
Markdown, puis sauvegarde et rechargement JSON.

Il se lance depuis la racine du dépôt::

    python exemples/demo.py

Les logs sont écrits dans ``logs/debug.log`` (tout) et ``logs/erreurs.log`` (erreurs
seulement). Quelques erreurs sont provoquées volontairement puis attrapées, pour montrer
les exceptions de la bibliothèque et remplir ``erreurs.log``. Les fichiers produits
(Markdown, JSON) vont dans ``exemples/sortie/``, ignoré par git. Tous les chemins sont
relatifs : aucun chemin absolu de la machine n'apparaît dans les logs.
"""

import logging
import sys
from datetime import date, time, timedelta
from pathlib import Path

from bujo import (
    BujoError,
    EntreeIntrouvableError,
    EtatTache,
    Journal,
    MigrationFatigueError,
    MigrationInterditeError,
    Signifiant,
    Tache,
    TransitionInterditeError,
    charger,
    configurer_logs,
    diagramme_mermaid,
    fermer_logs,
    markdown_mois,
    rendu_jour,
    rendu_mois,
    sauvegarder,
)

SORTIE = Path("exemples") / "sortie"

logger = logging.getLogger("bujo.demo")


def titre(texte: str) -> None:
    """Affiche un titre de section dans la console et le note dans les logs.

    Args:
        texte: Titre de la section.
    """
    print(f"\n=== {texte} ===")
    logger.info("--- %s ---", texte)


def mois_plus(jour: date, n: int) -> tuple[int, int]:
    """Calcule l'année et le mois situés ``n`` mois après celui de ``jour``.

    Args:
        jour: Date de départ.
        n: Nombre de mois à ajouter.

    Returns:
        Le couple ``(annee, mois)``.
    """
    total = jour.year * 12 + (jour.month - 1) + n
    return total // 12, total % 12 + 1


def remplir(journal: Journal, aujourd_hui: date) -> dict[str, Tache]:
    """Crée les entrées du jour : tâches, événements et notes avec signifiants.

    Args:
        journal: Journal à remplir.
        aujourd_hui: Jour du Daily Log.

    Returns:
        Les tâches créées, indexées par un nom court.
    """
    titre("Daily Log du jour")
    taches = {
        "rapport": journal.ajouter_tache(
            "Rendre le rapport de projet", "dépôt GitHub + compte-rendu", aujourd_hui,
            [Signifiant.PRIORITE],
        ),
        "courses": journal.ajouter_tache("Faire les courses", jour=aujourd_hui),
        "sport": journal.ajouter_tache("Aller courir 30 min", jour=aujourd_hui),
        "lettre": journal.ajouter_tache("Écrire au syndic", jour=aujourd_hui),
        "voyage": journal.ajouter_tache(
            "Réserver le train pour les vacances", jour=aujourd_hui,
            signifiants=[Signifiant.IDEE],
        ),
    }
    journal.ajouter_evenement("Soutenance", aujourd_hui, time(14, 30), "salle B204",
                              [Signifiant.PRIORITE])
    journal.ajouter_evenement("Anniversaire de Léa", aujourd_hui)
    journal.ajouter_note("Lire « The Bullet Journal Method »", jour=aujourd_hui,
                         signifiants=[Signifiant.IDEE])
    journal.ajouter_note("Le prof préfère les PR courtes", jour=aujourd_hui)
    print(rendu_jour(journal.daily_log(aujourd_hui)))
    return taches


def cycle_de_vie(journal: Journal, taches: dict[str, Tache]) -> None:
    """Termine et abandonne des tâches, puis tente une transition interdite.

    Args:
        journal: Journal de la démonstration.
        taches: Tâches créées par :func:`remplir`.
    """
    titre("Cycle de vie des tâches")
    journal.terminer(taches["rapport"].id)
    journal.abandonner(taches["lettre"].id)
    print(f"{taches['rapport']}  -> état {taches['rapport'].etat.name}")
    print(f"{taches['lettre']}  -> état {taches['lettre'].etat.name}")

    # Erreur volontaire : une tâche terminée ne peut plus changer d'état.
    try:
        journal.abandonner(taches["rapport"].id)
    except TransitionInterditeError as erreur:
        print(f"Erreur attendue (transition interdite) : {erreur}")


def migrations(journal: Journal, taches: dict[str, Tache], aujourd_hui: date) -> None:
    """Migre une tâche jour après jour jusqu'à déclencher la fatigue de migration.

    Args:
        journal: Journal de la démonstration (seuil de 3 migrations).
        taches: Tâches créées par :func:`remplir`.
        aujourd_hui: Jour de départ.
    """
    titre("Migrations et fatigue de migration")
    courante = taches["sport"]
    for decalage in range(1, journal.max_migrations + 2):
        try:
            courante = journal.migrer(courante.id, aujourd_hui + timedelta(days=decalage))
            print(f"Migrée au {courante.date_log} : {courante}")
        except MigrationFatigueError as erreur:
            print(f"Erreur attendue (fatigue) : {erreur}")
            break
    chaine = journal.historique_migrations(courante.id)
    print("Historique :", " -> ".join(f"{t.date_log}{t.etat.symbole}" for t in chaine))

    # La fatigue force une décision : on abandonne la dernière copie.
    journal.abandonner(courante.id)
    print(f"Décision : {courante}")

    # Erreur volontaire : une note ne se migre pas.
    note = journal.ajouter_note("Note à ne pas migrer", jour=aujourd_hui)
    try:
        journal.migrer(note.id, aujourd_hui + timedelta(days=1))
    except MigrationInterditeError as erreur:
        print(f"Erreur attendue (migration interdite) : {erreur}")


def planification(journal: Journal, taches: dict[str, Tache], aujourd_hui: date) -> None:
    """Planifie une tâche dans un mois futur (Future Log) et migre une journée entière.

    Args:
        journal: Journal de la démonstration.
        taches: Tâches créées par :func:`remplir`.
        aujourd_hui: Jour courant.
    """
    titre("Planification (Future Log)")
    annee, mois = mois_plus(aujourd_hui, 2)
    planifiee = journal.planifier(taches["voyage"].id, annee, mois)
    print(f"Planifiée en {mois:02d}/{annee} : {planifiee}")
    print(rendu_mois(journal.monthly_log(annee, mois)))

    # Les tâches encore à faire du jour (ici les courses) passent au lendemain.
    demain = aujourd_hui + timedelta(days=1)
    for tache in journal.migrer_jour(aujourd_hui, demain):
        print(f"Migrée avec la journée : {tache}")


def recherche_et_collection(journal: Journal, aujourd_hui: date) -> None:
    """Montre la recherche multicritère, une collection personnalisée et l'index.

    Args:
        journal: Journal de la démonstration.
        aujourd_hui: Jour courant.
    """
    titre("Recherche")
    for entree in journal.rechercher(signifiant=Signifiant.PRIORITE):
        print(f"Prioritaire : {entree}")
    for entree in journal.rechercher(type_entree=Tache, etat=EtatTache.A_FAIRE):
        print(f"À faire : {entree} ({entree.date_log})")
    for entree in journal.rechercher(mot_cle="bullet"):
        print(f"Mot-clé « bullet » : {entree}")

    titre("Collection personnalisée et index")
    journal.creer_collection("Livres à lire")
    livre = journal.ajouter_note("Atomic Habits", jour=aujourd_hui)
    journal.ajouter_a_collection("Livres à lire", livre.id)
    for entree in journal.rechercher(mot_cle="Bullet Journal Method"):
        journal.ajouter_a_collection("Livres à lire", entree.id)
    for entree in journal.entrees_collection("Livres à lire"):
        print(f"Livres à lire : {entree}")
    for page, contenu in journal.index().items():
        print(f"Index / {page} : {', '.join(contenu)}")

    # Erreur volontaire : identifiant inconnu.
    try:
        journal.trouver("identifiant-inexistant")
    except EntreeIntrouvableError as erreur:
        print(f"Erreur attendue (entrée introuvable) : {erreur}")


def exports(journal: Journal, aujourd_hui: date) -> None:
    """Exporte le mois en Markdown, sauvegarde en JSON puis recharge le journal.

    Args:
        journal: Journal de la démonstration.
        aujourd_hui: Jour courant.
    """
    titre("Rapid logging du mois")
    mois_courant = journal.monthly_log(aujourd_hui.year, aujourd_hui.month)
    print(rendu_mois(mois_courant))

    titre("Export Markdown, sauvegarde et rechargement JSON")
    fichier_md = SORTIE / "mois.md"
    markdown_mois(mois_courant, fichier_md)
    print(f"Markdown écrit dans {fichier_md.as_posix()}")

    fichier_json = sauvegarder(journal, SORTIE / "journal.json")
    relu = charger(fichier_json)
    print(f"JSON : {len(journal)} entrées sauvegardées, {len(relu)} rechargées, "
          f"collections : {[c.nom for c in relu.collections]}")
    assert {e.id for e in relu.entrees} == {e.id for e in journal.entrees}

    # Erreur volontaire : fichier absent.
    try:
        charger(SORTIE / "absent.json")
    except BujoError as erreur:
        print(f"Erreur attendue (chargement) : {erreur}")


def main() -> None:
    """Lance le scénario complet de démonstration."""
    # Sous Windows, une sortie redirigée (fichier, pipe) est encodée en cp1252, qui ne
    # connaît pas les symboles du rapid logging (○, –, ×) : on force l'UTF-8.
    sys.stdout.reconfigure(encoding="utf-8")
    configurer_logs("logs")
    SORTIE.mkdir(parents=True, exist_ok=True)
    aujourd_hui = date.today()
    journal = Journal(max_migrations=3)

    taches = remplir(journal, aujourd_hui)
    cycle_de_vie(journal, taches)
    migrations(journal, taches, aujourd_hui)
    planification(journal, taches, aujourd_hui)
    recherche_et_collection(journal, aujourd_hui)
    exports(journal, aujourd_hui)

    titre("Machine à états (Mermaid)")
    print(diagramme_mermaid())
    logger.info("Démonstration terminée")
    fermer_logs()


if __name__ == "__main__":
    main()
