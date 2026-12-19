set -uo pipefail
URL="${1:?Usage: health_check.sh <url> <max_tries>}"
MAX_TRIES="${2:-10}"
for i in $(seq 1 "$MAX_TRIES"); do
  code=$(curl -s -o /tmp/health_body.json -w "%{http_code}" "$URL" || echo "000")
  if [ "$code" = "200" ]; then
    echo "[health_check] OK on attempt $i -> $URL responded 200"
    cat /tmp/health_body.json
    exit 0
  fi
  echo "[health_check] attempt $i/$MAX_TRIES: got HTTP $code, retrying in 1s..."
  sleep 1
done
echo "[health_check] FAILED after $MAX_TRIES attempts -> $URL never returned 200"
exit 1