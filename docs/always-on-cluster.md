# Always-on cluster on Oracle Cloud Always Free

One Arm VM runs k3s; Argo CD keeps it in sync with `main`. Cost: £0 within the
Always Free limits (Arm: 2 OCPU and 12 GB in total per tenancy).

## Create the VM

1. Oracle Cloud console, Compute, Instances, Create instance.
2. Image: Canonical Ubuntu 24.04 (aarch64). Shape: VM.Standard.A1.Flex,
   2 OCPU, 12 GB.
3. Boot volume: 100 GB (inside the free 200 GB).
4. Add your SSH public key.
5. Advanced options, Management, cloud-init script: paste
   `infra/oracle/cloud-init.yaml`.
6. Create. If the region reports no Arm capacity, retry later or pick another
   availability domain.

Setup takes about 15 minutes after boot (k3s, Argo CD, then the charts and
the model download).

## Use it

```sh
# API server, Grafana and the gateway over SSH; nothing else is opened.
ssh -N -L 6443:127.0.0.1:6443 ubuntu@<vm-ip> &
scp ubuntu@<vm-ip>:/etc/rancher/k3s/k3s.yaml ~/.kube/oracle.yaml
export KUBECONFIG=~/.kube/oracle.yaml

kubectl -n argocd get applications          # all Synced / Healthy
make grafana                                # http://localhost:3000, admin/admin
kubectl -n inference port-forward svc/$(kubectl -n inference get svc -l gateway.envoyproxy.io/owning-gateway-name=inference -o name | cut -d/ -f2) 8080:80 &
make smoke load
```

Argo CD UI: `kubectl -n argocd port-forward svc/argocd-server 8443:443`, user
`admin`, password from
`kubectl -n argocd get secret argocd-initial-admin-secret -o jsonpath='{.data.password}' | base64 -d`.

## What runs here

The arm overlay (`deploy/overlays/arm`) with one replica of the small pool
(Qwen3 0.6B, CPU), both endpoint pickers, the AI gateway, Prometheus,
Grafana and KEDA. The large pool needs the GPU node.
