# 0004. Autoscale on requests in the engine, not CPU or GPU use

Date: 2026-12-19. Status: accepted.

## Context

A model server's CPU or GPU use is high whenever it is busy, whether it is
keeping up or falling behind, so it says little about whether users are
waiting. Request rate alone ignores how long each request runs.

## Decision

KEDA scales each model pool on `vllm:num_requests_running +
vllm:num_requests_waiting`, summed across the pool's pods and read from
Prometheus every 5 seconds, with a target per replica (4 on CPU). Scale-up adds
one pod every 15 s with no stabilisation window; scale-down waits 60 s, then
removes one pod every 30 s.

## Alternatives

- **HPA on CPU:** pegged at 100% under any load on CPU inference, useless as a
  signal.
- **Time to first token as the signal:** closer to what users feel, but it lags
  (it is measured after the queue has grown) and is noisy at low traffic.
- **KEDA HTTP add-on for scale to zero:** holds requests while a pod starts.
  Deferred to the large pool, where a cold start is long enough to measure.

## Consequences

- Scaling reacts to queue build-up within one polling interval plus pod start
  time. CI records both and fails if the pool does not scale out under a burst
  and back in afterwards.
- The target per replica must be retuned per model and hardware: it is a
  trade-off between batch efficiency and per-token latency.
