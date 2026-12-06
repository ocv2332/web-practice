# Кинозал

Учебный киносайт с интерфейсом на PHP и отдельным REST API на FastAPI.

| Папка | Содержимое |
| --- | --- |
| `frontend/` | Сайт на PHP 8.4, шаблоны, статика, Composer и тесты первой практики. Текущий сайт подключается к MySQL через PDO. |
| `backend/` | API на Python 3.14 и FastAPI. Маршруты предметных модулей находятся в `src/modules/` и подключаются в `main.py`. Подключение к MySQL, сессия SQLAlchemy и Unit of Work находятся в `src/infrastructure/database/connections/`. |
| `database/` | Инициализация MySQL 8.4 и демонстрационные данные. |

## Запуск

Открой Docker Desktop и выполни в корне проекта:

```bash
docker compose up -d --build
docker compose ps
```

Открой [Кинозал](http://127.0.0.1:8080) и [документацию FastAPI](http://127.0.0.1:8000/docs). При первом запуске MySQL создаст таблицы и загрузит четыре фильма из `database/init.sql`.

Если порт занят, скопируй `.env.example` в `.env` и укажи свободные `CINEMA_PORT` и `CINEMA_API_PORT`. Значения паролей по умолчанию предназначены для запуска на своём компьютере.

## Проверка FastAPI

Первый маршрут проверяет, что API отвечает. Каталог, учётные записи и комментарии сейчас обслуживает PHP-сайт.

```bash
curl http://127.0.0.1:8000/api/v1/health
```

Ожидаемый ответ — `{"status":"ok"}`. Для локального запуска FastAPI с Python 3.14 и uv выполни:

```bash
uv run --directory backend --locked python -m uvicorn --app-dir src main:app --reload
```

Для разработки в PyCharm выбери интерпретатор `backend/.venv/bin/python` и отметь `backend/src` как Sources Root.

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
