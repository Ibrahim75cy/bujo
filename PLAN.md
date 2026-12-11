# PLAN — sessions de travail

Objectif : tout terminé le **mardi 15/12 à midi** (rendu au plus tard le 15/12 à minuit d'après le sujet).

## Session 1 — ven. 11
- [ ] Ibrahim : git init, dépôt GitHub `Ibrahim75cy/bujo` (public), structure des dossiers,
      pyproject.toml, requirements.txt, environment.yml, .flake8, .pydocstyle, .gitignore, CI,
      exceptions.py, journalisation.py + tests, CLAUDE.md, PLAN.md, README minimal
- [ ] Yannis (après merge d'Ibrahim) : entree.py (ABC) + signifiants.py + tests
- [ ] Nabil (après merge d'Ibrahim) : squelettes documentés de daily_log.py et monthly_log.py
      (classes, attributs, ajout/retrait d'entrées) + premiers tests

## Session 2 — sam. 12
- [ ] Yannis : etats.py (table TRANSITIONS + diagramme_mermaid) + tache.py + evenement.py + note.py
      + test paramétré des 20 cas
- [ ] Nabil : finir daily_log.py + monthly_log.py (filtres par type/état, tâches à faire) + tests
- [ ] Ibrahim : relecture et merge des PR, ajustement CI si besoin

## Session 3 — dim. 13
- [ ] Yannis (EN PREMIER, mergé avant Journal.migrer) : entrees/migration.py
      (compter_migrations, verifier_fatigue) + tests
- [ ] Nabil : journal.py (ajouter, terminer, supprimer, trouver, taches_en_cours, migrer,
      migrer_jour, migrer_mois, planifier, abandonner, historique_migrations, max_migrations)
      en appelant verifier_fatigue + tests (cas nominaux ET d'erreur)
- [ ] Ibrahim : docs Sphinx (autodoc, napoleon, mermaid), page « Choix de conception » avec le
      diagramme généré

## Session 4 — lun. 14
- [ ] Nabil : affichage rapid_logging.py + markdown.py, json_store.py, recherche, index,
      **collections personnalisées** (`organisation/collection.py`, exigé au niveau 3) + tests
- [ ] Yannis : compléter les tests jusqu'à > 90 % de couverture, cas limites
- [ ] Ibrahim : exemples/demo.py, génération et commit de logs/debug.log et logs/erreurs.log,
      README complet

## Session 5 — mar. 15 matin
- [ ] Ibrahim : audit complet vs sujet (docs/sujet.pdf), CI verte, couverture, flake8,
      pydocstyle, installation dans un environnement vierge, tag v1.0.0, release GitHub
- [ ] Yannis et Nabil : relecture (petits commits de correction / doc)
- [ ] Envoyer le lien du dépôt au professeur (adresse dans le sujet)

## README final (à compléter en session 4)
Présentation, installation (conda + pip), exemple d'utilisation de l'API, lancer les tests,
structure du projet, diagramme Mermaid de la machine à états, « Choix de conception » (table de
transitions, fatigue de migration, uuid, dict pour les entrées, JSON plutôt que pickle, écriture
atomique), répartition du travail.
