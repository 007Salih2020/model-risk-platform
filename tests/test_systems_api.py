"""Tests for AI System CRUD API."""
import pytest


def test_create_system(client, sample_system_payload):
    r = client.post("/systems", json=sample_system_payload)
    assert r.status_code == 201
    data = r.json()
    assert data["name"] == "DevOps Release Copilot"
    assert data["system_type"] == "agentic_workflow"
    assert data["approval_status"] == "draft"
    assert "id" in data


def test_list_systems_empty(client):
    r = client.get("/systems")
    assert r.status_code == 200
    assert r.json()["total"] == 0


def test_list_systems(client, sample_system_payload):
    client.post("/systems", json=sample_system_payload)
    r = client.get("/systems")
    assert r.status_code == 200
    assert r.json()["total"] == 1


def test_get_system(client, sample_system_payload):
    created = client.post("/systems", json=sample_system_payload).json()
    r = client.get(f"/systems/{created['id']}")
    assert r.status_code == 200
    assert r.json()["id"] == created["id"]


def test_get_system_not_found(client):
    r = client.get("/systems/nonexistent-id")
    assert r.status_code == 404


def test_update_system(client, sample_system_payload):
    created = client.post("/systems", json=sample_system_payload).json()
    r = client.put(f"/systems/{created['id']}", json={"version": "3.0.0", "description": "Updated"})
    assert r.status_code == 200
    assert r.json()["version"] == "3.0.0"


def test_delete_system(client, sample_system_payload):
    created = client.post("/systems", json=sample_system_payload).json()
    r = client.delete(f"/systems/{created['id']}")
    assert r.status_code == 204
    r2 = client.get(f"/systems/{created['id']}")
    assert r2.status_code == 404


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"
