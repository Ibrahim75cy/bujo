"""Configuration de Sphinx pour la documentation de bujo.

Le diagramme de la machine à états n'est pas recopié à la main : il est
généré à chaque build à partir de la table ``TRANSITIONS`` grâce à
:func:`bujo.entrees.etats.diagramme_mermaid`, puis écrit dans
``docs/_genere/etats.mmd`` (dossier ignoré par git).
"""

import sys
from pathlib import Path

DOSSIER_DOCS = Path(__file__).resolve().parent
sys.path.insert(0, str(DOSSIER_DOCS.parent / "src"))

from bujo import __version__  # noqa: E402
from bujo.entrees.etats import diagramme_mermaid  # noqa: E402

# -- Informations sur le projet ----------------------------------------------
project = "bujo"
author = "Ibrahim Fridjine, Yannis Leroy, Nabil Touat"
copyright = "2026, " + author
release = __version__
version = __version__
language = "fr"

# -- Extensions ----------------------------------------------------------------
extensions = [
    "sphinx.ext.autodoc",
    "sphinx.ext.napoleon",
    "sphinxcontrib.mermaid",
]

napoleon_google_docstring = True
napoleon_numpy_docstring = False
# Les sections « Attributes » deviennent des champs :ivar: : sinon elles
# doublonnent les @property documentées par autodoc (avertissements -W).
napoleon_use_ivar = True
autodoc_member_order = "bysource"
autodoc_typehints = "description"
autodoc_default_options = {
    "members": True,
    "show-inheritance": True,
}

exclude_patterns = ["_build", "_genere"]

# -- Sortie HTML -----------------------------------------------------------------
html_theme = "alabaster"
html_static_path: list[str] = []


def generer_diagramme_etats() -> Path:
    """Écrit le diagramme Mermaid de la machine à états dans ``_genere/``.

    Returns:
        Le chemin du fichier ``etats.mmd`` généré.
    """
    dossier = DOSSIER_DOCS / "_genere"
    dossier.mkdir(exist_ok=True)
    fichier = dossier / "etats.mmd"
    fichier.write_text(diagramme_mermaid() + "\n", encoding="utf-8")
    return fichier


generer_diagramme_etats()
