# Kubernetes Incident Remediation for k3s


[![License: Apache 2.0](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](LICENSE)
[![CI](https://github.com/sunkaradp/k3s-ai-remediation/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/sunkaradp/k3s-ai-remediation/actions/workflows/ci.yml)

A Kubernetes remediation service that connects alert context, local LLM-assisted diagnosis, policy evaluation and a small set of predefined runbooks.

The design goal is controlled automation: the model can recommend an action, but it cannot execute arbitrary commands. A policy layer decides whether a runbook is observed, sent for approval or eligible to run.

## Architecture

```mermaid
flowchart LR
    P[Prometheus] --> A[Alertmanager]
    A -->|webhook| R[Remediator API]
    R --> K[Kubernetes API]
    R --> L[Loki]
    R --> M[Local model]
    M -->|structured recommendation| R
    R --> G{Policy gate}
    G -->|OBSERVE| O[Audit only]
    G -->|APPROVAL| H[Human approval]
    G -->|AUTO, eligible actions| B[Allowlisted runbook]
    B --> K
```

## Design and safety controls

- **Constrained actions:** the model selects from named runbooks; it does not receive shell or Kubernetes command execution.
- **Policy ceiling:** `REMEDIATION_MODE` supports `OBSERVE`, `APPROVAL` and `AUTO`.
- **Risk separation:** medium-risk actions require human approval; automatic execution is restricted to eligible low-risk actions above the configured confidence threshold.
- **Safe defaults:** `DRY_RUN=true` by default; the production Kubernetes deployment requires a webhook bearer token.
- **Untrusted telemetry:** alert labels, events and logs are JSON-encoded before they are sent to the model; Loki selector values are escaped.
- **Fallback behavior:** invalid model output or an unavailable model falls back to rule-based diagnosis.
- **Least privilege:** the sample RoleBinding grants the service account access only in the `demo` workload namespace; context collection and runbooks both enforce the namespace allowlist.

## Available runbooks

| Runbook | Risk | Intended operation |
|---|---|---|
| `restart_pod` | Low | Delete a pod managed by a controller so it can be recreated |
| `scale_up` | Low | Increase replicas within the configured cap |
| `increase_memory` | Medium | Increase a workload memory limit within the configured cap |
| `rollback_deployment` | Medium | Request a Deployment rollout rollback |
| `none` | — | Take no action |

## Repository structure

```text
remediator/         FastAPI webhook, context collection, diagnosis, policy, runbooks and tests
deploy/remediator/  Kustomize manifests and RBAC
monitoring/         Prometheus stack values and alert rules
gitops/argocd/      Argo CD application definitions
terraform/          Example Hetzner infrastructure provisioning
chaos/              Fault-injection scenarios
.github/workflows/  Lint, tests, manifest validation, Terraform validation and image checks
```

## Local development

```bash
cd remediator
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
pytest -q
```

The repository also contains deployment examples for a k3s cluster. Review `terraform/terraform.tfvars.example` and the deployment manifests before applying anything to a real environment. Supply provider tokens and cluster-specific values through local, untracked configuration or your CI secret store.


## Try the webhook locally

This smoke test runs the API without a Kubernetes cluster. Keep the default policy mode at `OBSERVE`; the example demonstrates diagnosis and audit output, not a live cluster change.

Requirements: Python 3.12+.

```bash
cd remediator
python -m venv .venv
source .venv/bin/activate
pip install -e .
LLM_ENABLED=false uvicorn app.main:app --host 127.0.0.1 --port 8000
```

In a second terminal, check health and submit a sample Alertmanager v4 payload:

```bash
curl --fail http://127.0.0.1:8000/healthz

curl --fail --request POST http://127.0.0.1:8000/webhook/alertmanager \\
  --header 'Content-Type: application/json' \\
  --data '{
    "version": "4",
    "status": "firing",
    "receiver": "local-demo",
    "alerts": [{
      "status": "firing",
      "labels": {
        "alertname": "KubePodCrashLooping",
        "namespace": "demo",
        "pod": "api-7d9c8f"
      },
      "annotations": {"summary": "Demo pod is restarting"}
    }]
  }'
```

With `LLM_ENABLED=false`, the deterministic rule-based fallback is used. Since the default `REMEDIATION_MODE` is `OBSERVE`, the response should report an observe-only decision. The API also exposes Prometheus metrics at `/metrics`.

### Before connecting a cluster

The Kubernetes deployment requires a webhook bearer token. Create the namespace and
Secret before applying the full Kustomize bundle:

```bash
kubectl apply -f deploy/remediator/namespace.yaml
kubectl -n remediation create secret generic remediator-webhook \\
  --from-literal=WEBHOOK_TOKEN="$(openssl rand -hex 32)"
kubectl apply -k deploy/remediator
```

Configure the Alertmanager receiver to send the same value in its
`Authorization: Bearer <token>` header. The token is not stored in Git. If the
Secret or key is missing, the application refuses to start. Local development
keeps webhook auth optional unless `WEBHOOK_AUTH_REQUIRED=true` is set.

- Keep `REMEDIATION_MODE=OBSERVE` and `DRY_RUN=true` for initial validation.
- The sample Kustomize bundle grants access only in the `demo` namespace. For another workload namespace, create a RoleBinding there for the `remediator` ClusterRole and update `REMEDIATION_ALLOWED_NAMESPACES`; do not replace it with a cluster-wide binding.
- Review the namespace allowlist, service account RBAC, resource limits and network access.
- Configure and test the Ollama endpoint separately if LLM diagnosis is enabled.
- Do not switch to `APPROVAL` or `AUTO` until the approval path, rollback behavior and runbooks have been validated in a disposable cluster.

## Current implementation status

The initial service milestone includes the webhook, context collection, rule-based and LLM-assisted diagnosis, policy evaluation, runbooks, tests and CI configuration.

The end-to-end cluster deployment, approval integration and chaos-test verification are tracked separately in the roadmap. The results table is intentionally not populated until repeatable test evidence is available.

| Scenario | Diagnosis | Remediation | Recovery time |
|---|---|---|---|
| OOMKilled | Not yet reported | Not yet reported | Not yet measured |
| CrashLoopBackOff | Not yet reported | Not yet reported | Not yet measured |
| Bad image tag | Not yet reported | Not yet reported | Not yet measured |

## Roadmap

- [x] Initial service, policy layer, runbooks, tests and CI
- [ ] Provision and validate the target k3s cluster
- [ ] Verify alert delivery and GitOps synchronization
- [ ] Complete local-model and human-approval integration
- [ ] Run the chaos suite and publish measured outcomes

## Architecture and verification evidence

- [Architecture diagram and trust boundaries](docs/architecture.md)
- [CI checks, implemented scope and evidence gaps](docs/evidence.md)

## Related work

This project builds on [k8s-platform-intelligence](https://github.com/sunkaradp/k8s-platform-intelligence), which explores early warning signals for node memory pressure and intentionally stops at observe-only recommendations.
