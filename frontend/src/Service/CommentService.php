<?php

declare(strict_types=1);

namespace Cinema\Service;

use Cinema\Domain\ValidationException;
use Cinema\Infrastructure\ApiClient;
use Cinema\Infrastructure\ApiException;

final readonly class CommentService
{
    public function __construct(private ApiClient $api)
    {
    }

    public function listForMovie(int $movieId): array
    {
        $comments = [];
        $page = 1;
        do {
            $items = $this->api->request('GET', "/movies/$movieId/comments?page=$page&per_page=50")['data'];
            array_push($comments, ...$items);
            ++$page;
        } while (count($items) === 50);

        return $comments;
    }

    public function publish(int $movieId, string $token, string $body): void
    {
        $body = trim($body);
        if (!preg_match('/\A.{1,1000}\z/us', $body)) {
            throw new ValidationException('Введите от 1 до 1000 символов.');
        }

        try {
            $this->api->request('POST', "/movies/$movieId/comments", ['body' => $body], $token);
        } catch (ApiException $error) {
            if ($error->getCode() === 429) {
                throw new ValidationException('Слишком много комментариев. Попробуйте через минуту.');
            }

            throw $error;
        }
    }
}
