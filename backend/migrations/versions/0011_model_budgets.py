"""Record model spending prospectively by learning session and preparation run."""

import sqlalchemy as sa
from alembic import op

revision = "0011"
down_revision = "0010"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "ll_model_budgets",
        sa.Column("scope", sa.String(20), primary_key=True),
        sa.Column("scope_id", sa.String(36), primary_key=True),
        sa.Column("spent_nanos", sa.BigInteger(), nullable=False),
        sa.Column("active_call_id", sa.String(36)),
        sa.Column("lease_until", sa.DateTime(timezone=True)),
    )
    op.create_table(
        "ll_model_budget_calls",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("scope_id", sa.String(36), nullable=False),
        sa.Column("cost_nanos", sa.BigInteger(), nullable=False),
        sa.Column("cost_reported", sa.Boolean(), nullable=False),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_ll_model_budget_calls_scope_id", "ll_model_budget_calls", ["scope_id"])


def downgrade():
    op.drop_table("ll_model_budget_calls")
    op.drop_table("ll_model_budgets")
