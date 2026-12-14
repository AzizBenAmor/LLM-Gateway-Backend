"""add returned_message and severity to logs

Revision ID: a3c9e1f27b64
Revises: 548f4fdbbb5d
Create Date: 2026-12-12 00:00:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'a3c9e1f27b64'
down_revision = '548f4fdbbb5d'
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table('logs', schema=None) as batch_op:
        batch_op.add_column(sa.Column('returned_message', sa.Text(), nullable=True))
        batch_op.add_column(sa.Column('severity', sa.SmallInteger(), nullable=True))
        batch_op.create_index(batch_op.f('ix_logs_severity'), ['severity'], unique=False)


def downgrade():
    with op.batch_alter_table('logs', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_logs_severity'))
        batch_op.drop_column('severity')
        batch_op.drop_column('returned_message')
