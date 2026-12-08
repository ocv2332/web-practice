FROM composer:2.8.12 AS composer

FROM php:8.4.28-fpm-bookworm AS php-base
RUN docker-php-ext-install pdo_mysql
WORKDIR /app

FROM php-base AS composer-base
RUN apt-get update \
    && apt-get install -y --no-install-recommends unzip \
    && rm -rf /var/lib/apt/lists/*
COPY --from=composer /usr/bin/composer /usr/bin/composer
ENV COMPOSER_ALLOW_SUPERUSER=1
COPY composer.json composer.lock ./

FROM composer-base AS production-deps
RUN composer install --no-dev --no-interaction --prefer-dist --no-progress

FROM composer-base AS test
RUN composer install --no-interaction --prefer-dist --no-progress
COPY src/ src/
COPY phpunit.xml ./
COPY tests/ tests/
USER www-data
CMD ["vendor/bin/phpunit", "--do-not-cache-result"]

FROM nginx:1.28.0-alpine AS web
COPY docker/nginx.conf /etc/nginx/conf.d/default.conf
COPY public/ /app/public/

FROM php-base AS app
COPY --from=production-deps /app/vendor/ vendor/
COPY bootstrap.php ./
COPY src/ src/
COPY templates/ templates/
COPY public/ public/
