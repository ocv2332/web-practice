<?php

declare(strict_types=1);

use Cinema\Controller\Application;
use Cinema\Controller\AuthController;
use Cinema\Controller\MovieController;
use Cinema\Infrastructure\ApiClient;
use Cinema\Infrastructure\ErrorHandler;
use Cinema\Infrastructure\Request;
use Cinema\Infrastructure\Session;
use Cinema\Infrastructure\View;
use Cinema\Repository\ApiMovieRepository;
use Cinema\Service\AuthService;
use Cinema\Service\CommentService;
use Cinema\Service\MovieService;

ini_set('display_errors', '0');
$root = __DIR__;
require $root . '/vendor/autoload.php';

$api = new ApiClient(getenv('CINEMA_API_URL') ?: 'http://127.0.0.1:8000');
$session = new Session();
$movies = new MovieController(
    new MovieService(new ApiMovieRepository($api)),
    new CommentService($api),
    $session,
);
$auth = new AuthController(new AuthService($api), $session);

$application = new Application($movies, $auth, $session, new View($root . '/templates/site.php'), new ErrorHandler());
$application->run(Request::fromGlobals());
