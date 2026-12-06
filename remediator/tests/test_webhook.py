from types import SimpleNamespace

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from app import context, diagnose, main
from app.models import Context
from app.policy import Tier

client = TestClient(main.app)


def payload(alertname: str, status: str = "firing") -> dict:
    return {
        "status": status,
        "receiver": "remediator",
        "alerts": [
            {
                "status": status,
                "labels": {"alertname": alertname, "namespace": "demo", "pod": "api-123"},
                "annotations": {},
            }
        ],
    }


def no_cluster(monkeypatch, mode: Tier):
    monkeypatch.setattr(context, "collect", lambda a: Context(alert=a))
    monkeypatch.setattr(diagnose, "LLM_ENABLED", False)
    monkeypatch.setenv("REMEDIATION_MODE", mode.value)


def test_healthz():
    assert client.get("/healthz").json() == {"status": "ok"}


def test_observe_mode_takes_no_action(monkeypatch):
    no_cluster(monkeypatch, Tier.OBSERVE)
    r = client.post("/webhook/alertmanager", json=payload("PodOOMKilled")).json()
    assert r[0]["tier"] == "OBSERVE" and r[0]["action"] == "observed only"


def test_medium_risk_waits_for_approval(monkeypatch):
    no_cluster(monkeypatch, Tier.AUTO)
    r = client.post("/webhook/alertmanager", json=payload("PodOOMKilled")).json()
    assert r[0]["diagnosis"]["runbook"] == "increase_memory"
    assert r[0]["tier"] == "APPROVAL"


def test_resolved_alerts_are_ignored(monkeypatch):
    no_cluster(monkeypatch, Tier.AUTO)
    r = client.post("/webhook/alertmanager", json=payload("PodOOMKilled", "resolved"))
    assert r.json() == []


def test_metrics_exposed():
    assert client.get("/metrics/").status_code == 200


def request_with_auth(authorization: str = ""):
    return SimpleNamespace(headers={"authorization": authorization})


def test_auth_is_optional_for_local_development():
    main.validate_webhook_auth("", False)
    main.authorize_webhook(request_with_auth(), "", False)


def test_required_auth_fails_closed_without_a_token():
    with pytest.raises(RuntimeError, match="WEBHOOK_AUTH_REQUIRED"):
        main.validate_webhook_auth("", True)


def test_required_auth_rejects_missing_or_invalid_bearer_token():
    with pytest.raises(HTTPException) as exc:
        main.authorize_webhook(request_with_auth(), "secret", True)
    assert exc.value.status_code == 401
    with pytest.raises(HTTPException):
        main.authorize_webhook(request_with_auth("Bearer wrong"), "secret", True)


def test_required_auth_accepts_valid_bearer_token():
    main.authorize_webhook(request_with_auth("Bearer secret"), "secret", True)
