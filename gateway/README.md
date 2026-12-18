# PHP API gateway

The browser never talks to the Python model service directly. Every `/api` call goes through this PHP 8.3 gateway:

```
Angular (nginx :8081) ──/api──► PHP gateway (:8080) ──► Flask model service (:5000, PaperDNN models)
```

| Route | Behaviour |
| --- | --- |
| `GET /api/health` | forwarded |
| `GET /api/model/info`, `/api/features`, `/api/analytics` | forwarded, cached for 60 s (`X-Cache: HIT/MISS`) |
| `POST /api/predict` | validated (`features` object of numbers, `configuration` string), then forwarded |
| `POST /api/predict/batch` | validated (`records`, 1–1000 items), then forwarded |
| `GET /api/gateway/health` | gateway status plus model-service reachability and latency |
| `GET /api/gateway/routes` | list of allowed routes |

Anything else returns 404/405 without reaching the model. Errors are JSON (`error`, `message`, `request_id`); a model outage returns 502. Every response carries `X-Request-Id`, `X-Gateway` and `X-Response-Time`. CORS is limited to the origins in `CORS_ORIGINS`.

Configuration: `MODEL_API_URL` (default `http://backend:5000`), `CORS_ORIGINS`, `GATEWAY_CACHE_DIR`.

```bash
php gateway/tests/unit.php                                   # no model service needed
MODEL_API_URL=http://127.0.0.1:5000 php -S 127.0.0.1:8080 -t gateway/public gateway/public/index.php
GATEWAY=http://127.0.0.1:8080 bash gateway/tests/integration.sh   # needs the Flask service running
```
