<?php

declare(strict_types=1);

namespace Cinema\Repository;

use Cinema\Domain\Pagination;
use Cinema\Infrastructure\ApiClient;
use Cinema\Infrastructure\ApiException;
use InvalidArgumentException;

final class ApiMovieRepository implements MovieRepositoryInterface
{
    private array $totals = [];

    public function __construct(private readonly ApiClient $api)
    {
    }

    public function genres(): array
    {
        return $this->api->request('GET', '/movies/genres')['data'];
    }

    public function findById(int $id): ?array
    {
        if ($id > 4_294_967_295) {
            return null;
        }

        try {
            return $this->api->request('GET', '/movies/' . $id)['data'];
        } catch (ApiException $error) {
            if ($error->getCode() === 404) {
                return null;
            }

            throw $error;
        }
    }

    public function search(string $query, string $genre, Pagination $pagination): array
    {
        if ($pagination->page > 1_000_000) {
            throw new InvalidArgumentException('Укажите номер страницы от 1 до 1000000.');
        }

        $params = array_filter([
            'q' => $query,
            'genre' => $genre,
            'page' => $pagination->page,
            'per_page' => $pagination->perPage,
            'include_total' => 'true',
        ], static fn (mixed $value): bool => $value !== '');
        $response = $this->api->request('GET', '/movies?' . http_build_query($params));
        $total = $response['headers']['x-total-count'] ?? '';
        if (!ctype_digit($total)) {
            throw new ApiException('Cinema API omitted the catalog total.', 502);
        }

        $this->totals[$query][$genre] = (int) $total;

        return $response['data'];
    }

    public function count(string $query, string $genre): int
    {
        if (!isset($this->totals[$query][$genre])) {
            $this->search($query, $genre, new Pagination(1, 1));
        }

        return $this->totals[$query][$genre];
    }
}
