"""add auth tables

Revision ID: 7206097832b4
Revises:
Create Date: 2026-12-07 11:38:17.443260

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import mysql

# revision identifiers, used by Alembic.
revision: str = '7206097832b4'
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "user_roles",
        sa.Column(
            "user_id",
            mysql.INTEGER(unsigned=True),
            sa.ForeignKey(
                "users.id", name="fk_user_roles_user", ondelete="CASCADE"
            ),
            primary_key=True,
        ),
        sa.Column("role", mysql.ENUM("moderator", "admin"), nullable=False),
        if_not_exists=True,
        mysql_engine="InnoDB",
    )

    op.create_table(
        "api_sessions",
        sa.Column("token_hash", sa.BINARY(32), primary_key=True),
        sa.Column(
            "user_id",
            mysql.INTEGER(unsigned=True),
            sa.ForeignKey(
                "users.id", name="fk_api_sessions_user", ondelete="CASCADE"
            ),
            nullable=False,
        ),
        sa.Column("expires_at", sa.TIMESTAMP(), nullable=False),
        if_not_exists=True,
        mysql_engine="InnoDB",
    )


def downgrade() -> None:
    op.drop_table("api_sessions")
    op.drop_table("user_roles")
