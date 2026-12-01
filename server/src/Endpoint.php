<?php
declare(strict_types=1);

namespace KindleEink;

require_once __DIR__ . '/Renderer.php';

final class Endpoint
{
    public static function serve(bool $demo): void
    {
        header('Cache-Control: no-store');
        header('X-Content-Type-Options: nosniff');
        header('X-Robots-Tag: noindex, nofollow');
        header('Referrer-Policy: no-referrer');
        $head = ($_SERVER['REQUEST_METHOD'] ?? 'GET') === 'HEAD';
        try {
            if (!in_array($_SERVER['REQUEST_METHOD'] ?? 'GET', ['GET', 'HEAD'], true)) {
                http_response_code(405);
                header('Allow: GET, HEAD');
                throw new \RuntimeException('Use GET or HEAD.');
            }
            $token = getenv('DASHBOARD_TOKEN');
            $provided = $_SERVER['HTTP_X_DASHBOARD_TOKEN'] ?? '';
            if (!$demo && is_string($token) && $token !== '' &&
                (!is_string($provided) || !hash_equals($token, $provided))) {
                http_response_code(401);
                throw new \RuntimeException('Unauthorized.');
            }
            $device = $_GET['device'] ?? 'k4';
            $theme = $_GET['theme'] ?? 'light';
            if (!is_string($device) || !isset(Renderer::SIZES[$device]) ||
                !is_string($theme) || !in_array($theme, ['light', 'dark'], true)) {
                http_response_code(400);
                throw new \RuntimeException('Unsupported device or theme.');
            }
            $path = $demo ? dirname(__DIR__) . '/sample.json' :
                (getenv('DASHBOARD_DATA_FILE') ?: dirname(__DIR__) . '/sample.json');
            $bytes = Renderer::render(Renderer::load($path), $device, $theme);
            header('Content-Type: image/png');
            header('Content-Length: ' . strlen($bytes));
            if (!$head) echo $bytes;
        } catch (\Throwable) {
            if (http_response_code() < 400) http_response_code(503);
            header('Content-Type: application/json');
            if (!$head) echo '{"error":"Image unavailable or request rejected."}';
        }
    }
}
