<?php
declare(strict_types=1);

/**
 * Stores every successful prediction that passes through the gateway, and reads
 * them back for the history and statistics routes. Works with MySQL (production)
 * and SQLite (tests). Feature values are stored; client IP addresses are not.
 */
final class PredictionStore
{
    private ?PDO $pdo = null;

    public function __construct(
        private readonly string $dsn,
        private readonly ?string $user = null,
        private readonly ?string $password = null,
    ) {
    }

    public static function fromEnv(): ?self
    {
        $dsn = getenv('DB_DSN') ?: '';
        if ($dsn === '') {
            return null;
        }
        return new self($dsn, getenv('DB_USER') ?: null, getenv('DB_PASSWORD') ?: null);
    }

    public function driver(): string
    {
        return strtolower(strtok($this->dsn, ':'));
    }

    private function pdo(): PDO
    {
        if ($this->pdo === null) {
            $this->pdo = new PDO($this->dsn, $this->user, $this->password, [
                PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION,
                PDO::ATTR_DEFAULT_FETCH_MODE => PDO::FETCH_ASSOC,
                PDO::ATTR_TIMEOUT => 3,
                PDO::ATTR_EMULATE_PREPARES => false,
            ]);
            $this->ensureSchema();
        }
        return $this->pdo;
    }

    public function ensureSchema(): void
    {
        $pdo = $this->pdo ?? $this->pdo();
        if ($this->driver() === 'mysql') {
            $pdo->exec(file_get_contents(__DIR__ . '/../db/schema.sql'));
            return;
        }
        $pdo->exec('CREATE TABLE IF NOT EXISTS predictions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            request_id TEXT NOT NULL, source TEXT NOT NULL, configuration TEXT NOT NULL,
            prediction TEXT NOT NULL, class_id INTEGER, confidence REAL,
            benign_probability REAL, malware_probability REAL, model_version TEXT,
            feature_count INTEGER NOT NULL, features TEXT NOT NULL, latency_ms REAL,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)');
    }

    /** @param array<int,array{features:array,result:array}> $rows */
    public function record(string $requestId, string $source, array $rows, float $latencyMs): int
    {
        $pdo = $this->pdo();
        $st = $pdo->prepare('INSERT INTO predictions
            (request_id, source, configuration, prediction, class_id, confidence,
             benign_probability, malware_probability, model_version, feature_count, features, latency_ms)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)');
        $pdo->beginTransaction();
        try {
            foreach ($rows as $row) {
                $r = $row['result'];
                $st->execute([
                    $requestId,
                    $source,
                    (string) ($r['configuration'] ?? ''),
                    (string) ($r['prediction'] ?? ''),
                    isset($r['class_id']) ? (int) $r['class_id'] : null,
                    isset($r['confidence']) ? (float) $r['confidence'] : null,
                    isset($r['benign_probability']) ? (float) $r['benign_probability'] : null,
                    isset($r['malware_probability']) ? (float) $r['malware_probability'] : null,
                    isset($r['model_version']) ? (string) $r['model_version'] : null,
                    count($row['features']),
                    json_encode($row['features'], JSON_THROW_ON_ERROR | JSON_PRESERVE_ZERO_FRACTION),
                    round($latencyMs, 1),
                ]);
            }
            $pdo->commit();
        } catch (Throwable $e) {
            $pdo->rollBack();
            throw $e;
        }
        return count($rows);
    }

    public function history(int $limit, int $offset): array
    {
        $limit = max(1, min(200, $limit));
        $offset = max(0, $offset);
        $st = $this->pdo()->prepare("SELECT id, request_id, source, configuration, prediction, class_id, confidence,
                benign_probability, malware_probability, model_version, feature_count, latency_ms, created_at
            FROM predictions ORDER BY id DESC LIMIT $limit OFFSET $offset");
        $st->execute();
        $items = array_map(function (array $r): array {
            foreach (['id', 'class_id', 'feature_count'] as $k) {
                $r[$k] = $r[$k] === null ? null : (int) $r[$k];
            }
            foreach (['confidence', 'benign_probability', 'malware_probability', 'latency_ms'] as $k) {
                $r[$k] = $r[$k] === null ? null : (float) $r[$k];
            }
            return $r;
        }, $st->fetchAll());
        $total = (int) $this->pdo()->query('SELECT COUNT(*) FROM predictions')->fetchColumn();
        return ['total' => $total, 'limit' => $limit, 'offset' => $offset, 'items' => $items];
    }

    public function find(int $id): ?array
    {
        $st = $this->pdo()->prepare('SELECT * FROM predictions WHERE id = ?');
        $st->execute([$id]);
        $r = $st->fetch();
        if (!$r) {
            return null;
        }
        $r['features'] = json_decode((string) $r['features'], true);
        return $r;
    }

    public function stats(): array
    {
        $pdo = $this->pdo();
        $total = (int) $pdo->query('SELECT COUNT(*) FROM predictions')->fetchColumn();
        $byLabel = $pdo->query('SELECT prediction, COUNT(*) AS n, AVG(confidence) AS avg_confidence
            FROM predictions GROUP BY prediction ORDER BY n DESC')->fetchAll();
        $byConfig = $pdo->query('SELECT configuration, COUNT(*) AS n FROM predictions
            GROUP BY configuration ORDER BY n DESC')->fetchAll();
        $last = $pdo->query('SELECT MAX(created_at) FROM predictions')->fetchColumn();
        return [
            'total_predictions' => $total,
            'by_prediction' => array_map(fn ($r) => ['prediction' => $r['prediction'], 'count' => (int) $r['n'],
                'average_confidence' => $r['avg_confidence'] === null ? null : round((float) $r['avg_confidence'], 4)], $byLabel),
            'by_configuration' => array_map(fn ($r) => ['configuration' => $r['configuration'], 'count' => (int) $r['n']], $byConfig),
            'last_prediction_at' => $last ?: null,
        ];
    }

    public function ping(): array
    {
        try {
            $t = microtime(true);
            $this->pdo()->query('SELECT 1')->fetchColumn();
            return ['configured' => true, 'reachable' => true, 'driver' => $this->driver(),
                'latency_ms' => round((microtime(true) - $t) * 1000, 1)];
        } catch (Throwable $e) {
            $this->pdo = null;
            return ['configured' => true, 'reachable' => false, 'driver' => $this->driver(), 'error' => $e->getMessage()];
        }
    }
}
