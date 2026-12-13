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


# --- Backup before migration -------------------------------------------------

import sqlite3  # noqa: E402

import pytest  # noqa: E402

from app.db.migrate import MigrationBackupError, backup_before_migration  # noqa: E402


def _legacy_with_data(path):
    """A database as version 1.1.3 left it: create_all, no Alembic history."""
    engine = create_engine(f"sqlite:///{path}")
    Base.metadata.create_all(engine)
    with engine.begin() as connection:
        connection.execute(text("INSERT INTO settings (key, value) VALUES ('callsign', 'PU2BRU')"))
        connection.execute(text("INSERT INTO sources (name, type, is_active, reliability_score) VALUES ('QRZ', 'LOGBOOK', 1, 0.9)"))
    return engine


def _rows(db_path, sql):
    with sqlite3.connect(str(db_path)) as db:
        return db.execute(sql).fetchall()


def test_upgrade_saves_a_verified_copy_before_changing_a_legacy_database(tmp_path):
    engine = _legacy_with_data(tmp_path / "qso_manager.db")
    folder = tmp_path / "backups"

    assert upgrade_database(engine, backup_folder=folder) == head_revision()

    copies = list(folder.glob("qso_manager-*-legacy-to-*.db"))
    assert len(copies) == 1
    # The copy is the database as it was: data present, no Alembic history yet.
    assert _rows(copies[0], "SELECT value FROM settings WHERE key = 'callsign'") == [("PU2BRU",)]
    assert _rows(copies[0], "SELECT name FROM sqlite_master WHERE name = 'alembic_version'") == []
    assert _rows(copies[0], "PRAGMA integrity_check") == [("ok",)]
    # And the live database kept its data after the upgrade.
    assert _rows(tmp_path / "qso_manager.db", "SELECT name FROM sources") == [("QRZ",)]


def test_no_copy_for_a_new_database_or_one_already_up_to_date(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'fresh.db'}")
    folder = tmp_path / "backups"
    upgrade_database(engine, backup_folder=folder)
    upgrade_database(engine, backup_folder=folder)
    assert not folder.exists() or not list(folder.iterdir())


def test_pending_migration_on_a_managed_database_is_backed_up(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'managed.db'}")
    upgrade_database(engine, backup_folder=tmp_path / "unused")
    with engine.begin() as connection:
        connection.execute(text("UPDATE alembic_version SET version_num = '0001_baseline'"))
    folder = tmp_path / "backups"
    upgrade_database(engine, backup_folder=folder)
    assert [p.name.endswith("-0001_baseline-to-" + head_revision() + ".db") for p in folder.iterdir()] == [True]


def test_failed_backup_leaves_the_database_untouched(tmp_path):
    engine = _legacy_with_data(tmp_path / "qso_manager.db")
    blocker = tmp_path / "not-a-folder"
    blocker.write_text("x")  # a file where the backup folder should be

    with pytest.raises(MigrationBackupError):
        upgrade_database(engine, backup_folder=blocker / "pre-migration")

    tables = {r[0] for r in _rows(tmp_path / "qso_manager.db", "SELECT name FROM sqlite_master WHERE type = 'table'")}
    assert "alembic_version" not in tables


def test_old_copies_are_pruned(tmp_path):
    engine = _legacy_with_data(tmp_path / "qso_manager.db")
    folder = tmp_path / "backups"
    folder.mkdir()
    for i in range(12):
        (folder / f"qso_manager-2026010{i:02d}-old.db").write_bytes(b"x")
    backup_before_migration(engine, None, head_revision(), folder)
    assert len(list(folder.glob("qso_manager-*.db"))) == 10
