# 0006. The always-on cluster is run by Argo CD from this repository

Date: 2026-12-19. Status: accepted.

## Context

CI clusters live for 25 minutes. Watching dashboards over days, and trying
changes against a cluster that keeps state, needs one that stays up, at no
cost. Oracle Cloud's Always Free tier gives one Arm VM with 2 OCPU and 12 GB.

## Decision

- Single-node k3s on that VM, bootstrapped by cloud-init.
- Argo CD syncs an app of apps from `deploy/argocd/clusters/oracle`: CRDs,
  Envoy Gateway and the AI gateway, kube-prometheus-stack, KEDA, the endpoint
  pickers, the Arm model-server overlay and the routes, in sync waves.
- Helm charts are pinned in the Application specs; values come from this
  repository through Argo CD's multi-source `$values` reference.
- Nothing but SSH is exposed; the API server, Grafana and the gateway are
  reached through an SSH tunnel.
- The same Applications are bootstrapped on k3d in CI (`clusters/ci`, which
  swaps in the x86 image) on every change under `deploy/`.

## Consequences

- A change merged to `main` reaches the cluster without anyone running kubectl.
- Arm capacity in Always Free regions is often exhausted; creating the VM may
  need retries.
- 12 GB holds one small-model replica, so autoscaling is exercised in CI and
  on the GPU node, not here.
