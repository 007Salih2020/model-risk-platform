"""SQLAlchemy ORM models for the Model Risk Platform."""
import uuid
from datetime import datetime, timezone
from typing import Optional
from sqlalchemy import (
    String, Text, DateTime, ForeignKey, JSON, Enum as SAEnum, Float
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from src.db.base import Base


def _uuid() -> str:
    return str(uuid.uuid4())


def _now() -> datetime:
    return datetime.now(timezone.utc)


# ── Enumerations ──────────────────────────────────────────────────────────────

import enum


class SystemType(str, enum.Enum):
    classic_ml = "classic_ml"
    llm_app = "llm_app"
    rag = "rag"
    document_ai = "document_ai"
    agentic_workflow = "agentic_workflow"
    hybrid = "hybrid"


class ApprovalStatus(str, enum.Enum):
    draft = "draft"
    submitted = "submitted"
    under_review = "under_review"
    approved_dev = "approved_dev"
    approved_staging = "approved_staging"
    approved_production = "approved_production"
    rejected = "rejected"
    retired = "retired"


class RiskTier(str, enum.Enum):
    unacceptable = "unacceptable"
    high = "high"
    limited = "limited"
    minimal = "minimal"
    unknown = "unknown"


class ArtifactType(str, enum.Enum):
    evaluation = "evaluation"
    test_results = "test_results"
    screenshot = "screenshot"
    policy_exception = "policy_exception"
    validation_memo = "validation_memo"
    model_card = "model_card"
    fairness_report = "fairness_report"
    other = "other"


class ValidationStatus(str, enum.Enum):
    pending = "pending"
    passed = "passed"
    failed = "failed"
    warning = "warning"


class IncidentSeverity(str, enum.Enum):
    low = "low"
    medium = "medium"
    high = "high"
    critical = "critical"


# ── Models ────────────────────────────────────────────────────────────────────

class AISystem(Base):
    __tablename__ = "ai_systems"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    system_type: Mapped[SystemType] = mapped_column(SAEnum(SystemType), nullable=False)
    version: Mapped[str] = mapped_column(String(50), default="1.0.0")
    description: Mapped[Optional[str]] = mapped_column(Text)
    business_owner: Mapped[str] = mapped_column(String(255), nullable=False)
    technical_owner: Mapped[str] = mapped_column(String(255), nullable=False)
    purpose: Mapped[Optional[str]] = mapped_column(Text)
    business_unit: Mapped[Optional[str]] = mapped_column(String(255))
    model_provider: Mapped[Optional[str]] = mapped_column(String(255))
    model_name: Mapped[Optional[str]] = mapped_column(String(255))
    deployment_pattern: Mapped[Optional[str]] = mapped_column(String(255))
    approval_status: Mapped[ApprovalStatus] = mapped_column(
        SAEnum(ApprovalStatus), default=ApprovalStatus.draft
    )
    preliminary_risk_classification: Mapped[Optional[RiskTier]] = mapped_column(SAEnum(RiskTier))
    final_risk_classification: Mapped[Optional[RiskTier]] = mapped_column(SAEnum(RiskTier))
    review_date: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    revalidation_due_date: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, onupdate=_now)

    details: Mapped[Optional["AISystemDetails"]] = relationship(
        "AISystemDetails", back_populates="system", uselist=False, cascade="all, delete-orphan"
    )
    risk_assessments: Mapped[list["RiskAssessment"]] = relationship(
        "RiskAssessment", back_populates="system", cascade="all, delete-orphan"
    )
    evidence_artifacts: Mapped[list["EvidenceArtifact"]] = relationship(
        "EvidenceArtifact", back_populates="system", cascade="all, delete-orphan"
    )
    validation_runs: Mapped[list["ValidationRun"]] = relationship(
        "ValidationRun", back_populates="system", cascade="all, delete-orphan"
    )
    approval_records: Mapped[list["ApprovalRecord"]] = relationship(
        "ApprovalRecord", back_populates="system", cascade="all, delete-orphan"
    )
    incidents: Mapped[list["IncidentLog"]] = relationship(
        "IncidentLog", back_populates="system", cascade="all, delete-orphan"
    )
    business_kpis: Mapped[list["BusinessKPI"]] = relationship(
        "BusinessKPI", back_populates="system", cascade="all, delete-orphan"
    )


class AISystemDetails(Base):
    __tablename__ = "ai_system_details"

    ai_system_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("ai_systems.id", ondelete="CASCADE"), primary_key=True
    )
    system_prompt: Mapped[Optional[str]] = mapped_column(Text)
    retrieval_sources: Mapped[Optional[str]] = mapped_column(Text)
    training_data_summary: Mapped[Optional[str]] = mapped_column(Text)
    inference_data_summary: Mapped[Optional[str]] = mapped_column(Text)
    human_oversight_method: Mapped[Optional[str]] = mapped_column(Text)
    fallback_procedure: Mapped[Optional[str]] = mapped_column(Text)
    fairness_notes: Mapped[Optional[str]] = mapped_column(Text)
    privacy_notes: Mapped[Optional[str]] = mapped_column(Text)
    security_notes: Mapped[Optional[str]] = mapped_column(Text)
    monitoring_notes: Mapped[Optional[str]] = mapped_column(Text)
    geographic_scope: Mapped[Optional[str]] = mapped_column(String(255))

    system: Mapped["AISystem"] = relationship("AISystem", back_populates="details")


class RiskAssessment(Base):
    __tablename__ = "risk_assessments"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    ai_system_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("ai_systems.id", ondelete="CASCADE"), nullable=False
    )
    assessment_version: Mapped[int] = mapped_column(default=1)
    questionnaire_answers_json: Mapped[Optional[dict]] = mapped_column(JSON)
    deterministic_classification_result: Mapped[Optional[str]] = mapped_column(String(50))
    reviewer_override: Mapped[Optional[str]] = mapped_column(String(50))
    final_decision: Mapped[Optional[str]] = mapped_column(String(50))
    rationale: Mapped[Optional[str]] = mapped_column(Text)
    assessed_by: Mapped[str] = mapped_column(String(255), nullable=False)
    assessed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)

    system: Mapped["AISystem"] = relationship("AISystem", back_populates="risk_assessments")


class EvidenceArtifact(Base):
    __tablename__ = "evidence_artifacts"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    ai_system_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("ai_systems.id", ondelete="CASCADE"), nullable=False
    )
    artifact_type: Mapped[ArtifactType] = mapped_column(SAEnum(ArtifactType), nullable=False)
    file_name: Mapped[str] = mapped_column(String(255), nullable=False)
    file_path: Mapped[str] = mapped_column(String(1024), nullable=False)
    uploaded_by: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text)
    metadata_json: Mapped[Optional[dict]] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)

    system: Mapped["AISystem"] = relationship("AISystem", back_populates="evidence_artifacts")


class ValidationRun(Base):
    __tablename__ = "validation_runs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    ai_system_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("ai_systems.id", ondelete="CASCADE"), nullable=False
    )
    validation_type: Mapped[str] = mapped_column(String(50), nullable=False)
    status: Mapped[ValidationStatus] = mapped_column(SAEnum(ValidationStatus), default=ValidationStatus.pending)
    summary: Mapped[Optional[str]] = mapped_column(Text)
    metrics_json: Mapped[Optional[dict]] = mapped_column(JSON)
    executed_by: Mapped[str] = mapped_column(String(255), nullable=False)
    executed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)

    system: Mapped["AISystem"] = relationship("AISystem", back_populates="validation_runs")


class ApprovalRecord(Base):
    __tablename__ = "approval_records"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    ai_system_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("ai_systems.id", ondelete="CASCADE"), nullable=False
    )
    environment: Mapped[str] = mapped_column(String(50), nullable=False)
    decision: Mapped[str] = mapped_column(String(50), nullable=False)
    approver: Mapped[str] = mapped_column(String(255), nullable=False)
    comments: Mapped[Optional[str]] = mapped_column(Text)
    decided_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)

    system: Mapped["AISystem"] = relationship("AISystem", back_populates="approval_records")


class IncidentLog(Base):
    __tablename__ = "incident_logs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    ai_system_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("ai_systems.id", ondelete="CASCADE"), nullable=False
    )
    incident_type: Mapped[str] = mapped_column(String(100), nullable=False)
    severity: Mapped[IncidentSeverity] = mapped_column(SAEnum(IncidentSeverity), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    remediation: Mapped[Optional[str]] = mapped_column(Text)
    opened_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    closed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))

    system: Mapped["AISystem"] = relationship("AISystem", back_populates="incidents")


class BusinessKPI(Base):
    __tablename__ = "business_kpis"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    ai_system_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("ai_systems.id", ondelete="CASCADE"), nullable=False
    )
    kpi_name: Mapped[str] = mapped_column(String(255), nullable=False)
    kpi_value: Mapped[float] = mapped_column(Float, nullable=False)
    kpi_unit: Mapped[Optional[str]] = mapped_column(String(50))
    period: Mapped[Optional[str]] = mapped_column(String(50))
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    recorded_by: Mapped[str] = mapped_column(String(255), nullable=False)

    system: Mapped["AISystem"] = relationship("AISystem", back_populates="business_kpis")


class AuditEvent(Base):
    __tablename__ = "audit_events"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    entity_type: Mapped[str] = mapped_column(String(100), nullable=False)
    entity_id: Mapped[str] = mapped_column(String(36), nullable=False)
    action: Mapped[str] = mapped_column(String(100), nullable=False)
    actor: Mapped[str] = mapped_column(String(255), nullable=False)
    details_json: Mapped[Optional[dict]] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
