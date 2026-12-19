SHELL := /bin/bash
ENVOY_GATEWAY_VERSION ?= v1.10.1
KPS_VERSION ?= 96.9.1
KEDA_VERSION ?= 2.21.2
GIE_VERSION ?= v1.6.2
AIGW_VERSION ?= v1.3.0
ROUTER_VERSION ?= v1.1.0
BASE_URL ?= http://localhost:8080

.PHONY: cluster platform deploy deploy-large smoke routing-test load scale-test metrics grafana down test dashboard

cluster:            ## k3d cluster with the loadbalancer on :8080
	k3d cluster create --config cluster/k3d.yaml --wait

platform:           ## Envoy Gateway + AI gateway, inference CRDs, Prometheus/Grafana, KEDA
	kubectl apply --server-side -f https://github.com/kubernetes-sigs/gateway-api-inference-extension/releases/download/$(GIE_VERSION)/manifests.yaml
	helm upgrade --install eg oci://docker.io/envoyproxy/gateway-helm \
	  --version $(ENVOY_GATEWAY_VERSION) -n envoy-gateway-system --create-namespace \
	  -f deploy/gateway/eg-values.yaml -f deploy/gateway/eg-values-inferencepool.yaml
	# Envoy Gateway only turns ready once its extension server (the AI gateway) answers.
	helm upgrade --install aieg-crd oci://docker.io/envoyproxy/ai-gateway-crds-helm \
	  --version $(AIGW_VERSION) -n envoy-ai-gateway-system --create-namespace
	helm upgrade --install aieg oci://docker.io/envoyproxy/ai-gateway-helm \
	  --version $(AIGW_VERSION) -n envoy-ai-gateway-system --wait --timeout 10m
	kubectl -n envoy-gateway-system wait deploy/envoy-gateway --for=condition=Available --timeout=5m
	helm repo add prometheus-community https://prometheus-community.github.io/helm-charts >/dev/null
	helm upgrade --install kps prometheus-community/kube-prometheus-stack \
	  --version $(KPS_VERSION) -n monitoring --create-namespace -f deploy/monitoring/values.yaml --wait --timeout 10m
	kubectl apply -f deploy/monitoring/dashboard-vllm.yaml
	helm repo add kedacore https://kedacore.github.io/charts >/dev/null
	helm upgrade --install keda kedacore/keda --version $(KEDA_VERSION) -n keda --create-namespace --wait

deploy:             ## small model pool, endpoint pickers and routes
	kubectl apply -k deploy/base
	for pool in small large; do \
	  helm upgrade --install $$pool oci://ghcr.io/llm-d/charts/llm-d-router-gateway \
	    --version $(ROUTER_VERSION) -n inference -f deploy/router/values-$$pool.yaml --wait || exit 1; \
	done
	kubectl apply -f deploy/gateway/gateway.yaml
	kubectl -n inference rollout status deploy/vllm-small --timeout=20m
	kubectl -n inference wait --for=condition=Programmed gateway/inference --timeout=5m

deploy-large:       ## large model pool (after the scale test on CI, so both fit)
	kubectl apply -k deploy/large
	kubectl -n inference rollout status deploy/vllm-large --timeout=20m

smoke:
	scripts/smoke.sh $(BASE_URL)

routing-test:       ## each model reaches its own pool; mixed load across both
	scripts/routing_test.sh $(BASE_URL)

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
