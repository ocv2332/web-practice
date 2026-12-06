<?php

declare(strict_types=1);

namespace Cinema\Infrastructure;

final readonly class Response
{
    private function __construct(
        public string $page,
        public array $data,
        public int $status,
        public ?string $location = null,
    ) {
    }

    public static function page(string $page, array $data = [], int $status = 200): self
    {
        return new self($page, $data, $status);
    }

    public static function redirect(string $location): self
    {
        return new self('', [], 303, $location);
    }
}
