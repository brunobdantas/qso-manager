"""Ensure the import coverage columns exist

Databases created before the coverage window was added were never altered
(``create_all`` only creates missing tables), so ``imports`` may lack these
columns there. New databases already get them from the baseline.

Revision ID: 0002_import_coverage
Revises: 0001_baseline
Create Date: 2026-12-13
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import sqlite

revision = "0002_import_coverage"
down_revision = "0001_baseline"
branch_labels = None
depends_on = None

COLUMNS = {
    "coverage_start": sa.DateTime(),
    "coverage_end": sa.DateTime(),
    "coverage_metadata": sqlite.JSON(),
}


def upgrade() -> None:
    existing = {c["name"] for c in sa.inspect(op.get_bind()).get_columns("imports")}
    missing = [name for name in COLUMNS if name not in existing]
    if not missing:
        return
    with op.batch_alter_table("imports") as batch_op:
        for name in missing:
            batch_op.add_column(sa.Column(name, COLUMNS[name], nullable=True))


def downgrade() -> None:
    # Data-preserving: the columns are nullable and harmless to keep.
    pass
