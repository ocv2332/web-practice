FROM python:3.14.6-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PYTHONPATH=/app/src
ENV UV_PROJECT_ENVIRONMENT=/opt/venv UV_LINK_MODE=copy
COPY --from=ghcr.io/astral-sh/uv:0.11.25 /uv /usr/local/bin/uv
WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev --no-install-project --no-python-downloads
COPY main.py ./
COPY src/ src/

RUN groupadd --gid 10001 webuser \
    && useradd --no-log-init --uid 10001 --gid webuser \
        --no-create-home --shell /usr/sbin/nologin webuser

RUN install -d -m 0700 -o webuser -g webuser /app/var/posters
USER webuser:webuser
EXPOSE 8000
CMD ["/opt/venv/bin/python", "-m", "uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
