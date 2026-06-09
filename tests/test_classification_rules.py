"""Tests for deterministic enterprise AI classification rules engine."""
from src.classification.rules_engine import classify


def test_privileged_access_is_high():
    result = classify({"has_privileged_access": True, "has_human_review": True})
    assert result.proposed_risk_class == "high"
    assert any("privileged" in rule.lower() for rule in result.triggered_rules)


def test_security_incident_workflow_is_high():
    result = classify({"influences_security_incidents": True})
    assert result.proposed_risk_class == "high"


def test_production_modification_is_high():
    result = classify({"can_modify_production_systems": True})
    assert result.proposed_risk_class == "high"


def test_unacceptable_autonomous_identity_access():
    result = classify({
        "impacts_identity_or_access": True,
        "has_human_review": False,
        "is_fully_automated": True,
    })
    assert result.proposed_risk_class == "unacceptable"


def test_customer_facing_limited():
    result = classify({"is_customer_facing": True})
    assert result.proposed_risk_class == "limited"


def test_internal_productivity_minimal():
    result = classify({"is_internal_productivity_only": True})
    assert result.proposed_risk_class == "minimal"


def test_sandbox_minimal():
    result = classify({"is_experimental_sandbox": True})
    assert result.proposed_risk_class == "minimal"


def test_empty_answers_minimal():
    result = classify({})
    assert result.proposed_risk_class == "minimal"


def test_high_risk_has_required_controls():
    result = classify({"has_privileged_access": True})
    assert len(result.required_controls) > 0
    assert any("security review" in c.lower() or "approval" in c.lower() for c in result.required_controls)


def test_unacceptable_has_halt_control():
    result = classify({"impacts_identity_or_access": True, "has_human_review": False, "is_fully_automated": True})
    assert any("halt" in c.lower() or "prohibited" in c.lower() for c in result.required_controls)


def test_classification_via_api(client, sample_system_payload):
    created = client.post("/systems", json=sample_system_payload).json()
    r = client.post(f"/systems/{created['id']}/classify", json={
        "questionnaire": {"has_privileged_access": True, "has_human_review": True},
        "assessed_by": "test_reviewer",
    })
    assert r.status_code == 200
    data = r.json()
    assert data["deterministic_classification_result"] == "high"
    assert data["final_decision"] == "high"


def test_legacy_credit_flag_still_maps_to_high():
    result = classify({"influences_credit_or_lending": True})
    assert result.proposed_risk_class == "high"
