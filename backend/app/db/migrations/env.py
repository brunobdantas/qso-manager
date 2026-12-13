"""Alembic environment for the local QSO Manager database.

Migrations run from ``app.db.migrate.upgrade_database`` at startup, with the
application's own connection passed in ``config.attributes``. This folder is
deliberately not a Python package, so PyInstaller's ``collect_submodules``
never imports it; the installer ships it as data.
"""
from alembic import context

from app.db.database import Base
import app.models  # noqa: F401 - registers every table on Base.metadata

connection = context.config.attributes.get("connection")
if connection is None:  # pragma: no cover - offline mode is not used
    raise RuntimeError("Run migrations through app.db.migrate.upgrade_database()")

context.configure(
    connection=connection,
    target_metadata=Base.metadata,
    render_as_batch=True,  # SQLite needs batch mode to alter tables
    compare_type=True,
)
with context.begin_transaction():
    context.run_migrations()
