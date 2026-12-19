#!/usr/bin/env bash
# Checks the gateway serves the model list and one completion.
set -euo pipefail
BASE_URL="${1:-http://localhost:8080}"
MODEL="${MODEL:-qwen3-0.6b}"

for i in $(seq 1 30); do
  if curl -fsS "$BASE_URL/v1/models" >/tmp/models.json; then break; fi
  sleep 5
done
python3 -c "import json,sys; ids=[m['id'] for m in json.load(open('/tmp/models.json'))['data']]; print('models:', ids); sys.exit(0 if '$MODEL' in ids else 1)"

curl -fsS "$BASE_URL/v1/chat/completions" -H 'content-type: application/json' -d "{
  \"model\": \"$MODEL\", \"max_tokens\": 32, \"temperature\": 0,
  \"chat_template_kwargs\": {\"enable_thinking\": false},
  \"messages\": [{\"role\": \"user\", \"content\": \"Name one prime number.\"}]
}" | tee /tmp/completion.json | python3 -c "import json,sys; r=json.load(sys.stdin); print('reply:', r['choices'][0]['message']['content'][:200]); print('usage:', r['usage'])"
