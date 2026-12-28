"""Keep logbook credentials out of the log files.

eQSL and LoTW only accept the username and password in the request URL, and
httpx logs every request URL at INFO level. This module masks credentials in
whatever reaches a handler, silences the per-request noise and cleans log files
written by earlier versions.
"""
from __future__ import annotations

import logging
import os
import re
from logging.handlers import RotatingFileHandler
from pathlib import Path

MASK = "***"
MAX_LOG_BYTES = 2 * 1024 * 1024
LOG_BACKUPS = 2

_NAMES = r"password|passwd|pswd|eqsl_pswd|app_password|username|login|api_key|apikey|key|code|upload_code"
_QUERY_RE = re.compile(rf"(?i)([?&\s](?:{_NAMES})=)[^&\s\"'<>]*")


def redact(text: str) -> str:
    """Mask credential values in URLs and form-encoded text."""
    return _QUERY_RE.sub(rf"\g<1>{MASK}", str(text))


class RedactingFormatter(logging.Formatter):
    """Mask the final text, so tracebacks are covered as well."""

    def format(self, record: logging.LogRecord) -> str:
        return redact(super().format(record))


def scrub_log_file(path: Path, max_bytes: int = MAX_LOG_BYTES) -> bool:
    """Mask credentials in an existing log and keep only its most recent part.

    Returns True when the file was rewritten. The original is replaced only
    after the clean copy is complete.
    """
    if not path.exists():
        return False
    raw = path.read_bytes()
    original = raw.decode("utf-8", errors="replace")
    clean = redact(original)
    if len(clean) > max_bytes:
        clean = clean[-max_bytes:]
        clean = clean[clean.find("\n") + 1:]
    if clean == original:
        return False
    temp = path.with_name(path.name + ".tmp")
    temp.write_bytes(clean.encode("utf-8"))
    os.replace(temp, path)
    return True


def configure_file_logging(path: Path) -> None:
    """Send the application log to ``path`` without credentials."""
    problem = None
    for candidate in (path, *(path.with_name(f"{path.name}.{n}") for n in range(1, LOG_BACKUPS + 1))):
        try:
            scrub_log_file(candidate)
        except OSError as exc:
            # Another running instance may hold the file; the next start retries.
            problem = exc
    handler = RotatingFileHandler(path, maxBytes=MAX_LOG_BYTES, backupCount=LOG_BACKUPS, encoding="utf-8")
    handler.setFormatter(RedactingFormatter("%(asctime)s %(levelname)s %(message)s"))
    logging.basicConfig(level=logging.INFO, handlers=[handler], force=True)
    for name in ("httpx", "httpcore"):
        logging.getLogger(name).setLevel(logging.WARNING)
    if problem is not None:
        logging.warning("Could not clean the previous log file: %s", problem)
