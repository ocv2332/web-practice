<?php

declare(strict_types=1);

namespace Cinema\Controller;

use Cinema\Domain\ValidationException;
use Cinema\Infrastructure\Request;
use Cinema\Infrastructure\Response;
use Cinema\Infrastructure\Session;
use Cinema\Service\AuthService;

final readonly class AuthController
{
    public function __construct(private AuthService $auth, private Session $session)
    {
    }

    public function account(Request $request, string $page): Response
    {
        $name = $email = $error = '';
        if ($request->isPost()) {
            $name = trim($request->form('name'));
            $email = strtolower(trim($request->form('email')));
            $password = $request->form('password');
            try {
                $user = $page === 'register'
                    ? $this->auth->register($name, $email, $password)
                    : $this->auth->login($email, $password);
                $this->session->signIn($user['name'], $user['access_token'], $user['expires_in']);
                $film = $request->returnFilm();

                return Response::redirect($film ? '/?page=movie&id=' . $film . '#comments' : '/');
            } catch (ValidationException $validation) {
                $error = $validation->getMessage();
            }
        }

        return Response::page($page, compact('name', 'email', 'error'));
    }

    public function logout(Request $request): Response
    {
        if (!$request->isPost()) {
            return Response::page('error', ['error' => 'Страница не найдена.'], 404);
        }

        $token = $this->session->accessToken();
        try {
            if ($token !== null) {
                $this->auth->logout($token);
            }
        } finally {
            $this->session->signOut();
        }

        return Response::redirect('/');
    }
}
