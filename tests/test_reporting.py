"""Tests for report generation and dashboard."""
import pytest


def test_governance_report(client, sample_system_payload):
    created = client.post("/systems", json=sample_system_payload).json()
    r = client.get(f"/systems/{created['id']}/report?report_type=governance_summary")
    assert r.status_code == 200
    data = r.json()
    assert "content" in data
    assert "DevOps Release Copilot" in data["content"]
    assert data["report_type"] == "governance_summary"


def test_security_review_report(client, sample_system_payload):
    created = client.post("/systems", json=sample_system_payload).json()
    r = client.get(f"/systems/{created['id']}/report?report_type=security_review")
    assert r.status_code == 200
    assert "Security & Privacy Review" in r.json()["content"]


def test_production_readiness_report(client, sample_system_payload):
    created = client.post("/systems", json=sample_system_payload).json()
    r = client.get(f"/systems/{created['id']}/report?report_type=production_readiness")
    assert r.status_code == 200
    assert "Production & Operational Readiness" in r.json()["content"]


def test_customer_impact_report(client, sample_system_payload):
    created = client.post("/systems", json=sample_system_payload).json()
    r = client.get(f"/systems/{created['id']}/report?report_type=customer_impact")
    assert r.status_code == 200
    assert "Customer & Stakeholder Impact" in r.json()["content"]


def test_legacy_report_types_are_mapped(client, sample_system_payload):
    created = client.post("/systems", json=sample_system_payload).json()
    r = client.get(f"/systems/{created['id']}/report?report_type=eu_ai_act")
    assert r.status_code == 200
    assert r.json()["report_type"] == "security_review"


def test_full_report(client, sample_system_payload):
    created = client.post("/systems", json=sample_system_payload).json()
    # Add classification
    client.post(f"/systems/{created['id']}/classify", json={
        "questionnaire": {"has_privileged_access": True, "can_modify_production_systems": True},
        "assessed_by": "reviewer",
    })
    # Add approval
    client.post(f"/systems/{created['id']}/approve", json={
        "environment": "dev", "decision": "approve", "approver": "Alice"
    })
    r = client.get(f"/systems/{created['id']}/report?report_type=full")
    assert r.status_code == 200
    content = r.json()["content"]
    assert "Security & Privacy Review" in content
    assert "Production & Operational Readiness" in content
    assert "Customer & Stakeholder Impact" in content
    assert "Evidence Pack Checklist" in content


def test_dashboard_summary_empty(client):
    r = client.get("/dashboard/summary")
    assert r.status_code == 200
    data = r.json()
    assert data["total_systems"] == 0
    assert data["overdue_reviews"] == 0


def test_dashboard_summary_with_systems(client, sample_system_payload):
    client.post("/systems", json=sample_system_payload)
    r = client.get("/dashboard/summary")
    assert r.status_code == 200
    data = r.json()
    assert data["total_systems"] == 1
    assert data["missing_evidence"] == 1  # no evidence uploaded


def test_report_not_found(client):
    r = client.get("/systems/nonexistent/report")
    assert r.status_code == 404


def test_log_incident(client, sample_system_payload):
    created = client.post("/systems", json=sample_system_payload).json()
    r = client.post(f"/systems/{created['id']}/incidents", json={
        "incident_type": "model_drift",
        "severity": "high",
        "description": "Model accuracy dropped below threshold",
        "remediation": "Retrain with recent data",
    })
    assert r.status_code == 201
    assert r.json()["severity"] == "high"
