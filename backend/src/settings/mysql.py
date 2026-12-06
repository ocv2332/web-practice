from os import environ

from sqlalchemy.engine import URL


def get_mysql_url() -> URL:
    return URL.create(
        "mysql+aiomysql",
        username=environ["DB_USER"],
        password=environ["DB_PASSWORD"],
        host=environ["DB_HOST"],
        port=int(environ.get("DB_PORT", "3306")),
        database=environ["DB_NAME"],
        query={"charset": "utf8mb4"},
    )
