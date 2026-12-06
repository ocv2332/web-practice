SET NAMES utf8mb4;

CREATE TABLE movies (
    id INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    title VARCHAR(120) NOT NULL,
    genre VARCHAR(50) NOT NULL,
    release_year SMALLINT UNSIGNED NOT NULL,
    duration_seconds SMALLINT UNSIGNED NOT NULL,
    description TEXT NOT NULL,
    artwork VARCHAR(60) NOT NULL UNIQUE
) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

CREATE TABLE users (
    id INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(40) NOT NULL,
    email VARCHAR(254) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL
) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

CREATE TABLE comments (
    id INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    movie_id INT UNSIGNED NOT NULL,
    user_id INT UNSIGNED NOT NULL,
    body TEXT NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (movie_id) REFERENCES movies(id),
    FOREIGN KEY (user_id) REFERENCES users(id)
) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

INSERT INTO movies (title, genre, release_year, duration_seconds, description, artwork)
VALUES
    ('Северный сигнал', 'Фантастика', 2026, 8,
     'Радистка на полярной станции слышит в эфире голос, которого там быть не должно. До рассвета ей предстоит найти источник сигнала.',
     'north'),
    ('Последний рейс', 'Драма', 2026, 8,
     'Ночной поезд задерживается, и случайная встреча на пустом перроне меняет планы двух незнакомцев.',
     'train'),
    ('По ту сторону прилива', 'Приключения', 2026, 8,
     'Старый рыбак выходит в море за час до отлива. У скал он замечает проход, которого прежде не было на карте.',
     'tide'),
    ('Тихая оранжерея', 'Детектив', 2026, 8,
     'Ботаник возвращается в заброшенную оранжерею и обнаруживает свежую запись в журнале, закрытом десять лет назад.',
     'glasshouse');
