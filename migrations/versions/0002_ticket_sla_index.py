"""Add partial index for SLA overdue-first ticket queries (P2-B05).

Revision ID: 0002_ticket_sla_index
Revises: 0001_initial_phase2
Create Date: 2026-12-26
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0002_ticket_sla_index"
down_revision: str | Sequence[str] | None = "0001_initial_phase2"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # due_at column already exists from 0001_initial_phase2; add SLA lookup index.
    op.create_index(
        "ix_tickets_open_due_at",
        "tickets",
        ["due_at"],
        postgresql_where=sa.text("status NOT IN ('resolved', 'closed') AND due_at IS NOT NULL"),
    )


def downgrade() -> None:
    op.drop_index("ix_tickets_open_due_at", table_name="tickets")
