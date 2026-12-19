# 0001. vLLM as the inference engine

Date: 2026-12-19. Status: accepted.

## Context

The platform serves open-weight chat models behind an OpenAI-compatible API, on
CPU in CI and on one NVIDIA L4 later. It needs continuous batching, prefix
caching, Prometheus metrics, and the same engine on both kinds of hardware so
CI results and GPU results come from the same code path.

## Decision

Use vLLM (pinned to v0.35.0), with the official `vllm/vllm-openai-cpu` image in
CI and on the Arm cluster, and the CUDA image on the GPU node.

## Alternatives

- **llama.cpp server:** excellent on CPU, but GGUF-only, a different batching
  model and different metrics. Results on CPU would not carry over to the GPU.
- **SGLang:** strong on GPU, but no maintained CPU image to run in CI.
- **TGI:** in maintenance mode upstream.

## Consequences

CPU numbers are for checking behaviour (autoscaling, routing, metrics), not
for comparing with GPU throughput. Model choice on CPU is limited to small
models (Qwen3 0.6B).
