SELECT 'Q1. Просмотры пользователя за неделю' AS query_name;
EXPLAIN
SELECT movie_id, watched_at
FROM watch_history
WHERE user_id = 5
  AND watched_at >= '2026-01-15'
  AND watched_at < '2026-01-22'
ORDER BY watched_at DESC
LIMIT 20;

SELECT 'Q2. Просмотры фильма за неделю' AS query_name;
EXPLAIN
SELECT user_id, watched_at
FROM watch_history
WHERE movie_id = 6
  AND watched_at >= '2026-01-15'
  AND watched_at < '2026-01-22'
ORDER BY watched_at DESC
LIMIT 20;

SELECT 'Q3. Число просмотров по фильмам за сутки' AS query_name;
EXPLAIN
SELECT movie_id, COUNT(*) AS view_count
FROM watch_history
WHERE watched_at >= '2026-01-15'
  AND watched_at < '2026-01-16'
GROUP BY movie_id;
