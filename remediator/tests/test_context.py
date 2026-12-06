import json
import re

import pytest

from app.context import _loki_selector


def test_loki_selector_json_escapes_untrusted_label_values():
    namespace = 'demo",pod="other'
    pod = 'api\\",evil="true'
    selector = _loki_selector(namespace, pod)
    match = re.fullmatch(r"\{namespace=(.*), pod=(.*)\}", selector)
    assert match is not None
    assert json.loads(match.group(1)) == namespace
    assert json.loads(match.group(2)) == pod


def test_context_collection_rejects_namespaces_outside_allowlist(monkeypatch):
    from app import context
    from app.models import Alert

    monkeypatch.setattr(context, "ALLOWED_NAMESPACES", {"demo"})
    monkeypatch.setattr(context, "_k8s", lambda: pytest.fail("Kubernetes API must not be called"))
    monkeypatch.setattr(context, "_loki_logs", lambda *_: pytest.fail("Loki must not be queried"))

    result = context.collect(
        Alert(
            status="firing",
            labels={"alertname": "PodOOMKilled", "namespace": "other", "pod": "api-123"},
        )
    )
    assert result.errors == ["alert namespace is not allowlisted for context collection"]
    assert result.logs == ""
