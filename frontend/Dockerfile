FROM php:8.4-cli

RUN docker-php-ext-install pdo_mysql
COPY --from=composer:2 /usr/bin/composer /usr/bin/composer
WORKDIR /app
COPY --chown=www-data:www-data composer.* ./
COPY --chown=www-data:www-data bootstrap.php ./
COPY --chown=www-data:www-data src/ src/
COPY --chown=www-data:www-data templates/ templates/
COPY --chown=www-data:www-data public/ public/
RUN chown www-data:www-data /app
USER www-data
RUN composer install --no-dev --no-interaction --prefer-dist
EXPOSE 8080
CMD ["php", "-S", "0.0.0.0:8080", "-t", "public"]
