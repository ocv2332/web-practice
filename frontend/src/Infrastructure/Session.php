<?php

declare(strict_types=1);

namespace Cinema\Infrastructure;

final class Session
{
    public function start(): void
    {
        session_start([
            'use_strict_mode' => true,
            'cookie_httponly' => true,
            'cookie_samesite' => 'Lax',
            'cookie_secure' => !empty($_SERVER['HTTPS']) && $_SERVER['HTTPS'] !== 'off',
        ]);
    }

    public function csrfToken(): string
    {
        return $_SESSION['csrf'] ??= bin2hex(random_bytes(32));
    }

    public function accountName(): string
    {
        return $_SESSION['name'] ?? '';
    }

    public function userId(): ?int
    {
        return isset($_SESSION['user_id']) ? (int) $_SESSION['user_id'] : null;
    }

    public function signIn(int $userId, string $name): void
    {
        session_regenerate_id(true);
        $_SESSION = ['user_id' => $userId, 'name' => $name];
    }

    public function signOut(): void
    {
        $_SESSION = [];
        session_regenerate_id(true);
    }

    public function rememberNotice(string $notice): void
    {
        $_SESSION['notice'] = $notice;
    }

    public function consumeNotice(): string
    {
        $notice = $_SESSION['notice'] ?? '';
        unset($_SESSION['notice']);

        return $notice;
    }
}
