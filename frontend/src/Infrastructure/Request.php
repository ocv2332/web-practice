<?php

declare(strict_types=1);

namespace Cinema\Infrastructure;

final readonly class Request
{
    public function __construct(
        private array $query,
        private array $form,
        private string $method,
    ) {
    }

    public static function fromGlobals(): self
    {
        return new self($_GET, $_POST, $_SERVER['REQUEST_METHOD'] ?? 'GET');
    }

    public function query(string $key, string $default = ''): string
    {
        $value = $this->query[$key] ?? $default;

        return is_string($value) ? $value : '';
    }

    public function form(string $key): string
    {
        $value = $this->form[$key] ?? '';

        return is_string($value) ? $value : '';
    }

    public function isPost(): bool
    {
        return $this->method === 'POST';
    }

    public function returnFilm(): int
    {
        return filter_var($this->query('film'), FILTER_VALIDATE_INT, ['options' => ['min_range' => 1]]) ?: 0;
    }
}
