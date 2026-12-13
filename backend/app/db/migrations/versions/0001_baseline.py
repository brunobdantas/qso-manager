"""baseline schema

Revision ID: 0001_baseline
Revises:
Create Date: 2026-12-13 04:17:26.885923
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import sqlite

revision = '0001_baseline'
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Schema of QSO Manager 1.1.3, generated from the SQLAlchemy models.
    op.create_table('audit_events',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('timestamp', sa.DateTime(), nullable=False),
    sa.Column('operation', sa.Enum('CREATE', 'UPDATE', 'DELETE', 'IMPORT', 'EXPORT', 'RECONCILIATION', 'SYNC', 'BACKUP', 'QRZ_INSERT', 'QRZ_REPLACE', 'QRZ_DELETE', name='auditoperation'), nullable=False),
    sa.Column('entity_type', sa.String(length=50), nullable=False),
    sa.Column('entity_id', sa.Integer(), nullable=True),
    sa.Column('source', sa.String(length=100), nullable=True),
    sa.Column('before', sqlite.JSON(), nullable=True),
    sa.Column('after', sqlite.JSON(), nullable=True),
    sa.Column('reason', sa.Text(), nullable=True),
    sa.Column('result', sa.String(length=20), nullable=True),
    sa.Column('error', sa.Text(), nullable=True),
    sa.Column('ip_address', sa.String(length=45), nullable=True),
    sa.Column('user_agent', sa.String(length=255), nullable=True),
    sa.PrimaryKeyConstraint('id')
    )
    with op.batch_alter_table('audit_events', schema=None) as batch_op:
        batch_op.create_index('idx_audit_entity', ['entity_type', 'entity_id'], unique=False)
        batch_op.create_index('idx_audit_operation', ['operation'], unique=False)
        batch_op.create_index(batch_op.f('ix_audit_events_id'), ['id'], unique=False)
        batch_op.create_index(batch_op.f('ix_audit_events_timestamp'), ['timestamp'], unique=False)

    op.create_table('backups',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('backup_type', sa.String(length=20), nullable=False),
    sa.Column('file_path', sa.String(length=500), nullable=False),
    sa.Column('file_size', sa.Integer(), nullable=True),
    sa.Column('record_count', sa.Integer(), nullable=True),
    sa.Column('checksum', sa.String(length=64), nullable=True),
    sa.Column('description', sa.Text(), nullable=True),
    sa.Column('created_at', sa.DateTime(), nullable=True),
    sa.Column('expires_at', sa.DateTime(), nullable=True),
    sa.PrimaryKeyConstraint('id')
    )
    with op.batch_alter_table('backups', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_backups_id'), ['id'], unique=False)

    op.create_table('qso_identities',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('uuid', sa.String(length=36), nullable=False),
    sa.Column('callsign', sa.String(length=20), nullable=False),
    sa.Column('qso_date', sa.String(length=10), nullable=False),
    sa.Column('time_on', sa.String(length=8), nullable=True),
    sa.Column('created_at', sa.DateTime(), nullable=True),
    sa.Column('updated_at', sa.DateTime(), nullable=True),
    sa.PrimaryKeyConstraint('id')
    )
    with op.batch_alter_table('qso_identities', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_qso_identities_callsign'), ['callsign'], unique=False)
        batch_op.create_index(batch_op.f('ix_qso_identities_id'), ['id'], unique=False)
        batch_op.create_index(batch_op.f('ix_qso_identities_qso_date'), ['qso_date'], unique=False)
        batch_op.create_index(batch_op.f('ix_qso_identities_time_on'), ['time_on'], unique=False)
        batch_op.create_index(batch_op.f('ix_qso_identities_uuid'), ['uuid'], unique=True)

    op.create_table('reconciliation_runs',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('started_at', sa.DateTime(), nullable=True),
    sa.Column('completed_at', sa.DateTime(), nullable=True),
    sa.Column('status', sa.String(length=20), nullable=True),
    sa.Column('total_logical_qsos', sa.Integer(), nullable=True),
    sa.Column('total_matches', sa.Integer(), nullable=True),
    sa.Column('total_divergences', sa.Integer(), nullable=True),
    sa.Column('total_duplicates', sa.Integer(), nullable=True),
    sa.Column('parameters', sqlite.JSON(), nullable=True),
    sa.PrimaryKeyConstraint('id')
    )
    with op.batch_alter_table('reconciliation_runs', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_reconciliation_runs_id'), ['id'], unique=False)

    op.create_table('settings',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('key', sa.String(length=100), nullable=False),
    sa.Column('value', sa.Text(), nullable=True),
    sa.Column('value_type', sa.String(length=20), nullable=True),
    sa.Column('description', sa.Text(), nullable=True),
    sa.Column('is_sensitive', sa.Boolean(), nullable=True),
    sa.Column('created_at', sa.DateTime(), nullable=True),
    sa.Column('updated_at', sa.DateTime(), nullable=True),
    sa.PrimaryKeyConstraint('id')
    )
    with op.batch_alter_table('settings', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_settings_id'), ['id'], unique=False)
        batch_op.create_index(batch_op.f('ix_settings_key'), ['key'], unique=True)

    op.create_table('sources',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('name', sa.String(length=100), nullable=False),
    sa.Column('type', sa.String(length=50), nullable=False),
    sa.Column('is_active', sa.Boolean(), nullable=True),
    sa.Column('reliability_score', sa.Float(), nullable=True),
    sa.Column('created_at', sa.DateTime(), nullable=True),
    sa.Column('updated_at', sa.DateTime(), nullable=True),
    sa.PrimaryKeyConstraint('id')
    )
    with op.batch_alter_table('sources', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_sources_id'), ['id'], unique=False)
        batch_op.create_index(batch_op.f('ix_sources_name'), ['name'], unique=True)

    op.create_table('divergence_resolutions',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('qso_identity_id', sa.Integer(), nullable=False),
    sa.Column('divergence_key', sa.String(length=255), nullable=False),
    sa.Column('field_name', sa.String(length=50), nullable=False),
    sa.Column('source_1_name', sa.String(length=100), nullable=True),
    sa.Column('source_2_name', sa.String(length=100), nullable=True),
    sa.Column('resolved_value', sa.Text(), nullable=False),
    sa.Column('reason', sa.Text(), nullable=True),
    sa.Column('status', sa.String(length=20), nullable=True),
    sa.Column('created_at', sa.DateTime(), nullable=True),
    sa.Column('updated_at', sa.DateTime(), nullable=True),
    sa.ForeignKeyConstraint(['qso_identity_id'], ['qso_identities.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    with op.batch_alter_table('divergence_resolutions', schema=None) as batch_op:
        batch_op.create_index('idx_resolution_identity_key', ['qso_identity_id', 'divergence_key'], unique=False)
        batch_op.create_index(batch_op.f('ix_divergence_resolutions_divergence_key'), ['divergence_key'], unique=False)
        batch_op.create_index(batch_op.f('ix_divergence_resolutions_id'), ['id'], unique=False)
        batch_op.create_index(batch_op.f('ix_divergence_resolutions_qso_identity_id'), ['qso_identity_id'], unique=False)

    op.create_table('duplicate_groups',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('duplicate_type', sa.Enum('REAL_DUPLICATE', 'REIMPORT', name='duplicatetype'), nullable=False),
    sa.Column('source_id', sa.Integer(), nullable=True),
    sa.Column('description', sa.Text(), nullable=True),
    sa.Column('qso_ids', sqlite.JSON(), nullable=True),
    sa.Column('action_taken', sa.String(length=50), nullable=True),
    sa.Column('created_at', sa.DateTime(), nullable=True),
    sa.ForeignKeyConstraint(['source_id'], ['sources.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    with op.batch_alter_table('duplicate_groups', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_duplicate_groups_id'), ['id'], unique=False)

    op.create_table('imports',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('source_id', sa.Integer(), nullable=False),
    sa.Column('coverage_type', sa.Enum('FULL_EXPORT', 'PARTIAL_EXPORT', 'FILTERED_EXPORT', 'DATE_RANGE', 'API_FULL_SYNC', 'API_INCREMENTAL', name='coveragetype'), nullable=False),
    sa.Column('started_at', sa.DateTime(), nullable=True),
    sa.Column('completed_at', sa.DateTime(), nullable=True),
    sa.Column('status', sa.String(length=20), nullable=True),
    sa.Column('total_records', sa.Integer(), nullable=True),
    sa.Column('processed_records', sa.Integer(), nullable=True),
    sa.Column('error_message', sa.Text(), nullable=True),
    sa.Column('coverage_start', sa.DateTime(), nullable=True),
    sa.Column('coverage_end', sa.DateTime(), nullable=True),
    sa.Column('coverage_metadata', sqlite.JSON(), nullable=True),
    sa.ForeignKeyConstraint(['source_id'], ['sources.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    with op.batch_alter_table('imports', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_imports_id'), ['id'], unique=False)

    op.create_table('logical_qso_field_overrides',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('qso_identity_id', sa.Integer(), nullable=False),
    sa.Column('field_name', sa.String(length=50), nullable=False),
    sa.Column('original_value', sa.Text(), nullable=True),
    sa.Column('override_value', sa.Text(), nullable=False),
    sa.Column('reason', sa.Text(), nullable=True),
    sa.Column('created_by', sa.String(length=100), nullable=True),
    sa.Column('is_active', sa.Boolean(), nullable=False),
    sa.Column('created_at', sa.DateTime(), nullable=True),
    sa.Column('updated_at', sa.DateTime(), nullable=True),
    sa.ForeignKeyConstraint(['qso_identity_id'], ['qso_identities.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    with op.batch_alter_table('logical_qso_field_overrides', schema=None) as batch_op:
        batch_op.create_index('idx_override_identity_field', ['qso_identity_id', 'field_name'], unique=False)
        batch_op.create_index(batch_op.f('ix_logical_qso_field_overrides_id'), ['id'], unique=False)
        batch_op.create_index(batch_op.f('ix_logical_qso_field_overrides_qso_identity_id'), ['qso_identity_id'], unique=False)

    op.create_table('logical_qsos',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('uuid', sa.String(length=36), nullable=False),
    sa.Column('qso_identity_id', sa.Integer(), nullable=True),
    sa.Column('callsign', sa.String(length=20), nullable=False),
    sa.Column('qso_date', sa.String(length=10), nullable=False),
    sa.Column('time_on', sa.String(length=8), nullable=True),
    sa.Column('time_off', sa.String(length=8), nullable=True),
    sa.Column('band', sa.String(length=10), nullable=True),
    sa.Column('freq_hz', sa.Integer(), nullable=True),
    sa.Column('mode', sa.String(length=20), nullable=True),
    sa.Column('submode', sa.String(length=20), nullable=True),
    sa.Column('operating_mode', sa.String(length=20), nullable=True),
    sa.Column('mode_family', sa.String(length=20), nullable=True),
    sa.Column('rst_sent', sa.String(length=5), nullable=True),
    sa.Column('rst_rcvd', sa.String(length=5), nullable=True),
    sa.Column('grid', sa.String(length=6), nullable=True),
    sa.Column('dxcc', sa.Integer(), nullable=True),
    sa.Column('country', sa.String(length=50), nullable=True),
    sa.Column('state', sa.String(length=50), nullable=True),
    sa.Column('county', sa.String(length=50), nullable=True),
    sa.Column('cqz', sa.Integer(), nullable=True),
    sa.Column('ituz', sa.Integer(), nullable=True),
    sa.Column('continent', sa.String(length=2), nullable=True),
    sa.Column('iota', sa.String(length=10), nullable=True),
    sa.Column('comment', sa.Text(), nullable=True),
    sa.Column('confirmations', sqlite.JSON(), nullable=True),
    sa.Column('field_provenance', sqlite.JSON(), nullable=True),
    sa.Column('status', sa.String(length=20), nullable=True),
    sa.Column('divergence_count', sa.Integer(), nullable=True),
    sa.Column('created_at', sa.DateTime(), nullable=True),
    sa.Column('updated_at', sa.DateTime(), nullable=True),
    sa.ForeignKeyConstraint(['qso_identity_id'], ['qso_identities.id'], ),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('uuid')
    )
    with op.batch_alter_table('logical_qsos', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_logical_qsos_callsign'), ['callsign'], unique=False)
        batch_op.create_index(batch_op.f('ix_logical_qsos_id'), ['id'], unique=False)
        batch_op.create_index(batch_op.f('ix_logical_qsos_qso_date'), ['qso_date'], unique=False)
        batch_op.create_index(batch_op.f('ix_logical_qsos_qso_identity_id'), ['qso_identity_id'], unique=False)

    op.create_table('divergences',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('logical_qso_id', sa.Integer(), nullable=False),
    sa.Column('field_name', sa.String(length=50), nullable=False),
    sa.Column('source_1_value', sa.String(length=255), nullable=True),
    sa.Column('source_1_name', sa.String(length=100), nullable=True),
    sa.Column('source_2_value', sa.String(length=255), nullable=True),
    sa.Column('source_2_name', sa.String(length=100), nullable=True),
    sa.Column('resolution', sa.String(length=255), nullable=True),
    sa.Column('resolution_reason', sa.Text(), nullable=True),
    sa.Column('status', sa.String(length=20), nullable=True),
    sa.Column('created_at', sa.DateTime(), nullable=True),
    sa.ForeignKeyConstraint(['logical_qso_id'], ['logical_qsos.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    with op.batch_alter_table('divergences', schema=None) as batch_op:
        batch_op.create_index('idx_divergence_logical_field', ['logical_qso_id', 'field_name'], unique=False)
        batch_op.create_index(batch_op.f('ix_divergences_id'), ['id'], unique=False)

    op.create_table('import_files',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('import_id', sa.Integer(), nullable=False),
    sa.Column('filename', sa.String(length=255), nullable=False),
    sa.Column('file_path', sa.String(length=500), nullable=True),
    sa.Column('file_hash', sa.String(length=64), nullable=True),
    sa.Column('file_size', sa.Integer(), nullable=True),
    sa.Column('record_count', sa.Integer(), nullable=True),
    sa.Column('already_imported', sa.Boolean(), nullable=True),
    sa.Column('imported_at', sa.DateTime(), nullable=True),
    sa.ForeignKeyConstraint(['import_id'], ['imports.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    with op.batch_alter_table('import_files', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_import_files_file_hash'), ['file_hash'], unique=False)
        batch_op.create_index(batch_op.f('ix_import_files_id'), ['id'], unique=False)

    op.create_table('sync_jobs',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('destination', sa.String(length=50), nullable=False),
    sa.Column('logical_qso_id', sa.Integer(), nullable=True),
    sa.Column('operation', sa.String(length=20), nullable=False),
    sa.Column('status', sa.Enum('PENDING', 'SENDING', 'SENT', 'CONFIRMED', 'FAILED', 'RETRY_REQUIRED', 'MANUAL_REVIEW', name='queuestatus'), nullable=True),
    sa.Column('retry_count', sa.Integer(), nullable=True),
    sa.Column('last_attempt_at', sa.DateTime(), nullable=True),
    sa.Column('error_message', sa.Text(), nullable=True),
    sa.Column('dry_run', sa.Boolean(), nullable=True),
    sa.Column('result_data', sqlite.JSON(), nullable=True),
    sa.Column('created_at', sa.DateTime(), nullable=True),
    sa.Column('updated_at', sa.DateTime(), nullable=True),
    sa.ForeignKeyConstraint(['logical_qso_id'], ['logical_qsos.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    with op.batch_alter_table('sync_jobs', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_sync_jobs_id'), ['id'], unique=False)

    op.create_table('raw_qsos',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('source_id', sa.Integer(), nullable=False),
    sa.Column('import_file_id', sa.Integer(), nullable=True),
    sa.Column('external_id', sa.String(length=255), nullable=True),
    sa.Column('raw_data', sqlite.JSON(), nullable=False),
    sa.Column('record_fingerprint', sa.String(length=64), nullable=True),
    sa.Column('imported_at', sa.DateTime(), nullable=True),
    sa.ForeignKeyConstraint(['import_file_id'], ['import_files.id'], ),
    sa.ForeignKeyConstraint(['source_id'], ['sources.id'], ),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('source_id', 'external_id', name='uq_source_external_id')
    )
    with op.batch_alter_table('raw_qsos', schema=None) as batch_op:
        batch_op.create_index('idx_raw_fingerprint', ['record_fingerprint'], unique=False)
        batch_op.create_index(batch_op.f('ix_raw_qsos_external_id'), ['external_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_raw_qsos_id'), ['id'], unique=False)
        batch_op.create_index(batch_op.f('ix_raw_qsos_record_fingerprint'), ['record_fingerprint'], unique=False)

    op.create_table('sync_attempts',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('sync_job_id', sa.Integer(), nullable=False),
    sa.Column('attempt_number', sa.Integer(), nullable=False),
    sa.Column('status', sa.String(length=20), nullable=False),
    sa.Column('request_data', sqlite.JSON(), nullable=True),
    sa.Column('response_data', sqlite.JSON(), nullable=True),
    sa.Column('error_message', sa.Text(), nullable=True),
    sa.Column('duration_ms', sa.Integer(), nullable=True),
    sa.Column('attempted_at', sa.DateTime(), nullable=True),
    sa.ForeignKeyConstraint(['sync_job_id'], ['sync_jobs.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    with op.batch_alter_table('sync_attempts', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_sync_attempts_id'), ['id'], unique=False)

    op.create_table('normalized_qsos',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('raw_qso_id', sa.Integer(), nullable=False),
    sa.Column('source_id', sa.Integer(), nullable=False),
    sa.Column('callsign', sa.String(length=20), nullable=False),
    sa.Column('qso_date', sa.String(length=10), nullable=False),
    sa.Column('time_on', sa.String(length=8), nullable=True),
    sa.Column('time_off', sa.String(length=8), nullable=True),
    sa.Column('band', sa.String(length=10), nullable=True),
    sa.Column('freq_hz', sa.Integer(), nullable=True),
    sa.Column('mode', sa.String(length=20), nullable=True),
    sa.Column('submode', sa.String(length=20), nullable=True),
    sa.Column('rst_sent', sa.String(length=5), nullable=True),
    sa.Column('rst_rcvd', sa.String(length=5), nullable=True),
    sa.Column('grid', sa.String(length=6), nullable=True),
    sa.Column('comment', sa.Text(), nullable=True),
    sa.Column('qsl_sent', sa.String(length=1), nullable=True),
    sa.Column('qsl_rcvd', sa.String(length=1), nullable=True),
    sa.Column('eqsl_sent', sa.String(length=1), nullable=True),
    sa.Column('eqsl_rcvd', sa.String(length=1), nullable=True),
    sa.Column('lotw_sent', sa.String(length=1), nullable=True),
    sa.Column('lotw_rcvd', sa.String(length=1), nullable=True),
    sa.Column('dxcc', sa.Integer(), nullable=True),
    sa.Column('country', sa.String(length=50), nullable=True),
    sa.Column('state', sa.String(length=50), nullable=True),
    sa.Column('county', sa.String(length=50), nullable=True),
    sa.Column('cqz', sa.Integer(), nullable=True),
    sa.Column('ituz', sa.Integer(), nullable=True),
    sa.Column('continent', sa.String(length=2), nullable=True),
    sa.Column('iota', sa.String(length=10), nullable=True),
    sa.Column('raw_mode', sa.String(length=20), nullable=True),
    sa.Column('raw_submode', sa.String(length=20), nullable=True),
    sa.Column('operating_mode', sa.String(length=20), nullable=True),
    sa.Column('mode_family', sa.String(length=20), nullable=True),
    sa.Column('source_record_id', sa.String(length=255), nullable=True),
    sa.Column('confidence', sa.Float(), nullable=True),
    sa.Column('normalized_at', sa.DateTime(), nullable=True),
    sa.ForeignKeyConstraint(['raw_qso_id'], ['raw_qsos.id'], ),
    sa.ForeignKeyConstraint(['source_id'], ['sources.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    with op.batch_alter_table('normalized_qsos', schema=None) as batch_op:
        batch_op.create_index('idx_normalized_callsign_date', ['callsign', 'qso_date'], unique=False)
        batch_op.create_index('idx_normalized_time', ['time_on'], unique=False)
        batch_op.create_index(batch_op.f('ix_normalized_qsos_band'), ['band'], unique=False)
        batch_op.create_index(batch_op.f('ix_normalized_qsos_callsign'), ['callsign'], unique=False)
        batch_op.create_index(batch_op.f('ix_normalized_qsos_id'), ['id'], unique=False)
        batch_op.create_index(batch_op.f('ix_normalized_qsos_qso_date'), ['qso_date'], unique=False)

    op.create_table('qso_source_links',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('logical_qso_id', sa.Integer(), nullable=False),
    sa.Column('normalized_qso_id', sa.Integer(), nullable=False),
    sa.Column('match_level', sa.Enum('A', 'B', 'C', 'D', 'E', name='matchlevel'), nullable=False),
    sa.Column('match_status', sa.Enum('AUTO_MATCHED', 'MANUAL_REVIEW', 'POSSIBLE_MATCH', 'REVISAO_MANUAL', 'CONFIRMED', 'REJECTED', name='matchstatus'), nullable=False),
    sa.Column('match_score', sa.Float(), nullable=True),
    sa.Column('matched_at', sa.DateTime(), nullable=True),
    sa.ForeignKeyConstraint(['logical_qso_id'], ['logical_qsos.id'], ),
    sa.ForeignKeyConstraint(['normalized_qso_id'], ['normalized_qsos.id'], ),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('logical_qso_id', 'normalized_qso_id', name='uq_logical_normalized')
    )
    with op.batch_alter_table('qso_source_links', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_qso_source_links_id'), ['id'], unique=False)

    op.create_table('reconciliation_matches',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('run_id', sa.Integer(), nullable=False),
    sa.Column('normalized_qso_id_1', sa.Integer(), nullable=False),
    sa.Column('normalized_qso_id_2', sa.Integer(), nullable=False),
    sa.Column('match_level', sa.Enum('A', 'B', 'C', 'D', 'E', name='matchlevel'), nullable=False),
    sa.Column('match_status', sa.Enum('AUTO_MATCHED', 'MANUAL_REVIEW', 'POSSIBLE_MATCH', 'REVISAO_MANUAL', 'CONFIRMED', 'REJECTED', name='matchstatus'), nullable=False),
    sa.Column('match_score', sa.Float(), nullable=False),
    sa.Column('time_difference_seconds', sa.Integer(), nullable=True),
    sa.Column('frequency_difference', sa.Float(), nullable=True),
    sa.Column('reasoning', sa.Text(), nullable=True),
    sa.Column('created_at', sa.DateTime(), nullable=True),
    sa.ForeignKeyConstraint(['normalized_qso_id_1'], ['normalized_qsos.id'], ),
    sa.ForeignKeyConstraint(['normalized_qso_id_2'], ['normalized_qsos.id'], ),
    sa.ForeignKeyConstraint(['run_id'], ['reconciliation_runs.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    with op.batch_alter_table('reconciliation_matches', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_reconciliation_matches_id'), ['id'], unique=False)



def downgrade() -> None:
    # Schema of QSO Manager 1.1.3, generated from the SQLAlchemy models.
    with op.batch_alter_table('reconciliation_matches', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_reconciliation_matches_id'))

    op.drop_table('reconciliation_matches')
    with op.batch_alter_table('qso_source_links', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_qso_source_links_id'))

    op.drop_table('qso_source_links')
    with op.batch_alter_table('normalized_qsos', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_normalized_qsos_qso_date'))
        batch_op.drop_index(batch_op.f('ix_normalized_qsos_id'))
        batch_op.drop_index(batch_op.f('ix_normalized_qsos_callsign'))
        batch_op.drop_index(batch_op.f('ix_normalized_qsos_band'))
        batch_op.drop_index('idx_normalized_time')
        batch_op.drop_index('idx_normalized_callsign_date')

    op.drop_table('normalized_qsos')
    with op.batch_alter_table('sync_attempts', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_sync_attempts_id'))

    op.drop_table('sync_attempts')
    with op.batch_alter_table('raw_qsos', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_raw_qsos_record_fingerprint'))
        batch_op.drop_index(batch_op.f('ix_raw_qsos_id'))
        batch_op.drop_index(batch_op.f('ix_raw_qsos_external_id'))
        batch_op.drop_index('idx_raw_fingerprint')

    op.drop_table('raw_qsos')
    with op.batch_alter_table('sync_jobs', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_sync_jobs_id'))

    op.drop_table('sync_jobs')
    with op.batch_alter_table('import_files', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_import_files_id'))
        batch_op.drop_index(batch_op.f('ix_import_files_file_hash'))

    op.drop_table('import_files')
    with op.batch_alter_table('divergences', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_divergences_id'))
        batch_op.drop_index('idx_divergence_logical_field')

    op.drop_table('divergences')
    with op.batch_alter_table('logical_qsos', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_logical_qsos_qso_identity_id'))
        batch_op.drop_index(batch_op.f('ix_logical_qsos_qso_date'))
        batch_op.drop_index(batch_op.f('ix_logical_qsos_id'))
        batch_op.drop_index(batch_op.f('ix_logical_qsos_callsign'))

    op.drop_table('logical_qsos')
    with op.batch_alter_table('logical_qso_field_overrides', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_logical_qso_field_overrides_qso_identity_id'))
        batch_op.drop_index(batch_op.f('ix_logical_qso_field_overrides_id'))
        batch_op.drop_index('idx_override_identity_field')

    op.drop_table('logical_qso_field_overrides')
    with op.batch_alter_table('imports', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_imports_id'))

    op.drop_table('imports')
    with op.batch_alter_table('duplicate_groups', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_duplicate_groups_id'))

    op.drop_table('duplicate_groups')
    with op.batch_alter_table('divergence_resolutions', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_divergence_resolutions_qso_identity_id'))
        batch_op.drop_index(batch_op.f('ix_divergence_resolutions_id'))
        batch_op.drop_index(batch_op.f('ix_divergence_resolutions_divergence_key'))
        batch_op.drop_index('idx_resolution_identity_key')

    op.drop_table('divergence_resolutions')
    with op.batch_alter_table('sources', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_sources_name'))
        batch_op.drop_index(batch_op.f('ix_sources_id'))

    op.drop_table('sources')
    with op.batch_alter_table('settings', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_settings_key'))
        batch_op.drop_index(batch_op.f('ix_settings_id'))

    op.drop_table('settings')
    with op.batch_alter_table('reconciliation_runs', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_reconciliation_runs_id'))

    op.drop_table('reconciliation_runs')
    with op.batch_alter_table('qso_identities', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_qso_identities_uuid'))
        batch_op.drop_index(batch_op.f('ix_qso_identities_time_on'))
        batch_op.drop_index(batch_op.f('ix_qso_identities_qso_date'))
        batch_op.drop_index(batch_op.f('ix_qso_identities_id'))
        batch_op.drop_index(batch_op.f('ix_qso_identities_callsign'))

    op.drop_table('qso_identities')
    with op.batch_alter_table('backups', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_backups_id'))

    op.drop_table('backups')
    with op.batch_alter_table('audit_events', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_audit_events_timestamp'))
        batch_op.drop_index(batch_op.f('ix_audit_events_id'))
        batch_op.drop_index('idx_audit_operation')
        batch_op.drop_index('idx_audit_entity')

    op.drop_table('audit_events')
