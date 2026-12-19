"""Prints a Prometheus instant query as markdown bullets. Usage: prom_query.py URL QUERY [LABEL ...]"""
import json
import sys
import time
import urllib.parse
import urllib.request

url, query, labels = sys.argv[1], sys.argv[2], sys.argv[3:]
for attempt in range(10):
    try:
        with urllib.request.urlopen(f"{url}/api/v1/query?{urllib.parse.urlencode({'query': query})}") as r:
            result = json.load(r)["data"]["result"]
        break
    except OSError:
        time.sleep(2)
else:
    sys.exit(f"Prometheus not reachable at {url}")
for series in result:
    name = ", ".join(f"{k} {series['metric'].get(k, '?')}" for k in labels)
    print(f"- {name}: {float(series['value'][1]):.0f}")
