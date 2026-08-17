"""allow superseded timesheets with partial unique index

Revision ID: f7g8h9i0j1k2
Revises: e5f6a7b8c9d0
Create Date: 2026-07-21 14:00:00.000000

"""
from typing import Sequence, Union

from alembic import op


revision: str = 'f7g8h9i0j1k2'
down_revision: Union[str, None] = 'e5f6a7b8c9d0'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Drop the existing unique constraint
    op.drop_constraint('uq_timesheet_assignment_date', 'timesheet_entries', type_='unique')

    # Create a partial unique index that only enforces uniqueness for non-REJECTED timesheets
    # This allows multiple REJECTED timesheets (superseded batches) for the same (assignment_id, work_date)
    # but only ONE active (non-REJECTED) timesheet
    op.execute("""
        CREATE UNIQUE INDEX uq_timesheet_assignment_date_active
        ON timesheet_entries (assignment_id, work_date)
        WHERE status != 'REJECTED'
    """)


def downgrade() -> None:
    # Remove the partial index
    op.drop_index('uq_timesheet_assignment_date_active', 'timesheet_entries')

    # Restore the original unique constraint
    # WARNING: This will fail if there are multiple REJECTED timesheets for same (assignment, date)
    # You'll need to clean those up first
    op.create_unique_constraint('uq_timesheet_assignment_date', 'timesheet_entries', ['assignment_id', 'work_date'])
