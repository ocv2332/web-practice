# Кинозал

Учебный киносайт с интерфейсом на PHP и отдельным REST API на FastAPI.

| Папка | Содержимое |
| --- | --- |
| `frontend/` | Сайт на PHP 8.4, шаблоны, статика и PHPUnit. PHP получает данные каталога и комментариев и выполняет вход и регистрацию через FastAPI. |
| `backend/` | API на Python 3.14 и FastAPI. Маршруты предметных модулей находятся в `src/modules/` и подключаются в `main.py`. Подключение к MySQL, сессия SQLAlchemy и Unit of Work находятся в `src/infrastructure/database/connections/`. |
| `database/` | Инициализация MySQL 8.4 и демонстрационные данные. |

## Запуск

Открой Docker Desktop и выполни в корне проекта:

```bash
docker compose up -d --build
docker compose exec -T backend /opt/venv/bin/alembic -c /app/src/alembic.ini upgrade head
docker compose ps
```

Открой [Кинозал](http://127.0.0.1:8080) и [документацию FastAPI](http://127.0.0.1:8000/docs). При первом запуске MySQL создаст таблицы и загрузит четыре фильма из `database/init.sql`.

Если порт занят, скопируй `.env.example` в `.env` и укажи свободные `CINEMA_PORT` и `CINEMA_API_PORT`. Значения паролей по умолчанию предназначены для запуска на своём компьютере.

## Проверка FastAPI

После запуска Docker Compose и применения миграций проверь доступность API.

```bash
curl http://127.0.0.1:8000/api/v1/health
```

Ожидаемый ответ — `{"status":"ok"}`. Маршруты каталога, комментариев и авторизации описаны в [Swagger](http://127.0.0.1:8000/docs) и [OpenAPI](http://127.0.0.1:8000/openapi.json).

`POST /api/v1/auth/login` и `POST /api/v1/auth/register` выдают `access_token`. При использовании API напрямую передай его как `Authorization: Bearer <access_token>`. Сайт хранит токен в серверной PHP-сессии и отзывает его при выходе. После перехода с прежней PHP-аутентификации нужно войти заново.

Для изменения каталога нужна роль администратора. Свой комментарий может изменить или удалить автор, а модератор и администратор могут работать с любыми комментариями.

Ошибки используют общий JSON-формат. В ответе `422` поле `details` указывает расположение и код ошибки валидации.

```json
{"error":{"code":"validation_error","message":"Проверьте параметры запроса","details":[{"location":["query","per_page"],"code":"less_than_equal"}]}}
```

### Автопроверки API

Из корня проекта запусти тесты на Python 3.14 через uv. Они создают отдельную базу SQLite в памяти и вызывают приложение через ASGI.

```bash
PYTHONPATH=src uv run --directory backend --locked python -m unittest discover -s tests -v
```

Для разработки в PyCharm выбери интерпретатор `backend/.venv/bin/python` и отметь `backend/src` как Sources Root.

### Коллекция Postman

Импортируй [коллекцию практики №2](backend/postman/practice-02.postman_collection.json) и задай пароль трёх учебных аккаунтов в переменной окружения Postman `practice_password`. По умолчанию используются `user@example.com`, `moderator@example.com` и `admin@example.com`. На чистой базе зарегистрируй эти аккаунты на PHP-сайте с общим учебным паролем, затем назначь две роли в MySQL. Выполняй этот шаг на локальной учебной базе.

```bash
docker compose exec db sh -c 'exec mysql -u "$MYSQL_USER" -p"$MYSQL_PASSWORD" "$MYSQL_DATABASE"'
```

```sql
INSERT INTO user_roles (user_id, role)
SELECT id, 'moderator' FROM users WHERE email = 'moderator@example.com'
UNION ALL
SELECT id, 'admin' FROM users WHERE email = 'admin@example.com';
```

Через 60 секунд после последней попытки входа с текущего IP запусти всю коллекцию через **Run collection**. Для другого порта измени `base_url`. Коллекция проверяет лимит входа, создаёт и удаляет собственные фильм и комментарий, затем отзывает три полученных токена.

## Проверка PHP

Образ сайта выполняет `composer install --no-dev`. Для установки зависимостей и запуска PHPUnit вне Docker нужны PHP 8.2+ и Composer.

```bash
composer --working-dir=frontend install
composer --working-dir=frontend test
```

## Что проверить

1. Открой каталог, введи «северный» в поиск и попробуй фильтр по жанру.
2. Открой «Северный сигнал» и запусти видео. Все четыре карточки используют собственные восьмисекундные демонстрационные ролики.
3. Нажми «Войдите» под видео, создай аккаунт и оставь комментарий. Обнови страницу и проверь, что комментарий сохранился.
4. Выйди из аккаунта и войди снова с теми же данными.
5. Открой [каталог по два фильма на страницу](http://127.0.0.1:8080/?per_page=2#catalog). Ссылки «Назад» и «Далее» сохраняют выбранный жанр и поисковый запрос.

## Остановка и диагностика

```bash
docker compose logs app backend db
docker compose down
```

`docker compose down` останавливает сайт и сохраняет базу в томе `cinema-data`. Для продолжения работы снова выполни `docker compose up -d`.
