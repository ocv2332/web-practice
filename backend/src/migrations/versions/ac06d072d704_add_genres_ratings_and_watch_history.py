"""Add genres, ratings, and watch history

Revision ID: ac06d072d704
Revises: e3b7cb9bfe24
Create Date: 2026-12-07 13:25:11.614638

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import mysql

# revision identifiers, used by Alembic.
revision: str = 'ac06d072d704'
down_revision: Union[str, Sequence[str], None] = 'e3b7cb9bfe24'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "genres",
        sa.Column("id", mysql.INTEGER(unsigned=True), primary_key=True),
        sa.Column("name", sa.String(50), nullable=False),
        sa.UniqueConstraint("name", name="uq_genres_name"),
        if_not_exists=True,
        mysql_engine="InnoDB",
        mysql_charset="utf8mb4",
        mysql_collate="utf8mb4_unicode_ci",
    )

    op.create_table(
        "movie_genres",
        sa.Column("movie_id", mysql.INTEGER(unsigned=True), primary_key=True),
        sa.Column("genre_id", mysql.INTEGER(unsigned=True), primary_key=True),
        sa.ForeignKeyConstraint(
            ["movie_id"], ["movies.id"], name="fk_movie_genres_movie", ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(
            ["genre_id"], ["genres.id"], name="fk_movie_genres_genre"
        ),
        if_not_exists=True,
        mysql_engine="InnoDB",
    )

    op.create_table(
        "ratings",
        sa.Column("movie_id", mysql.INTEGER(unsigned=True), primary_key=True),
        sa.Column("user_id", mysql.INTEGER(unsigned=True), primary_key=True),
        sa.Column("score", mysql.TINYINT(unsigned=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["movie_id"], ["movies.id"], name="fk_ratings_movie", ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(
            ["user_id"], ["users.id"], name="fk_ratings_user"
        ),
        sa.CheckConstraint("score BETWEEN 1 AND 10", name="ck_ratings_score"),
        if_not_exists=True,
        mysql_engine="InnoDB",
    )

    op.create_table(
        "watch_history",
        sa.Column("id", mysql.BIGINT(unsigned=True), primary_key=True),
        sa.Column("movie_id", mysql.INTEGER(unsigned=True), nullable=False),
        sa.Column("user_id", mysql.INTEGER(unsigned=True), nullable=False),
        sa.Column(
            "watched_at",
            sa.TIMESTAMP(),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP"),
        ),
        sa.ForeignKeyConstraint(
            ["movie_id"], ["movies.id"], name="fk_watch_history_movie", ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(
            ["user_id"], ["users.id"], name="fk_watch_history_user"
        ),
        if_not_exists=True,
        mysql_engine="InnoDB",
    )

    op.execute("""
        INSERT INTO genres (name)
        SELECT DISTINCT genre FROM movies
        ON DUPLICATE KEY UPDATE name = genres.name
    """)

    op.execute("""
        INSERT INTO movie_genres (movie_id, genre_id)
        SELECT movie.id, genre.id
        FROM movies AS movie
        JOIN genres AS genre ON genre.name = movie.genre
        ON DUPLICATE KEY UPDATE genre_id = movie_genres.genre_id
    """)


def downgrade() -> None:
    op.drop_table("watch_history")
    op.drop_table("ratings")
    op.drop_table("movie_genres")
    op.drop_table("genres")
