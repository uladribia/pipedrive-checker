"""Tests for logging configuration."""

from logging.handlers import RotatingFileHandler
from pathlib import Path

from pipedrive_checker.logging_config import (
    LOG_BACKUP_COUNT,
    LOG_FILE_PATH,
    MAX_LOG_FILE_BYTES,
    configure_logging,
)


def test_configure_logging_uses_bounded_storage_policy(tmp_path: Path, monkeypatch) -> None:
    """Logger should use rotation policy with total storage below 1MB."""
    monkeypatch.chdir(tmp_path)

    logger = configure_logging()

    assert LOG_FILE_PATH.parent.exists()
    assert logger.handlers

    handler = logger.handlers[0]
    assert isinstance(handler, RotatingFileHandler)
    assert handler.maxBytes == MAX_LOG_FILE_BYTES
    assert handler.backupCount == LOG_BACKUP_COUNT
    assert MAX_LOG_FILE_BYTES * (LOG_BACKUP_COUNT + 1) < 1_000_000
