import asyncio
from datetime import datetime, timedelta
from secrets import token_bytes

import bcrypt
from sqlalchemy import column, select, table, text
from sqlalchemy.dialects.mysql import insert
from sqlalchemy.ext.asyncio import async_sessionmaker

from infrastructure.database.connections.mysql import create_db_engine
from infrastructure.database.connections.unit_of_work import UnitOfWork
from infrastructure.database.models.auth import User
from infrastructure.database.models.comments import Comment
from infrastructure.database.models.movies import Movie

GENRES = ("Фантастика", "Драма", "Приключения", "Детектив", "Комедия")

genres = table("genres", column("id"), column("name"))
movie_genres = table("movie_genres", column("movie_id"), column("genre_id"))
ratings = table("ratings", column("movie_id"), column("user_id"), column("score"))
watch_history = table(
    "watch_history", column("movie_id"), column("user_id"), column("watched_at")
)


async def insert_if_absent(session, target, rows, key):
    statement = insert(target).on_duplicate_key_update(**{key: target.c[key]})
    await session.execute(statement, rows)


async def get_ids(session, target, key, values):
    field = target.c[key]
    result = await session.execute(
        select(field, target.c.id).where(field.in_(values))
    )
    return {value: row_id for value, row_id in result}


async def insert_missing_activity(session, target, marker, rows, movie_ids, user_ids):
    result = await session.execute(
        select(target.c.movie_id, target.c.user_id, target.c[marker]).where(
            target.c.movie_id.in_(movie_ids),
            target.c.user_id.in_(user_ids),
        )
    )
    existing = {tuple(row) for row in result}
    missing = [
        row for row in rows
        if (row["movie_id"], row["user_id"], row[marker]) not in existing
    ]
    if missing:
        await session.execute(target.insert(), missing)
    return len(missing)


async def seed(uow):
    session = uow.session
    await session.execute(text("SET time_zone = '+00:00'"))

    artwork_keys = [f"practice03-{i:02d}" for i in range(1, 21)]
    emails = [f"practice03-{i:02d}@example.test" for i in range(1, 11)]
    password_hash = bcrypt.hashpw(token_bytes(32), bcrypt.gensalt()).decode("ascii")

    await insert_if_absent(session, genres, [{"name": name} for name in GENRES], "id")
    await insert_if_absent(
        session,
        Movie.__table__,
        [
            {
                "title": f"Учебный фильм №{i + 1}",
                "genre": GENRES[i % len(GENRES)],
                "release_year": 2010 + i % 16,
                "duration_seconds": 5400 + i * 120,
                "description": "Фильм из учебного набора практики №3.",
                "artwork": artwork,
            }
            for i, artwork in enumerate(artwork_keys)
        ],
        "id",
    )
    await insert_if_absent(
        session,
        User.__table__,
        [
            {"name": f"Учебный зритель №{i}", "email": email, "password_hash": password_hash}
            for i, email in enumerate(emails, start=1)
        ],
        "id",
    )

    genre_ids = await get_ids(session, genres, "name", GENRES)
    movies_by_artwork = await get_ids(session, Movie.__table__, "artwork", artwork_keys)
    users_by_email = await get_ids(session, User.__table__, "email", emails)
    movie_ids = [movies_by_artwork[key] for key in artwork_keys]
    user_ids = [users_by_email[email] for email in emails]

    links = []
    for i, movie_id in enumerate(movie_ids):
        links.append({"movie_id": movie_id, "genre_id": genre_ids[GENRES[i % 5]]})
        if i % 4 == 0:
            links.append({"movie_id": movie_id, "genre_id": genre_ids[GENRES[(i + 1) % 5]]})
    await insert_if_absent(session, movie_genres, links, "genre_id")

    await insert_if_absent(
        session,
        ratings,
        [
            {
                "movie_id": movie_id,
                "user_id": user_ids[(i + offset) % 10],
                "score": 5 + (i * 3 + offset) % 6,
            }
            for i, movie_id in enumerate(movie_ids[:10])
            for offset in range(2)
        ],
        "score",
    )

    comments = [
        {
            "movie_id": movie_ids[i % 15],
            "user_id": user_ids[i % 10],
            "body": f"Практика №3. Учебный комментарий №{i + 1}.",
        }
        for i in range(30)
    ]

    start = datetime(2026, 1, 1)
    views = [
        {
            "movie_id": movie_ids[i % 20],
            "user_id": user_ids[(i // 20) % 10],
            "watched_at": start + timedelta(minutes=30 * i),
        }
        for i in range(10_000)
    ]

    comments_added = await insert_missing_activity(
        session, Comment.__table__, "body", comments, movie_ids, user_ids
    )
    views_added = await insert_missing_activity(
        session, watch_history, "watched_at", views, movie_ids, user_ids
    )
    return comments_added, views_added


async def main():
    engine = create_db_engine()
    sessions = async_sessionmaker(engine)

    try:
        async with sessions() as session:
            uow = UnitOfWork(session)
            async with uow.transaction():
                comments_added, views_added = await seed(uow)
    finally:
        await engine.dispose()

    print("Учебный набор: 20 фильмов, 5 жанров, 10 пользователей, 20 оценок.")
    print(f"Добавлено комментариев: {comments_added} из 30")
    print(f"Добавлено просмотров: {views_added} из 10000")


if __name__ == "__main__":
    asyncio.run(main())