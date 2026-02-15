"""Logging configuration for the pipedrive checker CLI."""

from __future__ import annotations

import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path

LOGS_DIR = Path("logs")
LOG_FILE_PATH = LOGS_DIR / "pipedrive_checker.log"
MAX_LOG_FILE_BYTES = 450_000
LOG_BACKUP_COUNT = 1


def configure_logging() -> logging.Logger:
    """Configure and return application logger with bounded log storage.

    Log policy keeps storage under ~1MB by using a rotating file handler with
    one backup file and a max size of 450KB per file.
    """
    LOGS_DIR.mkdir(parents=True, exist_ok=True)

    logger = logging.getLogger("pipedrive_checker")
    logger.setLevel(logging.INFO)

    if not logger.handlers:
        handler = RotatingFileHandler(
            filename=LOG_FILE_PATH,
            maxBytes=MAX_LOG_FILE_BYTES,
            backupCount=LOG_BACKUP_COUNT,
            encoding="utf-8",
        )
        formatter = logging.Formatter(
            fmt="%(asctime)s | %(levelname)s | %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )
        handler.setFormatter(formatter)
        logger.addHandler(handler)

    return logger
