"""Make external provider message IDs unique when present.

Revision ID: c7a2f14e9b31
Revises: d64b16135e59
Create Date: 2026-12-03
"""

from alembic import op
import sqlalchemy as sa

revision = "c7a2f14e9b31"
down_revision = "d64b16135e59"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.drop_index("ix_messages_external_message_id", table_name="messages")
    op.create_index(
        "uq_messages_external_message_id",
        "messages",
        ["external_message_id"],
        unique=True,
        postgresql_where=sa.text("external_message_id IS NOT NULL"),
    )


def downgrade() -> None:
    op.drop_index("uq_messages_external_message_id", table_name="messages")
    op.create_index(
        "ix_messages_external_message_id",
        "messages",
        ["external_message_id"],
    )
