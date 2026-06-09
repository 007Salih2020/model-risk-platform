"""Pydantic schemas for risk classification."""
from datetime import datetime
from typing import Optional, Any
from pydantic import BaseModel


class QuestionnaireAnswers(BaseModel):
    # IT / enterprise AI criticality
    has_privileged_access: bool = False
    can_modify_production_systems: bool = False
    impacts_identity_or_access: bool = False
    influences_security_incidents: bool = False
    affects_customer_experience: bool = False
    can_take_external_actions: bool = False
    # Exposure
    is_customer_facing: bool = False
    impacts_fundamental_rights: bool = False
    impacts_significant_decisions: bool = False
    # Automation
    is_fully_automated: bool = False
    has_human_review: bool = True
    # Data
    processes_sensitive_data: bool = False
    processes_personal_data: bool = False
    # Scope
    is_internal_productivity_only: bool = False
    is_experimental_sandbox: bool = False
    # Monitoring
    has_monitoring: bool = False
    has_fallback: bool = False
    # Legacy banking fields kept for backwards compatibility with stored assessments
    influences_credit_or_lending: bool = False
    influences_fraud_detection: bool = False
    influences_identity_verification: bool = False
    influences_customer_eligibility: bool = False
    influences_aml_or_sanctions: bool = False


class ClassificationRequest(BaseModel):
    questionnaire: QuestionnaireAnswers
    reviewer_override: Optional[str] = None
    rationale: Optional[str] = None
    assessed_by: str = "system"


class ClassificationResult(BaseModel):
    proposed_risk_class: str
    triggered_rules: list[str]
    rationale_text: str
    required_controls: list[str]


class RiskAssessmentResponse(BaseModel):
    id: str
    ai_system_id: str
    assessment_version: int
    questionnaire_answers_json: Optional[dict]
    deterministic_classification_result: Optional[str]
    reviewer_override: Optional[str]
    final_decision: Optional[str]
    rationale: Optional[str]
    assessed_by: str
    assessed_at: datetime
    classification_detail: Optional[ClassificationResult] = None

    model_config = {"from_attributes": True}
