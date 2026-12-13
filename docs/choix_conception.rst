Choix de conception
===================

Cette page explique les décisions qui structurent la bibliothèque et pourquoi
nous les avons prises.

Une machine à états pilotée par une table
-----------------------------------------

Une tâche passe par cinq états : À FAIRE (``•``), TERMINÉE (``×``), MIGRÉE
(``>``), PLANIFIÉE (``<``) et ABANDONNÉE (nom barré). Plutôt que de disperser
des ``if``/``elif`` sur les états dans le code, toutes les transitions
autorisées sont rassemblées dans un seul dictionnaire,
:data:`bujo.entrees.etats.TRANSITIONS`, de type
``dict[tuple[EtatTache, Action], EtatTache]``.

La fonction :func:`~bujo.entrees.etats.transition` se contente de lire cette
table : si le couple (état, action) n'y figure pas, elle lève
:class:`~bujo.exceptions.TransitionInterditeError`. Conséquences :

* les règles métier tiennent en quatre lignes, lisibles d'un coup d'œil ;
* ajouter un état ou une action ne demande de modifier qu'un seul endroit ;
* les tests couvrent les 20 combinaisons (5 états × 4 actions) avec un seul
  test paramétré.

Le diagramme ci-dessous n'est pas dessiné à la main : il est **généré à chaque
construction de la documentation** à partir de la table, grâce à
:func:`~bujo.entrees.etats.diagramme_mermaid`. Il ne peut donc pas être en
décalage avec le code.

.. mermaid:: _genere/etats.mmd

La fatigue de migration
-----------------------

Dans la méthode de Ryder Carroll, migrer une tâche oblige à la **réécrire** :
c'est l'occasion de se demander si elle vaut encore la peine. Nous avons
traduit cette idée ainsi :

* migrer ne déplace pas la tâche : cela crée une **nouvelle** tâche (nouvel
  identifiant) dont l'attribut ``origine_id`` pointe vers l'ancienne, et
  l'ancienne passe à l'état MIGRÉE ;
* :meth:`Journal.historique_migrations <bujo.organisation.journal.Journal.historique_migrations>`
  remonte cette chaîne, de la plus ancienne à la plus récente, et s'arrête
  proprement si un maillon a été supprimé ;
* ``Journal(max_migrations=3)`` fixe un seuil : une tâche déjà migrée trois
  fois ne peut plus l'être, :class:`~bujo.exceptions.MigrationFatigueError`
  invite à l'abandonner ou à la planifier.

La planification dans le Future Log fonctionne de la même façon (l'ancienne
tâche passe à PLANIFIÉE), mais seules les migrations comptent pour la fatigue.
Le calcul est isolé dans :mod:`bujo.entrees.migration`
(:func:`~bujo.entrees.migration.compter_migrations`,
:func:`~bujo.entrees.migration.verifier_fatigue`), ce qui permet de le tester
sans Journal.

Un identifiant uuid pour chaque entrée
--------------------------------------

Deux tâches peuvent porter le même nom (« Courses » revient chaque semaine).
Chaque entrée reçoit donc un identifiant unique ``uuid4`` (une chaîne) à sa
création ; c'est lui qu'utilisent toutes les opérations du Journal
(``terminer``, ``migrer``, ``supprimer``…). La recherche par nom n'est qu'une
facilité. Un uuid est aussi stable une fois sauvegardé, ce qui permet de
reconstruire les chaînes de migration après un rechargement.

Un dictionnaire pour ranger les entrées
---------------------------------------

Daily Logs, Monthly Logs et Journal stockent leurs entrées dans un
``dict[str, Entree]`` indexé par identifiant, et non dans une liste :

* retrouver, retirer ou tester la présence d'une entrée se fait en temps
  constant, sans parcourir toutes les entrées ;
* un même identifiant ne peut pas être ajouté deux fois ;
* depuis Python 3.7 un dictionnaire conserve l'ordre d'insertion : l'ordre
  chronologique d'écriture dans le journal est préservé.

JSON plutôt que pickle
----------------------

La persistance utilise le format JSON (chaque entrée sait se convertir avec
``to_dict()`` et se reconstruire avec
:func:`~bujo.entrees.serialisation.entree_depuis_dict`) plutôt que ``pickle`` :

* charger un fichier ``pickle`` peut **exécuter du code arbitraire** : c'est
  dangereux dès que le fichier ne vient pas de soi ;
* un fichier JSON est lisible et modifiable dans un éditeur de texte, et
  indépendant des noms de classes Python ;
* comme le contenu d'un fichier n'est jamais sûr, la reconstruction valide
  chaque champ (type inconnu, champ manquant ou en trop, valeur mal formée)
  et lève une :class:`~bujo.exceptions.BujoError` explicite.

L'écriture atomique
-------------------

Si le programme s'arrête au milieu d'une sauvegarde (coupure, erreur), le
fichier du journal ne doit pas être à moitié écrit. La sauvegarde écrit donc
d'abord dans un fichier temporaire placé dans le même dossier, puis le
substitue au fichier final avec ``os.replace``, une opération atomique :
on obtient soit l'ancien fichier complet, soit le nouveau, jamais un mélange.
