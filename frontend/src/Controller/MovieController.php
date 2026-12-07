<?php

declare(strict_types=1);

namespace Cinema\Controller;

use Cinema\Domain\ValidationException;
use Cinema\Infrastructure\ApiException;
use Cinema\Infrastructure\Request;
use Cinema\Infrastructure\Response;
use Cinema\Infrastructure\Session;
use Cinema\Service\CommentService;
use Cinema\Service\MovieService;
use InvalidArgumentException;

final readonly class MovieController
{
    public function __construct(
        private MovieService $movies,
        private CommentService $comments,
        private Session $session,
    ) {
    }

    public function catalog(Request $request): Response
    {
        try {
            $catalog = $this->movies->catalog(
                $request->query('q'),
                $request->query('genre'),
                $request->query('p', '1'),
                $request->query('per_page', '12'),
            );
        } catch (InvalidArgumentException $error) {
            return Response::page('error', ['error' => $error->getMessage()], 400);
        }

        return Response::page('catalog', $catalog);
    }

    public function detail(Request $request): Response
    {
        $movie = $this->movies->find($request->query('id'));
        if ($movie === null) {
            return Response::page('error', ['error' => 'Фильм не найден.'], 404);
        }

        $movieId = (int) $movie['id'];
        $comment = $error = '';
        if ($request->isPost()) {
            $token = $this->session->accessToken();
            if ($token === null) {
                return Response::redirect('/?page=login&film=' . $movieId);
            }

            $comment = $request->form('comment');
            try {
                $this->comments->publish($movieId, $token, $comment);
                $this->session->rememberNotice('Комментарий опубликован.');

                return Response::redirect('/?page=movie&id=' . $movieId . '#comments');
            } catch (ValidationException $validation) {
                $error = $validation->getMessage();
            } catch (ApiException $apiError) {
                if ($apiError->getCode() !== 401) {
                    throw $apiError;
                }

                $this->session->signOut();

                return Response::redirect('/?page=login&film=' . $movieId);
            }
        }

        $comments = $this->comments->listForMovie($movieId);

        return Response::page('movie', compact('movie', 'comment', 'error', 'comments'));
    }
}
