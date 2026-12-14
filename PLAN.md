# Notre plan de travail

On rend le projet le 15/12 au soir, mais on s'est fixé de tout boucler **mardi 15 à midi** pour
garder l'après-midi en réserve si quelque chose casse.

## Comment on s'organise

- Chacun travaille sur sa branche (`prenom/session-N`) et ouvre une PR quand sa partie est prête.
- On ne merge dans `main` qu'une fois la CI verte, après une relecture.
- On se répartit le code par dossier pour ne pas se marcher dessus :
  Yannis s'occupe des entrées (`entrees/`), Nabil de l'organisation, de la sauvegarde JSON et de
  l'affichage, et Ibrahim de la structure du projet, de la CI, de la doc et de la démo.

## Planning

| Quand | Qui | Ce qu'on veut avoir fini |
|---|---|---|
| Ven. 11 | tous | le squelette du projet, la CI qui tourne, les premières classes |
| Sam. 12 matin | Yannis | les états des tâches, `Tache`, `Evenement`, `Note`, le test des 20 cas |
| Sam. 12 après-midi | Nabil | `DailyLog` et `MonthlyLog` complets |
| Sam. 12 soir | Ibrahim | relire et merger les deux PR |
| Dim. 13 matin | Yannis | `migration.py`, à merger avant 14 h (Nabil en a besoin pour le Journal) |
| Dim. 13 après-midi | Nabil | `journal.py` : migrer, planifier, fatigue de migration... |
| Dim. 13 soir | Ibrahim | la doc Sphinx, merger la PR de Nabil |
| Lun. 14 matin | Nabil | affichage, JSON, recherche, index, collections |
| Lun. 14 après-midi | Yannis | plus de tests, viser plus de 90 % de couverture |
| Lun. 14 soir | Ibrahim | la démo, les fichiers de logs, le README complet |
| Mar. 15 matin | Ibrahim | tout revérifier, tester l'installation sur un environnement propre |
| Mar. 15 fin de matinée | Yannis et Nabil | relire leur code, petites corrections |
| Mar. 15 avant midi | Ibrahim | version 1.0.0, tag, release, envoyer le lien au prof |

## Ce qui est fait / ce qui reste

### Vendredi 11
- [x] Ibrahim : créer le dépôt, la structure, `pyproject.toml`, `requirements.txt`,
      `environment.yml`, la config flake8/pydocstyle, la CI, `exceptions.py`,
      `journalisation.py` et leurs tests, un premier README
- [x] Yannis : la classe abstraite `Entree` et les signifiants, avec leurs tests
- [x] Nabil : les premières versions de `DailyLog` et `MonthlyLog`, avec leurs tests

### Samedi 12
- [x] Yannis : `etats.py` (la table des transitions et le diagramme), `Tache`, `Evenement`,
      `Note`, le test qui passe en revue les 20 combinaisons état/action
- [x] Nabil : finir `DailyLog` et `MonthlyLog` (filtres par type et par état, tâches à faire)
- [x] Ibrahim : relire et merger, régler la CI, exposer l'API dans `__init__.py`

### Dimanche 13
- [x] Yannis : `migration.py` (`compter_migrations`, `verifier_fatigue`), à faire en premier
      parce que le Journal s'en sert
- [x] Nabil : `journal.py` (ajouter, terminer, supprimer, trouver, tâches en cours, migrer un
      jour ou un mois, planifier, abandonner, historique, limite de migrations), avec des tests
      sur les cas normaux et sur les erreurs
- [x] Ibrahim : la doc Sphinx et la page « Choix de conception » avec le diagramme des états

### Lundi 14
- [x] Nabil : affichage texte et Markdown, sauvegarde JSON, recherche, index et collections
- [x] Yannis : tests des cas limites pour dépasser 90 % de couverture
- [x] Ibrahim : `exemples/demo.py`, les deux fichiers de logs, le README complet

### Mardi 15
- [x] Ibrahim : tout revérifier (couverture à 100 %, flake8, pydocstyle, doc), installer la
      bibliothèque dans un environnement neuf et lancer la démo
- [ ] Nabil : ajouter une vraie vue Future Log (les mois à venir et ce qui y est planifié,
      en texte et en Markdown) ; pour l'instant on a seulement `planifier`
- [ ] Yannis et Nabil : relire leur code et corriger ce qui doit l'être
- [ ] Ibrahim : passer en 1.0.0, tag `v1.0.0`, release GitHub
- [ ] Envoyer le lien du dépôt au prof
