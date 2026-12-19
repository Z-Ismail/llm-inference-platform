#!/usr/bin/env bash
# Fails unless Prometheus has scraped vLLM's metrics.
set -euo pipefail
kubectl -n monitoring port-forward svc/kps-kube-prometheus-stack-prometheus 9090:9090 >/dev/null 2>&1 &
PF=$!
trap 'kill $PF' EXIT
sleep 5
for q in 'vllm:num_requests_running' 'vllm:generation_tokens_total' 'vllm:time_to_first_token_seconds_count'; do
  n=$(curl -fsS --get http://localhost:9090/api/v1/query --data-urlencode "query=$q" | python3 -c 'import json,sys; print(len(json.load(sys.stdin)["data"]["result"]))')
  echo "$q: $n series"
  [ "$n" -gt 0 ] || { echo "missing $q"; exit 1; }
done
