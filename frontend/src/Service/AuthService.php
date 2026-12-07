<?php

declare(strict_types=1);

namespace Cinema\Service;

use Cinema\Domain\ValidationException;
use Cinema\Infrastructure\ApiClient;
use Cinema\Infrastructure\ApiException;

final readonly class AuthService
{
    public function __construct(private ApiClient $api)
    {
    }

    public function register(string $name, string $email, string $password): array
    {
        $this->validateCredentials($email, $password);
        if (!preg_match('/\A.{2,40}\z/u', $name)) {
            throw new ValidationException('Введите имя длиной от 2 до 40 символов.');
        }
        if (!preg_match('/\A.{8,}\z/us', $password)) {
            throw new ValidationException('Используйте пароль из 8 или более символов.');
        }

        return $this->authenticate('/auth/register', compact('name', 'email', 'password'));
    }

    public function login(string $email, string $password): array
    {
        $this->validateCredentials($email, $password);
        return $this->authenticate('/auth/login', compact('email', 'password'));
    }

    public function logout(string $token): void
    {
        try {
            $this->api->request('POST', '/auth/logout', token: $token);
        } catch (ApiException $error) {
            if ($error->getCode() !== 401) {
                throw $error;
            }
        }
    }

    private function authenticate(string $path, array $credentials): array
    {
        try {
            $session = $this->api->request('POST', $path, $credentials)['data'];
        } catch (ApiException $error) {
            $message = match ($error->getCode()) {
                401 => 'Проверьте email и пароль.',
                409 => 'Этот email уже зарегистрирован. Войдите в аккаунт.',
                422 => 'Проверьте данные в форме.',
                429 => 'Слишком много попыток. Попробуйте через минуту.',
                default => null,
            };
            if ($message === null) {
                throw $error;
            }

            throw new ValidationException($message);
        }

        $token = $session['access_token'] ?? null;
        $expiresIn = $session['expires_in'] ?? null;
        if (!is_string($token) || !preg_match('/\A[A-Za-z0-9_-]{43}\z/', $token)
            || !is_int($expiresIn) || $expiresIn <= 0) {
            throw new ApiException('Cinema API returned an invalid session.', 502);
        }
        $user = $this->api->request('GET', '/auth/me', token: $token)['data'];
        if (!is_string($user['name'] ?? null)) {
            throw new ApiException('Cinema API returned an invalid account.', 502);
        }

        return ['name' => $user['name'], 'access_token' => $token, 'expires_in' => $expiresIn];
    }

    private function validateCredentials(string $email, string $password): void
    {
        if (strlen($email) > 254 || !filter_var($email, FILTER_VALIDATE_EMAIL)) {
            throw new ValidationException('Укажите действительный адрес электронной почты.');
        }
        if (strlen($password) > 72 || str_contains($password, "\0")) {
            throw new ValidationException('Используйте пароль длиной до 72 байт.');
        }
    }
}
