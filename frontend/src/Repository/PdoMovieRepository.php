<?php

declare(strict_types=1);

namespace Cinema\Repository;

use Cinema\Domain\Pagination;
use Cinema\Infrastructure\Connection;
use PDO;
use PDOStatement;

final readonly class PdoMovieRepository implements MovieRepositoryInterface
{
    private const FILTER = " WHERE LOCATE(:query, title) > 0 AND (:genre_filter = '' OR genre = :genre)";

    public function __construct(private Connection $connection)
    {
    }

    public function genres(): array
    {
        return $this->connection->pdo()
            ->query('SELECT DISTINCT genre FROM movies ORDER BY genre')
            ->fetchAll(PDO::FETCH_COLUMN);
    }

    public function findById(int $id): ?array
    {
        $statement = $this->connection->pdo()->prepare('SELECT * FROM movies WHERE id = ?');
        $statement->execute([$id]);
        $movie = $statement->fetch();

        return $movie === false ? null : $movie;
    }

    public function search(string $query, string $genre, Pagination $pagination): array
    {
        $statement = $this->filtered('SELECT * FROM movies', $query, $genre, ' ORDER BY id LIMIT :limit OFFSET :offset');
        $statement->bindValue('limit', $pagination->perPage, PDO::PARAM_INT);
        $statement->bindValue('offset', $pagination->offset(), PDO::PARAM_INT);
        $statement->execute();

        return $statement->fetchAll();
    }

    public function count(string $query, string $genre): int
    {
        $statement = $this->filtered('SELECT COUNT(*) FROM movies', $query, $genre);
        $statement->execute();

        return (int) $statement->fetchColumn();
    }

    private function filtered(string $select, string $query, string $genre, string $suffix = ''): PDOStatement
    {
        $statement = $this->connection->pdo()->prepare($select . self::FILTER . $suffix);
        $statement->bindValue('query', $query);
        $statement->bindValue('genre_filter', $genre);
        $statement->bindValue('genre', $genre);

        return $statement;
    }
}
