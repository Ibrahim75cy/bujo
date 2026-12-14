"""Tests de cohérence entre la documentation du dépôt et le code.

Le README recopie le diagramme Mermaid de la machine à états : ces tests
vérifient qu'il reste identique à celui généré par ``diagramme_mermaid()``, et
que ``pyproject.toml`` déclare une version valide (utile pour le tag de release).
"""

import re
import tomllib
from pathlib import Path

from bujo import diagramme_mermaid

RACINE = Path(__file__).resolve().parents[1]


def _bloc_mermaid(texte: str) -> str:
    """Extrait le premier bloc de code Mermaid d'un texte Markdown.

    Args:
        texte: Contenu Markdown.

    Returns:
        Le contenu du bloc, sans les balises de code.
    """
    trouve = re.search(r"```mermaid\n(.*?)```", texte, re.DOTALL)
    assert trouve is not None, "aucun bloc ```mermaid dans le README"
    return trouve.group(1)


def test_readme_diagramme_identique_a_la_table() -> None:
    """Le diagramme du README est exactement celui généré depuis TRANSITIONS."""
    readme = (RACINE / "README.md").read_text(encoding="utf-8").replace("\r\n", "\n")
    assert _bloc_mermaid(readme).strip() == diagramme_mermaid().strip()


def test_pyproject_declare_une_version() -> None:
    """Le fichier pyproject.toml déclare un nom et une version au format X.Y.Z."""
    with open(RACINE / "pyproject.toml", "rb") as fichier:
        projet = tomllib.load(fichier)["project"]
    assert projet["name"] == "bujo"
    assert re.fullmatch(r"\d+\.\d+\.\d+", projet["version"])
