#!/usr/bin/env bash
# End-to-end: PHP gateway in front of the real Flask model service.
# Usage: GATEWAY=http://127.0.0.1:8080 bash gateway/tests/integration.sh
set -euo pipefail
G="${GATEWAY:-http://127.0.0.1:8080}"

for i in $(seq 1 30); do
  curl -fsS "$G/api/gateway/health" | grep -q '"status":"healthy"' && break
  [ "$i" = 30 ] && { echo "gateway or model service not healthy"; curl -sS "$G/api/gateway/health" || true; exit 1; }
  sleep 2
done
echo "gateway healthy"

curl -fsS "$G/api/health" | grep -q '"status":"healthy"'
curl -fsS -o /dev/null -D - "$G/api/features" | grep -qi '^x-gateway: php/'
curl -fsS -o /dev/null -D - "$G/api/features" | grep -qi '^x-cache: HIT'
echo "metadata routes ok (second call served from cache)"

body=$(python3 - "$G" <<'PY'
import json, sys, urllib.request
cfg = json.load(urllib.request.urlopen(sys.argv[1] + "/api/features"))["configurations"]
key = next(iter(cfg)); feats = cfg[key]["features"] if isinstance(cfg[key], dict) else cfg[key]
names = [f if isinstance(f, str) else f["name"] for f in feats]
print(json.dumps({"features": {n: 0.0 for n in names}, "configuration": key.split()[0]}))
PY
)
curl -fsS -H 'Content-Type: application/json' -d "$body" "$G/api/predict" | grep -q '"prediction"'
curl -fsS -H 'Content-Type: application/json' -d "{\"records\":[$body,$body]}" "$G/api/predict/batch" | grep -q '"predictions"'
echo "single and batch prediction through the gateway ok"

if curl -fsS "$G/api/gateway/health" | grep -q '"configured":true'; then
  before=$(curl -fsS "$G/api/predictions/stats" | python3 -c "import json,sys;print(json.load(sys.stdin)['total_predictions'])")
  curl -fsS -D - -o /dev/null -H 'Content-Type: application/json' -d "$body" "$G/api/predict" | grep -qi '^x-db: saved'
  after=$(curl -fsS "$G/api/predictions/stats" | python3 -c "import json,sys;print(json.load(sys.stdin)['total_predictions'])")
  [ "$after" -eq $((before + 1)) ] || { echo "prediction was not stored ($before -> $after)"; exit 1; }
  curl -fsS "$G/api/predictions/history?limit=1" | grep -q '"prediction"'
  echo "predictions saved to the database and readable from history ($after rows)"
fi

code=$(curl -s -o /dev/null -w '%{http_code}' -H 'Content-Type: application/json' -d '{"configuration":"14"}' "$G/api/predict")
[ "$code" = 422 ] || { echo "expected 422 for invalid input, got $code"; exit 1; }
echo "invalid input rejected by the gateway (422)"
