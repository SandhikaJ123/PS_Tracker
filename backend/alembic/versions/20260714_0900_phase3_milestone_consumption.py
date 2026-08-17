"""phase 3: milestone and consumption_summary tables

Revision ID: d4e5f6a7b8c9
Revises: c3d4e5f6a7b8
Create Date: 2026-07-14 09:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID


revision: str = 'd4e5f6a7b8c9'
down_revision: Union[str, None] = 'c3d4e5f6a7b8'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("DO $$ BEGIN CREATE TYPE milestonestatus AS ENUM ('PLANNED', 'IN_PROGRESS', 'COMPLETED', 'CANCELLED'); EXCEPTION WHEN duplicate_object THEN null; END $$;")
    op.execute("DO $$ BEGIN CREATE TYPE consumptiontype AS ENUM ('TM', 'FIXED'); EXCEPTION WHEN duplicate_object THEN null; END $$;")

    op.execute("""
        CREATE TABLE milestones (
            id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            project_id UUID NOT NULL REFERENCES projects(id),
            sow_id UUID NOT NULL REFERENCES sows(id),
            name VARCHAR NOT NULL,
            amount NUMERIC(14, 2) NOT NULL,
            percent_complete NUMERIC(5, 2) NOT NULL DEFAULT 0,
            due_date DATE,
            completed_date DATE,
            status milestonestatus NOT NULL DEFAULT 'PLANNED',
            created_at TIMESTAMP NOT NULL DEFAULT now(),
            updated_at TIMESTAMP NOT NULL DEFAULT now()
        )
    """)
    op.execute("CREATE INDEX ix_milestones_project_id ON milestones(project_id)")
    op.execute("CREATE INDEX ix_milestones_sow_id ON milestones(sow_id)")

    op.execute("""
        CREATE TABLE consumption_summaries (
            id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            client_id UUID NOT NULL REFERENCES clients(id),
            project_id UUID NOT NULL REFERENCES projects(id),
            sow_id UUID NOT NULL REFERENCES sows(id),
            sow_line_id UUID REFERENCES sow_lines(id),
            milestone_id UUID REFERENCES milestones(id),
            consumption_type consumptiontype NOT NULL,
            period_start DATE NOT NULL,
            period_end DATE NOT NULL,
            total_hours NUMERIC(10, 2),
            rate NUMERIC(12, 2),
            amount NUMERIC(14, 2) NOT NULL,
            currency VARCHAR(3) NOT NULL DEFAULT 'USD',
            created_at TIMESTAMP NOT NULL DEFAULT now(),
            updated_at TIMESTAMP NOT NULL DEFAULT now(),
            CONSTRAINT uq_consumption_line_period UNIQUE (sow_line_id, period_start, period_end)
        )
    """)
    op.execute("CREATE INDEX ix_consumption_summaries_client_id ON consumption_summaries(client_id)")
    op.execute("CREATE INDEX ix_consumption_summaries_project_id ON consumption_summaries(project_id)")
    op.execute("CREATE INDEX ix_consumption_summaries_sow_id ON consumption_summaries(sow_id)")
    op.execute("CREATE INDEX ix_consumption_client_period ON consumption_summaries(client_id, period_start)")


def downgrade() -> None:
    op.execute("DROP TABLE IF EXISTS consumption_summaries CASCADE")
    op.execute("DROP TABLE IF EXISTS milestones CASCADE")
    op.execute("DROP TYPE IF EXISTS consumptiontype")
    op.execute("DROP TYPE IF EXISTS milestonestatus")
