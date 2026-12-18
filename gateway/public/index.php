<?php
declare(strict_types=1);

require __DIR__ . '/../src/PredictionStore.php';
require __DIR__ . '/../src/Gateway.php';

$headers = [];
foreach ($_SERVER as $k => $v) {
    if (str_starts_with($k, 'HTTP_')) {
        $headers[strtolower(str_replace('_', '-', substr($k, 5)))] = $v;
    }
}
if (isset($_SERVER['CONTENT_TYPE'])) {
    $headers['content-type'] = $_SERVER['CONTENT_TYPE'];
}

[$status, $out, $body] = (new Gateway())->handle(
    $_SERVER['REQUEST_METHOD'] ?? 'GET',
    $_SERVER['REQUEST_URI'] ?? '/',
    (string) file_get_contents('php://input'),
    $headers
);

http_response_code($status);
foreach ($out as $name => $value) {
    header("$name: $value");
}
echo $body;
