"""add chat timer_at

Revision ID: a7d3f6b91c24
Revises: f0bd01a18a3d
Create Date: 2026-07-28 10:12:44.190283

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import context, op


# revision identifiers, used by Alembic.
revision: str = 'a7d3f6b91c24'
down_revision: str | None = 'f0bd01a18a3d'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column('chat', sa.Column('timer_at', sa.BigInteger(), nullable=True))
    op.create_index(
        'timer_at_idx',
        'chat',
        ['timer_at'],
        sqlite_where=sa.text('timer_at IS NOT NULL'),
        postgresql_where=sa.text('timer_at IS NOT NULL'),
    )

    if context.is_offline_mode():  # existing meta cannot be read, so those timers stay unscheduled
        return

    # Timers created before this migration carry their due time in meta only, and would never fire.
    chat = sa.table(
        'chat', sa.column('id', sa.String), sa.column('meta', sa.JSON), sa.column('timer_at', sa.BigInteger)
    )
    conn = op.get_bind()
    pending = conn.execute(
        sa.select(chat.c.id, chat.c.meta)
        .where(chat.c.meta['type'].as_string() == 'timer')
        .where(chat.c.meta['status'].as_string() == 'pending')
    ).all()
    for chat_id, meta in pending:
        # Imported chats can carry any meta, and a non-numeric due time would abort the whole migration.
        if isinstance(meta.get('timer_at'), int):
            conn.execute(chat.update().where(chat.c.id == chat_id).values(timer_at=meta['timer_at']))


def downgrade() -> None:
    op.drop_index('timer_at_idx', table_name='chat')
    op.drop_column('chat', 'timer_at')
