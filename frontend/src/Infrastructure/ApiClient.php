<?php

declare(strict_types=1);

namespace Cinema\Infrastructure;

use JsonException;

final readonly class ApiClient
{
    public function __construct(private string $baseUrl)
    {
    }

    /** @return array{data: array, headers: array<string, string>} */
    public function request(string $method, string $path, ?array $payload = null, ?string $token = null): array
    {
        $headers = ['Accept: application/json', 'Connection: close'];
        $options = [
            'method' => $method,
            'ignore_errors' => true,
            'follow_location' => 0,
            'timeout' => 5,
        ];
        if ($payload !== null) {
            $headers[] = 'Content-Type: application/json';
            $options['content'] = json_encode($payload, JSON_THROW_ON_ERROR);
        }
        if ($token !== null) {
            $headers[] = 'Authorization: Bearer ' . $token;
        }
        $options['header'] = $headers;

        $stream = @fopen(
            rtrim($this->baseUrl, '/') . '/api/v1' . $path,
            'rb',
            false,
            stream_context_create(['http' => $options]),
        );
        if ($stream === false) {
            throw new ApiException('Cinema API is unavailable.', 503);
        }

        try {
            $response = stream_get_meta_data($stream)['wrapper_data'] ?? [];
            $body = stream_get_contents($stream);
        } finally {
            fclose($stream);
        }

        $status = (int) (explode(' ', $response[0] ?? '', 3)[1] ?? 0);
        if ($status < 200 || $status >= 300) {
            throw new ApiException('Cinema API returned an unsuccessful response.', $status ?: 502);
        }
        if ($status === 204) {
            return ['data' => [], 'headers' => []];
        }

        try {
            $data = $body === false ? null : json_decode($body, true, flags: JSON_THROW_ON_ERROR);
        } catch (JsonException $error) {
            throw new ApiException('Cinema API returned invalid JSON.', 502, $error);
        }
        if (!is_array($data)) {
            throw new ApiException('Cinema API returned an unexpected response.', 502);
        }

        $responseHeaders = [];
        foreach (array_slice($response, 1) as $line) {
            [$name, $value] = array_pad(explode(':', $line, 2), 2, '');
            $responseHeaders[strtolower($name)] = trim($value);
        }

        return ['data' => $data, 'headers' => $responseHeaders];
    }
}
