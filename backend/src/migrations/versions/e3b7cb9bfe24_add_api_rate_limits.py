"""add API rate limits

Revision ID: e3b7cb9bfe24
Revises: 7206097832b4
Create Date: 2026-12-07 12:06:22.838008

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import mysql

# revision identifiers, used by Alembic.
revision: str = 'e3b7cb9bfe24'
down_revision: Union[str, Sequence[str], None] = '7206097832b4'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "api_rate_limits",
        sa.Column("scope", sa.String(32), primary_key=True),
        sa.Column("subject", sa.String(64), primary_key=True),
        sa.Column("window_start", mysql.BIGINT(unsigned=True), nullable=False),
        sa.Column("attempts", mysql.INTEGER(unsigned=True), nullable=False),
        if_not_exists=True,
        mysql_engine="InnoDB",
    )


def downgrade() -> None:
    op.drop_table("api_rate_limits")
