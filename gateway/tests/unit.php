<?php
// Fast checks that need no running model service (the upstream URL is unreachable on purpose).
declare(strict_types=1);
require __DIR__ . '/../src/Gateway.php';

$fail = 0;
function check(string $name, bool $ok): void { global $fail; echo ($ok ? 'PASS ' : 'FAIL ') . $name . PHP_EOL; $fail += $ok ? 0 : 1; }
function run(string $m, string $p, string $body = '', array $h = []): array {
    return (new Gateway('http://127.0.0.1:9', sys_get_temp_dir() . '/gw-test-' . getmypid(), ['http://localhost:4200']))
        ->handle($m, $p, $body, $h + ['content-type' => 'application/json']);
}
$ok = json_encode(['features' => ['a' => 1.5], 'configuration' => '14']);

check('unknown route is 404', run('GET', '/api/admin')[0] === 404);
check('wrong method is 405', run('GET', '/api/predict')[0] === 405);
check('non-JSON content type is 415', run('POST', '/api/predict', $ok, ['content-type' => 'text/plain'])[0] === 415);
check('broken JSON is 400', run('POST', '/api/predict', '{oops')[0] === 400);
check('missing features is 422', run('POST', '/api/predict', '{"configuration":"14"}')[0] === 422);
check('text feature value is 422', run('POST', '/api/predict', '{"features":{"a":"x"},"configuration":"14"}')[0] === 422);
check('missing configuration is 422', run('POST', '/api/predict', '{"features":{"a":1}}')[0] === 422);
check('empty batch is 422', run('POST', '/api/predict/batch', '{"records":[]}')[0] === 422);
check('bad record in batch is 422', run('POST', '/api/predict/batch', '{"records":[{"features":{}}]}')[0] === 422);
check('oversized body is 413', run('POST', '/api/predict', str_repeat(' ', 1_048_577))[0] === 413);
check('valid request, model down is 502', run('POST', '/api/predict', $ok)[0] === 502);
[$s, $h] = run('OPTIONS', '/api/predict', '', ['origin' => 'http://localhost:4200']);
check('CORS preflight allowed origin', $s === 204 && ($h['Access-Control-Allow-Origin'] ?? '') === 'http://localhost:4200');
[, $h] = run('GET', '/api/gateway/routes', '', ['origin' => 'http://evil.example']);
check('CORS denied for other origin', !isset($h['Access-Control-Allow-Origin']));
[$s, $h, $b] = run('GET', '/api/gateway/health');
check('gateway health reports degraded when model is down', $s === 200 && json_decode($b, true)['status'] === 'degraded');
check('every response has request id and timing', isset($h['X-Request-Id'], $h['X-Response-Time'], $h['X-Gateway']));

echo $fail === 0 ? "All gateway unit checks passed\n" : "$fail check(s) failed\n";
exit($fail === 0 ? 0 : 1);
