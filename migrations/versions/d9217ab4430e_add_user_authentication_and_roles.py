
"""Add user authentication and roles

Revision ID: d9217ab4430e
Revises: de2d7795e7a1
Create Date: 2026-12-14 21:11:58.874451

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'd9217ab4430e'
down_revision = 'de2d7795e7a1'
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table('users', schema=None) as batch_op:

        batch_op.add_column(
            sa.Column(
                'password_hash',
                sa.String(length=255),
                nullable=False
            )
        )

        batch_op.add_column(
            sa.Column(
                'role',
                sa.String(length=20),
                server_default='user',
                nullable=False
            )
        )

        batch_op.create_unique_constraint(
            'uq_users_name',
            ['name']
        )

        batch_op.create_check_constraint(
            'check_valid_user_role',
            "role IN ('user', 'auditor', 'admin')"
        )


def downgrade():
    with op.batch_alter_table('users', schema=None) as batch_op:

        batch_op.drop_constraint(
            'check_valid_user_role',
            type_='check'
        )

        batch_op.drop_constraint(
            'uq_users_name',
            type_='unique'
        )

        batch_op.drop_column('role')
        batch_op.drop_column('password_hash')
