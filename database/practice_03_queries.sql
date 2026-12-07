-- 1. Фильмы со списком жанров.
SELECT
    m.id,
    m.title,
    GROUP_CONCAT(g.name ORDER BY g.name SEPARATOR ', ') AS genres
FROM movies AS m
LEFT JOIN movie_genres AS mg ON mg.movie_id = m.id
LEFT JOIN genres AS g ON g.id = mg.genre_id
GROUP BY m.id, m.title
ORDER BY m.id;

-- 2. Средняя оценка и число голосов по каждому фильму.
SELECT
    m.id,
    m.title,
    ROUND(AVG(r.score), 2) AS average_rating,
    COUNT(r.user_id) AS vote_count
FROM movies AS m
LEFT JOIN ratings AS r ON r.movie_id = m.id
GROUP BY m.id, m.title
ORDER BY m.id;

-- 3. Топ-10 фильмов с минимум двумя голосами.
SET @min_votes = 2;

SELECT
    m.id,
    m.title,
    ROUND(AVG(r.score), 2) AS average_rating,
    COUNT(*) AS vote_count
FROM movies AS m
JOIN ratings AS r ON r.movie_id = m.id
GROUP BY m.id, m.title
HAVING COUNT(*) >= @min_votes
ORDER BY AVG(r.score) DESC, vote_count DESC, m.id ASC
LIMIT 10;

-- 4. Активность пользователей по просмотрам, комментариям и оценкам.
WITH view_counts AS (
    SELECT user_id, COUNT(*) AS total, MAX(watched_at) AS last_watched_at
    FROM watch_history
    GROUP BY user_id
),
comment_counts AS (
    SELECT user_id, COUNT(*) AS total
    FROM comments
    GROUP BY user_id
),
rating_counts AS (
    SELECT user_id, COUNT(*) AS total
    FROM ratings
    GROUP BY user_id
)
SELECT
    u.id,
    u.name,
    COALESCE(v.total, 0) AS view_count,
    COALESCE(c.total, 0) AS comment_count,
    COALESCE(r.total, 0) AS rating_count,
    v.last_watched_at
FROM users AS u
LEFT JOIN view_counts AS v ON v.user_id = u.id
LEFT JOIN comment_counts AS c ON c.user_id = u.id
LEFT JOIN rating_counts AS r ON r.user_id = u.id
ORDER BY view_count DESC, comment_count DESC, u.id ASC;

-- 5. Фильмы без комментариев.
SELECT m.id, m.title
FROM movies AS m
WHERE NOT EXISTS (
    SELECT 1
    FROM comments AS c
    WHERE c.movie_id = m.id
)
ORDER BY m.id;
