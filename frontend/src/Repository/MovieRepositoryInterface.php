<?php

declare(strict_types=1);

namespace Cinema\Repository;

use Cinema\Domain\Pagination;

interface MovieRepositoryInterface
{
    /** @return list<string> */
    public function genres(): array;

    /** @return array{id: int, title: string, genre: string, release_year: int, duration_seconds: int, description: string, artwork: string}|null */
    public function findById(int $id): ?array;

    /** @return list<array{id: int, title: string, genre: string, release_year: int, duration_seconds: int, description: string, artwork: string}> */
    public function search(string $query, string $genre, Pagination $pagination): array;

    public function count(string $query, string $genre): int;
}
