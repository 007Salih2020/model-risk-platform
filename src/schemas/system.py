"""Pydantic schemas for AI System endpoints."""
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field
from src.db.models import SystemType, ApprovalStatus, RiskTier


class AISystemDetailsSchema(BaseModel):
    system_prompt: Optional[str] = None
    retrieval_sources: Optional[str] = None
    training_data_summary: Optional[str] = None
    inference_data_summary: Optional[str] = None
    human_oversight_method: Optional[str] = None
    fallback_procedure: Optional[str] = None
    fairness_notes: Optional[str] = None
    privacy_notes: Optional[str] = None
    security_notes: Optional[str] = None
    monitoring_notes: Optional[str] = None
    geographic_scope: Optional[str] = None


class AISystemCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=255)
    system_type: SystemType
    version: str = "1.0.0"
    description: Optional[str] = None
    business_owner: str
    technical_owner: str
    purpose: Optional[str] = None
    business_unit: Optional[str] = None
    model_provider: Optional[str] = None
    model_name: Optional[str] = None
    deployment_pattern: Optional[str] = None
    revalidation_due_date: Optional[datetime] = None
    details: Optional[AISystemDetailsSchema] = None


class AISystemUpdate(BaseModel):
    name: Optional[str] = None
    version: Optional[str] = None
    description: Optional[str] = None
    business_owner: Optional[str] = None
    technical_owner: Optional[str] = None
    purpose: Optional[str] = None
    business_unit: Optional[str] = None
    model_provider: Optional[str] = None
    model_name: Optional[str] = None
    deployment_pattern: Optional[str] = None
    revalidation_due_date: Optional[datetime] = None
    details: Optional[AISystemDetailsSchema] = None


class AISystemResponse(BaseModel):
    id: str
    name: str
    system_type: SystemType
    version: str
    description: Optional[str]
    business_owner: str
    technical_owner: str
    purpose: Optional[str]
    business_unit: Optional[str]
    model_provider: Optional[str]
    model_name: Optional[str]
    deployment_pattern: Optional[str]
    approval_status: ApprovalStatus
    preliminary_risk_classification: Optional[RiskTier]
    final_risk_classification: Optional[RiskTier]
    review_date: Optional[datetime]
    revalidation_due_date: Optional[datetime]
    created_at: datetime
    updated_at: datetime
    details: Optional[AISystemDetailsSchema] = None

    model_config = {"from_attributes": True}


class AISystemList(BaseModel):
    items: list[AISystemResponse]
    total: int


class BusinessKPICreate(BaseModel):
    kpi_name: str = Field(..., min_length=1, max_length=255)
    kpi_value: float
    kpi_unit: Optional[str] = None
    period: Optional[str] = None
    recorded_by: str = Field(..., min_length=1)


class BusinessKPIResponse(BaseModel):
    id: str
    ai_system_id: str
    kpi_name: str
    kpi_value: float
    kpi_unit: Optional[str]
    period: Optional[str]
    recorded_at: datetime
    recorded_by: str

    model_config = {"from_attributes": True}
