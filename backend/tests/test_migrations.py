"""Alembic migrations: new installs, adopted legacy databases, idempotence."""
from sqlalchemy import create_engine, inspect, text

from app.db.database import Base
from app.db.migrate import current_revision, head_revision, upgrade_database
import app.models  # noqa: F401


def _columns(engine, table):
    return {c["name"] for c in inspect(engine).get_columns(table)}


def test_new_database_is_created_by_migrations(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'new.db'}")
    assert upgrade_database(engine) == head_revision()
    tables = set(inspect(engine).get_table_names())
    assert set(Base.metadata.tables) <= tables
    assert {"coverage_start", "coverage_end", "coverage_metadata"} <= _columns(engine, "imports")


def test_baseline_matches_the_models(tmp_path):
    from alembic.autogenerate import compare_metadata
    from alembic.runtime.migration import MigrationContext

    engine = create_engine(f"sqlite:///{tmp_path / 'diff.db'}")
    upgrade_database(engine)
    with engine.connect() as connection:
        diff = compare_metadata(MigrationContext.configure(connection), Base.metadata)
    assert diff == []


def test_legacy_database_is_adopted_and_keeps_its_data(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'legacy.db'}")
    Base.metadata.create_all(engine)
    with engine.begin() as connection:
        # Simulate an install from before the import coverage window.
        connection.execute(text("ALTER TABLE imports DROP COLUMN coverage_metadata"))
        connection.execute(text("ALTER TABLE imports DROP COLUMN coverage_end"))
        connection.execute(text("ALTER TABLE imports DROP COLUMN coverage_start"))
        connection.execute(text("INSERT INTO settings (key, value) VALUES ('callsign', '\"PU2BRU\"')"))
    assert "coverage_start" not in _columns(engine, "imports")

    assert upgrade_database(engine) == head_revision()

    assert {"coverage_start", "coverage_end", "coverage_metadata"} <= _columns(engine, "imports")
    with engine.connect() as connection:
        value = connection.execute(text("SELECT value FROM settings WHERE key = 'callsign'")).scalar()
    assert value == '"PU2BRU"'


def test_upgrade_is_idempotent(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'again.db'}")
    upgrade_database(engine)
    upgrade_database(engine)
    assert current_revision(engine) == head_revision()
