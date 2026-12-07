<?php

declare(strict_types=1);

$escape = static fn (string $value): string => htmlspecialchars($value, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8');
$movieUrl = static fn (int $id): string => '/?page=movie&id=' . $id;
$movieMedia = static function (string $artwork, string $extension): ?string {
    if (!preg_match('/\A[a-z0-9][a-z0-9_-]*\z/', $artwork)) {
        return null;
    }

    $path = '/media/' . $artwork . '.' . $extension;

    return is_file(__DIR__ . '/../public' . $path) ? $path : null;
};
$catalogUrl = static function (string $query, string $genre, int $page, int $size): string {
    $filters = array_filter([
        'q' => $query,
        'genre' => $genre,
        'p' => $page === 1 ? '' : (string) $page,
        'per_page' => $size === 12 ? '' : (string) $size,
    ], static fn (string $value): bool => $value !== '');

    return '/' . ($filters === [] ? '' : '?' . http_build_query($filters)) . '#catalog';
};
?>
<!doctype html>
<html lang="ru">
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <meta name="theme-color" content="#f5f4ed">
    <title><?= $escape($pageTitle) ?><?= $pageTitle === 'Кинозал' ? '' : ' — Кинозал' ?></title>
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
                <span class="account-name"><?= $escape($account) ?></span>
                <form method="post" action="/?page=logout">
                    <input type="hidden" name="csrf" value="<?= $escape($csrf) ?>">
                    <button class="outline" type="submit">Выйти</button>
                </form>
            <?php else: ?>
                <a class="outline" href="/?page=login<?= $escape($authSuffix) ?>">Войти</a>
            <?php endif; ?>
        </nav>
    </div>
</header>

<main class="shell" id="content">
<?php if ($page === 'catalog'): ?>
    <?php if ($featured): ?>
    <?php
    $featuredPoster = $movieMedia($featured['artwork'], 'jpg');
    $featuredVideo = $movieMedia($featured['artwork'], 'mp4');
    ?>
    <section class="feature" aria-labelledby="feature-title">
        <?php if ($featuredPoster !== null): ?>
            <img class="feature-image" src="<?= $escape($featuredPoster) ?>" alt="">
        <?php endif; ?>
        <div class="feature-copy">
            <p class="meta"><span><?= $escape($featured['genre']) ?></span><span><?= (int) $featured['release_year'] ?></span></p>
            <h1 id="feature-title"><?= $escape($featured['title']) ?></h1>
            <p><?= $escape($featured['description']) ?></p>
            <a class="button button-light" href="<?= $escape($movieUrl((int) $featured['id'])) ?>#player">
                <?php if ($featuredVideo !== null): ?>
                    <span class="play-icon" aria-hidden="true"></span> Смотреть
                <?php else: ?>
                    Открыть фильм
                <?php endif; ?>
            </a>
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
                <?php if ($genre !== ''): ?><input type="hidden" name="genre" value="<?= $escape($genre) ?>"><?php endif; ?>
                <?php if ($pagination->perPage !== 12): ?><input type="hidden" name="per_page" value="<?= $pagination->perPage ?>"><?php endif; ?>
                <label class="sr-only" for="search">Название фильма</label>
                <input id="search" type="search" name="q" value="<?= $escape($query) ?>" maxlength="100" placeholder="Название фильма">
                <button type="submit">Найти</button>
            </form>
        </div>
        <nav class="genres" aria-label="Жанры">
            <?php foreach (array_merge([''], $genres) as $option): ?>
                <a href="<?= $escape($catalogUrl($query, $option, 1, $pagination->perPage)) ?>"<?= $genre === $option ? ' aria-current="true"' : '' ?>><?= $escape($option ?: 'Все фильмы') ?></a>
            <?php endforeach; ?>
        </nav>
        <?php if ($movies === []): ?>
            <div class="empty"><p>По этому запросу ничего не нашлось.</p><a href="/#catalog">Сбросить фильтры</a></div>
        <?php else: ?>
            <div class="film-grid">
                <?php foreach ($movies as $film): ?>
                    <?php $poster = $movieMedia($film['artwork'], 'jpg'); ?>
                    <article class="film-card">
                        <a href="<?= $escape($movieUrl((int) $film['id'])) ?>">
                            <?php if ($poster !== null): ?>
                                <img src="<?= $escape($poster) ?>" alt="" width="764" height="508">
                            <?php else: ?>
                                <span class="film-placeholder" aria-hidden="true"></span>
                            <?php endif; ?>
                            <h3><?= $escape($film['title']) ?></h3>
                        </a>
                        <p class="meta"><span><?= $escape($film['genre']) ?></span><span><?= (int) $film['release_year'] ?></span></p>
                    </article>
                <?php endforeach; ?>
            </div>
        <?php endif; ?>
        <?php if ($lastPage > 1 || $pagination->page > 1): ?>
            <nav class="genres pagination" aria-label="Страницы каталога">
                <?php if ($pagination->page > 1): ?>
                    <a href="<?= $escape($catalogUrl($query, $genre, min($pagination->page - 1, $lastPage), $pagination->perPage)) ?>">Назад</a>
                <?php endif; ?>
                <?php if ($pagination->page <= $lastPage): ?>
                    <span>Страница <?= $pagination->page ?> из <?= $lastPage ?></span>
                <?php endif; ?>
                <?php if ($pagination->page < $lastPage): ?>
                    <a href="<?= $escape($catalogUrl($query, $genre, $pagination->page + 1, $pagination->perPage)) ?>">Далее</a>
                <?php endif; ?>
            </nav>
        <?php endif; ?>
    </section>
<?php elseif ($page === 'movie'): ?>
    <?php
    $video = $movieMedia($movie['artwork'], 'mp4');
    $poster = $movieMedia($movie['artwork'], 'jpg');
    ?>
    <article class="film-detail">
        <a class="back-link" href="/#catalog">← Каталог</a>
        <p class="meta"><span><?= $escape($movie['genre']) ?></span><span><?= (int) $movie['release_year'] ?></span><span><?= (int) $movie['duration_seconds'] ?> сек.</span></p>
        <h1><?= $escape($movie['title']) ?></h1>
        <p class="film-description"><?= $escape($movie['description']) ?></p>
        <?php if ($video !== null): ?>
            <video id="player" controls playsinline preload="metadata"<?= $poster === null ? '' : ' poster="' . $escape($poster) . '"' ?> aria-label="<?= $escape($movie['title']) ?>">
                <source src="<?= $escape($video) ?>" type="video/mp4">
                <a href="<?= $escape($video) ?>">Скачать видео</a>
            </video>
            <p class="video-note">Демонстрационный ролик</p>
        <?php else: ?>
            <p class="video-note" id="player">Видео пока недоступно.</p>
        <?php endif; ?>
    </article>
    <section class="comments" id="comments" aria-labelledby="comments-title">
        <h2 id="comments-title">Комментарии <span><?= count($comments) ?></span></h2>
        <?php if ($notice !== ''): ?><p class="success" role="status"><?= $escape($notice) ?></p><?php endif; ?>
        <?php if ($error !== ''): ?><p class="form-error" role="alert"><?= $escape($error) ?></p><?php endif; ?>
        <?php if ($account !== ''): ?>
            <form class="comment-form" method="post" action="<?= $escape($movieUrl((int) $movie['id'])) ?>#comments">
                <input type="hidden" name="csrf" value="<?= $escape($csrf) ?>">
                <label for="comment">Ваш комментарий</label>
                <textarea id="comment" name="comment" rows="3" maxlength="1000" required><?= $escape($comment) ?></textarea>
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
                    <p class="comment-byline"><strong><?= $escape($item['name']) ?></strong>
                        <time datetime="<?= $escape(str_replace(' ', 'T', $item['created_at'])) ?>"><?= $escape((new DateTimeImmutable($item['created_at']))->format('d.m.Y H:i')) ?></time>
                    </p>
                    <p class="comment-body"><?= $escape($item['body']) ?></p>
                </li>
                <?php endforeach; ?>
            </ul>
        <?php endif; ?>
    </section>
<?php elseif ($page === 'login' || $page === 'register'): ?>
    <section class="form-page">
        <h1><?= $registering ? 'Регистрация' : 'Вход' ?></h1>
        <?php if ($error !== ''): ?><p class="form-error" role="alert"><?= $escape($error) ?></p><?php endif; ?>
        <form class="account-form" method="post" action="/?page=<?= $escape($page . $authSuffix) ?>">
            <input type="hidden" name="csrf" value="<?= $escape($csrf) ?>">
            <?php if ($registering): ?>
                <label for="name">Имя</label>
                <input id="name" name="name" value="<?= $escape($name) ?>" minlength="2" maxlength="40" autocomplete="nickname" required>
            <?php endif; ?>
            <label for="email">Электронная почта</label>
            <input id="email" type="email" name="email" value="<?= $escape($email) ?>" maxlength="254" autocomplete="email" required>
            <label for="password">Пароль</label>
            <input id="password" type="password" name="password" autocomplete="<?= $registering ? 'new-password' : 'current-password' ?>" <?= $registering ? 'minlength="8"' : '' ?> maxlength="72" required>
            <button type="submit" class="button"><?= $registering ? 'Создать аккаунт' : 'Войти' ?></button>
        </form>
        <p class="form-switch">
            <?php if ($registering): ?>
                Уже есть аккаунт? <a href="/?page=login<?= $escape($authSuffix) ?>">Войти</a>
            <?php else: ?>
                Впервые в «Кинозале»? <a href="/?page=register<?= $escape($authSuffix) ?>">Создать аккаунт</a>
            <?php endif; ?>
        </p>
    </section>
<?php else: ?>
    <section class="form-page">
        <h1><?= $status === 404 ? 'Страница не найдена' : 'Не удалось открыть страницу' ?></h1>
        <p><?= $escape($error) ?></p>
        <a class="button" href="/">Вернуться в каталог</a>
    </section>
<?php endif; ?>
</main>
<footer class="site-footer"><div class="shell"><a class="brand" href="/">Кинозал<span aria-hidden="true"></span></a><span>Учебная коллекция коротких видео</span></div></footer>
</body>
</html>
