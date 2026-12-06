<?php

declare(strict_types=1);

namespace Cinema\Service;

use Cinema\Domain\ValidationException;
use Cinema\Repository\PdoUserRepository;

final readonly class AuthService
{
    public function __construct(private PdoUserRepository $users)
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

        $id = $this->users->add($name, $email, password_hash($password, PASSWORD_DEFAULT));
        if ($id === null) {
            throw new ValidationException('Этот email уже зарегистрирован. Войдите в аккаунт.');
        }

        return ['id' => $id, 'name' => $name];
    }

    public function login(string $email, string $password): array
    {
        $this->validateCredentials($email, $password);
        $user = $this->users->findByEmail($email);
        if ($user === null || !password_verify($password, $user['password_hash'])) {
            throw new ValidationException('Проверьте email и пароль.');
        }

        return ['id' => (int) $user['id'], 'name' => $user['name']];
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
