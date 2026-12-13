"""Schema migrations for the local SQLite database (Alembic).

``upgrade_database`` runs at startup and handles three cases:

* a new install: the migrations create every table;
* a database made by an older version with ``Base.metadata.create_all`` and no
  Alembic history: missing tables are created, it is stamped at the baseline
  and the later migrations run;
* a database already under Alembic: pending migrations run, if any.
"""
from __future__ import annotations

import logging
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


def upgrade_database(engine: Engine) -> str | None:
    from .database import Base
    import app.models  # noqa: F401 - registers every table on Base.metadata

    with engine.begin() as connection:
        tables = set(inspect(connection).get_table_names())
        config = _config(connection)
        known = set(Base.metadata.tables)
        if "alembic_version" not in tables and tables & known:
            logger.info("Adopting existing database into Alembic at %s", BASELINE)
            Base.metadata.create_all(bind=connection)
            command.stamp(config, BASELINE)
        command.upgrade(config, "head")
        revision = MigrationContext.configure(connection).get_current_revision()
    logger.info("Database schema at revision %s", revision)
    return revision
