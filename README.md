# Кинозал

Учебный киносайт с интерфейсом на PHP и отдельным REST API на FastAPI.

| Папка | Содержимое |
| --- | --- |
| `frontend/` | Сайт на PHP 8.4, шаблоны, статика и PHPUnit. PHP получает данные каталога и комментариев и выполняет вход и регистрацию через FastAPI. |
| `backend/` | API на Python 3.14 и FastAPI. Маршруты предметных модулей находятся в `src/modules/` и подключаются в `main.py`. Подключение к MySQL, сессия SQLAlchemy и Unit of Work находятся в `src/infrastructure/database/connections/`. |
| `database/` | Инициализация MySQL 8.4 и демонстрационные данные. |

## Запуск через Docker Compose

Для локального запуска нужны Docker Desktop или Docker Engine с Compose v2.
Скопируй `.env.example` в `.env` и замени оба пароля на свои. `.env` игнорируется Git.
При занятом порте укажи свободные значения `CINEMA_PORT` и `CINEMA_API_PORT`.

```bash
cp -n .env.example .env
docker compose config --quiet
docker compose up -d --build --wait --wait-timeout 180
docker compose ps -a
```

По умолчанию сайт доступен по адресу [127.0.0.1:8080](http://127.0.0.1:8080),
документация FastAPI — [127.0.0.1:8000/docs](http://127.0.0.1:8000/docs).
`web`, `app`, `backend` и `db` должны быть в состоянии `healthy`.
Сервис `migrate` должен завершиться с кодом `0`.

| Сервис | Назначение |
| --- | --- |
| `web` | Nginx отдаёт статику из `frontend/public` и передаёт запросы к `index.php` в PHP-FPM. |
| `app` | PHP-FPM рендерит сайт. Каталог, комментарии и авторизация используют FastAPI по `http://backend:8000`. |
| `backend` | Python FastAPI выполняет операции с данными и проверяет права доступа. |
| `migrate` | Alembic применяет миграции после готовности MySQL. FastAPI запускается после завершения миграций. |
| `db` | MySQL хранит данные в томе `cinema-data`. Порт БД доступен внутри Docker-сети. |
| `phpunit` | Образ для модульных и HTTP-тестов. Сервис включается при запуске тестов. |

Nginx и FastAPI публикуют порты на loopback. PHP-FPM и MySQL доступны через
внутреннюю сеть Compose. Постеры сохраняются в отдельном томе `cinema-posters`.

### Миграции и данные

Пустой том MySQL запускает `database/init.sql`, который создаёт базовые таблицы
и добавляет четыре фильма. Затем `migrate` выполняет `alembic upgrade head`.
При необходимости миграции и учебный набор практики №3 можно запустить вручную:

```bash
docker compose run --rm migrate
docker compose exec -T backend /opt/venv/bin/python -m seed_practice_03
```

Скрипт наполнения проверяет существующие записи, поэтому его можно повторить
на той же учебной базе. У пользователя MySQL и имени БД существующего тома
должны быть те же значения, с которыми этот том инициализировали.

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

## Приёмка практики №5

```bash
./scripts/verify-practice-05.sh
```

Скрипт проверяет конфигурацию, собирает и запускает отдельный проект Compose
с БД `cinema_test`, временными паролями и отдельными томами. В контейнере
PHPUnit проверяет каталог, отказ гостю, запрет менять или удалять чужой
комментарий и ответы `404` на служебные пути. Затем скрипт создаёт тестовый
фильм, выполняет `down` и повторный `up` и проверяет фильм через сайт. В конце
скрипт удаляет ресурсы своего тестового проекта.

Для сценария нужен `openssl`. Тестовые порты по умолчанию — 18080 и 18000.
При необходимости укажи другие свободные порты:

```bash
PRACTICE05_TEST_WEB_PORT=28080 PRACTICE05_TEST_API_PORT=28000 ./scripts/verify-practice-05.sh
```

Локальные модульные тесты PHP:

```bash
composer --working-dir=frontend install
composer --working-dir=frontend test
```

Для запуска HTTP-тестов нужен стенд. Локальный PHPUnit пропускает их, если
`CINEMA_TEST_WEB_URL` и `CINEMA_TEST_API_URL` не заданы.

Отчёт по выполненным проверкам находится в [docs/practice-05/results.md](docs/practice-05/results.md).

## Что проверить

1. Открой каталог, введи «северный» в поиск и попробуй фильтр по жанру.
2. Открой «Северный сигнал» и запусти видео. Все четыре карточки используют собственные восьмисекундные демонстрационные ролики.
3. Нажми «Войдите» под видео, создай аккаунт и оставь комментарий. Обнови страницу и проверь, что комментарий сохранился.
4. Выйди из аккаунта и войди снова с теми же данными.
5. Открой [каталог по два фильма на страницу](http://127.0.0.1:8080/?per_page=2#catalog). Ссылки «Назад» и «Далее» сохраняют выбранный жанр и поисковый запрос.

## Остановка и диагностика

```bash
docker compose ps -a
docker compose logs --tail=100 web app backend migrate db
docker compose down
```

Обычная остановка сохраняет тома MySQL и постеров. Повторный запуск
`docker compose up -d --wait` использует существующие тома.
