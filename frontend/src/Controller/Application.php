<?php

declare(strict_types=1);

namespace Cinema\Controller;

use Cinema\Infrastructure\ErrorHandler;
use Cinema\Infrastructure\Request;
use Cinema\Infrastructure\Response;
use Cinema\Infrastructure\Session;
use Cinema\Infrastructure\View;
use Throwable;

final readonly class Application
{
    public function __construct(
        private MovieController $movies,
        private AuthController $auth,
        private Session $session,
        private View $view,
        private ErrorHandler $errors,
    ) {
    }

    public function run(Request $request): void
    {
        $common = ['authSuffix' => '', 'account' => '', 'csrf' => ''];
        try {
            $this->session->start();
            $film = $request->returnFilm();
            $common = [
                'authSuffix' => $film ? '&film=' . $film : '',
                'account' => $this->session->accountName(),
                'csrf' => $this->session->csrfToken(),
                'notice' => $this->session->consumeNotice(),
            ];
            $response = $this->dispatch($request, $common['csrf']);
            if ($response->location !== null) {
                header('Location: ' . $response->location, true, $response->status);

                return;
            }
            $html = $this->view->render($response, $common);
        } catch (Throwable $error) {
            $response = $this->errors->response($error);
            $html = $this->view->render($response, $common);
        }

        http_response_code($response->status);
        echo $html;
    }

    private function dispatch(Request $request, string $csrf): Response
    {
        if ($request->isPost() && !hash_equals($csrf, $request->form('csrf'))) {
            return Response::page('error', ['error' => 'Обновите страницу и отправьте форму ещё раз.'], 403);
        }

        $page = $request->query('page') ?: 'catalog';

        return match ($page) {
            'catalog' => $this->movies->catalog($request),
            'movie' => $this->movies->detail($request),
            'login', 'register' => $this->auth->account($request, $page),
            'logout' => $this->auth->logout($request),
            default => Response::page('error', ['error' => 'Страница не найдена.'], 404),
        };
    }
}
