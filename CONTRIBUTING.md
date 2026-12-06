# Contributing

Thanks for taking an interest in Kubernetes Incident Remediation for k3s.

## Before opening a change

- Read the [README](README.md), [architecture](docs/architecture.md), [verification notes](docs/evidence.md) and [security policy](SECURITY.md).
- Keep changes aligned with the project's constrained-runbook model.
- Do not add credentials, kubeconfigs, customer telemetry or production manifests.
- Keep claims and measurements reproducible; label planned work as planned.

## Local checks

From the repository root:

```bash
cd remediator
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
ruff check .
ruff format --check .
pytest -q
```

For infrastructure or manifest changes, also render and validate the Kustomize bundle and run Terraform validation from `terraform/`. CI runs the repository's automated checks.

## Safety expectations

- Preserve OBSERVE and DRY_RUN as safe defaults.
- Keep model output constrained to validated runbook names and bounded parameters.
- Maintain namespace allowlists and least-privilege RBAC.
- Treat alert labels, events, logs and model responses as untrusted.
- Do not enable AUTO mode in examples or tests that target a real cluster.
- Add tests for policy boundaries and failure paths when changing action logic.

## Pull requests

Explain the problem, summarize the change, list tests run and note any operational or security implications. Include updated documentation when behavior or setup changes.
