#!/bin/sh
set -eu

cd "$(dirname "$0")/.."
docker info --format "{{.ServerVersion}}" > /dev/null

# Always use separate Compose resources and a separate database for acceptance tests.
export CINEMA_DB_NAME=cinema_test
CINEMA_DB_PASSWORD=$(openssl rand -hex 24)
CINEMA_DB_ROOT_PASSWORD=$(openssl rand -hex 24)
export CINEMA_DB_PASSWORD CINEMA_DB_ROOT_PASSWORD

project_dir=$(mktemp -d "${TMPDIR:-/tmp}/practice05.XXXXXXXX")
project="practice-05-test-$(basename "$project_dir" | tr '[:upper:]' '[:lower:]' | tr . -)"

export CINEMA_PORT="${PRACTICE05_TEST_WEB_PORT:-18080}"
export CINEMA_API_PORT="${PRACTICE05_TEST_API_PORT:-18000}"

compose() {
  docker compose --project-name "$project" "$@"
}

cleanup() {
  status=$?
  trap - EXIT
  if [ "$status" -ne 0 ]; then
    compose ps -a >&2 || true
  fi
  compose down --volumes --remove-orphans >&2 || {
    printf '%s\n' "Не удалось удалить тестовый проект $project." >&2
    if [ "$status" -eq 0 ]; then
      status=1
    fi
  }
  rmdir "$project_dir"
  exit "$status"
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

printf '%s\n' "Тестовый проект: $project"
compose config --quiet
compose up -d --build --wait --wait-timeout 180
compose ps -a
compose run --build --rm -T phpunit

movie_id=$(
  compose exec -T db sh -ec '
    export MYSQL_PWD="$MYSQL_PASSWORD"
    exec mysql --user="$MYSQL_USER" --database="$MYSQL_DATABASE" --batch --skip-column-names
  ' <<'SQL'
INSERT INTO movies (title, genre, release_year, duration_seconds, description, artwork)
VALUES ('Practice05 volume check', 'Драма', 2026, 8, 'Проверка тома MySQL', 'practice05-volume-check');
SELECT LAST_INSERT_ID();
SQL
)
case "$movie_id" in
  ''|*[!0-9]*)
    printf '%s\n' "Не удалось получить ID тестового фильма." >&2
    exit 1
    ;;
esac

verify_record() {
  compose exec -T web sh -ec '
    result=$(wget -qO- "http://127.0.0.1/?page=movie&id=$1")
    printf "%s\n" "$result" | grep -q "Practice05 volume check"
  ' sh "$movie_id"
}

verify_record
printf '%s\n' "Запись доступна через сайт до остановки."
compose down
compose up -d --wait --wait-timeout 180
verify_record
printf '%s\n' "Запись доступна через сайт после повторного запуска."
