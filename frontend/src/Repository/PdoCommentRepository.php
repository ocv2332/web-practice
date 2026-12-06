<?php

declare(strict_types=1);

namespace Cinema\Repository;

use Cinema\Infrastructure\Connection;

final readonly class PdoCommentRepository
{
    public function __construct(private Connection $connection)
    {
    }

    public function listForMovie(int $movieId): array
    {
        $statement = $this->connection->pdo()->prepare(
            'SELECT comments.body, comments.created_at, users.name
             FROM comments INNER JOIN users ON users.id = comments.user_id
             WHERE comments.movie_id = ? ORDER BY comments.id DESC',
        );
        $statement->execute([$movieId]);

        return $statement->fetchAll();
    }

    public function add(int $movieId, int $userId, string $body): void
    {
        $statement = $this->connection->pdo()->prepare('INSERT INTO comments (movie_id, user_id, body) VALUES (?, ?, ?)');
        $statement->execute([$movieId, $userId, $body]);
    }
}
