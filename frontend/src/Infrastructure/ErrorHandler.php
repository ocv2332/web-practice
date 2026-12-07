<?php

declare(strict_types=1);

namespace Cinema\Infrastructure;

use PDOException;
use Throwable;

final class ErrorHandler
{
    public function response(Throwable $error): Response
    {
        error_log(sprintf(
            'Cinema: %s (%s) at %s:%d',
            $error::class,
            $error->getCode(),
            basename($error->getFile()),
            $error->getLine(),
        ));

        return Response::page('error', [
            'error' => 'Сервис временно недоступен. Попробуйте открыть страницу чуть позже.',
        ], $error instanceof PDOException || $error instanceof ApiException ? 503 : 500);
    }
}
