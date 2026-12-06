<?php

declare(strict_types=1);

namespace Cinema\Service;

use Cinema\Domain\Pagination;
use Cinema\Repository\MovieRepositoryInterface;
use InvalidArgumentException;

final readonly class MovieService
{
    public function __construct(private MovieRepositoryInterface $movies)
    {
    }

    public function catalog(string $query, string $genre, string $page = '1', string $perPage = '12'): array
    {
        $number = filter_var($page, FILTER_VALIDATE_INT);
        $size = filter_var($perPage, FILTER_VALIDATE_INT);
        if ($number === false || $size === false) {
            throw new InvalidArgumentException('Укажите целые числа для номера и размера страницы.');
        }
        $pagination = new Pagination($number, $size);

        $query = trim($query);
        if (!preg_match('/\A.{0,100}\z/us', $query)) {
            $query = '';
        }

        $genres = $this->movies->genres();
        $genre = in_array($genre, $genres, true) ? $genre : '';
        $movies = $this->movies->search($query, $genre, $pagination);
        $lastPage = max(1, (int) ceil($this->movies->count($query, $genre) / $pagination->perPage));
        $featured = $query === '' && $genre === '' && $pagination->page === 1 ? ($movies[0] ?? null) : null;

        return compact('query', 'genre', 'genres', 'movies', 'pagination', 'lastPage', 'featured');
    }

    public function find(string $rawId): ?array
    {
        $id = filter_var($rawId, FILTER_VALIDATE_INT, ['options' => ['min_range' => 1]]);

        return $id === false ? null : $this->movies->findById($id);
    }
}
