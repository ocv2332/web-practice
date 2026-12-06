<?php

declare(strict_types=1);

namespace Cinema\Infrastructure;

use Throwable;

final readonly class View
{
    public function __construct(private string $template)
    {
    }

    public function render(Response $response, array $common): string
    {
        $page = $response->page;
        $status = $response->status;
        extract($response->data + $common + ['error' => '', 'notice' => '', 'comment' => ''], EXTR_SKIP);
        $pageTitle = match ($page) {
            'movie' => $movie['title'],
            'login' => 'Вход',
            'register' => 'Регистрация',
            default => 'Кинозал',
        };
        $registering = $page === 'register';

        ob_start();
        try {
            require $this->template;

            return (string) ob_get_clean();
        } catch (Throwable $error) {
            ob_end_clean();
            throw $error;
        }
    }
}
