"""Service layer for approval workflow."""
import uuid
from sqlalchemy.orm import Session
from src.db.models import ApprovalRecord, AISystem, ApprovalStatus, AuditEvent
from src.schemas.approval import ApprovalRequest
from src.utils.time import utcnow

ENVIRONMENT_TO_STATUS = {
    ("dev", "approve"): ApprovalStatus.approved_dev,
    ("staging", "approve"): ApprovalStatus.approved_staging,
    ("production", "approve"): ApprovalStatus.approved_production,
    ("dev", "reject"): ApprovalStatus.rejected,
    ("staging", "reject"): ApprovalStatus.rejected,
    ("production", "reject"): ApprovalStatus.rejected,
}


def submit_approval(db: Session, system_id: str, request: ApprovalRequest) -> ApprovalRecord:
    system = db.query(AISystem).filter(AISystem.id == system_id).first()
    if not system:
        raise ValueError(f"System {system_id} not found")

    record = ApprovalRecord(
        id=str(uuid.uuid4()),
        ai_system_id=system_id,
        environment=request.environment,
        decision=request.decision,
        approver=request.approver,
        comments=request.comments,
        decided_at=utcnow(),
    )
    db.add(record)

    new_status = ENVIRONMENT_TO_STATUS.get((request.environment, request.decision))
    if new_status:
        system.approval_status = new_status
        system.updated_at = utcnow()

    db.add(AuditEvent(
        id=str(uuid.uuid4()),
        entity_type="AISystem",
        entity_id=system_id,
        action="approve",
        actor=request.approver,
        details_json={"environment": request.environment, "decision": request.decision},
        created_at=utcnow(),
    ))
    db.commit()
    db.refresh(record)
    return record


def list_approvals(db: Session, system_id: str) -> list[ApprovalRecord]:
    return db.query(ApprovalRecord).filter(ApprovalRecord.ai_system_id == system_id).all()
