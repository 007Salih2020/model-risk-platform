"""Pydantic schemas for reporting and dashboard."""
from datetime import datetime
from typing import Optional, Any
from pydantic import BaseModel


class BusinessValueSummary(BaseModel):
    systems_with_kpis: int
    total_kpis_tracked: int
    top_value_driver: Optional[str]
    top_kpis: list[dict[str, Any]]
    kpis_by_business_unit: dict[str, int]


class DashboardSummary(BaseModel):
    total_systems: int
    by_risk_tier: dict[str, int]
    by_approval_status: dict[str, int]
    by_system_type: dict[str, int]
    overdue_reviews: int
    missing_evidence: int
    open_incidents: int
    business_value: Optional[BusinessValueSummary] = None
    generated_at: datetime


class GovernanceReport(BaseModel):
    system_id: str
    system_name: str
    report_type: str
    content: str
    generated_at: datetime
    generated_by: str


class IncidentLogResponse(BaseModel):
    id: str
    ai_system_id: str
    incident_type: str
    severity: str
    description: str
    remediation: Optional[str]
    opened_at: datetime
    closed_at: Optional[datetime]

    model_config = {"from_attributes": True}


class IncidentCreate(BaseModel):
    incident_type: str
    severity: str
    description: str
    remediation: Optional[str] = None
