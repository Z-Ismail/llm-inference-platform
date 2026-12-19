# llm-inference-platform

Serving open-weight LLMs on Kubernetes: vLLM behind a gateway, autoscaling on
queue depth with KEDA, routing between a small and a large model, and the cost
of a million tokens measured on real hardware.

## Status

Just started. Nothing is built yet and there are no results.

## Plan

| Milestone | What | Where it runs |
| --- | --- | --- |
| 1. Stack | k3d cluster, vLLM (CPU build, small Qwen3 model), gateway, Prometheus and Grafana, smoke and load tests | GitHub Actions |
| 2. Autoscaling and routing | KEDA on vLLM's waiting-request metric with scale to zero; small/large model pools; prefix-cache-aware routing; cold-start cost measured | GitHub Actions |
| 3. Always-on cluster | k3s on an Arm VM, deployed with Argo CD | Oracle Cloud Always Free |
| 4. GPU runs | One L4 node: batching, quantisation and prefix caching compared; cost per million tokens | Rented GPU VM, scripted create and teardown |
| 5. Results | Benchmark tables, cost figures, decisions | This README and `docs/` |

Design decisions are recorded as ADRs in `docs/decisions/`.
