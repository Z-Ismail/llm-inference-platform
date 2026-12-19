#!/usr/bin/env bash
# Checks model-based routing: each model name reaches its own pool, then runs
# mixed load across both and reports per-model latency.
set -euo pipefail
BASE_URL="${1:-http://localhost:8080}"
OUT="${OUT:-results/ci/routing}"
mkdir -p "$OUT"

for model in qwen3-0.6b qwen2.5-0.5b; do
  got=$(curl -fsS "$BASE_URL/v1/chat/completions" -H 'content-type: application/json' -d "{
    \"model\": \"$model\", \"max_tokens\": 16, \"temperature\": 0,
        \"messages\": [{\"role\": \"user\", \"content\": \"Say hello.\"}]}" \
    | python3 -c 'import json,sys; print(json.load(sys.stdin)["model"])')
  echo "asked for $model, served by $got"
  [ "$got" = "$model" ] || { echo "FAIL: wrong pool"; exit 1; }
done

python -m loadgen.cli --base-url "$BASE_URL" --model qwen3-0.6b --rate 0.5 --duration 90 \
  --title "Mixed load: qwen3-0.6b at 0.5 req/s" --out "$OUT/small.json" --markdown "$OUT/report.md" &
A=$!
python -m loadgen.cli --base-url "$BASE_URL" --model qwen2.5-0.5b --rate 0.25 --duration 90 \
  --title "Mixed load: qwen2.5-0.5b at 0.25 req/s" --out "$OUT/large.json" --markdown "$OUT/report.md" &
B=$!
wait $A; wait $B

# Each pool's engine counted only its own model's requests.
kubectl -n monitoring port-forward svc/kps-kube-prometheus-stack-prometheus 9090:9090 >/dev/null 2>&1 &
PF=$!; trap 'kill $PF' EXIT; sleep 5
{
  echo; echo "Successful requests per pool (vLLM counters):"; echo
  python3 scripts/prom_query.py http://localhost:9090 \
    'sum by (pool, model_name) (vllm:request_success_total{namespace="inference"})' pool model_name
} >> "$OUT/report.md"
cat "$OUT/report.md"
