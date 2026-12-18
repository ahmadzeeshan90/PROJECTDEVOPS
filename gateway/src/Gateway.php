<?php
declare(strict_types=1);

/**
 * PHP API gateway between the Angular frontend and the Python (Flask) model service.
 *
 *   browser ──► nginx (/api) ──► PHP gateway ──► Flask model API (PaperDNN models)
 *
 * - Only whitelisted routes reach the model service.
 * - Prediction requests are validated before they are forwarded.
 * - Read-only model metadata is cached for a short time, so repeated page loads are fast.
 * - Every response carries X-Request-Id, X-Gateway and X-Response-Time headers.
 */
final class Gateway
{
    public const VERSION = '1.0.0';

    /** method + path => [cache ttl in seconds (0 = no cache), validator] */
    private const ROUTES = [
        'GET /api/health'         => [0, null],
        'GET /api/model/info'     => [60, null],
        'GET /api/features'       => [60, null],
        'GET /api/analytics'      => [60, null],
        'POST /api/predict'       => [0, 'validatePredict'],
        'POST /api/predict/batch' => [0, 'validateBatch'],
        'GET /api/predictions/history' => [0, null],
        'GET /api/predictions/stats'   => [0, null],
        'GET /api/predictions/item'    => [0, null],
    ];

    private const MAX_BODY_BYTES = 1_048_576;   // 1 MiB
    private const MAX_BATCH = 1000;

    private string $modelUrl;
    private string $cacheDir;
    private array $allowedOrigins;
    private float $started;
    private ?PredictionStore $store;
    private string $requestId;

    public function __construct(?string $modelUrl = null, ?string $cacheDir = null, ?array $allowedOrigins = null, ?PredictionStore $store = null, bool $storeFromEnv = true)
    {
        $this->store = $store ?? ($storeFromEnv ? PredictionStore::fromEnv() : null);
        $this->modelUrl = rtrim($modelUrl ?? (getenv('MODEL_API_URL') ?: 'http://backend:5000'), '/');
        $this->cacheDir = $cacheDir ?? (getenv('GATEWAY_CACHE_DIR') ?: sys_get_temp_dir() . '/gateway-cache');
        $origins = $allowedOrigins ?? explode(',', getenv('CORS_ORIGINS') ?: 'http://localhost:4200,http://localhost:8081');
        $this->allowedOrigins = array_values(array_filter(array_map('trim', $origins)));
        $this->started = microtime(true);
        $this->requestId = bin2hex(random_bytes(8));
    }

    /** Handles one request and returns [status, headers, body]. */
    public function handle(string $method, string $uri, string $body, array $headers): array
    {
        $method = strtoupper($method);
        $path = '/' . trim((string) parse_url($uri, PHP_URL_PATH), '/');
        $out = ['X-Request-Id' => $this->requestId, 'X-Gateway' => 'php/' . self::VERSION];
        $out += $this->corsHeaders($headers['origin'] ?? '');

        if ($method === 'OPTIONS') {
            return $this->finish(204, $out, '');
        }
        if ($path === '/api/gateway/health' && $method === 'GET') {
            return $this->finish(200, $out, $this->gatewayHealth());
        }
        if ($path === '/api/gateway/routes' && $method === 'GET') {
            return $this->finish(200, $out, $this->json(['routes' => array_keys(self::ROUTES)]));
        }

        $key = "$method $path";
        if (!isset(self::ROUTES[$key])) {
            $known = array_filter(array_keys(self::ROUTES), fn ($r) => str_ends_with($r, " $path"));
            return $known
                ? $this->error(405, 'method_not_allowed', "$method is not allowed on $path", $out)
                : $this->error(404, 'not_found', "No gateway route for $path", $out);
        }
        [$ttl, $validator] = self::ROUTES[$key];

        if ($method === 'POST') {
            if (strlen($body) > self::MAX_BODY_BYTES) {
                return $this->error(413, 'payload_too_large', 'Request body exceeds 1 MiB', $out);
            }
            if (!str_contains(strtolower($headers['content-type'] ?? ''), 'application/json')) {
                return $this->error(415, 'unsupported_media_type', 'Content-Type must be application/json', $out);
            }
            $data = json_decode($body, true);
            if (!is_array($data)) {
                return $this->error(400, 'invalid_json', 'Request body is not valid JSON', $out);
            }
            $problem = $this->$validator($data);
            if ($problem !== null) {
                return $this->error(422, 'validation_error', $problem, $out);
            }
        }

        if (str_starts_with($path, '/api/predictions/')) {
            return $this->historyRoute($path, $uri, $out);
        }

        if ($ttl > 0 && ($hit = $this->cacheGet($key, $ttl)) !== null) {
            return $this->finish(200, $out + ['Content-Type' => 'application/json', 'X-Cache' => 'HIT'], $hit);
        }

        [$status, $type, $payload, $err] = $this->forward($method, $path, $method === 'POST' ? $body : null);
        if ($err !== null) {
            return $this->error(502, 'model_service_unavailable', "Model service did not respond: $err", $out);
        }
        if ($ttl > 0 && $status === 200) {
            $this->cachePut($key, $payload);
            $out['X-Cache'] = 'MISS';
        }
        if ($method === 'POST' && $status === 200) {
            $out['X-DB'] = $this->save($path, json_decode($body, true), $payload);
        }
        return $this->finish($status, $out + ['Content-Type' => $type ?: 'application/json'], $payload);
    }

    // ---------------------------------------------------------------- validation
    private function validatePredict(array $d): ?string
    {
        if (!isset($d['features']) || !is_array($d['features']) || $d['features'] === []) {
            return "'features' must be a non-empty object of feature values";
        }
        foreach ($d['features'] as $name => $value) {
            if (!is_string($name) || !(is_int($value) || is_float($value))) {
                return "Feature '$name' must have a numeric value";
            }
        }
        if (!isset($d['configuration']) || !is_string($d['configuration']) || $d['configuration'] === '') {
            return "'configuration' must be a non-empty string such as \"33\"";
        }
        return null;
    }

    private function validateBatch(array $d): ?string
    {
        $records = $d['records'] ?? null;
        if (!is_array($records) || $records === [] || !array_is_list($records)) {
            return "'records' must be a non-empty list";
        }
        if (count($records) > self::MAX_BATCH) {
            return 'A batch may contain at most ' . self::MAX_BATCH . ' records';
        }
        foreach ($records as $i => $r) {
            $problem = is_array($r) ? $this->validatePredict($r) : 'must be an object';
            if ($problem !== null) {
                return "Record $i: $problem";
            }
        }
        return null;
    }

    // ---------------------------------------------------------------- database
    /** Saves the prediction(s); a database problem never breaks the prediction itself. */
    private function save(string $path, array $request, string $payload): string
    {
        if ($this->store === null) {
            return 'off';
        }
        $resp = json_decode($payload, true);
        if (!is_array($resp)) {
            return 'skipped';
        }
        if ($path === '/api/predict') {
            $rows = [['features' => $request['features'], 'result' => $resp]];
            $source = 'single';
        } else {
            $rows = [];
            foreach (($resp['predictions'] ?? []) as $i => $r) {
                $rows[] = ['features' => $request['records'][$i]['features'] ?? [], 'result' => (array) $r];
            }
            $source = 'batch';
        }
        try {
            $this->store->record($this->requestId, $source, $rows, (microtime(true) - $this->started) * 1000);
            return 'saved';
        } catch (Throwable $e) {
            error_log('[gateway] prediction not saved: ' . $e->getMessage());
            return 'error';
        }
    }

    private function historyRoute(string $path, string $uri, array $out): array
    {
        if ($this->store === null) {
            return $this->error(503, 'database_not_configured', 'Set DB_DSN to enable prediction history', $out);
        }
        parse_str((string) parse_url($uri, PHP_URL_QUERY), $q);
        try {
            if ($path === '/api/predictions/history') {
                $data = $this->store->history((int) ($q['limit'] ?? 50), (int) ($q['offset'] ?? 0));
            } elseif ($path === '/api/predictions/stats') {
                $data = $this->store->stats();
            } else {
                $data = $this->store->find((int) ($q['id'] ?? 0));
                if ($data === null) {
                    return $this->error(404, 'not_found', 'No prediction with that id', $out);
                }
            }
        } catch (Throwable $e) {
            error_log('[gateway] history query failed: ' . $e->getMessage());
            return $this->error(503, 'database_unavailable', 'The prediction database is not reachable', $out);
        }
        return $this->finish(200, $out + ['Content-Type' => 'application/json'], $this->json($data));
    }

    // ---------------------------------------------------------------- upstream
    private function forward(string $method, string $path, ?string $body): array
    {
        $ch = curl_init($this->modelUrl . $path);
        $respHeaders = [];
        curl_setopt_array($ch, [
            CURLOPT_CUSTOMREQUEST => $method,
            CURLOPT_RETURNTRANSFER => true,
            CURLOPT_CONNECTTIMEOUT => 3,
            CURLOPT_TIMEOUT => 30,
            CURLOPT_HTTPHEADER => ['Content-Type: application/json', 'Accept: application/json', 'X-Request-Id: ' . $this->requestId],
            CURLOPT_HEADERFUNCTION => function ($c, $line) use (&$respHeaders) {
                $parts = explode(':', $line, 2);
                if (count($parts) === 2) {
                    $respHeaders[strtolower(trim($parts[0]))] = trim($parts[1]);
                }
                return strlen($line);
            },
        ]);
        if ($body !== null) {
            curl_setopt($ch, CURLOPT_POSTFIELDS, $body);
        }
        $payload = curl_exec($ch);
        $status = (int) curl_getinfo($ch, CURLINFO_RESPONSE_CODE);
        $err = $payload === false ? curl_error($ch) : null;
        curl_close($ch);
        return [$status, $respHeaders['content-type'] ?? null, $payload === false ? '' : $payload, $err];
    }

    private function gatewayHealth(): string
    {
        $t = microtime(true);
        [$status, , $payload, $err] = $this->forward('GET', '/api/health', null);
        $model = $err === null ? json_decode($payload, true) : null;
        $db = $this->store?->ping() ?? ['configured' => false];
        $dbOk = !$db['configured'] || $db['reachable'];
        return $this->json([
            'status' => ($err === null && $status === 200 && $dbOk) ? 'healthy' : 'degraded',
            'database' => $db,
            'gateway' => ['name' => 'php-gateway', 'version' => self::VERSION, 'php' => PHP_VERSION],
            'model_service' => [
                'url' => $this->modelUrl,
                'reachable' => $err === null,
                'status_code' => $status,
                'latency_ms' => round((microtime(true) - $t) * 1000, 1),
                'health' => $model,
                'error' => $err,
            ],
        ]);
    }

    // ---------------------------------------------------------------- cache
    private function cacheFile(string $key): string
    {
        return $this->cacheDir . '/' . sha1($key) . '.json';
    }

    private function cacheGet(string $key, int $ttl): ?string
    {
        $f = $this->cacheFile($key);
        if (is_file($f) && (time() - (int) filemtime($f)) < $ttl) {
            $v = @file_get_contents($f);
            return $v === false ? null : $v;
        }
        return null;
    }

    private function cachePut(string $key, string $payload): void
    {
        if (!is_dir($this->cacheDir)) {
            @mkdir($this->cacheDir, 0700, true);
        }
        $tmp = $this->cacheFile($key) . '.' . $this->requestId;
        if (@file_put_contents($tmp, $payload) !== false) {
            @rename($tmp, $this->cacheFile($key));
        }
    }

    // ---------------------------------------------------------------- helpers
    private function corsHeaders(string $origin): array
    {
        if ($origin === '' || !in_array($origin, $this->allowedOrigins, true)) {
            return [];
        }
        return [
            'Access-Control-Allow-Origin' => $origin,
            'Vary' => 'Origin',
            'Access-Control-Allow-Methods' => 'GET, POST, OPTIONS',
            'Access-Control-Allow-Headers' => 'Content-Type, X-Request-Id',
            'Access-Control-Max-Age' => '600',
        ];
    }

    private function error(int $status, string $code, string $message, array $headers): array
    {
        return $this->finish($status, $headers + ['Content-Type' => 'application/json'],
            $this->json(['error' => $code, 'message' => $message, 'request_id' => $this->requestId]));
    }

    private function finish(int $status, array $headers, string $body): array
    {
        $headers['X-Response-Time'] = round((microtime(true) - $this->started) * 1000, 1) . 'ms';
        $headers += ['Content-Type' => 'application/json'];
        return [$status, $headers, $body];
    }

    private function json(array $data): string
    {
        return json_encode($data, JSON_UNESCAPED_SLASHES | JSON_THROW_ON_ERROR);
    }
}
