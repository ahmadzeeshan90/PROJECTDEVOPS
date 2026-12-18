# PHP API gateway

The browser never talks to the Python model service directly. Every `/api` call goes through this PHP 8.3 gateway:

```
Angular (nginx :8081) ──/api──► PHP gateway (:8080) ──► Flask model service (:5000, PaperDNN models)
                                        └──► MySQL (predictions table) ◄── phpMyAdmin (:8082)
```

| Route | Behaviour |
| --- | --- |
| `GET /api/health` | forwarded |
| `GET /api/model/info`, `/api/features`, `/api/analytics` | forwarded, cached for 60 s (`X-Cache: HIT/MISS`) |
| `POST /api/predict` | validated (`features` object of numbers, `configuration` string), then forwarded |
| `POST /api/predict/batch` | validated (`records`, 1–1000 items), then forwarded |
| `GET /api/predictions/history?limit=50&offset=0` | saved predictions from MySQL, newest first |
| `GET /api/predictions/stats` | counts by result and by feature configuration |
| `GET /api/predictions/item?id=N` | one saved prediction including its input features |
| `GET /api/gateway/health` | gateway status plus model-service reachability and latency |
| `GET /api/gateway/routes` | list of allowed routes |

Anything else returns 404/405 without reaching the model. Errors are JSON (`error`, `message`, `request_id`); a model outage returns 502. Every response carries `X-Request-Id`, `X-Gateway` and `X-Response-Time`. CORS is limited to the origins in `CORS_ORIGINS`.

## Database

Every successful prediction (single or batch) is written to the MySQL table `predictions` (schema in `db/schema.sql`). Each row holds the configuration, the result and probabilities, the input features as JSON, the latency, and the request id. A database outage never blocks a prediction: the response header `X-DB` reports `saved`, `error` or `off`.

With Docker Compose:

| What | Where |
| --- | --- |
| phpMyAdmin (browse the table) | http://localhost:8082 (user `gateway`, password `gateway_dev_password`, or `DB_PASSWORD` if you set it) |
| MySQL for desktop clients (Workbench, DBeaver) | `127.0.0.1:3306`, database `projectdevops` |
| History in the app | Prediction page → *Prediction History* |

Both ports are bound to 127.0.0.1, so only your own computer can reach them. Set `DB_PASSWORD` and `DB_ROOT_PASSWORD` in a `.env` file to replace the development defaults.

Configuration: `MODEL_API_URL` (default `http://backend:5000`), `DB_DSN`, `DB_USER`, `DB_PASSWORD`, `CORS_ORIGINS`, `GATEWAY_CACHE_DIR`.

```bash
php gateway/tests/unit.php                                   # no model service needed
MODEL_API_URL=http://127.0.0.1:5000 php -S 127.0.0.1:8080 -t gateway/public gateway/public/index.php
GATEWAY=http://127.0.0.1:8080 bash gateway/tests/integration.sh   # needs the Flask service running
```
