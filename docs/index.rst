bujo : un Bullet Journal en Python
==================================

**bujo** est une bibliothèque Python (et non une application) qui reproduit la
méthode du Bullet Journal : tâches, événements et notes rangés dans des Daily
Logs et des Monthly Logs, migration des tâches non terminées, planification
dans le Future Log et signifiants (priorité, idée).

.. code-block:: python

   from datetime import date
   from bujo import Journal

   journal = Journal(max_migrations=3)
   tache = journal.ajouter_tache("Réviser l'examen", jour=date(2026, 12, 14))
   nouvelle = journal.migrer(tache.id, date(2026, 12, 15))

.. toctree::
   :maxdepth: 2
   :caption: Sommaire

   installation
   choix_conception
   api
