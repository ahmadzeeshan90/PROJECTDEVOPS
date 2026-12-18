<?php
// Fast checks that need no running model service (the upstream URL is unreachable on purpose).
declare(strict_types=1);
require __DIR__ . '/../src/PredictionStore.php';
require __DIR__ . '/../src/Gateway.php';

$fail = 0;
function check(string $name, bool $ok): void { global $fail; echo ($ok ? 'PASS ' : 'FAIL ') . $name . PHP_EOL; $fail += $ok ? 0 : 1; }
function run(string $m, string $p, string $body = '', array $h = []): array {
    return (new Gateway('http://127.0.0.1:9', sys_get_temp_dir() . '/gw-test-' . getmypid(), ['http://localhost:4200'], null, false))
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

check('history without database is 503', run('GET', '/api/predictions/history')[0] === 503);

// Prediction store on an in-memory SQLite database
$db = new PredictionStore('sqlite::memory:');
$res = ['prediction' => 'Malware', 'class_id' => 1, 'confidence' => 0.97, 'benign_probability' => 0.03,
        'malware_probability' => 0.97, 'configuration' => '14 features', 'model_version' => '1.0.0'];
$db->record('abc123', 'single', [['features' => ['prio' => 1.0, 'nvcsw' => 2.0], 'result' => $res]], 12.5);
$db->record('def456', 'batch', [['features' => ['prio' => 0.0], 'result' => ['prediction' => 'Benign', 'confidence' => 0.8] + $res],
                                 ['features' => ['prio' => 3.0], 'result' => $res]], 20.0);
$h = $db->history(10, 0);
check('store keeps every row', $h['total'] === 3 && count($h['items']) === 3);
check('history is newest first', $h['items'][0]['id'] === 3 && $h['items'][2]['request_id'] === 'abc123');
$st = $db->stats();
check('stats count by prediction', $st['total_predictions'] === 3 && $st['by_prediction'][0] === ['prediction' => 'Malware', 'count' => 2, 'average_confidence' => 0.97]);
check('single record keeps its features', $db->find(1)['features'] === ['prio' => 1.0, 'nvcsw' => 2.0]);
$gw = fn (string $p) => (new Gateway('http://127.0.0.1:9', sys_get_temp_dir() . '/gw-test-' . getmypid(), [], $db))->handle('GET', $p, '', []);
[$s, , $b] = $gw('/api/predictions/history?limit=2');
check('history route returns stored rows', $s === 200 && count(json_decode($b, true)['items']) === 2);
check('item route returns 404 for unknown id', $gw('/api/predictions/item?id=99')[0] === 404);
check('health reports the database', json_decode($gw('/api/gateway/health')[2], true)['database']['reachable'] === true);

echo $fail === 0 ? "All gateway unit checks passed\n" : "$fail check(s) failed\n";
exit($fail === 0 ? 0 : 1);
