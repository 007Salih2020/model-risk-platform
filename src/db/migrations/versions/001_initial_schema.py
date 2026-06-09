"""Initial schema

Revision ID: 001
Revises:
Create Date: 2024-01-01 00:00:00.000000
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = "001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "ai_systems",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("system_type", sa.String(50), nullable=False),
        sa.Column("version", sa.String(50), default="1.0.0"),
        sa.Column("description", sa.Text),
        sa.Column("business_owner", sa.String(255), nullable=False),
        sa.Column("technical_owner", sa.String(255), nullable=False),
        sa.Column("purpose", sa.Text),
        sa.Column("business_unit", sa.String(255)),
        sa.Column("model_provider", sa.String(255)),
        sa.Column("model_name", sa.String(255)),
        sa.Column("deployment_pattern", sa.String(255)),
        sa.Column("approval_status", sa.String(50), default="draft"),
        sa.Column("preliminary_risk_classification", sa.String(50)),
        sa.Column("final_risk_classification", sa.String(50)),
        sa.Column("review_date", sa.DateTime(timezone=True)),
        sa.Column("revalidation_due_date", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True)),
        sa.Column("updated_at", sa.DateTime(timezone=True)),
    )
    op.create_index("ix_ai_systems_name", "ai_systems", ["name"])

    op.create_table(
        "ai_system_details",
        sa.Column("ai_system_id", sa.String(36), sa.ForeignKey("ai_systems.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("system_prompt", sa.Text),
        sa.Column("retrieval_sources", sa.Text),
        sa.Column("training_data_summary", sa.Text),
        sa.Column("inference_data_summary", sa.Text),
        sa.Column("human_oversight_method", sa.Text),
        sa.Column("fallback_procedure", sa.Text),
        sa.Column("fairness_notes", sa.Text),
        sa.Column("privacy_notes", sa.Text),
        sa.Column("security_notes", sa.Text),
        sa.Column("monitoring_notes", sa.Text),
        sa.Column("geographic_scope", sa.String(255)),
    )

    op.create_table(
        "risk_assessments",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("ai_system_id", sa.String(36), sa.ForeignKey("ai_systems.id", ondelete="CASCADE"), nullable=False),
        sa.Column("assessment_version", sa.Integer, default=1),
        sa.Column("questionnaire_answers_json", sa.JSON),
        sa.Column("deterministic_classification_result", sa.String(50)),
        sa.Column("reviewer_override", sa.String(50)),
        sa.Column("final_decision", sa.String(50)),
        sa.Column("rationale", sa.Text),
        sa.Column("assessed_by", sa.String(255), nullable=False),
        sa.Column("assessed_at", sa.DateTime(timezone=True)),
    )

    op.create_table(
        "evidence_artifacts",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("ai_system_id", sa.String(36), sa.ForeignKey("ai_systems.id", ondelete="CASCADE"), nullable=False),
        sa.Column("artifact_type", sa.String(50), nullable=False),
        sa.Column("file_name", sa.String(255), nullable=False),
        sa.Column("file_path", sa.String(1024), nullable=False),
        sa.Column("uploaded_by", sa.String(255), nullable=False),
        sa.Column("description", sa.Text),
        sa.Column("metadata_json", sa.JSON),
        sa.Column("created_at", sa.DateTime(timezone=True)),
    )

    op.create_table(
        "validation_runs",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("ai_system_id", sa.String(36), sa.ForeignKey("ai_systems.id", ondelete="CASCADE"), nullable=False),
        sa.Column("validation_type", sa.String(50), nullable=False),
        sa.Column("status", sa.String(50), default="pending"),
        sa.Column("summary", sa.Text),
        sa.Column("metrics_json", sa.JSON),
        sa.Column("executed_by", sa.String(255), nullable=False),
        sa.Column("executed_at", sa.DateTime(timezone=True)),
    )

    op.create_table(
        "approval_records",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("ai_system_id", sa.String(36), sa.ForeignKey("ai_systems.id", ondelete="CASCADE"), nullable=False),
        sa.Column("environment", sa.String(50), nullable=False),
        sa.Column("decision", sa.String(50), nullable=False),
        sa.Column("approver", sa.String(255), nullable=False),
        sa.Column("comments", sa.Text),
        sa.Column("decided_at", sa.DateTime(timezone=True)),
    )

    op.create_table(
        "incident_logs",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("ai_system_id", sa.String(36), sa.ForeignKey("ai_systems.id", ondelete="CASCADE"), nullable=False),
        sa.Column("incident_type", sa.String(100), nullable=False),
        sa.Column("severity", sa.String(50), nullable=False),
        sa.Column("description", sa.Text, nullable=False),
        sa.Column("remediation", sa.Text),
        sa.Column("opened_at", sa.DateTime(timezone=True)),
        sa.Column("closed_at", sa.DateTime(timezone=True)),
    )

    op.create_table(
        "audit_events",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("entity_type", sa.String(100), nullable=False),
        sa.Column("entity_id", sa.String(36), nullable=False),
        sa.Column("action", sa.String(100), nullable=False),
        sa.Column("actor", sa.String(255), nullable=False),
        sa.Column("details_json", sa.JSON),
        sa.Column("created_at", sa.DateTime(timezone=True)),
    )


def downgrade() -> None:
    op.drop_table("audit_events")
    op.drop_table("incident_logs")
    op.drop_table("approval_records")
    op.drop_table("validation_runs")
    op.drop_table("evidence_artifacts")
    op.drop_table("risk_assessments")
    op.drop_table("ai_system_details")
    op.drop_index("ix_ai_systems_name", "ai_systems")
    op.drop_table("ai_systems")
