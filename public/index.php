<?php

declare(strict_types=1);

session_start([
    'use_strict_mode' => true,
    'cookie_httponly' => true,
    'cookie_samesite' => 'Lax',
    'cookie_secure' => !empty($_SERVER['HTTPS']) && $_SERVER['HTTPS'] !== 'off',
]);

function h(string $value): string
{
    return htmlspecialchars($value, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8');
}

function input(array $values, string $key): string
{
    return is_string($values[$key] ?? null) ? $values[$key] : '';
}

function movieUrl(int $id): string
{
    return '/?page=movie&id=' . $id;
}

function redirect(string $url): never
{
    header('Location: ' . $url, true, 303);
    exit;
}

$page = input($_GET, 'page') ?: 'catalog';
$target = filter_var(input($_GET, 'film'), FILTER_VALIDATE_INT, ['options' => ['min_range' => 1]]);
$authSuffix = $target ? '&film=' . $target : '';
$notice = $_SESSION['notice'] ?? '';
unset($_SESSION['notice']);
$_SESSION['csrf'] ??= bin2hex(random_bytes(32));
$csrf = $_SESSION['csrf'];
$isPost = $_SERVER['REQUEST_METHOD'] === 'POST';
$error = $name = $email = $comment = '';
$movie = null;
$movies = $comments = $genres = [];
$query = $genre = '';

try {
    if ($isPost && !hash_equals($csrf, input($_POST, 'csrf'))) {
        http_response_code(403);
        $page = 'error';
        $error = 'Обновите страницу и отправьте форму ещё раз.';
    } elseif ($isPost && $page === 'logout') {
        $_SESSION = [];
        session_regenerate_id(true);
        redirect('/');
    } elseif (!in_array($page, ['catalog', 'movie', 'login', 'register'], true)) {
        http_response_code(404);
        $page = 'error';
        $error = 'Страница не найдена.';
    } elseif ($page === 'catalog' || $page === 'movie' || $isPost) {
        $host = getenv('DB_HOST') ?: '127.0.0.1';
        $port = getenv('DB_PORT') ?: '3306';
        $database = getenv('DB_NAME') ?: 'cinema';
        $pdo = new PDO(
            "mysql:host={$host};port={$port};dbname={$database};charset=utf8mb4",
            getenv('DB_USER') ?: 'cinema',
            getenv('DB_PASSWORD') ?: '',
            [
                PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION,
                PDO::ATTR_DEFAULT_FETCH_MODE => PDO::FETCH_ASSOC,
                PDO::ATTR_EMULATE_PREPARES => false,
            ],
        );

        if ($page === 'catalog') {
            $query = trim(input($_GET, 'q'));
            if (!preg_match('/\A.{0,100}\z/us', $query)) {
                $query = '';
            }
            $genres = $pdo->query('SELECT DISTINCT genre FROM movies ORDER BY genre')->fetchAll(PDO::FETCH_COLUMN);
            $requestedGenre = input($_GET, 'genre');
            $genre = in_array($requestedGenre, $genres, true) ? $requestedGenre : '';
            $statement = $pdo->prepare(
                'SELECT * FROM movies WHERE LOCATE(:query, title) > 0
                 AND (:genre_filter = \'\' OR genre = :genre) ORDER BY id',
            );
            $statement->execute(['query' => $query, 'genre_filter' => $genre, 'genre' => $genre]);
            $movies = $statement->fetchAll();
        } elseif ($page === 'movie') {
            $id = filter_var(input($_GET, 'id'), FILTER_VALIDATE_INT, ['options' => ['min_range' => 1]]);
            $statement = $pdo->prepare('SELECT * FROM movies WHERE id = ?');
            $statement->execute([$id ?: 0]);
            $movie = $statement->fetch();
            if (!$movie) {
                http_response_code(404);
                $page = 'error';
                $error = 'Фильм не найден.';
            } else {
                if ($isPost) {
                    if (!isset($_SESSION['user_id'])) {
                        redirect('/?page=login&film=' . $id);
                    }
                    $comment = trim(input($_POST, 'comment'));
                    if (!preg_match('/\A.{1,1000}\z/us', $comment)) {
                        $error = 'Введите от 1 до 1000 символов.';
                    } else {
                        $statement = $pdo->prepare('INSERT INTO comments (movie_id, user_id, body) VALUES (?, ?, ?)');
                        $statement->execute([$id, $_SESSION['user_id'], $comment]);
                        $_SESSION['notice'] = 'Комментарий опубликован.';
                        redirect(movieUrl($id) . '#comments');
                    }
                }
                $statement = $pdo->prepare(
                    'SELECT comments.body, comments.created_at, users.name
                     FROM comments INNER JOIN users ON users.id = comments.user_id
                     WHERE comments.movie_id = ? ORDER BY comments.id DESC',
                );
                $statement->execute([$id]);
                $comments = $statement->fetchAll();
            }
        } elseif ($isPost) {
            $name = trim(input($_POST, 'name'));
            $email = strtolower(trim(input($_POST, 'email')));
            $password = input($_POST, 'password');
            if (strlen($email) > 254 || !filter_var($email, FILTER_VALIDATE_EMAIL)) {
                $error = 'Укажите действительный адрес электронной почты.';
            } elseif (strlen($password) > 72 || str_contains($password, "\0")) {
                $error = 'Используйте пароль длиной до 72 байт.';
            } elseif ($page === 'register') {
                if (!preg_match('/\A.{2,40}\z/u', $name)) {
                    $error = 'Введите имя длиной от 2 до 40 символов.';
                } elseif (!preg_match('/\A.{8,}\z/us', $password)) {
                    $error = 'Используйте пароль из 8 или более символов.';
                } else {
                    $statement = $pdo->prepare('INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)');
                    try {
                        $statement->execute([$name, $email, password_hash($password, PASSWORD_DEFAULT)]);
                        $user = ['id' => (int) $pdo->lastInsertId(), 'name' => $name];
                    } catch (PDOException $exception) {
                        if (($exception->errorInfo[1] ?? null) !== 1062) {
                            throw $exception;
                        }
                        $error = 'Этот email уже зарегистрирован. Войдите в аккаунт.';
                    }
                }
            } else {
                $statement = $pdo->prepare('SELECT id, name, password_hash FROM users WHERE email = ?');
                $statement->execute([$email]);
                $candidate = $statement->fetch();
                if ($candidate && password_verify($password, $candidate['password_hash'])) {
                    $user = $candidate;
                } else {
                    $error = 'Проверьте email и пароль.';
                }
            }

            if (isset($user)) {
                session_regenerate_id(true);
                $_SESSION = ['user_id' => $user['id'], 'name' => $user['name']];
                redirect($target ? movieUrl($target) . '#comments' : '/');
            }
        }
    }
} catch (PDOException $exception) {
    error_log('Cinema database error: ' . $exception->getCode());
    http_response_code(503);
    $page = 'error';
    $error = 'Сервис временно недоступен. Попробуйте открыть страницу чуть позже.';
}

$featured = $page === 'catalog' && $query === '' && $genre === '' ? ($movies[0] ?? null) : null;
$pageTitle = match ($page) {
    'movie' => $movie['title'],
    'login' => 'Вход',
    'register' => 'Регистрация',
    default => 'Кинозал',
};
$account = $_SESSION['name'] ?? '';
$registering = $page === 'register';
?>
<!doctype html>
<html lang="ru">
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <meta name="theme-color" content="#f5f4ed">
    <title><?= h($pageTitle) ?><?= $pageTitle === 'Кинозал' ? '' : ' — Кинозал' ?></title>
    <link rel="stylesheet" href="/style.css">
</head>
<body>
<a class="skip" href="#content">К содержимому</a>
<header class="site-header">
    <div class="shell header-inner">
        <a class="brand" href="/">Кинозал<span aria-hidden="true"></span></a>
        <nav class="navigation" aria-label="Основное меню">
            <a class="catalog-link" href="/#catalog">Каталог</a>
            <?php if ($account !== ''): ?>
                <span class="account-name"><?= h($account) ?></span>
                <form method="post" action="/?page=logout">
                    <input type="hidden" name="csrf" value="<?= h($csrf) ?>">
                    <button class="outline" type="submit">Выйти</button>
                </form>
            <?php else: ?>
                <a class="outline" href="/?page=login<?= h($authSuffix) ?>">Войти</a>
            <?php endif; ?>
        </nav>
    </div>
</header>

<main class="shell" id="content">
<?php if ($page === 'catalog'): ?>
    <?php if ($featured): ?>
    <section class="feature" aria-labelledby="feature-title">
        <img class="feature-image" src="/media/<?= h($featured['artwork']) ?>.jpg" alt="">
        <div class="feature-copy">
            <p class="meta"><span><?= h($featured['genre']) ?></span><span><?= (int) $featured['release_year'] ?></span></p>
            <h1 id="feature-title"><?= h($featured['title']) ?></h1>
            <p><?= h($featured['description']) ?></p>
            <a class="button button-light" href="<?= h(movieUrl((int) $featured['id'])) ?>#player"><span class="play-icon" aria-hidden="true"></span> Смотреть</a>
        </div>
    </section>
    <?php endif; ?>

    <section id="catalog" class="catalog" aria-labelledby="catalog-title">
        <div class="catalog-heading">
            <?php if ($featured): ?>
                <h2 id="catalog-title">Каталог</h2>
            <?php else: ?>
                <h1 id="catalog-title">Каталог</h1>
            <?php endif; ?>
            <form method="get" action="/#catalog" class="search" role="search">
                <?php if ($genre !== ''): ?><input type="hidden" name="genre" value="<?= h($genre) ?>"><?php endif; ?>
                <label class="sr-only" for="search">Название фильма</label>
                <input id="search" type="search" name="q" value="<?= h($query) ?>" maxlength="100" placeholder="Название фильма">
                <button type="submit">Найти</button>
            </form>
        </div>
        <nav class="genres" aria-label="Жанры">
            <?php foreach (array_merge([''], $genres) as $option): ?>
                <?php $filter = http_build_query(array_filter(['q' => $query, 'genre' => $option], static fn ($value) => $value !== '')); ?>
                <a href="<?= h($filter === '' ? '/' : '/?' . $filter) ?>#catalog"<?= $genre === $option ? ' aria-current="true"' : '' ?>><?= h($option ?: 'Все фильмы') ?></a>
            <?php endforeach; ?>
        </nav>
        <?php if ($movies === []): ?>
            <div class="empty"><p>По этому запросу ничего не нашлось.</p><a href="/#catalog">Сбросить фильтры</a></div>
        <?php else: ?>
            <div class="film-grid">
                <?php foreach ($movies as $film): ?>
                    <article class="film-card">
                        <a href="<?= h(movieUrl((int) $film['id'])) ?>">
                            <img src="/media/<?= h($film['artwork']) ?>.jpg" alt="" width="764" height="508">
                            <h3><?= h($film['title']) ?></h3>
                        </a>
                        <p class="meta"><span><?= h($film['genre']) ?></span><span><?= (int) $film['release_year'] ?></span></p>
                    </article>
                <?php endforeach; ?>
            </div>
        <?php endif; ?>
    </section>
<?php elseif ($page === 'movie'): ?>
    <article class="film-detail">
        <a class="back-link" href="/#catalog">← Каталог</a>
        <p class="meta"><span><?= h($movie['genre']) ?></span><span><?= (int) $movie['release_year'] ?></span><span><?= (int) $movie['duration_seconds'] ?> сек.</span></p>
        <h1><?= h($movie['title']) ?></h1>
        <p class="film-description"><?= h($movie['description']) ?></p>
        <video id="player" controls playsinline preload="metadata" poster="/media/<?= h($movie['artwork']) ?>.jpg" aria-label="<?= h($movie['title']) ?>">
            <source src="/media/<?= h($movie['artwork']) ?>.mp4" type="video/mp4">
            <a href="/media/<?= h($movie['artwork']) ?>.mp4">Скачать видео</a>
        </video>
        <p class="video-note">Демонстрационный ролик</p>
    </article>
    <section class="comments" id="comments" aria-labelledby="comments-title">
        <h2 id="comments-title">Комментарии <span><?= count($comments) ?></span></h2>
        <?php if ($notice !== ''): ?><p class="success" role="status"><?= h($notice) ?></p><?php endif; ?>
        <?php if ($error !== ''): ?><p class="form-error" role="alert"><?= h($error) ?></p><?php endif; ?>
        <?php if ($account !== ''): ?>
            <form class="comment-form" method="post" action="<?= h(movieUrl((int) $movie['id'])) ?>#comments">
                <input type="hidden" name="csrf" value="<?= h($csrf) ?>">
                <label for="comment">Ваш комментарий</label>
                <textarea id="comment" name="comment" rows="3" maxlength="1000" required><?= h($comment) ?></textarea>
                <button class="button" type="submit">Опубликовать</button>
            </form>
        <?php else: ?>
            <p><a href="/?page=login&amp;film=<?= (int) $movie['id'] ?>">Войдите</a>, чтобы оставить комментарий.</p>
        <?php endif; ?>
        <?php if ($comments === []): ?>
            <p class="muted">Комментариев пока нет.</p>
        <?php else: ?>
            <ul class="comment-list">
                <?php foreach ($comments as $item): ?>
                <li>
                    <p class="comment-byline"><strong><?= h($item['name']) ?></strong>
                        <time datetime="<?= h(str_replace(' ', 'T', $item['created_at'])) ?>"><?= h((new DateTimeImmutable($item['created_at']))->format('d.m.Y H:i')) ?></time>
                    </p>
                    <p class="comment-body"><?= h($item['body']) ?></p>
                </li>
                <?php endforeach; ?>
            </ul>
        <?php endif; ?>
    </section>
<?php elseif ($page === 'login' || $page === 'register'): ?>
    <section class="form-page">
        <h1><?= $registering ? 'Регистрация' : 'Вход' ?></h1>
        <?php if ($error !== ''): ?><p class="form-error" role="alert"><?= h($error) ?></p><?php endif; ?>
        <form class="account-form" method="post" action="/?page=<?= h($page . $authSuffix) ?>">
            <input type="hidden" name="csrf" value="<?= h($csrf) ?>">
            <?php if ($registering): ?>
                <label for="name">Имя</label>
                <input id="name" name="name" value="<?= h($name) ?>" minlength="2" maxlength="40" autocomplete="nickname" required>
            <?php endif; ?>
            <label for="email">Электронная почта</label>
            <input id="email" type="email" name="email" value="<?= h($email) ?>" maxlength="254" autocomplete="email" required>
            <label for="password">Пароль</label>
            <input id="password" type="password" name="password" autocomplete="<?= $registering ? 'new-password' : 'current-password' ?>" <?= $registering ? 'minlength="8"' : '' ?> maxlength="72" required>
            <button type="submit" class="button"><?= $registering ? 'Создать аккаунт' : 'Войти' ?></button>
        </form>
        <p class="form-switch">
            <?php if ($registering): ?>
                Уже есть аккаунт? <a href="/?page=login<?= h($authSuffix) ?>">Войти</a>
            <?php else: ?>
                Впервые в «Кинозале»? <a href="/?page=register<?= h($authSuffix) ?>">Создать аккаунт</a>
            <?php endif; ?>
        </p>
    </section>
<?php else: ?>
    <section class="form-page">
        <h1><?= http_response_code() === 404 ? 'Страница не найдена' : 'Не удалось открыть страницу' ?></h1>
        <p><?= h($error) ?></p>
        <a class="button" href="/">Вернуться в каталог</a>
    </section>
<?php endif; ?>
</main>
<footer class="site-footer"><div class="shell"><a class="brand" href="/">Кинозал<span aria-hidden="true"></span></a><span>Учебная коллекция коротких видео</span></div></footer>
</body>
</html>
