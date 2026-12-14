# PLAN — sessions de travail

Objectif : tout terminé le **mardi 15/12 à midi** (rendu au plus tard le 15/12 à minuit d'après le sujet).

## Planning horaire (Ibrahim pilote toutes les sessions sur son PC)

Une ligne = une session de travail d'une seule personne, sur sa propre branche.

| Jour | Heure | Partie | Résultat attendu |
|---|---|---|---|
| Sam. 12 | ~10 h | Session 2, Yannis | PR : etats.py, tache.py, evenement.py, note.py, test 20 cas |
| Sam. 12 | ~15 h | Session 2, Nabil | PR : daily_log / monthly_log complets |
| Sam. 12 | ~20 h | Session 2, Ibrahim | relecture + merge des 2 PR, CI verte |
| Dim. 13 | ~10 h | Session 3, Yannis | PR migration.py **mergée avant 14 h** |
| Dim. 13 | ~14 h | Session 3, Nabil | PR journal.py (migrer, planifier, fatigue...) |
| Dim. 13 | ~19 h | Session 3, Ibrahim | doc Sphinx + merge de la PR de Nabil |
| Lun. 14 | ~10 h | Session 4, Nabil | PR affichage, JSON, recherche, index, collections |
| Lun. 14 | ~15 h | Session 4, Yannis | PR tests complémentaires, couverture > 90 % |
| Lun. 14 | ~19 h | Session 4, Ibrahim | demo.py, logs commités, README complet, merges |
| Mar. 15 | ~9 h | Session 5, Ibrahim | audit vs sujet, corrections, install en env vierge |
| Mar. 15 | ~11 h | Session 5, Yannis puis Nabil | petits commits de relecture |
| Mar. 15 | avant 12 h | Session 5, Ibrahim | tag v1.0.0, release, envoi du lien au prof |

Marge de sécurité : le mardi après-midi reste libre en cas de retard (rendu le 15 à minuit).

## Session 1 — ven. 11
- [x] Ibrahim : git init, dépôt GitHub `Ibrahim75cy/bujo` (public), structure des dossiers,
      pyproject.toml, requirements.txt, environment.yml, .flake8, .pydocstyle, .gitignore, CI,
      exceptions.py, journalisation.py + tests, PLAN.md, README minimal
- [x] Yannis (après merge d'Ibrahim) : entree.py (ABC) + signifiants.py + tests
- [x] Nabil (après merge d'Ibrahim) : squelettes documentés de daily_log.py et monthly_log.py
      (classes, attributs, ajout/retrait d'entrées) + premiers tests

## Session 2 — sam. 12
- [x] Yannis : etats.py (table TRANSITIONS + diagramme_mermaid) + tache.py + evenement.py + note.py
      + test paramétré des 20 cas
- [x] Nabil : finir daily_log.py + monthly_log.py (filtres par type/état, tâches à faire) + tests
- [x] Ibrahim : relecture et merge des PR, ajustement CI si besoin, API publique dans `__init__.py`

## Session 3 — dim. 13
- [x] Yannis (EN PREMIER, mergé avant Journal.migrer) : entrees/migration.py
      (compter_migrations, verifier_fatigue) + tests
- [x] Nabil : journal.py (ajouter, terminer, supprimer, trouver, taches_en_cours, migrer,
      migrer_jour, migrer_mois, planifier, abandonner, historique_migrations, max_migrations)
      en appelant verifier_fatigue + tests (cas nominaux ET d'erreur)
- [x] Ibrahim : docs Sphinx (autodoc, napoleon, mermaid), page « Choix de conception » avec le
      diagramme généré

## Session 4 — lun. 14
- [x] Nabil : affichage rapid_logging.py + markdown.py, json_store.py, recherche, index,
      **collections personnalisées** (`organisation/collection.py`, exigé au niveau 3) + tests
- [x] Yannis : compléter les tests jusqu'à > 90 % de couverture, cas limites
- [x] Ibrahim : exemples/demo.py, génération et commit de logs/debug.log et logs/erreurs.log,
      README complet

## Session 5 — mar. 15 matin
- [x] Ibrahim (audit) : comparaison point par point avec le sujet, CI verte, couverture 100 %,
      flake8, pydocstyle, sphinx -W, installation dans un environnement vierge + démo OK
- [ ] Ibrahim (release) : version 1.0.0 dans pyproject.toml, tag v1.0.0, release GitHub
- [ ] Yannis et Nabil : relecture (petits commits de correction / doc)
- [ ] Envoyer le lien du dépôt au professeur (adresse dans le sujet)

### Résultat de l'audit (session 5)
- Niveaux 1 et 2 : complets. Niveau 3 : planification dans les mois futurs, index, collections,
  JSON, Markdown, recherche multicritère et couverture 100 % sont en place.
- À renforcer (Nabil) : une vraie **vue Future Log** (lister les mois à venir et leurs tâches
  planifiées, avec son rendu rapid logging / Markdown) ; aujourd'hui seule `planifier` existe.
- Corrigé : la CI vérifie aussi `exemples/` ; un test garantit que le diagramme Mermaid du README
  reste identique à `diagramme_mermaid()`.

## README final (à compléter en session 4)
Présentation, installation (conda + pip), exemple d'utilisation de l'API, lancer les tests,
structure du projet, diagramme Mermaid de la machine à états, « Choix de conception » (table de
transitions, fatigue de migration, uuid, dict pour les entrées, JSON plutôt que pickle, écriture
atomique), répartition du travail.
