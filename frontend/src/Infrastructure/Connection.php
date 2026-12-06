<?php

declare(strict_types=1);

namespace Cinema\Infrastructure;

use Closure;
use PDO;

final class Connection
{
    private ?PDO $pdo = null;

    /** @param Closure(): PDO $connect */
    public function __construct(private readonly Closure $connect)
    {
    }

    public static function fromEnvironment(): self
    {
        return new self(static function (): PDO {
            $host = getenv('DB_HOST') ?: '127.0.0.1';
            $port = getenv('DB_PORT') ?: '3306';
            $database = getenv('DB_NAME') ?: 'cinema';

            return new PDO(
                "mysql:host={$host};port={$port};dbname={$database};charset=utf8mb4",
                getenv('DB_USER') ?: 'cinema',
                getenv('DB_PASSWORD') ?: '',
                [
                    PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION,
                    PDO::ATTR_DEFAULT_FETCH_MODE => PDO::FETCH_ASSOC,
                    PDO::ATTR_EMULATE_PREPARES => false,
                ],
            );
        });
    }

    public function pdo(): PDO
    {
        return $this->pdo ??= ($this->connect)();
    }
}
