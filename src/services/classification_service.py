"""Service layer for risk classification."""
import uuid
from sqlalchemy.orm import Session
from src.db.models import AISystem, RiskAssessment, AuditEvent, RiskTier
from src.classification.rules_engine import classify
from src.schemas.classification import ClassificationRequest
from src.utils.time import utcnow


def run_classification(db: Session, system_id: str, request: ClassificationRequest) -> RiskAssessment:
    system = db.query(AISystem).filter(AISystem.id == system_id).first()
    if not system:
        raise ValueError(f"System {system_id} not found")

    answers = request.questionnaire.model_dump()
    result = classify(answers)

    # Reviewer override takes precedence for final decision
    final = request.reviewer_override or result.proposed_risk_class

    version = db.query(RiskAssessment).filter(RiskAssessment.ai_system_id == system_id).count() + 1

    assessment = RiskAssessment(
        id=str(uuid.uuid4()),
        ai_system_id=system_id,
        assessment_version=version,
        questionnaire_answers_json=answers,
        deterministic_classification_result=result.proposed_risk_class,
        reviewer_override=request.reviewer_override,
        final_decision=final,
        rationale=request.rationale or result.rationale_text,
        assessed_by=request.assessed_by,
        assessed_at=utcnow(),
    )
    db.add(assessment)

    # Update system risk classification
    try:
        system.preliminary_risk_classification = RiskTier(result.proposed_risk_class)
        if request.reviewer_override:
            system.final_risk_classification = RiskTier(request.reviewer_override)
    except ValueError:
        pass

    system.updated_at = utcnow()

    db.add(AuditEvent(
        id=str(uuid.uuid4()),
        entity_type="AISystem",
        entity_id=system_id,
        action="classify",
        actor=request.assessed_by,
        details_json={"result": result.proposed_risk_class, "final": final},
        created_at=utcnow(),
    ))

    db.commit()
    db.refresh(assessment)
    assessment._classification_detail = result
    return assessment


def list_classifications(db: Session, system_id: str) -> list[RiskAssessment]:
    return db.query(RiskAssessment).filter(RiskAssessment.ai_system_id == system_id).all()
