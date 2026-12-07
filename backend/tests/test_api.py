import unittest
from datetime import datetime, timedelta, timezone
from hashlib import sha256
from unittest.mock import patch

import bcrypt
from httpx import ASGITransport, AsyncClient
from sqlalchemy import event, insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from infrastructure.database.connections.session import get_async_session
from infrastructure.database.models.auth import ApiSession, User
from infrastructure.database.models.base import Base
from infrastructure.database.models.comments import Comment
from infrastructure.database.models.genres import Genre, movie_genres
from infrastructure.database.models.movies import Movie
from infrastructure.database.models.rate_limits import ApiRateLimit
from main import app
from modules.auth.repository import AuthRepository
from modules.movies.repository import MovieRepository
from modules.rate_limits import service as rate_limits

API = "/api/v1"
AUTHORS = {
    "user": (1, "Автор"),
    "reader": (2, "Читатель"),
    "moderator": (3, "Модератор"),
    "admin": (4, "Администратор"),
}
MOVIE_PAYLOAD = {
    "title": "Учебный фильм",
    "genre": "Драма",
    "release_year": 2026,
    "duration_seconds": 90,
    "description": "Проверка каталога.",
    "artwork": "practice-02-test",
}


def auth_headers(account: str) -> dict[str, str]:
    token = account.ljust(43, "_")
    return {"Authorization": f"Bearer {token}"}


async def add_sqlite_session(
    repository: AuthRepository, *, user_id: int, token_hash: bytes, ttl_seconds: int
) -> None:
    # MySQL's TIMESTAMPADD is specific to the production database.
    expires_at = datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(seconds=ttl_seconds)
    await repository.session.execute(
        insert(ApiSession).values(user_id=user_id, token_hash=token_hash, expires_at=expires_at)
    )


class SqliteRateLimitInsert:
    def __init__(self, model: type[ApiRateLimit]) -> None:
        self.statement = sqlite_insert(model)

    def values(self, **values):
        self.statement = self.statement.values(**values)
        return self

    def on_duplicate_key_update(self, updates):
        return self.statement.on_conflict_do_update(
            index_elements=["scope", "subject"], set_=dict(updates)
        )


def add_sqlite_functions(connection, _record) -> None:
    connection.create_function("unhex", 1, bytes.fromhex)
    connection.create_function("least", 2, min)


class ApiTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self) -> None:
        engine = create_async_engine("sqlite+aiosqlite://")
        self.engine = engine
        self.addAsyncCleanup(engine.dispose)
        event.listen(engine.sync_engine, "connect", add_sqlite_functions)
        async with engine.begin() as connection:
            await connection.run_sync(
                Base.metadata.create_all,
                tables=[
                    Movie.__table__,
                    Genre.__table__,
                    movie_genres,
                    Comment.__table__,
                    User.__table__,
                    ApiSession.__table__,
                    ApiRateLimit.__table__,
                ],
            )
            await connection.exec_driver_sql(
                "CREATE TABLE user_roles (user_id INTEGER PRIMARY KEY, role TEXT NOT NULL)"
            )
            await connection.exec_driver_sql(
                "INSERT INTO user_roles (user_id, role) VALUES (?, ?)",
                [(3, "moderator"), (4, "admin")],
            )

        sessions = async_sessionmaker(engine, expire_on_commit=False)
        async with sessions.begin() as session:
            password_hash = bcrypt.hashpw(b"test-password", bcrypt.gensalt(rounds=4)).decode()
            session.add_all(
                User(id=user_id, name=name, email=f"{account}@example.com", password_hash=password_hash)
                for account, (user_id, name) in AUTHORS.items()
            )
            session.add_all([
                Movie(id=1, **(MOVIE_PAYLOAD | {"title": "Северный сигнал", "artwork": "north"})),
                Movie(id=2, **(MOVIE_PAYLOAD | {
                    "title": "Последний рейс", "genre": "Детектив", "artwork": "train"
                })),
                Comment(id=1, movie_id=1, user_id=1, body="Комментарий автора"),
            ])
            await session.flush()
            await session.execute(
                insert(Genre.__table__),
                [{"id": 1, "name": "Драма"}, {"id": 2, "name": "Фантастика"}],
            )
            await session.execute(
                insert(movie_genres),
                [{"movie_id": 1, "genre_id": 1}, {"movie_id": 1, "genre_id": 2}],
            )
            for account, (user_id, _) in AUTHORS.items():
                await add_sqlite_session(
                    AuthRepository(session),
                    user_id=user_id,
                    token_hash=sha256(account.ljust(43, "_").encode()).digest(),
                    ttl_seconds=1800,
                )
        async def test_session():
            async with sessions() as session:
                yield session

        self.enterContext(patch.dict(app.dependency_overrides, {get_async_session: test_session}))
        self.enterContext(patch.object(AuthRepository, "add_session", add_sqlite_session))
        self.enterContext(patch.object(rate_limits, "insert", SqliteRateLimitInsert))
        self.client = await self.enterAsyncContext(
            AsyncClient(
                transport=ASGITransport(app=app, raise_app_exceptions=False),
                base_url="http://testserver",
            )
        )

    def assert_error(self, response, status_code: int, code: str) -> dict:
        self.assertEqual(response.status_code, status_code, response.text)
        payload = response.json()
        self.assertEqual(set(payload), {"error"})
        error = payload["error"]
        self.assertEqual(set(error), {"code", "message", "details"})
        self.assertEqual(error["code"], code)
        self.assertTrue(error["message"])
        self.assertIsInstance(error["details"], list)
        return error

    async def test_catalog_search_filters_and_pagination(self) -> None:
        response = await self.client.get(
            f"{API}/movies",
            params={"q": "сигнал", "genre": "Драма", "sort_by": "id", "order": "desc", "per_page": 1},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual([movie["id"] for movie in response.json()], [1])
        page = await self.client.get(f"{API}/movies", params={"page": 2, "per_page": 1})
        self.assertEqual([movie["id"] for movie in page.json()], [2])

    async def test_invalid_query_parameters_use_error_envelope(self) -> None:
        response = await self.client.get(
            f"{API}/movies", params={"sort_by": "private-value", "per_page": 51}
        )
        error = self.assert_error(response, 422, "validation_error")
        self.assertEqual(
            {tuple(issue["location"]) for issue in error["details"]},
            {("query", "sort_by"), ("query", "per_page")},
        )
        self.assertNotIn("private-value", response.text)

    async def test_catalog_supplies_card_fields_and_optional_total(self) -> None:
        genres = await self.client.get(f"{API}/movies/genres")
        self.assertEqual(genres.status_code, 200, genres.text)
        self.assertEqual(set(genres.json()), {"Детектив", "Драма", "Фантастика"})

        page = await self.client.get(
            f"{API}/movies",
            params={"genre": "Фантастика", "per_page": 1, "include_total": True},
        )
        self.assertEqual(page.status_code, 200, page.text)
        self.assertEqual(page.headers["X-Total-Count"], "1")
        card, = page.json()
        self.assertEqual(card["artwork"], "north")
        self.assertEqual(card["duration_seconds"], MOVIE_PAYLOAD["duration_seconds"])
        self.assertEqual(card["description"], MOVIE_PAYLOAD["description"])

        detail = await self.client.get(f"{API}/movies/1")
        self.assertEqual(detail.status_code, 200, detail.text)
        self.assertEqual(detail.json(), {key: value for key, value in card.items() if key != "genres"})

        empty_page = await self.client.get(
            f"{API}/movies", params={"page": 3, "per_page": 1, "include_total": True},
        )
        self.assertEqual(empty_page.headers["X-Total-Count"], "2")
        self.assertEqual(empty_page.json(), [])

    async def test_unknown_path_and_method_use_same_envelope(self) -> None:
        self.assert_error(await self.client.get("/missing"), 404, "not_found")
        response = await self.client.put(f"{API}/movies")
        self.assert_error(response, 405, "method_not_allowed")
        self.assertIn("Allow", response.headers)

    async def test_catalog_mutation_without_login(self) -> None:
        response = await self.client.post(f"{API}/movies", json=MOVIE_PAYLOAD)
        self.assert_error(response, 401, "unauthorized")
        self.assertEqual(response.headers["WWW-Authenticate"], "Bearer")

    async def test_catalog_mutation_requires_admin(self) -> None:
        for account in ("user", "moderator"):
            with self.subTest(account=account):
                response = await self.client.post(
                    f"{API}/movies", json=MOVIE_PAYLOAD, headers=auth_headers(account)
                )
                self.assert_error(response, 403, "forbidden")

    async def test_admin_can_create_patch_and_delete_movie(self) -> None:
        headers = auth_headers("admin")
        created = await self.client.post(f"{API}/movies", json=MOVIE_PAYLOAD, headers=headers)
        self.assertEqual(created.status_code, 201, created.text)
        path = created.headers["Location"]
        self.assertEqual(path, f'{API}/movies/{created.json()["id"]}')

        updated = await self.client.patch(path, json={"title": "Новое название"}, headers=headers)
        self.assertEqual(updated.status_code, 200, updated.text)
        self.assertEqual(updated.json()["title"], "Новое название")
        self.assertEqual(updated.json()["genre"], MOVIE_PAYLOAD["genre"])

        deleted = await self.client.delete(path, headers=headers)
        self.assertEqual((deleted.status_code, deleted.content), (204, b""))
        self.assert_error(await self.client.get(path), 404, "not_found")

    async def test_patch_rejects_empty_and_null_values(self) -> None:
        headers = auth_headers("admin")
        empty = await self.client.patch(f"{API}/movies/1", json={}, headers=headers)
        self.assert_error(empty, 400, "bad_request")
        null = await self.client.patch(f"{API}/movies/1", json={"title": None}, headers=headers)
        self.assert_error(null, 422, "validation_error")

    async def test_mysql_conflicts_are_translated_without_sql_details(self) -> None:
        headers = auth_headers("admin")
        for method, sql_error, verb, path, body in (
            ("create", 1062, "POST", f"{API}/movies", MOVIE_PAYLOAD),
            ("delete", 1451, "DELETE", f"{API}/movies/1", None),
        ):
            with self.subTest(sql_error=sql_error):
                failure = IntegrityError("SQL text", (), Exception(sql_error, "private value"))
                with patch.object(MovieRepository, method, side_effect=failure):
                    response = await self.client.request(verb, path, headers=headers, json=body)
                self.assert_error(response, 409, "conflict")
                self.assertNotIn("private value", response.text)

    async def test_user_cannot_modify_someone_elses_comment(self) -> None:
        path = f"{API}/comments/1"
        headers = auth_headers("reader")
        updated = await self.client.patch(path, json={"body": "Чужая правка"}, headers=headers)
        self.assert_error(updated, 403, "forbidden")
        self.assert_error(await self.client.delete(path, headers=headers), 403, "forbidden")
        comments = await self.client.get(f"{API}/movies/1/comments")
        self.assertEqual(comments.json()[0]["body"], "Комментарий автора")

    async def test_author_can_publish_and_edit_moderator_can_delete(self) -> None:
        headers = auth_headers("user")
        created = await self.client.post(
            f"{API}/movies/1/comments", json={"body": "Новый комментарий"}, headers=headers
        )
        self.assertEqual(created.status_code, 201, created.text)
        self.assertEqual(created.json()["user_id"], 1)
        path = f'{API}/comments/{created.json()["id"]}'
        updated = await self.client.patch(path, json={"body": "Правка автора"}, headers=headers)
        self.assertEqual(updated.status_code, 200, updated.text)
        self.assertEqual(updated.json()["body"], "Правка автора")
        removed = await self.client.delete(path, headers=auth_headers("moderator"))
        self.assertEqual((removed.status_code, removed.content), (204, b""))

    async def test_login_and_logout_revoke_the_token(self) -> None:
        response = await self.client.post(
            f"{API}/auth/login", json={"email": "user@example.com", "password": "test-password"}
        )
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.headers["Cache-Control"], "no-store")
        headers = {"Authorization": f'Bearer {response.json()["access_token"]}'}
        me = await self.client.get(f"{API}/auth/me", headers=headers)
        self.assertEqual(me.json(), {"id": 1, "name": "Автор"})
        logout = await self.client.post(f"{API}/auth/logout", headers=headers)
        self.assertEqual((logout.status_code, logout.content), (204, b""))
        self.assert_error(
            await self.client.get(f"{API}/auth/me", headers=headers), 401, "unauthorized"
        )

    async def test_login_limit_blocks_sixth_attempt_and_resets(self) -> None:
        url = f"{API}/auth/login"
        credentials = {"email": "user@example.com", "password": "wrong-password"}
        start = 1_800_000_000
        with patch.object(rate_limits, "time", return_value=start) as clock:
            for _ in range(5):
                response = await self.client.post(url, json=credentials)
                self.assert_error(response, 401, "unauthorized")
            clock.return_value += 30
            blocked = await self.client.post(url, json=credentials)
            self.assert_error(blocked, 429, "rate_limited")
            self.assertEqual(blocked.headers["Retry-After"], "30")

            clock.return_value += 30
            credentials["password"] = "test-password"
            accepted = await self.client.post(url, json=credentials)
            self.assertEqual(accepted.status_code, 200, accepted.text)

    async def test_registered_user_can_publish_a_comment_with_their_name(self) -> None:
        payload = {"name": "Новый зритель", "email": "new@example.com", "password": "test-password"}
        response = await self.client.post(f"{API}/auth/register", json=payload)
        self.assertEqual(response.status_code, 201, response.text)
        self.assertEqual(response.headers["Cache-Control"], "no-store")
        headers = {"Authorization": f'Bearer {response.json()["access_token"]}'}
        me = await self.client.get(f"{API}/auth/me", headers=headers)
        self.assertEqual(me.status_code, 200, me.text)
        self.assertEqual(me.json()["name"], payload["name"])
        self.assertNotIn("password_hash", me.json())

        url = f"{API}/movies/1/comments"
        posted = await self.client.post(url, json={"body": "Новый комментарий"}, headers=headers)
        self.assertEqual(posted.status_code, 201, posted.text)
        listed = await self.client.get(url)
        self.assertEqual(listed.status_code, 200, listed.text)
        self.assertEqual(listed.json()[0]["name"], payload["name"])
        self.assertEqual(listed.json()[0]["body"], "Новый комментарий")

        self.assert_error(await self.client.post(f"{API}/auth/register", json=payload), 409, "conflict")

    async def test_publication_limit_is_shared_across_movies_for_one_user(self) -> None:
        body = {"body": "Тест лимита"}
        headers = auth_headers("user")
        with patch.object(rate_limits, "time", return_value=1_800_000_000):
            for _ in range(5):
                response = await self.client.post(f"{API}/movies/1/comments", json=body, headers=headers)
                self.assertEqual(response.status_code, 201, response.text)

            url = f"{API}/movies/2/comments"
            blocked = await self.client.post(url, json=body, headers=headers)
            self.assert_error(blocked, 429, "rate_limited")
            self.assertEqual(blocked.headers["Retry-After"], "60")

            accepted = await self.client.post(url, json=body, headers=auth_headers("reader"))
            self.assertEqual(accepted.status_code, 201, accepted.text)

    async def test_unexpected_error_does_not_expose_exception_details(self) -> None:
        with patch.object(MovieRepository, "get_page", side_effect=ValueError("private message")):
            with self.assertLogs("infrastructure.api_errors", level="ERROR") as logs:
                response = await self.client.get(f"{API}/movies")
        self.assert_error(response, 500, "internal_error")
        self.assertNotIn("private message", response.text)
        self.assertNotIn("private message", " ".join(logs.output))

    async def test_openapi_uses_the_same_error_schema(self) -> None:
        document = (await self.client.get("/openapi.json")).json()
        login_responses = document["paths"][f"{API}/auth/login"]["post"]["responses"]
        for code in ("401", "422", "429", "500"):
            schema = login_responses[code]["content"]["application/json"]["schema"]
            self.assertEqual(schema["$ref"], "#/components/schemas/ApiError")
        self.assertIn("WWW-Authenticate", login_responses["401"]["headers"])
        self.assertIn("Retry-After", login_responses["429"]["headers"])

    async def test_catalog_loads_genres_in_two_queries(self) -> None:
        statements = []

        def count_selects(_conn, _cursor, statement, _params, _context, _many):
            if statement.lstrip().upper().startswith("SELECT"):
                statements.append(statement)

        engine = self.engine.sync_engine
        event.listen(engine, "before_cursor_execute", count_selects)
        try:
            for size in (1, 2):
                statements.clear()
                response = await self.client.get(f"{API}/movies", params={"per_page": size})

                self.assertEqual(response.status_code, 200, response.text)
                self.assertEqual(len(response.json()), size)
                self.assertEqual(response.json()[0]["genres"], ["Драма", "Фантастика"])
                self.assertEqual(len(statements), 2)

                if size == 2:
                    self.assertEqual(response.json()[1]["genres"], ["Детектив"])

            response = await self.client.get(f"{API}/movies", params={"genre": "Фантастика"})
            self.assertEqual(response.status_code, 200, response.text)
            self.assertEqual([movie["id"] for movie in response.json()], [1])
        finally:
            event.remove(engine, "before_cursor_execute", count_selects)
