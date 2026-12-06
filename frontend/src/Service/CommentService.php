<?php

declare(strict_types=1);

namespace Cinema\Service;

use Cinema\Domain\ValidationException;
use Cinema\Repository\PdoCommentRepository;

final readonly class CommentService
{
    public function __construct(private PdoCommentRepository $comments)
    {
    }

    public function listForMovie(int $movieId): array
    {
        return $this->comments->listForMovie($movieId);
    }

    public function publish(int $movieId, int $userId, string $body): void
    {
        $body = trim($body);
        if (!preg_match('/\A.{1,1000}\z/us', $body)) {
            throw new ValidationException('Введите от 1 до 1000 символов.');
        }

        $this->comments->add($movieId, $userId, $body);
    }
}
