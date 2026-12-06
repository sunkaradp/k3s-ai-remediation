# Security Policy

## Supported scope

This repository is an experimental Kubernetes remediation project. It is not a managed service and must not be connected to production clusters without an independent review of its code, permissions, configuration and operational controls.

Security reports are welcome for the current default branch.

## Reporting a vulnerability

Please do not publish exploitable details, credentials, cluster identifiers or customer data in a public issue. Use GitHub's private vulnerability reporting feature for this repository if it is enabled. Otherwise, contact the repository maintainer through the email address on the GitHub profile and include a concise description, affected path or component, impact and safe reproduction steps.

Do not include live kubeconfigs, cloud credentials, tokens, private keys or real customer telemetry.

## Security boundaries

- The default mode is observe-only and dry-run.
- The model is intended to select from predefined runbooks; it must not receive arbitrary shell or Kubernetes command execution.
- The sample RBAC is namespace-scoped. Review any changes to Roles, RoleBindings, service accounts and namespace allowlists.
- Treat alerts, logs, annotations and model output as untrusted input.
- Validate the approval path and runbooks in a disposable cluster before enabling actions.
- Never test destructive remediation against production infrastructure.

## Disclosure

Please allow reasonable time for investigation and a fix before sharing vulnerability details publicly. This project has no formal security response SLA.
