# 0002. The whole stack runs in CI on k3d

Date: 2026-12-19. Status: accepted.

## Context

There is no always-on GPU, and laptops are not a reliable place to run a
Kubernetes cluster plus a model server. Every change should still be tested on
a real cluster.

## Decision

Each push creates a one-node k3d cluster on a GitHub-hosted runner (4 vCPU,
16 GB), installs Envoy Gateway and kube-prometheus-stack, deploys vLLM on CPU,
then runs a smoke test, two load runs and a check that Prometheus is scraping
vLLM. Load results go to the job summary and an artifact.

## Consequences

- A full run takes 15 to 25 minutes, most of it pulling the model server image
  and the model.
- Runner hardware varies between runs, so CI timings are indicative only.
- The same `make` targets work on any machine with Docker, k3d, Helm and kubectl.

## Sizing note (2026-12-20)

Measured with `kubectl top` during the burst test: each CPU replica of the small
pool uses about 6.4 GB (weights, a 2 GB KV cache and the runtime). Two replicas
fill most of the runner's 16 GB, and in early runs the node came under memory
pressure: control-plane liveness probes failed and streams were cut. Requests
are now 6 GiB with an 8 GiB limit, so the scheduler sees the real cost and an
overrun kills one pod rather than destabilising the node.
