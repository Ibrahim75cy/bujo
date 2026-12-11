"""Tests de la configuration des logs (debug.log et erreurs.log)."""

import logging
from collections.abc import Iterator
from pathlib import Path

import pytest

from bujo.journalisation import NOM_LOGGER, configurer_logs, fermer_logs


@pytest.fixture
def dossier_logs(tmp_path: Path) -> Iterator[Path]:
    """Fournit un dossier temporaire et ferme les fichiers de log après le test."""
    yield tmp_path / "logs"
    fermer_logs()


def _lire(fichier: Path) -> str:
    """Vide les tampons des handlers puis lit le fichier.

    Args:
        fichier: Fichier de log à lire.

    Returns:
        Le contenu du fichier.
    """
    for handler in logging.getLogger(NOM_LOGGER).handlers:
        handler.flush()
    return fichier.read_text(encoding="utf-8")


def test_cree_le_dossier_et_les_deux_fichiers(dossier_logs: Path) -> None:
    """Les fichiers debug.log et erreurs.log sont créés."""
    configurer_logs(dossier_logs)
    assert (dossier_logs / "debug.log").exists()
    assert (dossier_logs / "erreurs.log").exists()


def test_repartition_des_niveaux(dossier_logs: Path) -> None:
    """DEBUG va seulement dans debug.log, ERROR et CRITICAL dans les deux."""
    configurer_logs(dossier_logs)
    logger = logging.getLogger("bujo.test")
    logger.debug("message de debug")
    logger.error("message d'erreur")
    logger.critical("message critique")

    debug = _lire(dossier_logs / "debug.log")
    erreurs = _lire(dossier_logs / "erreurs.log")
    assert "message de debug" in debug
    assert "message d'erreur" in debug
    assert "message de debug" not in erreurs
    assert "message d'erreur" in erreurs
    assert "message critique" in erreurs


def test_pas_de_doublon_si_appel_repete(dossier_logs: Path) -> None:
    """Appeler deux fois configurer_logs n'écrit pas les messages en double."""
    configurer_logs(dossier_logs)
    configurer_logs(dossier_logs)
    logging.getLogger("bujo.test").error("unique")
    assert _lire(dossier_logs / "erreurs.log").count("unique") == 1


def test_option_console(dossier_logs: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """Avec niveau_console, les messages s'affichent aussi dans la console."""
    configurer_logs(dossier_logs, niveau_console=logging.INFO)
    logging.getLogger("bujo.test").info("visible en console")
    assert "visible en console" in capsys.readouterr().err


def test_fermer_logs_retire_les_handlers(dossier_logs: Path) -> None:
    """fermer_logs ne laisse aucun handler de la bibliothèque."""
    configurer_logs(dossier_logs)
    fermer_logs()
    restants = [h for h in logging.getLogger(NOM_LOGGER).handlers
                if isinstance(h, logging.FileHandler)]
    assert restants == []
