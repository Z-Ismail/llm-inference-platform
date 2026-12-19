#!/usr/bin/env bash
# Drives the small pool past its scaling target and records replicas over time.
# Passes if KEDA adds a replica under load and removes it after.
set -euo pipefail
BASE_URL="${1:-http://localhost:8080}"
OUT="${OUT:-results/ci/scale}"
mkdir -p "$OUT"
NS=inference

sample() {
  local desired ready
  read -r desired ready < <(kubectl -n $NS get deploy vllm-small -o jsonpath='{.spec.replicas} {.status.readyReplicas}')
  echo "$(date +%s),$1,${desired:-0},${ready:-0}"
}

echo "t,phase,desired_replicas,ready_replicas" > "$OUT/replicas.csv"
python -m loadgen.cli --base-url "$BASE_URL" --rate 1.5 --duration 150 --max-tokens 96 \
  --title "Burst: 1.5 req/s for 150 s, 96 output tokens" --out "$OUT/burst.json" \
  --markdown "$OUT/burst.md" > "$OUT/burst.log" 2>&1 &
LOAD=$!

max=1
while kill -0 $LOAD 2>/dev/null; do
  line=$(sample load); echo "$line" >> "$OUT/replicas.csv"
  { echo "# $(date +%s)"; kubectl top pods -n $NS --no-headers 2>/dev/null; } >> "$OUT/memory.txt" || true
  r=${line##*,}; [ "$r" -gt "$max" ] && max=$r
  sleep 5
done
wait $LOAD
echo "peak ready replicas under load: $max"

down=0
for i in $(seq 1 60); do
  line=$(sample cooldown); echo "$line" >> "$OUT/replicas.csv"
  if [ "${line##*,}" -le 1 ]; then down=1; break; fi
  sleep 5
done

kubectl -n $NS get events --sort-by=.lastTimestamp | grep -iE 'scaled|vllm-small' > "$OUT/events.txt" || true
python3 scripts/scale_report.py "$OUT" > "$OUT/report.md"
cat "$OUT/report.md"

[ "$max" -ge 2 ] || { echo "FAIL: never scaled out"; exit 1; }
[ "$down" -eq 1 ] || { echo "FAIL: did not scale back in"; exit 1; }
