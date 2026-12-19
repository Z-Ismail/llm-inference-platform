# 0005. Route by model with Envoy AI Gateway and an endpoint picker per pool

Date: 2026-12-19. Status: accepted. Amends 0003.

## Context

Clients name a model in the request body. Each model runs as its own pool of
vLLM replicas. Within a pool, round-robin load balancing ignores what matters
for LLMs: how deep each replica's queue is, how full its KV cache is, and
whether it already holds the prompt's prefix in cache.

## Decision

- **Between pools:** Envoy AI Gateway (v1.3.0) on top of Envoy Gateway reads the
  `model` field from the body and matches an `AIGatewayRoute` rule per model.
- **Within a pool:** each pool is a Gateway API Inference Extension
  `InferencePool` with its own endpoint picker (llm-d router v1.1.0), scoring
  replicas on queue depth, KV cache use and prefix cache affinity.
- Pools are installed with the upstream `llm-d-router-gateway` chart, one
  release per pool.

## Alternatives

- **Body-based routing as a separate ext_proc service:** what the AI gateway
  does internally, with one more component to run.
- **kgateway or Istio:** both support InferencePool, but would replace the
  Envoy Gateway set up in 0003 for no gain at this size.
- **Model name in the URL path:** simple, but not what OpenAI-compatible clients
  send.

## Consequences

- Adding a model is a Deployment, a Helm release and one route rule.
- The endpoint picker's prefix-cache benefit only shows with several replicas
  and repeated long prefixes; it is measured on the GPU node, where it matters.
- On the CI runner (4 cores, 16 GB) a second real model ran the node out of
  memory, so in CI the large pool serves a stand-in, Qwen2.5 0.5B, and is
  deployed only after the autoscaling test. The real large model runs on the GPU
  node.
