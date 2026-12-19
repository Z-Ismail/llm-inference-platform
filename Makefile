SHELL := /bin/bash
ENVOY_GATEWAY_VERSION ?= v1.10.1
KPS_VERSION ?= 96.9.1
KEDA_VERSION ?= 2.21.2
BASE_URL ?= http://localhost:8080

.PHONY: cluster platform deploy smoke load scale-test metrics grafana down test dashboard

cluster:            ## k3d cluster with the loadbalancer on :8080
	k3d cluster create --config cluster/k3d.yaml --wait

platform:           ## Envoy Gateway and Prometheus/Grafana
	helm upgrade --install eg oci://docker.io/envoyproxy/gateway-helm \
	  --version $(ENVOY_GATEWAY_VERSION) -n envoy-gateway-system --create-namespace --wait
	helm repo add prometheus-community https://prometheus-community.github.io/helm-charts >/dev/null
	helm upgrade --install kps prometheus-community/kube-prometheus-stack \
	  --version $(KPS_VERSION) -n monitoring --create-namespace -f deploy/monitoring/values.yaml --wait --timeout 10m
	kubectl apply -f deploy/monitoring/dashboard-vllm.yaml
	helm repo add kedacore https://kedacore.github.io/charts >/dev/null
	helm upgrade --install keda kedacore/keda --version $(KEDA_VERSION) -n keda --create-namespace --wait

deploy:             ## model servers and routes
	kubectl apply -k deploy/base
	kubectl apply -f deploy/gateway/gateway.yaml
	kubectl -n inference rollout status deploy/vllm-small --timeout=20m
	kubectl -n inference wait --for=condition=Programmed gateway/inference --timeout=5m

smoke:
	scripts/smoke.sh $(BASE_URL)

load:
	python -m loadgen.cli --base-url $(BASE_URL) --rate 0.5 --duration 60

scale-test:         ## burst of load, then checks KEDA scaled out and back in
	scripts/scale_test.sh $(BASE_URL)

metrics:            ## raw vLLM metrics, for checking dashboard queries
	kubectl -n inference exec deploy/vllm-small -- python3 -c \
	  "import urllib.request;print(urllib.request.urlopen('http://localhost:8000/metrics').read().decode())"

grafana:            ## Grafana on http://localhost:3000 (admin/admin)
	kubectl -n monitoring port-forward svc/kps-grafana 3000:80

dashboard:
	python3 scripts/gen_dashboard.py

test:
	python -m pytest -q loadgen/tests

down:
	k3d cluster delete inference
