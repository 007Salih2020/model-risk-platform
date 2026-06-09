"""Tests for approval workflow."""
import pytest


def test_approve_dev(client, sample_system_payload):
    created = client.post("/systems", json=sample_system_payload).json()
    r = client.post(f"/systems/{created['id']}/approve", json={
        "environment": "dev",
        "decision": "approve",
        "approver": "Alice",
        "comments": "Looks good for dev",
    })
    assert r.status_code == 201
    data = r.json()
    assert data["decision"] == "approve"
    assert data["environment"] == "dev"

    # System status should update
    sys = client.get(f"/systems/{created['id']}").json()
    assert sys["approval_status"] == "approved_dev"


def test_approve_staging(client, sample_system_payload):
    created = client.post("/systems", json=sample_system_payload).json()
    client.post(f"/systems/{created['id']}/approve", json={
        "environment": "staging", "decision": "approve", "approver": "Bob"
    })
    sys = client.get(f"/systems/{created['id']}").json()
    assert sys["approval_status"] == "approved_staging"


def test_approve_production(client, sample_system_payload):
    created = client.post("/systems", json=sample_system_payload).json()
    client.post(f"/systems/{created['id']}/approve", json={
        "environment": "production", "decision": "approve", "approver": "CISO"
    })
    sys = client.get(f"/systems/{created['id']}").json()
    assert sys["approval_status"] == "approved_production"


def test_reject(client, sample_system_payload):
    created = client.post("/systems", json=sample_system_payload).json()
    r = client.post(f"/systems/{created['id']}/approve", json={
        "environment": "production", "decision": "reject", "approver": "Auditor",
        "comments": "Missing fairness evidence",
    })
    assert r.status_code == 201
    sys = client.get(f"/systems/{created['id']}").json()
    assert sys["approval_status"] == "rejected"


def test_list_approvals(client, sample_system_payload):
    created = client.post("/systems", json=sample_system_payload).json()
    client.post(f"/systems/{created['id']}/approve", json={
        "environment": "dev", "decision": "approve", "approver": "Alice"
    })
    client.post(f"/systems/{created['id']}/approve", json={
        "environment": "staging", "decision": "approve", "approver": "Bob"
    })
    r = client.get(f"/systems/{created['id']}/approvals")
    assert r.status_code == 200
    assert r.json()["total"] == 2


def test_approve_nonexistent_system(client):
    r = client.post("/systems/bad-id/approve", json={
        "environment": "dev", "decision": "approve", "approver": "Alice"
    })
    assert r.status_code == 404
