<?php

declare(strict_types=1);

namespace Cinema\Domain;

use InvalidArgumentException;

final readonly class Pagination
{
    public function __construct(public int $page = 1, public int $perPage = 12)
    {
        if ($page < 1 || $perPage < 1 || $perPage > 50 || $page - 1 > intdiv(PHP_INT_MAX, $perPage)) {
            throw new InvalidArgumentException('Укажите номер страницы от 1 и размер страницы от 1 до 50.');
        }
    }

    public function offset(): int
    {
        return ($this->page - 1) * $this->perPage;
    }
}
