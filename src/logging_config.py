"""
Central logging setup for the music recommender.

Every part of the RAG pipeline (agent, retriever, evaluator) logs through a
single named logger so the run is traceable. Logs go to BOTH the console and
a rotating file at ``logs/recommender.log`` (the ``logs/`` directory already
exists in the repo).

Usage:
    from src.logging_config import get_logger
    log = get_logger()
    log.info("query received: %s", query)
"""

import logging
import os
from logging.handlers import RotatingFileHandler

LOGGER_NAME = "recommender"

# logs/ sits at the project root (one level up from src/).
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG_DIR = os.path.join(PROJECT_ROOT, "logs")
LOG_FILE = os.path.join(LOG_DIR, "recommender.log")


def get_logger(level: int = logging.INFO) -> logging.Logger:
    """Return the shared 'recommender' logger, configuring handlers once."""
    logger = logging.getLogger(LOGGER_NAME)

    # Configure handlers only on the first call to avoid duplicate log lines.
    if logger.handlers:
        return logger

    logger.setLevel(level)
    logger.propagate = False

    formatter = logging.Formatter(
        "%(asctime)s %(levelname)-7s [%(name)s] %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    console = logging.StreamHandler()
    console.setFormatter(formatter)
    logger.addHandler(console)

    # File logging is best-effort: never let a read-only FS crash the app.
    try:
        os.makedirs(LOG_DIR, exist_ok=True)
        file_handler = RotatingFileHandler(
            LOG_FILE, maxBytes=1_000_000, backupCount=3, encoding="utf-8"
        )
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
    except OSError as exc:
        logger.warning("File logging disabled (%s): %s", type(exc).__name__, exc)

    return logger
