<?php

declare(strict_types=1);

use PHPUnit\Framework\TestCase;

final class HttpIntegrationTest extends TestCase
{
    private string $webUrl;
    private string $apiUrl;

    protected function setUp(): void
    {
        $webUrl = getenv('CINEMA_TEST_WEB_URL');
        $apiUrl = getenv('CINEMA_TEST_API_URL');
        if (!$webUrl || !$apiUrl) {
            self::markTestSkipped('Run scripts/verify-practice-05.sh for integration tests.');
        }

        $this->webUrl = $webUrl;
        $this->apiUrl = $apiUrl;
    }

    public function testCatalogueLoadsThroughNginxAndPhp(): void
    {
        [$status, $html] = $this->request('GET', $this->webUrl . '/');
        self::assertSame(200, $status);
        self::assertStringContainsString('Северный сигнал', $html);

        [$status] = $this->request('GET', $this->webUrl . '/style.css');
        self::assertSame(200, $status);
    }

    public function testGuestCannotPublishComment(): void
    {
        [$status, $response] = $this->request('POST', $this->apiUrl . '/movies/1/comments', [
            'body' => 'Комментарий без входа',
        ]);
        self::assertSame(401, $status);
        self::assertSame('unauthorized', $this->decode($response)['error']['code']);
    }

    public function testUserCannotEditOrDeleteAnotherUsersComment(): void
    {
        $owner = $this->register();
        $reader = $this->register();
        $body = 'Кинообзор ' . bin2hex(random_bytes(6));
        $commentsUrl = $this->apiUrl . '/movies/1/comments';
        [$status, $response] = $this->request('POST', $commentsUrl, ['body' => $body], $owner);
        self::assertSame(201, $status);
        $commentId = $this->decode($response)['id'];
        $commentUrl = $this->apiUrl . '/comments/' . $commentId;

        try {
            [$status, $response] = $this->request('PATCH', $commentUrl, ['body' => 'Чужая правка'], $reader);
            self::assertSame(403, $status);
            self::assertSame('forbidden', $this->decode($response)['error']['code']);

            [$status, $response] = $this->request('DELETE', $commentUrl, null, $reader);
            self::assertSame(403, $status);
            self::assertSame('forbidden', $this->decode($response)['error']['code']);

            [$status, $response] = $this->request('GET', $commentsUrl);
            self::assertSame(200, $status);
            $comments = array_column($this->decode($response), 'body', 'id');
            self::assertSame($body, $comments[$commentId] ?? null);
        } finally {
            $this->request('DELETE', $commentUrl, null, $owner);
        }
    }

    public function testServiceFilesAreOutsidePublicRoot(): void
    {
        foreach (['/.env', '/tests', '/tests/HttpIntegrationTest.php', '/composer.json'] as $path) {
            [$status] = $this->request('GET', $this->webUrl . $path);
            self::assertSame(404, $status, $path);
        }
    }

    private function register(): string
    {
        [$status, $response] = $this->request('POST', $this->apiUrl . '/auth/register', [
            'name' => 'Проверка практики 5',
            'email' => 'practice05-' . bin2hex(random_bytes(8)) . '@example.com',
            'password' => bin2hex(random_bytes(16)),
        ]);
        self::assertSame(201, $status);

        return $this->decode($response)['access_token'];
    }

    /** @return array{int, string} */
    private function request(string $method, string $url, ?array $payload = null, ?string $token = null): array
    {
        $headers = ['Accept: application/json, text/html'];
        if ($token !== null) {
            $headers[] = 'Authorization: Bearer ' . $token;
        }
        if ($payload !== null) {
            $headers[] = 'Content-Type: application/json';
        }

        $context = stream_context_create(['http' => [
            'method' => $method,
            'header' => $headers,
            'content' => $payload === null ? '' : json_encode($payload, JSON_THROW_ON_ERROR),
            'ignore_errors' => true,
            'follow_location' => 0,
            'timeout' => 10,
        ]]);
        $stream = fopen($url, 'rb', false, $context);
        self::assertIsResource($stream);

        try {
            $responseHeaders = stream_get_meta_data($stream)['wrapper_data'];
            self::assertSame(1, preg_match('/^HTTP\/\S+ (\d{3})/', $responseHeaders[0], $matches));
            $body = stream_get_contents($stream);
            self::assertIsString($body);

            return [(int) $matches[1], $body];
        } finally {
            fclose($stream);
        }
    }

    private function decode(string $body): array
    {
        $payload = json_decode($body, true, flags: JSON_THROW_ON_ERROR);
        self::assertIsArray($payload);

        return $payload;
    }
}
