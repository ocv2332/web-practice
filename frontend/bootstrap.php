<?php

declare(strict_types=1);

use Cinema\Controller\Application;
use Cinema\Controller\AuthController;
use Cinema\Controller\MovieController;
use Cinema\Infrastructure\Connection;
use Cinema\Infrastructure\ErrorHandler;
use Cinema\Infrastructure\Request;
use Cinema\Infrastructure\Session;
use Cinema\Infrastructure\View;
use Cinema\Repository\PdoCommentRepository;
use Cinema\Repository\PdoMovieRepository;
use Cinema\Repository\PdoUserRepository;
use Cinema\Service\AuthService;
use Cinema\Service\CommentService;
use Cinema\Service\MovieService;

ini_set('display_errors', '0');
$root = __DIR__;
require $root . '/vendor/autoload.php';

$connection = Connection::fromEnvironment();
$session = new Session();
$movies = new MovieController(
    new MovieService(new PdoMovieRepository($connection)),
    new CommentService(new PdoCommentRepository($connection)),
    $session,
);
$auth = new AuthController(new AuthService(new PdoUserRepository($connection)), $session);

$application = new Application($movies, $auth, $session, new View($root . '/templates/site.php'), new ErrorHandler());
$application->run(Request::fromGlobals());
