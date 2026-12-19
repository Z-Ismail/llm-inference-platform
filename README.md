# llm-inference-platform

Serving open-weight LLMs on Kubernetes: vLLM behind a gateway, autoscaling on
queue depth with KEDA, routing between a small and a large model, and the cost
of a million tokens measured on real hardware.

## Status

- Done: the stack (k3d, vLLM on CPU, Envoy Gateway, Prometheus and Grafana)
  is built and tested on a fresh cluster in CI on every push.
- Built, in CI: KEDA scales the small pool out under a burst and back in
  afterwards, on vLLM's running and waiting requests.
- Built, in CI: routing by model name (Envoy AI Gateway) to per-model pools,
  each with an endpoint picker that is queue-, KV-cache- and prefix-aware.
- In progress: an always-on cluster on Oracle Cloud Always Free, run by
  Argo CD from `deploy/argocd` ([setup](docs/always-on-cluster.md)).
- No results yet. CI timings are on CPU and only show behaviour.

## Run it

Needs Docker, k3d, Helm, kubectl and Python 3.11+. About 10 GB of free memory.

```sh
pip install -e '.[dev]'
make cluster platform deploy   # k3d cluster, gateway, monitoring, model server
make smoke                     # model list and one completion through the gateway
make load                      # 60 s of Poisson arrivals at 0.5 req/s
make scale-test                # burst of load; KEDA scales the pool out and back in
make deploy-large routing-test # second model; each model name reaches its own pool
make grafana                   # dashboard "vLLM serving" on http://localhost:3000
make down
```

## Layout

| Path | What |
| --- | --- |
| `cluster/` | k3d cluster config |
| `deploy/base/` | model server Deployments, Services and PodMonitor |
| `deploy/gateway/` | Gateway, model routes, Envoy Gateway values |
| `deploy/router/` | endpoint picker and InferencePool values per pool |
| `deploy/large/` | the second, larger model pool |
| `deploy/monitoring/` | kube-prometheus-stack values and the Grafana dashboard |
| `loadgen/` | open-loop load generator (TTFT, latency, tokens per second) |
| `deploy/argocd/` | Argo CD app of apps for the always-on cluster |
| `deploy/overlays/arm/` | Arm image and sizing for the always-on cluster |
| `infra/oracle/` | cloud-init for the Oracle Cloud VM |
| `docs/decisions/` | architecture decision records |

## Plan

| Milestone | What | Where it runs |
| --- | --- | --- |
| 1. Stack | k3d cluster, vLLM (CPU build, small Qwen3 model), gateway, Prometheus and Grafana, smoke and load tests | GitHub Actions |
| 2. Autoscaling and routing | KEDA on vLLM's waiting-request metric with scale to zero; small/large model pools; prefix-cache-aware routing; cold-start cost measured | GitHub Actions |
| 3. Always-on cluster | k3s on an Arm VM, deployed with Argo CD | Oracle Cloud Always Free |
| 4. GPU runs | One L4 node: batching, quantisation and prefix caching compared; cost per million tokens | Rented GPU VM, scripted create and teardown |
| 5. Results | Benchmark tables, cost figures, decisions | This README and `docs/` |

Design decisions are recorded as ADRs in `docs/decisions/`.
