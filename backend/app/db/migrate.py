"""Schema migrations for the local SQLite database (Alembic).

``upgrade_database`` runs at startup and handles three cases:

* a new install: the migrations create every table;
* a database made by an older version with ``Base.metadata.create_all`` and no
  Alembic history: missing tables are created, it is stamped at the baseline
  and the later migrations run;
* a database already under Alembic: pending migrations run, if any.

Before any change to a database that already holds data, a consistent copy is
saved under ``backups/pre-migration`` (SQLite online backup API) and checked
with ``PRAGMA integrity_check``. If the copy cannot be made, the upgrade is not
attempted and the database is left untouched.
"""
from __future__ import annotations

import logging
import sqlite3
import sys
from pathlib import Path

from alembic import command
from alembic.config import Config
from alembic.runtime.migration import MigrationContext
from alembic.script import ScriptDirectory
from sqlalchemy import inspect
from sqlalchemy.engine import Engine

logger = logging.getLogger(__name__)

BASELINE = "0001_baseline"
KEEP_BACKUPS = 10


class MigrationBackupError(RuntimeError):
    """The pre-migration backup failed, so the schema was not changed."""


def migrations_dir() -> Path:
    bundle = getattr(sys, "_MEIPASS", None)
    if bundle:  # PyInstaller: shipped as data next to the frozen modules
        return Path(bundle) / "app" / "db" / "migrations"
    return Path(__file__).resolve().parent / "migrations"


def _config(connection) -> Config:
    config = Config()
    config.set_main_option("script_location", str(migrations_dir()))
    config.attributes["connection"] = connection
    return config


def head_revision() -> str:
    script = ScriptDirectory.from_config(_config(None))
    return script.get_current_head()


def current_revision(engine: Engine) -> str | None:
    with engine.connect() as connection:
        return MigrationContext.configure(connection).get_current_revision()


def _sqlite_path(engine: Engine) -> Path | None:
    url = engine.url
    if url.get_backend_name() != "sqlite" or not url.database or url.database == ":memory:":
        return None
    return Path(url.database).expanduser().resolve()


def _prune(folder: Path, keep: int = KEEP_BACKUPS) -> None:
    copies = sorted(folder.glob("qso_manager-*.db"), key=lambda p: p.stat().st_mtime, reverse=True)
    for old in copies[keep:]:
        try:
            old.unlink()
        except OSError:
            logger.warning("Could not remove old pre-migration backup %s", old, exc_info=True)


def backup_before_migration(engine: Engine, current: str | None, target: str, folder: Path | None = None) -> Path | None:
    """Copy the SQLite database before its schema changes; returns the copy's path."""
    source = _sqlite_path(engine)
    if source is None or not source.exists() or source.stat().st_size == 0:
        return None
    from ..core.clock import utc_now
    from ..core.runtime import backup_dir

    folder = folder or (Path(backup_dir()) / "pre-migration")
    stamp = utc_now().strftime("%Y%m%d-%H%M%S")
    target_path = folder / f"qso_manager-{stamp}-{current or 'legacy'}-to-{target}.db"
    try:
        folder.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(str(source)) as src, sqlite3.connect(str(target_path)) as dst:
            src.backup(dst)
            result = dst.execute("PRAGMA integrity_check").fetchone()[0]
        if result != "ok":
            raise MigrationBackupError(f"backup integrity check failed: {result}")
    except Exception as exc:
        try:
            target_path.unlink(missing_ok=True)
        except OSError:
            logger.debug("Could not remove partial backup %s", target_path, exc_info=True)
        raise MigrationBackupError(
            f"Não foi possível salvar uma cópia do banco antes de atualizá-lo ({exc}). "
            "Nada foi alterado. Verifique o espaço em disco e a pasta de backups."
        ) from exc
    _prune(folder)
    logger.info("Saved pre-migration backup %s", target_path)
    return target_path


def upgrade_database(engine: Engine, backup_folder: Path | None = None) -> str | None:
    from .database import Base
    import app.models  # noqa: F401 - registers every table on Base.metadata

    known = set(Base.metadata.tables)
    head = head_revision()
    with engine.connect() as connection:
        tables = set(inspect(connection).get_table_names())
        current = MigrationContext.configure(connection).get_current_revision()
    legacy = "alembic_version" not in tables and bool(tables & known)
    if (legacy or current is not None) and current != head:
        backup_before_migration(engine, current, head, backup_folder)

    with engine.begin() as connection:
        config = _config(connection)
        if legacy:
            logger.info("Adopting existing database into Alembic at %s", BASELINE)
            Base.metadata.create_all(bind=connection)
            command.stamp(config, BASELINE)
        command.upgrade(config, "head")
        revision = MigrationContext.configure(connection).get_current_revision()
    logger.info("Database schema at revision %s", revision)
    return revision
