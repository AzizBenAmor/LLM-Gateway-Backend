"""add token prices to preferences

Revision ID: 85ed5df8c426
Revises: eea206f5d2b3
Create Date: 2026-12-14 22:43:48.471362

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '85ed5df8c426'
down_revision = 'eea206f5d2b3'
branch_labels = None
depends_on = None


def upgrade():
    # The server defaults only fill the existing preferences row (same values as
    # the seeder) and are dropped right after, so new rows must set prices.
    with op.batch_alter_table('preferences', schema=None) as batch_op:
        batch_op.add_column(sa.Column('input_price_per_million', sa.Numeric(precision=10, scale=4), nullable=False, server_default='2.00'))
        batch_op.add_column(sa.Column('output_price_per_million', sa.Numeric(precision=10, scale=4), nullable=False, server_default='8.00'))
        batch_op.alter_column('input_price_per_million', server_default=None)
        batch_op.alter_column('output_price_per_million', server_default=None)
        batch_op.create_check_constraint('input_price_per_million_non_negative', 'input_price_per_million >= 0')
        batch_op.create_check_constraint('output_price_per_million_non_negative', 'output_price_per_million >= 0')


def downgrade():
    with op.batch_alter_table('preferences', schema=None) as batch_op:
        batch_op.drop_constraint('output_price_per_million_non_negative', type_='check')
        batch_op.drop_constraint('input_price_per_million_non_negative', type_='check')
        batch_op.drop_column('output_price_per_million')
        batch_op.drop_column('input_price_per_million')
