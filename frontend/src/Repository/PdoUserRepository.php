<?php

declare(strict_types=1);

namespace Cinema\Repository;

use Cinema\Infrastructure\Connection;
use PDOException;

final readonly class PdoUserRepository
{
    public function __construct(private Connection $connection)
    {
    }

    public function findByEmail(string $email): ?array
    {
        $statement = $this->connection->pdo()->prepare('SELECT id, name, password_hash FROM users WHERE email = ?');
        $statement->execute([$email]);
        $user = $statement->fetch();

        return $user === false ? null : $user;
    }

    public function add(string $name, string $email, string $hash): ?int
    {
        $pdo = $this->connection->pdo();
        $statement = $pdo->prepare('INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)');

        try {
            $statement->execute([$name, $email, $hash]);
        } catch (PDOException $error) {
            if (($error->errorInfo[1] ?? null) === 1062) {
                return null;
            }

            throw $error;
        }

        return (int) $pdo->lastInsertId();
    }
}
