Installation
============

La bibliothèque n'utilise que la bibliothèque standard de Python (3.12).
Les dépendances listées dans ``requirements.txt`` servent uniquement au
développement (tests, qualité du code, documentation).

Avec Anaconda
-------------

.. code-block:: bash

   conda env create -f environment.yml
   conda activate bujo

Avec pip et un environnement virtuel
------------------------------------

.. code-block:: bash

   python -m venv .venv
   .venv/bin/pip install -r requirements.txt   # Windows : .venv\Scripts\pip
   .venv/bin/pip install -e .

Vérifications
-------------

.. code-block:: bash

   flake8 src tests
   pydocstyle src tests
   pytest --cov=bujo

Générer cette documentation
---------------------------

.. code-block:: bash

   sphinx-build -W -b html docs docs/_build/html

La page d'accueil est alors ``docs/_build/html/index.html``. L'option ``-W``
transforme les avertissements en erreurs : c'est ainsi que la CI la construit.
