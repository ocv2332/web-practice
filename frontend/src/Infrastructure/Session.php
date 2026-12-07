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
        return $this->accessToken() === null ? '' : ($_SESSION['name'] ?? '');
    }

    public function accessToken(): ?string
    {
        return ($_SESSION['token_expires_at'] ?? 0) > time() ? ($_SESSION['access_token'] ?? null) : null;
    }

    public function signIn(string $name, string $token, int $expiresIn): void
    {
        session_regenerate_id(true);
        $_SESSION = [
            'name' => $name,
            'access_token' => $token,
            'token_expires_at' => time() + $expiresIn,
        ];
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
