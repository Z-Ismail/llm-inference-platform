# 0003. Gateway API with Envoy Gateway in front of the model servers

Date: 2026-12-19. Status: accepted.

## Context

Clients need one stable endpoint. Later milestones route between model pools
and on cache state, which plain Kubernetes Services cannot do.

## Decision

Use the Gateway API with Envoy Gateway (v1.10.1). For now one `HTTPRoute`
sends `/v1` to the small pool. Model-aware and cache-aware routing will use the
Gateway API Inference Extension (`InferencePool` with an endpoint picker), which
plugs into the same Gateway.

## Alternatives

- **Ingress-NGINX:** no path to the Inference Extension, and Ingress is frozen.
- **A custom proxy:** more code to own, and no standard model for routing rules.

## Consequences

One more controller in the cluster. Request timeouts are set on the route
(300 s) because streaming completions outlive default proxy timeouts.
