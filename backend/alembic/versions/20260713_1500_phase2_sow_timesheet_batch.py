"""phase2: add supersedes_sow_id, timesheet_upload_batches, timesheet_batch_rows, CLOSED status

Revision ID: b2c3d4e5f6a7
Revises: a1b2c3d4e5f6
Create Date: 2026-07-13 15:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID


revision: str = 'b2c3d4e5f6a7'
down_revision: Union[str, None] = 'a1b2c3d4e5f6'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Add supersedes_sow_id to sows table
    op.add_column('sows', sa.Column('supersedes_sow_id', UUID(as_uuid=True), nullable=True))
    op.create_foreign_key('fk_sow_supersedes', 'sows', 'sows', ['supersedes_sow_id'], ['id'])

    # Add CLOSED to sowstatus enum (must run outside transaction for enum changes)
    op.execute("ALTER TYPE sowstatus ADD VALUE IF NOT EXISTS 'CLOSED'")

    # Create timesheet_upload_batches table (lets sa.Enum handle type creation)
    op.create_table('timesheet_upload_batches',
        sa.Column('id', UUID(as_uuid=True), server_default=sa.text('gen_random_uuid()'), nullable=False),
        sa.Column('uploaded_by', UUID(as_uuid=True), nullable=False),
        sa.Column('filename', sa.String(), nullable=False),
        sa.Column('status', sa.Enum('PENDING_VALIDATION', 'VALIDATED', 'COMMITTED', 'SUPERSEDED', name='batchstatus'), nullable=False),
        sa.Column('supersedes_batch_id', UUID(as_uuid=True), nullable=True),
        sa.Column('total_rows', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('valid_rows', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('flagged_rows', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime(), nullable=False, server_default=sa.text('now()')),
        sa.ForeignKeyConstraint(['uploaded_by'], ['users.id']),
        sa.ForeignKeyConstraint(['supersedes_batch_id'], ['timesheet_upload_batches.id']),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_timesheet_batches_uploaded_by', 'timesheet_upload_batches', ['uploaded_by'])
    op.create_index('ix_timesheet_batches_status', 'timesheet_upload_batches', ['status'])

    # Create timesheet_batch_rows table
    op.create_table('timesheet_batch_rows',
        sa.Column('id', UUID(as_uuid=True), server_default=sa.text('gen_random_uuid()'), nullable=False),
        sa.Column('batch_id', UUID(as_uuid=True), nullable=False),
        sa.Column('row_number', sa.Integer(), nullable=False),
        sa.Column('emp_code', sa.String(), nullable=False),
        sa.Column('week_ending', sa.Date(), nullable=False),
        sa.Column('project_code', sa.String(), nullable=False),
        sa.Column('hours', sa.Numeric(precision=5, scale=2), nullable=False),
        sa.Column('task_description', sa.Text(), nullable=True),
        sa.Column('status', sa.Enum('VALID', 'FLAGGED', 'COMMITTED', 'SUPERSEDED', name='rowstatus'), nullable=False),
        sa.Column('flag_reason', sa.String(), nullable=True),
        sa.Column('resolved_employee_id', UUID(as_uuid=True), nullable=True),
        sa.Column('resolved_assignment_id', UUID(as_uuid=True), nullable=True),
        sa.Column('committed_timesheet_id', UUID(as_uuid=True), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime(), nullable=False, server_default=sa.text('now()')),
        sa.ForeignKeyConstraint(['batch_id'], ['timesheet_upload_batches.id']),
        sa.ForeignKeyConstraint(['resolved_employee_id'], ['employees.id']),
        sa.ForeignKeyConstraint(['resolved_assignment_id'], ['assignments.id']),
        sa.ForeignKeyConstraint(['committed_timesheet_id'], ['timesheet_entries.id']),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_timesheet_batch_rows_batch_id', 'timesheet_batch_rows', ['batch_id'])
    op.create_index('ix_timesheet_batch_rows_emp_code', 'timesheet_batch_rows', ['emp_code'])
    op.create_index('ix_timesheet_batch_rows_status', 'timesheet_batch_rows', ['status'])


def downgrade() -> None:
    op.drop_table('timesheet_batch_rows')
    op.drop_table('timesheet_upload_batches')
    op.execute("DROP TYPE rowstatus")
    op.execute("DROP TYPE batchstatus")
    op.drop_constraint('fk_sow_supersedes', 'sows', type_='foreignkey')
    op.drop_column('sows', 'supersedes_sow_id')
