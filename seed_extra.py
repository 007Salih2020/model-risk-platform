"""One-time script to populate the SQLite DB with rich demo data."""
import os
os.environ.setdefault("DATABASE_URL", "sqlite:///./mrp_local.db")

import uuid
from datetime import datetime, timezone, timedelta
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from src.db.base import Base
from src.db import models
from src.db.models import (
    AISystem, RiskAssessment, ApprovalRecord, IncidentLog,
    EvidenceArtifact, ValidationRun, AuditEvent, BusinessKPI,
    ArtifactType, ValidationStatus, IncidentSeverity
)

engine = create_engine("sqlite:///./mrp_local.db", connect_args={"check_same_thread": False})
Session = sessionmaker(bind=engine)
db = Session()

def now(): return datetime.now(timezone.utc)
def days_ago(n): return now() - timedelta(days=n)
def days_from_now(n): return now() + timedelta(days=n)
def uid(): return str(uuid.uuid4())

# ── Fetch seeded systems ──────────────────────────────────────────────────────
systems = db.query(AISystem).all()
if not systems:
    print("No systems found. Run: venv/bin/python -m src.cli.app seed-demo first.")
    exit(1)

credit = next(s for s in systems if "Credit" in s.name)
rag    = next(s for s in systems if "RAG" in s.name)
aml    = next(s for s in systems if "AML" in s.name)

print(f"Found: {[s.name for s in systems]}")

# ── Risk Assessments ──────────────────────────────────────────────────────────
assessments = [
    RiskAssessment(
        id=uid(), ai_system_id=credit.id, assessment_version=1,
        questionnaire_answers_json={
            "influences_credit_or_lending": True, "is_customer_facing": True,
            "processes_personal_data": True, "has_human_review": True,
            "has_monitoring": True, "has_fallback": True,
            "impacts_significant_decisions": True, "is_fully_automated": False,
        },
        deterministic_classification_result="high",
        reviewer_override=None, final_decision="high",
        rationale="Credit scoring directly influences lending decisions for retail customers. EU AI Act Annex III applies. SR 11-7 independent validation completed Q3 2024.",
        assessed_by="Dr. Elena Vasquez (Model Risk)", assessed_at=days_ago(90),
    ),
    RiskAssessment(
        id=uid(), ai_system_id=credit.id, assessment_version=2,
        questionnaire_answers_json={
            "influences_credit_or_lending": True, "is_customer_facing": True,
            "processes_personal_data": True, "has_human_review": True,
            "has_monitoring": True, "has_fallback": True,
        },
        deterministic_classification_result="high",
        reviewer_override=None, final_decision="high",
        rationale="Annual revalidation confirms HIGH risk classification. No change to use case or deployment pattern. Additional fairness controls added.",
        assessed_by="Dr. Elena Vasquez (Model Risk)", assessed_at=days_ago(10),
    ),
    RiskAssessment(
        id=uid(), ai_system_id=rag.id, assessment_version=1,
        questionnaire_answers_json={
            "is_customer_facing": True, "processes_personal_data": False,
            "has_human_review": True, "has_monitoring": True,
            "is_internal_productivity_only": False, "has_fallback": True,
        },
        deterministic_classification_result="limited",
        reviewer_override=None, final_decision="limited",
        rationale="Customer-facing LLM assistant. Transparency obligations apply per EU AI Act Art. 52. No significant automated decisions. Human escalation always available.",
        assessed_by="Marcus Webb (AI Governance)", assessed_at=days_ago(45),
    ),
    RiskAssessment(
        id=uid(), ai_system_id=aml.id, assessment_version=1,
        questionnaire_answers_json={
            "influences_aml_or_sanctions": True, "is_customer_facing": False,
            "processes_personal_data": True, "has_human_review": True,
            "has_monitoring": True, "has_fallback": True,
            "impacts_significant_decisions": True,
        },
        deterministic_classification_result="high",
        reviewer_override=None, final_decision="high",
        rationale="AML alert prioritisation directly supports financial crime investigation. Regulatory obligation under POCA 2002 and EU AMLD6. Independent validation by Group Model Risk required.",
        assessed_by="Amara Diallo (Financial Crime Risk)", assessed_at=days_ago(30),
    ),
]
db.add_all(assessments)

# ── Approval Records ──────────────────────────────────────────────────────────
approvals = [
    # Credit model — full production approval trail
    ApprovalRecord(id=uid(), ai_system_id=credit.id, environment="dev",
        decision="approve", approver="James Okafor (Tech Lead)",
        comments="Unit tests pass. Code review complete. No critical findings.",
        decided_at=days_ago(180)),
    ApprovalRecord(id=uid(), ai_system_id=credit.id, environment="staging",
        decision="approve", approver="Dr. Elena Vasquez (Model Risk)",
        comments="Independent validation complete. Gini 0.71, KS 0.42. Fairness checks passed. Minor documentation gap remediated.",
        decided_at=days_ago(120)),
    ApprovalRecord(id=uid(), ai_system_id=credit.id, environment="production",
        decision="approve", approver="Richard Thornton (CRO)",
        comments="Approved for production deployment. Revalidation due in 12 months. Monitoring dashboard reviewed and signed off.",
        decided_at=days_ago(90)),

    # RAG assistant — staging only
    ApprovalRecord(id=uid(), ai_system_id=rag.id, environment="dev",
        decision="approve", approver="Tom Brennan (Tech Lead)",
        comments="Prompt injection tests passed. Hallucination rate <3% on test set. PII filter validated.",
        decided_at=days_ago(60)),
    ApprovalRecord(id=uid(), ai_system_id=rag.id, environment="staging",
        decision="approve", approver="Marcus Webb (AI Governance)",
        comments="Transparency disclosure implemented. Escalation flow tested. Approved for staging. Production approval pending legal review of EU AI Act obligations.",
        decided_at=days_ago(30)),

    # AML model — under review, one rejection
    ApprovalRecord(id=uid(), ai_system_id=aml.id, environment="dev",
        decision="approve", approver="Fatima Al-Hassan (Tech Lead)",
        comments="Backtesting complete. Precision 0.84, Recall 0.91 on holdout set.",
        decided_at=days_ago(50)),
    ApprovalRecord(id=uid(), ai_system_id=aml.id, environment="staging",
        decision="reject", approver="Amara Diallo (Financial Crime Risk)",
        comments="REJECTED: Independent validation not yet complete. Fairness audit report missing. Resubmit with full validation pack.",
        decided_at=days_ago(20)),
]
db.add_all(approvals)

# ── Evidence Artifacts ────────────────────────────────────────────────────────
evidence = [
    EvidenceArtifact(id=uid(), ai_system_id=credit.id,
        artifact_type=ArtifactType.model_card, file_name="credit_model_card_v2.3.1.md",
        file_path="./uploads/credit_model_card.md", uploaded_by="James Okafor",
        description="Full model card including training data, evaluation metrics, fairness results, and limitations.",
        metadata_json={"size_bytes": 24500, "version": "2.3.1"}, created_at=days_ago(85)),
    EvidenceArtifact(id=uid(), ai_system_id=credit.id,
        artifact_type=ArtifactType.fairness_report, file_name="fairness_audit_Q3_2024.pdf",
        file_path="./uploads/fairness_audit_q3.pdf", uploaded_by="Dr. Elena Vasquez",
        description="Quarterly fairness audit. Demographic parity difference: 0.04 (within threshold). Equal opportunity difference: 0.03.",
        metadata_json={"size_bytes": 187000, "quarter": "Q3-2024"}, created_at=days_ago(80)),
    EvidenceArtifact(id=uid(), ai_system_id=credit.id,
        artifact_type=ArtifactType.evaluation, file_name="model_evaluation_v2.3.1.json",
        file_path="./uploads/eval_credit.json", uploaded_by="James Okafor",
        description="Holdout evaluation: Gini=0.71, KS=0.42, AUC=0.856, Brier=0.14",
        metadata_json={"gini": 0.71, "ks": 0.42, "auc": 0.856}, created_at=days_ago(95)),
    EvidenceArtifact(id=uid(), ai_system_id=credit.id,
        artifact_type=ArtifactType.validation_memo, file_name="sr117_validation_memo.pdf",
        file_path="./uploads/sr117_memo.pdf", uploaded_by="Dr. Elena Vasquez",
        description="SR 11-7 independent validation memo. Outcome: Approved with conditions. 2 minor findings remediated.",
        metadata_json={"size_bytes": 342000, "findings": 2}, created_at=days_ago(88)),

    EvidenceArtifact(id=uid(), ai_system_id=rag.id,
        artifact_type=ArtifactType.test_results, file_name="rag_hallucination_test_results.json",
        file_path="./uploads/rag_test.json", uploaded_by="Tom Brennan",
        description="500-question test set. Hallucination rate: 2.8%. Refusal rate on out-of-scope: 94%.",
        metadata_json={"hallucination_rate": 0.028, "refusal_rate": 0.94}, created_at=days_ago(55)),
    EvidenceArtifact(id=uid(), ai_system_id=rag.id,
        artifact_type=ArtifactType.policy_exception, file_name="llm_policy_exception_001.pdf",
        file_path="./uploads/llm_exception.pdf", uploaded_by="Marcus Webb",
        description="Policy exception approved for use of third-party LLM (Azure OpenAI). Data residency confirmed EU.",
        metadata_json={"exception_id": "PE-2024-001", "approved_by": "CISO"}, created_at=days_ago(70)),

    EvidenceArtifact(id=uid(), ai_system_id=aml.id,
        artifact_type=ArtifactType.evaluation, file_name="aml_backtest_results.json",
        file_path="./uploads/aml_eval.json", uploaded_by="Fatima Al-Hassan",
        description="Backtesting on 12-month holdout. Precision: 0.84, Recall: 0.91, F1: 0.87. False positive reduction: 34%.",
        metadata_json={"precision": 0.84, "recall": 0.91, "f1": 0.87}, created_at=days_ago(48)),
]
db.add_all(evidence)

# ── Validation Runs ───────────────────────────────────────────────────────────
validations = [
    ValidationRun(id=uid(), ai_system_id=credit.id, validation_type="bias",
        status=ValidationStatus.passed,
        summary="Fairlearn bias check passed. DPD=0.04 (threshold 0.10). EOD=0.03 (threshold 0.10). All protected attributes within acceptable range.",
        metrics_json={"protected_attributes": ["age_band", "gender"], "results": {
            "age_band": {"demographic_parity_difference": 0.04, "equalized_odds_difference": 0.03},
            "gender": {"demographic_parity_difference": 0.02, "equalized_odds_difference": 0.02},
        }},
        executed_by="Dr. Elena Vasquez", executed_at=days_ago(82)),
    ValidationRun(id=uid(), ai_system_id=credit.id, validation_type="explainability",
        status=ValidationStatus.passed,
        summary="SHAP explainability report generated. Top features: credit_score, debt_to_income, payment_history. Model behaviour consistent with domain expectations.",
        metrics_json={"top_features": [
            {"feature": "credit_score", "mean_abs_shap": 0.312},
            {"feature": "debt_to_income", "mean_abs_shap": 0.198},
            {"feature": "payment_history_12m", "mean_abs_shap": 0.154},
            {"feature": "loan_to_value", "mean_abs_shap": 0.121},
            {"feature": "employment_months", "mean_abs_shap": 0.089},
        ], "n_features": 42, "n_samples": 50000},
        executed_by="James Okafor", executed_at=days_ago(83)),
    ValidationRun(id=uid(), ai_system_id=aml.id, validation_type="bias",
        status=ValidationStatus.warning,
        summary="WARNING: Bias check incomplete. Protected attribute 'nationality' not available in test dataset. Rerun required with full demographic data.",
        metrics_json={"protected_attributes": ["nationality"], "results": {
            "nationality": {"error": "column not found in dataset"}
        }},
        executed_by="Fatima Al-Hassan", executed_at=days_ago(22)),
    ValidationRun(id=uid(), ai_system_id=rag.id, validation_type="explainability",
        status=ValidationStatus.warning,
        summary="Explainability check skipped — LLM/RAG systems not supported by SHAP TreeExplainer. Manual review of retrieval sources conducted instead.",
        metrics_json={"note": "RAG systems require manual explainability review", "retrieval_sources_reviewed": True},
        executed_by="Tom Brennan", executed_at=days_ago(52)),
]
db.add_all(validations)

# ── Incidents ─────────────────────────────────────────────────────────────────
incidents = [
    IncidentLog(id=uid(), ai_system_id=credit.id,
        incident_type="model_drift", severity=IncidentSeverity.medium,
        description="PSI score exceeded threshold (0.23 vs 0.20 limit) for 'employment_months' feature following economic data update. Model performance within acceptable range but drift flagged.",
        remediation="Feature distribution investigated. Root cause: post-pandemic employment pattern shift. Model recalibration scheduled for Q1 2025. Monitoring threshold temporarily adjusted.",
        opened_at=days_ago(45), closed_at=days_ago(30)),
    IncidentLog(id=uid(), ai_system_id=rag.id,
        incident_type="hallucination_spike", severity=IncidentSeverity.high,
        description="Hallucination rate increased to 8.4% (threshold 5%) following Azure OpenAI model version update from gpt-4-0613 to gpt-4-turbo. Incorrect fee information provided to 3 customers.",
        remediation="Rolled back to gpt-4-0613. Affected customers contacted and corrected. Retrieval prompt updated with stricter grounding instructions. Version pinning policy implemented.",
        opened_at=days_ago(20), closed_at=days_ago(12)),
    IncidentLog(id=uid(), ai_system_id=aml.id,
        incident_type="data_quality", severity=IncidentSeverity.low,
        description="Batch scoring job failed for 2% of transactions due to missing correspondent bank codes in upstream data feed. Affected transactions routed to manual review queue.",
        remediation="Data pipeline fix deployed. Missing code imputation logic added. Upstream data team notified. No regulatory impact — all transactions reviewed manually.",
        opened_at=days_ago(10), closed_at=None),  # still open
]
db.add_all(incidents)

# ── Audit Events ──────────────────────────────────────────────────────────────
audit_events = [
    AuditEvent(id=uid(), entity_type="AISystem", entity_id=credit.id,
        action="create", actor="seed-demo", details_json={"name": credit.name}, created_at=days_ago(200)),
    AuditEvent(id=uid(), entity_type="AISystem", entity_id=credit.id,
        action="classify", actor="Dr. Elena Vasquez",
        details_json={"result": "high", "final": "high"}, created_at=days_ago(90)),
    AuditEvent(id=uid(), entity_type="AISystem", entity_id=credit.id,
        action="approve", actor="Richard Thornton (CRO)",
        details_json={"environment": "production", "decision": "approve"}, created_at=days_ago(90)),
    AuditEvent(id=uid(), entity_type="AISystem", entity_id=aml.id,
        action="classify", actor="Amara Diallo",
        details_json={"result": "high", "final": "high"}, created_at=days_ago(30)),
    AuditEvent(id=uid(), entity_type="AISystem", entity_id=rag.id,
        action="approve", actor="Marcus Webb",
        details_json={"environment": "staging", "decision": "approve"}, created_at=days_ago(30)),
]
db.add_all(audit_events)

# ── Business KPIs ────────────────────────────────────────────────────────────
kpis = [
    BusinessKPI(id=uid(), ai_system_id=credit.id,
        kpi_name="loss_avoidance", kpi_value=2400000,
        kpi_unit="GBP/year", period="FY 2025",
        recorded_by="Richard Thornton (CRO)", recorded_at=days_ago(15)),
    BusinessKPI(id=uid(), ai_system_id=credit.id,
        kpi_name="false_positive_rate", kpi_value=3.2,
        kpi_unit="%", period="Q1 2026",
        recorded_by="Dr. Elena Vasquez", recorded_at=days_ago(10)),
    BusinessKPI(id=uid(), ai_system_id=credit.id,
        kpi_name="decision_speed", kpi_value=1.8,
        kpi_unit="seconds", period="Q1 2026",
        recorded_by="James Okafor", recorded_at=days_ago(8)),
    BusinessKPI(id=uid(), ai_system_id=rag.id,
        kpi_name="ticket_deflection_rate", kpi_value=34,
        kpi_unit="%", period="Q1 2026",
        recorded_by="Tom Brennan", recorded_at=days_ago(12)),
    BusinessKPI(id=uid(), ai_system_id=rag.id,
        kpi_name="avg_resolution_time", kpi_value=2.1,
        kpi_unit="minutes", period="Q1 2026",
        recorded_by="Tom Brennan", recorded_at=days_ago(12)),
    BusinessKPI(id=uid(), ai_system_id=rag.id,
        kpi_name="customer_satisfaction", kpi_value=4.2,
        kpi_unit="/5", period="Q1 2026",
        recorded_by="Marcus Webb", recorded_at=days_ago(7)),
    BusinessKPI(id=uid(), ai_system_id=aml.id,
        kpi_name="alerts_triaged_per_day", kpi_value=1200,
        kpi_unit="count", period="monthly",
        recorded_by="Fatima Al-Hassan", recorded_at=days_ago(5)),
    BusinessKPI(id=uid(), ai_system_id=aml.id,
        kpi_name="escalation_accuracy", kpi_value=91,
        kpi_unit="%", period="Q1 2026",
        recorded_by="Amara Diallo", recorded_at=days_ago(5)),
]
db.add_all(kpis)

db.commit()
db.close()

print("\n✅ Demo database populated:")
print("   - 3 AI systems (Credit, RAG, AML)")
print("   - 4 risk assessments")
print("   - 7 approval records")
print("   - 7 evidence artifacts")
print("   - 4 validation runs")
print("   - 3 incidents (1 open)")
print("   - 5 audit events")
print("   - 8 business KPIs")
print("\nRefresh the Streamlit UI — inventory should now be populated.")
